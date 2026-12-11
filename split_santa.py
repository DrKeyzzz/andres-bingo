"""Cut one Santa recording of santa-script.txt into audio/<word>.mp3 clips.

Usage: python3 split_santa.py /path/to/recording.mp3

The script reads the lines in santa-script.txt order, finds every pause in the
recording, and cuts at the longest pauses (between lines), never the shorter
pause inside a line. It trims silence, evens out the loudness, and writes one
mp3 per line with the name the bingo page expects.
"""
import re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).parent
WORDS = ["Advent Calendar","Angel","Candy Cane","Caroling","Chimney","Christmas Cookies","Christmas Eve","Christmas Lights",
"Christmas Morning","Christmas Tree","Eggnog","Elf","Festive Sweater","Fireplace","Gingerbread","Gingerbread House",
"Holiday Music","Holly","Hot Cocoa","Ice Skates","Jingle Bells","Milk and Cookies","Mistletoe","Mrs. Claus",
"North Pole","Nutcracker","Ornaments","Peppermint","Poinsettia","Presents","Reindeer","Ribbon",
"Rudolph","Santa Claus","Scarf","Silent Night","Sledding","Sleigh","Snow Globe","Snowflake",
"Snowman","Star","Stocking","Tinsel","Toy Train","Winter Mittens","Wrapping Paper","Wreath"]
slug = lambda w: re.sub(r"[^a-z0-9]+", "-", w.lower()).strip("-")
NAMES = [slug(w) for w in WORDS] + ["bingo", "new-game"]


# trim the ends, keep up to 0.7 s of pause inside a line, even out loudness
FILTER = ("silenceremove=start_periods=1:start_threshold=-40dB,areverse,"
          "silenceremove=start_periods=1:start_threshold=-40dB,areverse,"
          "silenceremove=stop_periods=-1:stop_threshold=-40dB:stop_duration=0.7:stop_silence=0.7")


def duration(f):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)],
                         capture_output=True, text=True).stdout
    return float(out.strip())


def silences(f, noise="-35dB", min_len=0.25):
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(f), "-af", f"silencedetect=noise={noise}:d={min_len}",
                          "-f", "null", "-"], capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
    return list(zip(starts, ends))


def main(src):
    src = Path(src)
    total = duration(src)
    gaps = [(s, e) for s, e in silences(src) if s > 0.05 and e < total - 0.05]   # inner pauses only
    need = len(NAMES) - 1
    if len(gaps) < need:
        sys.exit(f"Found only {len(gaps)} pauses but need {need}. Was every line read, with a pause between?")
    cuts = sorted(sorted(gaps, key=lambda g: g[1] - g[0], reverse=True)[:need])
    bounds = [0.0] + [(s + e) / 2 for s, e in cuts] + [total]
    out = HERE / "audio"
    out.mkdir(exist_ok=True)
    for i, name in enumerate(NAMES):
        a, b = bounds[i], bounds[i + 1]
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{a:.3f}", "-to", f"{b:.3f}",
                        "-i", str(src), "-af",
                        FILTER + ","
                        "loudnorm=I=-16:TP=-1.5,apad=pad_dur=0.1",
                        "-ar", "44100", "-ac", "1", "-b:a", "96k", str(out / f"{name}.mp3")], check=True)
        print(f"{name:20s} {b - a:5.2f}s")
    print(f"\n{len(NAMES)} clips written to {out}")


if __name__ == "__main__":
    main(sys.argv[1])
