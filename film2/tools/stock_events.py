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
    ap.add_argument("--k", type=float, default=4.0, help="threshold: times the median change")
    ap.add_argument("--surface", type=float, default=0.35, help="ignore change above this height (0 = top): background bokeh")
    ap.add_argument("--mode", choices=["point", "novel"], default="novel",
                    help="point: drops keep landing on one spot; novel: drops land at new places")
    a = ap.parse_args()
    t0 = time.time()
    print("reading %s from %.1f s for %.1f s at %d fps..." % (a.clip, a.t_in, a.dur, FPS), flush=True)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a.t_in), "-i", a.clip, "-t", str(a.dur), "-vf",
                          f"fps={FPS},scale={W}:{H}:flags=area,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    f = np.frombuffer(raw, np.uint8).reshape(-1, H, W).astype(np.float32)
    print("  %d frames in %.1f s" % (len(f), time.time() - t0), flush=True)
    d = np.abs(np.diff(f, axis=0))
    d = np.stack([cv2.GaussianBlur(x, (0, 0), 2.0) for x in d])
    top = int(a.surface * H)
    d[:, :top] = 0                                   # only the water surface counts
    # how busy each third of the screen is, frame by frame (for a dense texture that follows the picture)
    thirds = [d[:, top:, k * W // 3:(k + 1) * W // 3].mean(axis=(1, 2)) for k in range(3)]
    norm = max(float(np.percentile(np.concatenate(thirds), 98)), 1e-6)
    activity = [[round(float(min(1.0, v / norm)), 3) for v in th] for th in thirds]
    print("  activity (left, centre, right), mean: %.2f %.2f %.2f" % tuple(float(np.mean(x)) for x in activity), flush=True)
    events = []
    if a.mode == "point":
        # drops keep landing on one spot: find it (most change over the clip), then time each landing there
        act = cv2.GaussianBlur(d.mean(axis=0), (0, 0), 6)
        cy, cx = np.unravel_index(int(act.argmax()), act.shape)
        print("  landing point x %.2f y %.2f (most activity)" % (cx / W, cy / H), flush=True)
        r = 8
        series = d[:, max(0, cy - r):cy + r, max(0, cx - r):cx + r].mean(axis=(1, 2))
        base = np.median(series) + 0.3
        for i in range(1, len(series) - 1):
            if series[i] > a.k * base and series[i] >= series[i - 1] and series[i] > series[i + 1]:
                t = a.film_start + (i + 1) / FPS
                if events and t - events[-1]["t"] < 0.08:
                    continue
                events.append({"t": round(t, 3), "x": round(cx / W, 3), "y": round(cy / H, 3), "strength": round(float(series[i] / base), 1)})
                print("  landing at %.2f s (film time), strength %.1f" % (t, series[i] / base), flush=True)
    else:
        # drops land at new places: an impact is change where the last few frames were calm (ripples move on)
        scores = []
        for i in range(3, len(d)):
            prev = cv2.dilate(np.maximum(np.maximum(d[i - 1], d[i - 2]), d[i - 3]), np.ones((9, 9), np.uint8))
            nov = np.maximum(d[i] - 1.5 * prev, 0)
            j = int(nov.argmax())
            scores.append((i, float(nov.flat[j]), j))
        vals = np.array([x[1] for x in scores])
        thr = max(a.k * (np.median(d) + 0.3), np.percentile(vals, 75))
        print("  novelty: median %.2f, 75th %.2f, max %.2f; threshold %.2f" % (np.median(vals), np.percentile(vals, 75), vals.max(), thr), flush=True)
        for (i, v, j), (ip, vp, _), (inx, vn, _) in zip(scores[1:-1], scores[:-2], scores[2:]):
            if v < thr or v < vp or v < vn:
                continue
            y, x = divmod(j, W)
            t = a.film_start + (i + 1) / FPS
            if events and t - events[-1]["t"] < 0.1 and abs(x / W - events[-1]["x"]) < 0.1:
                continue
            events.append({"t": round(t, 3), "x": round(x / W, 3), "y": round(y / H, 3), "strength": round(v, 1)})
            print("  impact at %.2f s (film time), x %.2f y %.2f, strength %.1f" % (t, x / W, y / H, v), flush=True)
    json.dump({"clip": a.clip, "fps": FPS, "film_start": a.film_start, "events": events, "activity": activity}, open(a.out, "w"))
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
