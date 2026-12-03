"""The final render of film II on a rented NVIDIA machine: every scene at 1920x1080, one Blender process per scene.

It resumes where it left off (frames already on disk are skipped), stops itself at the film's spending cap, and when a
scene is complete checks that every frame is there and writes SHA256SUMS and a DONE marker in that scene's folder, so
the frames can be pulled home scene by scene while the next one renders. Progress goes to stdout and to status.json.

With --drive (an rclone destination, e.g. film2drive:SDHT/film2-render) the machine backs itself up, so nobody needs to
be connected: each scene is uploaded as soon as it is DONE, and everything so far every --sync-min minutes. At the end
(or at the spending cap) it uploads the last frames and the logs, checks every file in Drive against the local copy
(rclone check, MD5), and then stops its own Vast.ai instance, so the meter stops. Stopping, not destroying: the disk
is kept (a few cents an hour) until the owner destroys the instance.

usage (render-film.sh runs this for you, under nohup):
  python render_film.py --price 0.35 --spent 0.29 [--samples 192] [--cap 6.50] [--out /root/film2-render/frames]
                        [--scenes sky,sea,...] [--drive film2drive:SDHT/film2-render] [--sync-min 15] [--no-stop]
"""
import argparse
import hashlib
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
ap.add_argument("--price", type=float, required=True, help="the instance's price in US$ per hour")
ap.add_argument("--spent", type=float, default=0.0, help="US$ already spent on Vast.ai for this film, this machine's setup excluded")
ap.add_argument("--booted-min", type=float, default=3.0, help="minutes this machine ran before render-film.sh started")
ap.add_argument("--setup-sec", type=float, default=0.0, help="seconds render-film.sh spent on setup before this script")
ap.add_argument("--cap", type=float, default=6.50, help="the hard stop for all spending on this film, US$")
ap.add_argument("--samples", type=int, default=192, help="Cycles samples (chosen from the GPU test of 2026-12-02)")
ap.add_argument("--eevee-samples", type=int, default=64)
ap.add_argument("--res", default="1920x1080")
ap.add_argument("--gpu", default="optix", choices=["optix", "cuda", "cpu"], help="cpu: for testing the script")
ap.add_argument("--scenes", default=",".join(T.SCENES), help="comma-separated, in render order")
ap.add_argument("--out", default="/root/film2-render/frames")
ap.add_argument("--drive", default="", help="rclone destination to back the frames up to while rendering")
ap.add_argument("--sync-min", type=float, default=15.0, help="minutes between backups of the scene in progress")
ap.add_argument("--no-stop", action="store_true", help="do not stop this Vast.ai instance at the end")
a = ap.parse_args()

START = time.time() - a.setup_sec
SYNC_LOCK = threading.Lock()
SYNC_NOW = threading.Event()
PROC_LOCK = threading.Lock()
os.makedirs(a.out, exist_ok=True)
state = {"scene": None, "done": {}, "frames_done": 0, "frames_total": 0, "last_s": None, "proc": None, "finished": False, "capped": False}
FRAMES = {n: int(round((b - s) * T.FPS)) for n, (s, b, _) in T.SCENES.items()}
order = [s for s in a.scenes.split(",") if s]
for s in order:
    if s not in T.SCENES:
        sys.exit("no such scene: %s (scenes: %s)" % (s, ", ".join(T.SCENES)))


def money():
    here = (a.booted_min / 60 + (time.time() - START) / 3600) * a.price
    return here, a.spent + here


def scene_dir(s):
    return os.path.join(a.out, s)


def have(s):
    d = scene_dir(s)
    eng = T.SCENES[s][2]
    return sorted(f for f in os.listdir(d) if f.startswith("%s_%s_" % (s, eng)) and f.endswith(".exr")) if os.path.isdir(d) else []


def sync(why):
    """Upload everything new under --out to --drive (rclone copy skips what is already there unchanged)."""
    if not a.drive:
        return True
    with SYNC_LOCK:
        t = time.time()
        r = subprocess.run(["rclone", "copy", a.out, a.drive, "--exclude", ".status.tmp", "--transfers", "8",
                            "--checkers", "16", "--retries", "5", "--low-level-retries", "20", "--stats", "0",
                            "--log-level", "ERROR"], capture_output=True, text=True)
        main_log = os.path.join(os.path.dirname(a.out), "render.log")
        if os.path.exists(main_log):
            subprocess.run(["rclone", "copyto", main_log, a.drive + "/render.log"], capture_output=True)
        ok = r.returncode == 0
        print("  [drive] %s: %s in %.0f s%s" % (why, "uploaded" if ok else "UPLOAD FAILED", time.time() - t,
                                               "" if ok else " - " + r.stderr.strip()[-300:]), flush=True)
        return ok


def verify_upload():
    """Every local file is in Drive with the same MD5. Returns True when it all matches."""
    if not a.drive:
        return True
    r = subprocess.run(["rclone", "check", a.out, a.drive, "--one-way", "--exclude", ".status.tmp",
                        "--exclude", "status.json", "--log-level", "ERROR"], capture_output=True, text=True)
    print("  [drive] check: %s" % ("every file in Drive matches (MD5)" if r.returncode == 0
                                   else "MISMATCH - " + r.stderr.strip()[-500:]), flush=True)
    return r.returncode == 0


def uploader():
    """Back up the scene in progress every --sync-min minutes, and at once when a scene is DONE."""
    while not state["finished"]:
        SYNC_NOW.wait(a.sync_min * 60)
        SYNC_NOW.clear()
        if not state["finished"]:
            sync("backup during %s" % state["scene"])


def vast_env(name):
    """Vast.ai puts CONTAINER_ID and CONTAINER_API_KEY in the container's environment; an SSH session may not see
    them, so fall back to PID 1's environment."""
    if os.environ.get(name):
        return os.environ[name]
    try:
        for kv in open("/proc/1/environ", "rb").read().split(b"\0"):
            k, _, v = kv.decode(errors="replace").partition("=")
            if k == name:
                return v
    except OSError:
        pass
    return ""


def stop_instance(why):
    """Stop this Vast.ai instance with its own per-instance key, so billing for the GPU ends."""
    if a.no_stop:
        print("-- not stopping the instance (--no-stop). DESTROY it in the Vast.ai console.", flush=True)
        return
    cid, key = vast_env("CONTAINER_ID"), vast_env("CONTAINER_API_KEY")
    if not cid or not key:
        print("!!! cannot stop the instance myself (no CONTAINER_ID / CONTAINER_API_KEY). Stop or destroy it in the"
              " Vast.ai console: it is still billing.", flush=True)
        return
    print("-- %s: stopping this instance (%s) so the GPU stops billing" % (why, cid), flush=True)
    write_status("stopping the instance: " + why)
    sync("final status")
    import urllib.request
    req = urllib.request.Request("https://console.vast.ai/api/v0/instances/%s/" % cid, method="PUT",
                                 data=json.dumps({"state": "stopped"}).encode(),
                                 headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    try:
        print("   Vast.ai answered: %s" % urllib.request.urlopen(req, timeout=30).read().decode()[:200], flush=True)
    except Exception as e:
        print("!!! the stop request failed (%s). Stop or destroy the instance in the Vast.ai console." % e, flush=True)


def wrap_up(note):
    """Last upload, the Drive check, the status, then stop the instance."""
    write_status(note)
    if a.drive:
        ok = sync("final upload") and verify_upload()
        if not ok:                                   # one more try before giving up on the check
            ok = sync("final upload, second try") and verify_upload()
        note += "; Drive backup %s" % ("complete and verified" if ok else "INCOMPLETE - see render.log")
        write_status(note)
        sync("final status")
    stop_instance(note)


def write_status(note=""):
    here, total = money()
    st = {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "elapsed_min": round((time.time() - START) / 60, 1),
          "machine_usd": round(here, 3), "film_usd": round(total, 2), "cap_usd": a.cap, "samples": a.samples,
          "scene": state["scene"], "frames_done": state["frames_done"], "frames_total": state["frames_total"],
          "last_frame_s": state["last_s"], "scenes_done": sorted(state["done"]), "finished": state["finished"], "note": note}
    tmp = os.path.join(a.out, ".status.tmp")
    with open(tmp, "w") as f:
        json.dump(st, f, indent=1)
    os.replace(tmp, os.path.join(a.out, "status.json"))


def heartbeat():
    while not state["finished"]:
        here, total = money()
        print("  [%s | %.0f min | machine $%.3f | film $%.2f of $%.2f | %s %d/%d | last frame %ss]"
              % (time.strftime("%H:%M:%S"), (time.time() - START) / 60, here, total, a.cap, state["scene"],
                 state["frames_done"], state["frames_total"], state["last_s"]), flush=True)
        write_status()
        if total >= a.cap:
            print("\n!!! The film's spending has reached the cap of $%.2f. Stopping; frames so far are kept." % a.cap, flush=True)
            with PROC_LOCK:
                state["finished"] = state["capped"] = True
                if state["proc"]:
                    state["proc"].kill()
            wrap_up("stopped at the spending cap")
            os._exit(3)
        time.sleep(30)


def finish_scene(s):
    """Every frame there and readable-sized, then SHA256SUMS and DONE. Returns the missing frame numbers."""
    eng = T.SCENES[s][2]
    d = scene_dir(s)
    missing = [f for f in range(1, FRAMES[s] + 1)
               if not os.path.exists(os.path.join(d, "%s_%s_%04d.exr" % (s, eng, f)))
               or os.path.getsize(os.path.join(d, "%s_%s_%04d.exr" % (s, eng, f))) < 1000]
    if missing:
        return missing
    with open(os.path.join(d, "SHA256SUMS"), "w") as out:
        for name in have(s):
            h = hashlib.sha256()
            with open(os.path.join(d, name), "rb") as f:
                for block in iter(lambda: f.read(1 << 20), b""):
                    h.update(block)
            out.write("%s  %s\n" % (h.hexdigest(), name))
    with open(os.path.join(d, "DONE"), "w") as f:
        json.dump({"scene": s, "engine": eng, "frames": FRAMES[s], "res": a.res,
                   "samples": a.samples if eng == "cycles" else a.eevee_samples,
                   "finished": time.strftime("%Y-%m-%d %H:%M:%S")}, f)
    return []


def render_scene(s, gpu):
    eng = T.SCENES[s][2]
    n = FRAMES[s]
    os.makedirs(scene_dir(s), exist_ok=True)
    done = have(s)
    if done:                                     # a run that was killed may have left its last frame half-written
        last = max(done, key=lambda f: os.path.getmtime(os.path.join(scene_dir(s), f)))
        os.remove(os.path.join(scene_dir(s), last))
    state["scene"], state["frames_total"], state["frames_done"] = s, n, len(have(s))
    cmd = [sys.executable, os.path.join(FILM2, "blender", "render.py"), s, "--engine", eng, "--res", a.res,
           "--samples", str(a.samples if eng == "cycles" else a.eevee_samples), "--frames", "1:%d" % n,
           "--out", scene_dir(s), "--codec", "ZIP", "--resume"]
    if eng == "cycles" and gpu != "cpu":
        cmd += ["--gpu", gpu]
    print("\n-- %s (%s): %d frames, %d already on disk" % (s, eng, n, state["frames_done"]), flush=True)
    log = open(os.path.join(a.out, "%s.log" % s), "a")
    with PROC_LOCK:                              # never start Blender once the cap has tripped
        if state["capped"]:
            return -1
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=FILM2)
        state["proc"] = p
    for line in p.stdout:
        log.write(line)
        if line.startswith("{") and '"seconds"' in line:
            r = json.loads(line)
            state["frames_done"] += 1
            state["last_s"] = r["seconds"]
            log.flush()
    p.wait()
    log.close()
    return p.returncode


def main():
    if a.price <= 0 or a.price > 1.5:
        sys.exit("A price of $%.2f per hour looks wrong for one GPU. Check it and run again." % a.price)
    print("== Film II final render: %s, %d Cycles / %d Eevee samples, $%.3f/hr, film so far $%.2f, cap $%.2f =="
          % (a.res, a.samples, a.eevee_samples, a.price, a.spent, a.cap), flush=True)
    threading.Thread(target=heartbeat, daemon=True).start()
    if a.drive:
        print("   backing up to %s every %g min and after each scene" % (a.drive, a.sync_min), flush=True)
        threading.Thread(target=uploader, daemon=True).start()
    gpu = a.gpu
    for s in order:
        while state["capped"]:                   # the heartbeat is wrapping up and will end the process
            time.sleep(5)
        if os.path.exists(os.path.join(scene_dir(s), "DONE")):
            state["done"][s] = True
            print("-- %s: already DONE, skipped" % s, flush=True)
            continue
        for attempt in (1, 2):
            if state["capped"]:
                break
            code = render_scene(s, gpu)
            missing = finish_scene(s)
            if not missing:
                state["done"][s] = True
                print("-- %s: DONE (%d frames, checksums written)" % (s, FRAMES[s]), flush=True)
                SYNC_NOW.set()
                break
            print("!!! %s: Blender exited %d with %d frames missing (first: %s)%s"
                  % (s, code, len(missing), missing[:5], "; trying once more" if attempt == 1 else ""), flush=True)
            if attempt == 1 and gpu == "optix" and T.SCENES[s][2] == "cycles" and len(missing) == FRAMES[s]:
                gpu = "cuda"                     # nothing rendered at all: OptiX itself may be the problem
                print("    switching to CUDA", flush=True)
    while state["capped"]:
        time.sleep(5)
    state["finished"] = True
    SYNC_NOW.set()
    left = [s for s in order if s not in state["done"]]
    here, total = money()
    print("\n== %s. This machine about $%.2f; film total about $%.2f ==" % (
        "All scenes DONE" if not left else "INCOMPLETE: " + ", ".join(left), here, total), flush=True)
    wrap_up("finished" if not left else "finished with scenes incomplete: " + ", ".join(left))
    sys.exit(0 if not left else 1)


if __name__ == "__main__":
    main()
