#!/usr/bin/env python3
"""quick_short.py - render a Vice City Drops Short from a JSON list of shots and captions.

One command, no hand-built ffmpeg chains:
    python3 tools/quick_short.py shorts/2026-12-08_slug.json [--frames DIR] [--dry-run]

Output: 1080x1920 30 fps H.264 + AAC, text cards, slow zoom on every shot, cuts on the
music beat, music under everything and a FOLLOW end card.

JSON format (only "out", "music" and "shots" are required):
{
  "out": "videos/2026-12-08_slug.mp4",
  "music": "music/mixkit_synthwave_173.mp3",   # local file or https URL
  "music_start": 40,                            # seconds into the track (start at a loud part)
  "bpm": 0,                                     # 0/absent = detect the beat from the track
  "beats_per_shot": 2,                          # default cut length in beats (each shot may override "beats")
  "zoom": 0.08,                                 # slow zoom-in per shot (0.08 = 8 %), "zoom_out": true on a shot reverses it
  "volume": 0.9,
  "credit": "Footage: Rockstar Games official trailer + Pixabay | Music: Mixkit",
  "shots": [
    {"src": "footage/clean_t1.mp4", "start": 23.4, "beats": 2,
     "crop": "1920:864:0:108",                  # optional pre-crop (letterbox) before 9:16 cover crop
     "text": ["ONLY 1.7%", "FINISHED GTA 6"],  # card lines; a shot with "hold": true keeps the previous card
     "colors": ["#ffffff", "#ff3caa"],          # optional per-line colours
     "pos": "top"}                              # top | middle | bottom
  ],
  "end_card": {"question": "What chapter are you on?", "seconds": 2.0}
}

Rules built in (tools/README.md / STRATEGY.md):
- card on screen >= 0.4 s per word + 0.6 s: a card that is too short is held across the next shots
  automatically, and the script reports any card it could not hold long enough;
- FOLLOW end card "FOLLOW for daily GTA 6 drops" + the comment question for the last ~2 s;
- emoji are dropped from on-screen cards (Poppins has no emoji); keep them in captions.
"""
import argparse, json, math, os, re, shutil, subprocess, sys, tempfile, urllib.request

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
FONT = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
PINK, CYAN, GOLD, WHITE, OUTLINE = "#ff3caa", "#3cf0ff", "#ffd65a", "#ffffff", "#120830"
FOLLOW_LINE = ["FOLLOW", "for daily GTA 6 drops"]


def run(cmd, quiet=True):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("ffmpeg failed:\n" + " ".join(cmd) + "\n" + r.stderr[-2000:])
    return r


def fetch(src, tmp):
    """Local path or http(s) URL -> local path."""
    if re.match(r"https?://", src):
        dst = os.path.join(tmp, "dl_" + re.sub(r"[^A-Za-z0-9._-]", "_", src.split("?")[0][-60:]))
        if not os.path.exists(dst):
            urllib.request.urlretrieve(src, dst)
        return dst
    if not os.path.exists(src):
        sys.exit(f"missing file: {src}")
    return src


def duration(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path])
    return float(r.stdout.strip())


# ---------- beat detection (numpy only) ----------
def beat_grid(music, start, length, bpm=0):
    """Return beat times (s, relative to music_start) covering `length` seconds."""
    sr = 22050
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(length + 4), "-i", music,
                          "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True).stdout
    x = np.frombuffer(raw, dtype=np.float32)
    hop, win = 512, 1024
    if len(x) < sr * 2:
        period = 60.0 / (bpm or 120)
        return [i * period for i in range(int(length / period) + 2)], 60.0 / period
    frames = np.lib.stride_tricks.sliding_window_view(x, win)[::hop] * np.hanning(win)
    mag = np.log1p(np.abs(np.fft.rfft(frames, axis=1)))
    flux = np.maximum(0, np.diff(mag, axis=0)).sum(axis=1)
    flux = (flux - flux.mean()) / (flux.std() + 1e-9)
    fr = sr / hop  # onset frames per second
    if bpm:
        period = 60.0 / bpm
    else:
        ac = np.correlate(flux, flux, mode="full")[len(flux) - 1:]
        lo, hi = int(fr * 60 / 180), int(fr * 60 / 70)  # 70-180 BPM
        lag = lo + int(np.argmax(ac[lo:hi]))
        period = lag / fr
        bpm = 60.0 / period
    # phase: shift of the grid that lands on the most onset energy
    best, phase = -1e9, 0.0
    for ph in np.arange(0, period, 1 / fr):
        idx = (np.arange(ph, len(flux) / fr, period) * fr).astype(int)
        idx = idx[idx < len(flux)]
        s = flux[idx].sum()
        if s > best:
            best, phase = s, ph
    beats = [phase + i * period for i in range(int((length + period) / period) + 2)]
    return [0.0] + [b for b in beats if b > 0.15], bpm


# ---------- text cards ----------
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿️‍\U0001F1E6-\U0001F1FF]")


def clean(t):
    return EMOJI.sub("", t).strip()


def card_png(path, lines, colors=None, pos="top", credit=None, size=None, box=False):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lines = [clean(l) for l in lines if clean(l)]
    colors = colors or ([WHITE, PINK, CYAN, GOLD] * 3)
    wrapped = []  # (text, colour, size)
    for i, line in enumerate(lines):
        s = size or (110 if len(line) <= 12 else 90 if len(line) <= 18 else 72)
        f = ImageFont.truetype(FONT, s)
        words, cur = line.split(), ""
        for w_ in words:
            test = (cur + " " + w_).strip()
            if d.textbbox((0, 0), test, font=f, stroke_width=8)[2] > W - 100 and cur:
                wrapped.append((cur, colors[i % len(colors)], s)); cur = w_
            else:
                cur = test
        if cur:
            wrapped.append((cur, colors[i % len(colors)], s))
    total = sum(int(s * 1.22) for _, _, s in wrapped)
    y = {"top": 300, "middle": (H - total) // 2, "bottom": H - 420 - total}.get(pos, 300)
    if box:
        d.rounded_rectangle((40, y - 50, W - 40, y + total + 40), 40, fill=(18, 8, 48, 190))
    for text, col, s in wrapped:
        f = ImageFont.truetype(FONT, s)
        tw = d.textbbox((0, 0), text, font=f, stroke_width=8)[2]
        d.text(((W - tw) // 2, y), text, font=f, fill=col, stroke_width=8, stroke_fill=OUTLINE)
        y += int(s * 1.22)
    if credit:
        f = ImageFont.truetype(FONT, 28)
        tw = d.textbbox((0, 0), clean(credit), font=f)[2]
        d.text(((W - tw) // 2, 1790), clean(credit), font=f, fill=(255, 255, 255, 210), stroke_width=3, stroke_fill=OUTLINE)
    im.save(path)
    return sum(len(t.split()) for t, _, _ in wrapped)


# ---------- shots ----------
def render_shot(src, start, dur, out, crop=None, zoom=0.08, zoom_out=False, dark=False):
    n = max(1, round(dur * FPS))
    z = f"(1+{zoom}*(1-on/{n}))" if zoom_out else f"(1+{zoom}*on/{n})"
    pre = f"crop={crop}," if crop else ""
    vf = (f"{pre}scale={W*2}:{H*2}:force_original_aspect_ratio=increase,crop={W*2}:{H*2},setsar=1,"
          f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS}")
    if dark:
        vf += ",boxblur=12:2,eq=brightness=-0.25"
    vf += ",format=yuv420p"
    src_len = duration(src)
    if start + dur > src_len:  # loop short clips instead of failing
        start = max(0.0, src_len - dur) if src_len > dur else 0.0
    inp = ["-stream_loop", "-1"] if src_len < dur else []
    run(["ffmpeg", "-y", "-v", "error", *inp, "-ss", f"{start:.3f}", "-i", src, "-t", f"{dur:.3f}",
         "-vf", vf, "-frames:v", str(n), "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
         "-r", str(FPS), out])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("--frames", help="also write check frames every 0.7 s into this folder")
    ap.add_argument("--dry-run", action="store_true", help="print the timeline only")
    a = ap.parse_args()
    spec = json.load(open(a.spec))
    shots = spec["shots"]
    if not shots:
        sys.exit("no shots")
    tmp = tempfile.mkdtemp(prefix="qs_")
    music = fetch(spec["music"], tmp)
    mstart = float(spec.get("music_start", 0))
    bps = spec.get("beats_per_shot", 2)
    endc = spec.get("end_card", {})
    end_len = float(endc.get("seconds", 2.0))

    est = sum(s.get("beats", bps) for s in shots) * 0.6 + end_len + 4
    beats, bpm = beat_grid(music, mstart, est, float(spec.get("bpm", 0)))
    period = 60.0 / bpm
    # each shot = whole number of beats; cut times sit on the beat grid
    times, bi = [0.0], 0
    for s in shots:
        bi += int(s.get("beats", bps))
        while bi >= len(beats):
            beats.append(beats[-1] + period)
        times.append(beats[bi])
    # end card also starts on a beat and lasts >= end_len
    t_end = times[-1] + end_len
    plan = [(times[i], times[i + 1] - times[i]) for i in range(len(shots))]

    # captions: a shot's text runs until the next shot with different text; too-short cards are held
    caps, cur = [], None
    for i, s in enumerate(shots):
        txt = s.get("text")
        if s.get("hold") or (txt is not None and cur and txt == cur["text"]) or txt is None and cur and s.get("hold", True) and not s.get("clear"):
            if cur:
                cur["end"] = plan[i][0] + plan[i][1]
            continue
        if not txt:
            cur = None
            continue
        cur = {"text": txt if isinstance(txt, list) else [txt], "colors": s.get("colors"), "pos": s.get("pos", "top"),
               "start": plan[i][0], "end": plan[i][0] + plan[i][1]}
        caps.append(cur)
    warnings = []
    for k, c in enumerate(caps):
        words = sum(len(clean(l).split()) for l in c["text"])
        need = max(1.8, 0.4 * words + 0.6)
        nxt = caps[k + 1]["start"] if k + 1 < len(caps) else times[-1]
        if c["end"] - c["start"] < need:
            c["end"] = min(nxt, c["start"] + need)
        if c["end"] - c["start"] < need - 0.05:
            warnings.append(f"card '{' / '.join(c['text'])}' only {c['end']-c['start']:.1f}s, needs {need:.1f}s - give it more beats")
        c["end"] = min(c["end"], nxt)

    print(f"BPM {bpm:.1f}  beat {period:.2f}s  shots {len(shots)}  length {t_end:.1f}s")
    for (t, d), s in zip(plan, shots):
        print(f"  {t:5.2f}-{t+d:5.2f}  {s['src']} @{s.get('start',0)}")
    for c in caps:
        print(f"  card {c['start']:5.2f}-{c['end']:5.2f}  {' / '.join(c['text'])}")
    print(f"  end  {times[-1]:5.2f}-{t_end:5.2f}  FOLLOW + {endc.get('question','')}")
    for w_ in warnings:
        print("WARNING:", w_)
    if not 12 <= t_end <= 22:
        print(f"WARNING: length {t_end:.1f}s is outside 12-22 s (strategy: 15-18 s)")
    if a.dry_run:
        return

    # 1. shots
    parts = []
    for i, ((t, d), s) in enumerate(zip(plan, shots)):
        p = os.path.join(tmp, f"s{i:02d}.mp4")
        render_shot(fetch(s["src"], tmp), float(s.get("start", 0)), d, p, s.get("crop"),
                    float(s.get("zoom", spec.get("zoom", 0.08))), bool(s.get("zoom_out")))
        parts.append(p)
    # end card background: last shot's source, carried on, blurred and darkened
    ls = shots[-1]
    p = os.path.join(tmp, "send.mp4")
    render_shot(fetch(ls["src"], tmp), float(ls.get("start", 0)) + plan[-1][1], t_end - times[-1], p,
                ls.get("crop"), 0.04, False, dark=True)
    parts.append(p)
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("".join(f"file '{x}'\n" for x in parts))
    silent = os.path.join(tmp, "silent.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent])

    # 2. cards
    inputs, filt, last = ["-i", silent], [], "[0:v]"
    credit = spec.get("credit")
    for k, c in enumerate(caps):
        png = os.path.join(tmp, f"c{k}.png")
        card_png(png, c["text"], c["colors"], c["pos"], credit=credit)
        inputs += ["-i", png]
        filt.append(f"{last}[{k+1}:v]overlay=0:0:enable='between(t,{c['start']:.3f},{c['end']-0.001:.3f})'[v{k}]")
        last = f"[v{k}]"
    png = os.path.join(tmp, "follow.png")
    q = endc.get("question", "")
    card_png(png, FOLLOW_LINE + ([q] if q else []), [GOLD, WHITE, CYAN], "middle", credit=credit, box=True)
    inputs += ["-i", png]
    n = len(caps) + 1
    filt.append(f"{last}[{n}:v]overlay=0:0:enable='gte(t,{times[-1]:.3f})',format=yuv420p[vout]")

    # 3. music
    vol = spec.get("volume", 0.9)
    inputs += ["-ss", str(mstart), "-t", f"{t_end:.3f}", "-i", music]
    filt.append(f"[{n+1}:a]afade=t=in:d=0.3,afade=t=out:st={max(0,t_end-0.5):.3f}:d=0.5,volume={vol},"
                f"loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]")
    out = spec["out"]
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", ";".join(filt), "-map", "[vout]", "-map", "[aout]",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", str(FPS),
         "-c:a", "aac", "-b:a", "160k", "-t", f"{t_end:.3f}", "-movflags", "+faststart", out])
    print(f"OK {out}  {duration(out):.1f}s  {os.path.getsize(out)/1e6:.1f} MB")

    if a.frames:
        os.makedirs(a.frames, exist_ok=True)
        t = 0.3
        while t < t_end:
            run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", out, "-frames:v", "1", "-vf", "scale=360:-2",
                 os.path.join(a.frames, f"f_{t:05.2f}.jpg")])
            t += 0.7
        print(f"frames in {a.frames}")
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
