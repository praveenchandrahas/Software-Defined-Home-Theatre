"""Look at candidate stock clips before choosing one: a contact sheet and the numbers that matter for the film.

For every clip: 8 frames across its length, and per second the mean light (as it will land in the room, nits),
the colourfulness (mean HSV saturation), and how much the picture moves (mean frame-to-frame change).
For lightning clips also the times of the flashes, and the most flashes in any one second.

usage: python3 scout.py CLIP.mp4 [CLIP.mp4 ...] --out DIR [--use landscape|lightning|water]
Prints a line per step so a long run shows progress."""
import argparse
import json
import os
import subprocess
import sys
import time

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
STOCK_GAIN = 0.55            # as in assemble.py: SDR white lands at 55 nits


def probe(path):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                   "stream=width,height,r_frame_rate:format=duration", "-of", "json", path],
                                  capture_output=True, text=True, check=True).stdout)
    s = j["streams"][0]
    n, d = s["r_frame_rate"].split("/")
    return s["width"], s["height"], int(n) / int(d), float(j["format"]["duration"])


def frames(path, w=320, h=180):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={w}:{h},format=bgr24", "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


def flashes(lum, fps):
    """Flash = the frame-mean light jumps at least 2x above the running median and comes back down."""
    med = np.array([np.median(lum[max(0, i - int(fps)):i + 1]) for i in range(len(lum))])
    hot = lum > np.maximum(2.0 * med, med + 3.0)
    starts = [i for i in range(1, len(hot)) if hot[i] and not hot[i - 1]]
    win = int(round(fps))
    most = max([sum(1 for s in starts if i <= s < i + win) for i in range(len(lum))] or [0])
    return [round(s / fps, 2) for s in starts], most


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clips", nargs="+")
    ap.add_argument("--out", required=True)
    ap.add_argument("--use", default="landscape")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    report = []
    for path in a.clips:
        t0 = time.time()
        cid = os.path.splitext(os.path.basename(path))[0]
        W, H, fps, dur = probe(path)
        print(f"scout {cid}: {W}x{H} {fps:.3f} fps {dur:.1f} s ... decoding", flush=True)
        f = frames(path)
        lin = (f.astype(np.float32) / 255.0) ** 2.4
        lum = (0.0722 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.2126 * lin[..., 2]).mean(axis=(1, 2)) * 100 * STOCK_GAIN
        sat = np.array([cv2.cvtColor(x, cv2.COLOR_BGR2HSV)[..., 1].mean() / 255.0 for x in f])
        mov = np.r_[0, np.abs(np.diff(f.astype(np.int16), axis=0)).mean(axis=(1, 2, 3))]
        sec = int(fps)
        per_s = [{"t": i, "nits": round(float(lum[i * sec:(i + 1) * sec].mean()), 1),
                  "sat": round(float(sat[i * sec:(i + 1) * sec].mean()), 2),
                  "move": round(float(mov[i * sec:(i + 1) * sec].mean()), 1)} for i in range(len(f) // sec)]
        r = {"id": cid, "size": f"{W}x{H}", "fps": round(fps, 3), "dur": round(dur, 1),
             "nits": round(float(lum.mean()), 1), "sat": round(float(sat.mean()), 2), "move": round(float(mov.mean()), 1),
             "per_second": per_s}
        if a.use == "lightning":
            r["flashes"], r["max_flashes_per_s"] = flashes(lum, fps)
            print(f"  {len(r['flashes'])} flashes, at most {r['max_flashes_per_s']} in any second: {r['flashes'][:20]}", flush=True)
        # contact sheet: 8 frames, time and numbers on each
        picks = np.linspace(0, len(f) - 1, 8).astype(int)
        tiles = []
        for k in picks:
            t = cv2.resize(f[k], (320, 180))
            cv2.putText(t, f"{k / fps:.1f}s {lum[k]:.0f}nit s{sat[k]:.2f}", (6, 172), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 220, 255), 1)
            tiles.append(t)
        sheet = np.vstack([np.hstack(tiles[:4]), np.hstack(tiles[4:])])
        cv2.putText(sheet, f"{cid}  {W}x{H} {fps:.2f}fps {dur:.0f}s  mean {r['nits']} nits, sat {r['sat']}, move {r['move']}",
                    (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)
        cv2.imwrite(os.path.join(a.out, f"{cid}.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 85])
        print(f"  mean {r['nits']} nits, saturation {r['sat']}, movement {r['move']}  ({time.time() - t0:.0f} s)", flush=True)
        report.append(r)
    json.dump(report, open(os.path.join(a.out, f"scout-{a.use}.json"), "w"), indent=1)
    print(f"scout: {len(report)} clips -> {a.out}", flush=True)


if __name__ == "__main__":
    main()
