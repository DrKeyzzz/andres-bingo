"""Pick the 49 cut points that best fit the script, then check each word clip."""
import re, json
import split_santa as s
SRC = 'source/santa-full.mp3'
total = s.duration(SRC)
sil = [(a, b) for a, b in s.silences(SRC, min_len=0.2) if a > 0.05 and b < total - 0.05]
text = open('santa-script.txt').read().strip().split('\n\n...\n\n')
def syl(t):
    return sum(max(1, len(re.findall(r'[aeiouy]+', w.lower()))) for w in re.findall(r"[A-Za-z']+", t))
exp = [syl(t) for t in text]
N, M = len(text), len(sil)
mid = [(a + b) / 2 for a, b in sil]
pts = [0.0] + mid + [total]          # index 0 = start, M+1 = end
def fit(rate, base):
    INF = float('inf')
    # dp[k][j]: best cost with k segments ending at point j
    dp = [[INF] * (M + 2) for _ in range(N + 1)]; bk = [[-1] * (M + 2) for _ in range(N + 1)]
    dp[0][0] = 0
    for k in range(1, N + 1):
        for j in range(1, M + 2):
            if k == N and j != M + 1: continue
            if k < N and j == M + 1: continue
            gap = 0 if j == M + 1 else (sil[j - 1][1] - sil[j - 1][0])
            for i in range(0, j):
                if dp[k - 1][i] == INF: continue
                L = pts[j] - pts[i]
                c = dp[k - 1][i] + ((L - (base + rate * exp[k - 1])) / 1.0) ** 2 - 3.0 * gap
                if c < dp[k][j]: dp[k][j] = c; bk[k][j] = i
    cuts = []; j = M + 1
    for k in range(N, 0, -1):
        i = bk[k][j]; cuts.append((pts[i], pts[j])); j = i
    return cuts[::-1], dp[N][M + 1]
rate, base = 0.35, 1.5
for _ in range(4):
    segs, cost = fit(rate, base)
    import statistics as st
    xs = exp; ys = [b - a for a, b in segs]
    mx, my = st.mean(xs), st.mean(ys)
    rate = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs); base = my - rate * mx
print(f"rate {rate:.2f}s/syllable base {base:.2f}s")
# check: each word segment should have one interior pause splitting it into two similar halves
report = []
for k, ((a, b), t) in enumerate(zip(segs, text)):
    inner = [(x, y) for x, y in sil if x > a + 0.3 and y < b - 0.3]
    note = ''
    if k < 48:
        if not inner: note = 'NO INNER PAUSE'
        else:
            x, y = max(inner, key=lambda g: g[1] - g[0])
            h1 = x - a; h2 = b - y
            r = min(h1, h2) / max(h1, h2)
            if r < 0.45: note = f'halves uneven {h1:.1f}/{h2:.1f}'
    report.append((s.NAMES[k], round(b - a, 2), exp[k], note))
for r in report: print(*r)
json.dump([[a, b] for a, b in segs], open('source/cuts.json', 'w'))
print('flagged:', sum(1 for r in report if r[3]))
