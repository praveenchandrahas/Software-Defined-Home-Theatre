"""The 15-minute GPU test: what would the final render of film II cost on this rented machine?

Renders a few hard frames of every scene at the final size (1920x1080) and prints, every few seconds, how long it has
been running and what it has cost so far. At the end it projects the cost of the whole film at several sample counts
and says which of them fit in what is left of the budget. Nothing is uploaded anywhere; paste the last block back.

usage (gpu-test.sh runs this for you):
  python gpu_test.py --price 0.35 [--booted-min 3] [--minutes 15] [--spent 0] [--cap 6.50]
"""
import argparse
import json
import os
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
FILM2 = os.path.dirname(HERE)
sys.path.insert(0, FILM2)
import timeline as T  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--price", type=float, required=True, help="the instance's price in US$ per hour, as Vast.ai shows it")
ap.add_argument("--booted-min", type=float, default=3.0, help="minutes the instance had already run before this script")
ap.add_argument("--minutes", type=float, default=15.0, help="the whole test, setup included, stops by this many minutes")
ap.add_argument("--setup-sec", type=float, default=0.0, help="seconds the setup took before this script (gpu-test.sh passes it)")
ap.add_argument("--spent", type=float, default=0.0, help="US$ already spent on Vast.ai for this film before this test")
ap.add_argument("--cap", type=float, default=6.50, help="the hard stop for all spending on this film, US$")
ap.add_argument("--samples", type=int, default=128, help="Cycles samples for the main pass")
ap.add_argument("--out", default="/tmp/gputest")
a = ap.parse_args()

START = time.time() - a.setup_sec              # the clock starts when gpu-test.sh started
DEADLINE = START + a.minutes * 60 - 75         # leave time for the summary and for you to destroy the instance
state = {"task": "starting", "since": time.time(), "done": False, "proc": None}
results = []                                   # one dict per rendered frame
os.makedirs(a.out, exist_ok=True)
log = open(os.path.join(a.out, "gputest-log.jsonl"), "a")


def spent_now():
    """US$ spent on this instance so far (booted time + this test), and on the film overall."""
    hours = a.booted_min / 60 + (time.time() - START) / 3600
    return hours * a.price, a.spent + hours * a.price


def mmss(sec):
    return "%02d:%02d" % (sec // 60, sec % 60)


def smi(*args):
    try:
        return subprocess.run(["nvidia-smi"] + list(args), capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception:
        return "nvidia-smi not available"


def gpu_status():
    try:
        q = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.total,utilization.gpu", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=5).stdout.strip().splitlines()[0]
        used, total, util = [x.strip() for x in q.split(",")]
        return "GPU %s%%, VRAM %.1f/%.0f GB" % (util, float(used) / 1024, float(total) / 1024)
    except Exception:
        return "GPU status unavailable"


def heartbeat():
    """Every 5 seconds: elapsed, money, what is running, the GPU."""
    while not state["done"]:
        here, total = spent_now()
        left = DEADLINE - time.time()
        print("  [%s elapsed | this machine $%.3f | film total $%.2f of $%.2f | %s | %s for %ds | %s left]"
              % (mmss(time.time() - START), here, total, a.cap, gpu_status(), state["task"], time.time() - state["since"],
                 mmss(max(left, 0))), flush=True)
        if total >= a.cap or left < -60:
            why = "the film's spending has reached the cap of $%.2f" % a.cap if total >= a.cap else "the time limit has passed"
            print("\n!!! Stopping now: %s. Destroy the instance in the Vast.ai console." % why, flush=True)
            if state["proc"]:
                state["proc"].kill()
            os._exit(3)
        time.sleep(5)


def frame_of(scene, t):
    return T.scene_frame(scene, t)


# Hard frames: the busiest moment of each scene (volumes, strikes, the sunset, the burst), and a second one where a scene
# changes a lot. Their average is likely to overstate a scene's typical frame, so the projection errs on the high side.
TESTS = [
    ("sky", "cycles", [33.0, 41.0]),            # inside the storm at a strike; the fall over the farmland
    ("sea", "cycles", [64.0, 72.0]),            # the sunset under cumulus; the climb through broken cloud
    ("gorge", "cycles", [50.0]),
    ("rise", "cycles", [25.0]),
    ("space", "cycles", [80.0]),
    ("title", "cycles", [104.0]),
    ("echo", "eevee", [14.5]),
    ("landing", "eevee", [91.5]),
]


def render(scene, engine, frames, samples, gpu, label):
    """Render frames of one scene in one Blender process; returns [(frame, render seconds)], build seconds, error."""
    cmd = [sys.executable, os.path.join(FILM2, "blender", "render.py"), scene, "--engine", engine, "--res", "1920x1080",
           "--samples", str(samples), "--frames", ",".join(str(f) for f in frames), "--out", a.out, "--codec", "ZIP"]
    if engine == "cycles":
        cmd += ["--gpu", gpu]
    state["task"], state["since"] = label + " (building the scene)", time.time()
    t0 = time.time()
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=FILM2)
    state["proc"] = p
    got, first, tail = [], None, []
    for line in p.stdout:
        tail = (tail + [line.rstrip()])[-15:]
        if line.startswith("{") and '"seconds"' in line:
            r = json.loads(line)
            got.append((r["frame"], r["seconds"]))
            if first is None:
                first = time.time() - t0 - r["seconds"]
            print("    rendered %s frame %d (%.1f s into the scene) in %.1f s" % (scene, r["frame"], T.SCENES[scene][0] + (r["frame"] - 1) / T.FPS, r["seconds"]), flush=True)
            state["task"], state["since"] = label + " (next frame)", time.time()
        elif line.startswith('{"gl"'):
            print("    Eevee is drawing with: %s" % json.loads(line)["gl"], flush=True)
            if "llvmpipe" in line.lower() or "software" in line.lower():
                print("    !!! that is the CPU, not the GPU: Eevee times below are CPU times", flush=True)
        elif "Fra:" in line and "Sample" in line:
            state["task"] = label + " (" + line.split("|")[-1].strip()[:40] + ")"
        if time.time() > DEADLINE + 45:
            p.kill()
            return got, first, "stopped at the time limit"
    p.wait()
    err = None if p.returncode == 0 else "exit %d: %s" % (p.returncode, " / ".join(tail[-4:]))
    return got, first, err


def main():
    os.makedirs(a.out, exist_ok=True)
    if a.price <= 0 or a.price > 1.5:
        sys.exit("A price of $%.2f per hour looks wrong for one GPU (expected about $0.20-0.60). Check it and run again." % a.price)
    threading.Thread(target=heartbeat, daemon=True).start()
    print("\n== GPU test: %.0f-minute limit, $%.3f per hour; film spending so far $%.2f, cap $%.2f ==" % (a.minutes, a.price, a.spent, a.cap), flush=True)
    print(smi("--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"), flush=True)

    # 1. warm up: the first Cycles render on a machine loads the GPU kernels (a minute or two with OptiX)
    print("\n-- 1. warming up the GPU (kernel loading; not counted in the per-frame times)", flush=True)
    gpu = "optix"
    got, _, err = render("space", "cycles", [frame_of("space", 80.0)], 4, gpu, "warm-up (OptiX)")
    if err:
        print("   OptiX did not work (%s); trying CUDA" % err, flush=True)
        gpu = "cuda"
        got, _, err = render("space", "cycles", [frame_of("space", 80.0)], 4, gpu, "warm-up (CUDA)")
        if err:
            sys.exit("The GPU could not render with OptiX or CUDA: %s. Destroy the instance and tell Claude." % err)
    print("   device: %s" % gpu, flush=True)

    # 2. the main pass: every test frame at the main sample count
    print("\n-- 2. one or two hard frames of every scene, 1920x1080, %d samples" % a.samples, flush=True)
    for scene, engine, times in TESTS:
        if time.time() > DEADLINE - 30:
            print("   skipped %s: out of time" % scene, flush=True)
            continue
        frames = [frame_of(scene, t) for t in times]
        s = a.samples if engine == "cycles" else 64
        got, build, err = render(scene, engine, frames, s, gpu, "%s at %d samples" % (scene, s))
        for f, sec in got:
            results.append({"scene": scene, "engine": engine, "frame": f, "samples": s, "seconds": sec, "build": build, "main": True})
            log.write(json.dumps(results[-1]) + "\n"); log.flush()
        if err:
            print("   %s: %s" % (scene, err), flush=True)
            results.append({"scene": scene, "engine": engine, "error": err})

    # 3. how time grows with samples, on the slowest Cycles frames, while time allows
    print("\n-- 3. the slowest frames again at 64 and 256 samples, to see how time grows with samples", flush=True)
    cyc = sorted([r for r in results if r.get("engine") == "cycles" and "seconds" in r], key=lambda r: -r["seconds"])[:2]
    for r in cyc:
        for s in [x for x in (64, 256) if x != a.samples]:
            need = r["seconds"] * s / a.samples + (r["build"] or 20)
            if time.time() + need > DEADLINE:
                print("   skipped %s at %d samples: about %.0f s needed, not enough time left" % (r["scene"], s, need), flush=True)
                continue
            got, _, err = render(r["scene"], "cycles", [r["frame"]], s, gpu, "%s at %d samples" % (r["scene"], s))
            for f, sec in got:
                results.append({"scene": r["scene"], "engine": "cycles", "frame": f, "samples": s, "seconds": sec, "build": None})
                log.write(json.dumps(results[-1]) + "\n"); log.flush()
    state["done"] = True
    summary(gpu)


def summary(gpu):
    here, total = spent_now()
    destroy_margin = a.price * 3 / 60                      # about three minutes until you have destroyed it
    print("\n== Results ==", flush=True)
    frames = {n: int(round((b - x) * T.FPS)) for n, (x, b, _) in T.SCENES.items()}
    per = {}
    for r in results:
        if r.get("main"):
            per.setdefault(r["scene"], []).append(r["seconds"])
    builds = [r["build"] for r in results if r.get("build")]
    build = max(builds) if builds else 60.0
    # how Cycles time scales with samples: measured ratios, else a cautious guess (adaptive sampling makes it sublinear)
    ratio = {64: 0.6, 128: 1.0, 192: 1.4, 256: 1.8}
    meas = {}
    for r in results:
        if r.get("engine") == "cycles" and "seconds" in r and r["samples"] != a.samples:
            base = [x["seconds"] for x in results if x.get("main") and x["scene"] == r["scene"] and x["frame"] == r["frame"]]
            if base:
                meas.setdefault(r["samples"], []).append(r["seconds"] / base[0])
    if 64 in meas:
        ratio[64] = sum(meas[64]) / len(meas[64])
    if 256 in meas:
        ratio[256] = sum(meas[256]) / len(meas[256])
        ratio[192] = (1.0 + ratio[256]) / 2
    print("time per frame relative to %d samples: %s (%s)" % (a.samples, ", ".join("%d: %.2f" % kv for kv in sorted(ratio.items())),
                                                             "measured" if meas else "guessed: no time to measure"))
    print("\n%-8s %-6s %7s %14s" % ("scene", "engine", "frames", "s/frame@%d" % a.samples))
    missing = []
    for n, f in frames.items():
        eng = T.SCENES[n][2]
        if n in per:
            print("%-8s %-6s %7d %14.1f" % (n, eng, f, sum(per[n]) / len(per[n])))
        else:
            missing.append(n)
            print("%-8s %-6s %7d %14s" % (n, eng, f, "not measured"))
    left = a.cap - total - destroy_margin
    print("\nspent: this test about $%.3f (+ about $%.3f until destroyed); film total $%.2f; left under the $%.2f cap: $%.2f"
          % (here, destroy_margin, total + destroy_margin, a.cap, left))
    rows = []
    for s in (64, 128, 192, 256):
        sec = 0.0
        for n, f in frames.items():
            if n not in per:
                continue
            m = sum(per[n]) / len(per[n])
            sec += f * (m * ratio[s] if T.SCENES[n][2] == "cycles" else m) + build
        sec = sec * 1.10 + 15 * 60                         # 10% for slow frames and retries, 15 min for setup and checks
        cost = sec / 3600 * a.price
        rows.append((s, sec / 3600, cost, cost <= left * 0.85))
        print("final at %3d Cycles samples: about %5.1f GPU-hours, about $%.2f  %s" % (s, sec / 3600, cost, "fits (with 15% spare)" if rows[-1][3] else "does NOT fit"))
    best = max([r for r in rows if r[3]], key=lambda r: r[0], default=None)
    if missing:
        print("\nNOT MEASURED: %s - the projection leaves these out, so it is too low." % ", ".join(missing))
    print("recommendation: %s" % ("%d samples (about $%.2f)" % (best[0], best[2]) if best else "nothing fits: tell Claude; options are fewer samples, a cheaper GPU or splitting the film"))
    sizes = [os.path.getsize(os.path.join(a.out, f)) for f in os.listdir(a.out) if f.endswith(".exr")]
    if sizes:
        gb = sum(sizes) / len(sizes) * sum(frames.values()) / 1e9
        print("EXR frames (ZIP, half float): about %.1f MB each, about %.0f GB for the film" % (sum(sizes) / len(sizes) / 1e6, gb))
    paste = {"gpu": smi("--query-gpu=name", "--format=csv,noheader"),
             "device": gpu, "price": a.price, "test_cost": round(here, 3), "film_total": round(total, 2), "ratio": {k: round(v, 2) for k, v in ratio.items()},
             "s_per_frame": {n: round(sum(v) / len(v), 1) for n, v in per.items()}, "build_s": round(build, 1),
             "projection": [[s, round(h, 2), round(c, 2)] for s, h, c, _ in rows], "errors": [r for r in results if "error" in r]}
    print("\n==== PASTE EVERYTHING BETWEEN THESE LINES BACK TO CLAUDE ====")
    print(json.dumps(paste))
    print("==== END ====")
    print("\n>>> NOW DESTROY THE INSTANCE in the Vast.ai console (Instances -> the trash-can icon).")
    print(">>> 'Stop' is not enough: a stopped instance still bills for its disk.\n", flush=True)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        state["done"] = True
        print("\nInterrupted. Summary of what was measured:", flush=True)
        summary("?")
