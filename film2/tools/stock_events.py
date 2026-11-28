"""Find where and when drops hit the water in a stock clip, so the sound can land on the picture.

usage: python3 stock_events.py CLIP.mp4 --in SECONDS --dur SECONDS --film-start SECONDS --out events.json [--sheet sheet.png]
Method: frame differences at low resolution; an impact is a sudden local burst of change that is a peak in time.
Prints progress as it goes.
"""
import argparse, json, subprocess, sys, time
import numpy as np
import cv2

W, H, FPS = 240, 135, 24


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clip")
    ap.add_argument("--in", dest="t_in", type=float, required=True)
    ap.add_argument("--dur", type=float, required=True)
    ap.add_argument("--film-start", type=float, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--sheet")
    ap.add_argument("--k", type=float, default=7.0, help="threshold: times the median local change")
    a = ap.parse_args()
    t0 = time.time()
    print("reading %s from %.1f s for %.1f s at %d fps..." % (a.clip, a.t_in, a.dur, FPS), flush=True)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a.t_in), "-i", a.clip, "-t", str(a.dur), "-vf",
                          f"fps={FPS},scale={W}:{H}:flags=area,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    f = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32)
    print("  %d frames in %.1f s" % (len(f), time.time() - t0), flush=True)
    d = np.abs(np.diff(f, axis=0))
    d = np.stack([cv2.GaussianBlur(x, (0, 0), 2.5) for x in d])
    med = np.median(d) + 0.5
    peak = d.reshape(len(d), -1).max(axis=1)
    loc = d.reshape(len(d), -1).argmax(axis=1)
    print("  median local change %.2f, threshold %.2f" % (med, a.k * med), flush=True)
    events = []
    for i in range(1, len(d) - 1):
        if peak[i] < a.k * med or peak[i] < peak[i - 1] or peak[i] < peak[i + 1]:
            continue
        y, x = divmod(int(loc[i]), W)
        t = a.film_start + (i + 1) / FPS
        if events and t - events[-1]["t"] < 0.12 and abs(x / W - events[-1]["x"]) < 0.08:
            continue
        events.append({"t": round(t, 3), "x": round(x / W, 3), "y": round(y / H, 3), "strength": round(float(peak[i] / med), 1)})
        print("  impact at %.2f s (film time), x %.2f y %.2f, strength %.1f" % (t, x / W, y / H, peak[i] / med), flush=True)
    json.dump({"clip": a.clip, "events": events}, open(a.out, "w"), indent=1)
    print("found %d impacts; wrote %s" % (len(events), a.out), flush=True)
    if a.sheet and events:
        tiles = []
        for e in events[:24]:
            k = int(round((e["t"] - a.film_start) * FPS))
            im = cv2.cvtColor(f[min(k, len(f) - 1)].astype(np.uint8), cv2.COLOR_GRAY2BGR)
            cv2.circle(im, (int(e["x"] * W), int(e["y"] * H)), 9, (0, 140, 255), 1)
            cv2.putText(im, "%.2f" % e["t"], (4, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 200, 255), 1)
            tiles.append(im)
        while len(tiles) % 4:
            tiles.append(np.zeros_like(tiles[0]))
        rows = [np.hstack(tiles[i:i + 4]) for i in range(0, len(tiles), 4)]
        cv2.imwrite(a.sheet, np.vstack(rows))
        print("wrote %s" % a.sheet, flush=True)


if __name__ == "__main__":
    main()
