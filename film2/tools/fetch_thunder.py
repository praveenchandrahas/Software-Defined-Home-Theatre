"""Download the thunder recordings listed in film2/sound/thunder.json (Freesound high-quality previews, CC0).

Checks each page still says CC0 before downloading; refuses anything else.
usage: python3 fetch_thunder.py [film2/sound/thunder.json]
Prints a line per recording."""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from thunder_scout import get, licence  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")


def main():
    spec_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "film2/sound/thunder.json")
    spec = json.load(open(spec_path))
    out = os.path.join(ROOT, spec["dir"])
    os.makedirs(out, exist_ok=True)
    ok = 0
    for s in spec["strikes"]:
        t0 = time.time()
        dst = os.path.join(out, s["id"] + ".mp3")
        if os.path.exists(dst):
            print(f"{s['id']}: already here", flush=True); ok += 1; continue
        try:
            html = get(f"https://freesound.org/s/{s['id']}/").decode("utf-8", "replace")
            lic = licence(html)
            if lic != "CC0":
                print(f"{s['id']}: licence is now {lic}, not CC0: skipped", flush=True); continue
            m = re.search(r'https://cdn\.freesound\.org/previews/\d+/' + s["id"] + r'_\d+-hq\.mp3', html)
            if not m:
                print(f"{s['id']}: no preview link on the page", flush=True); continue
            open(dst, "wb").write(get(m.group(0)))
            ok += 1
            print(f"{s['id']}: {os.path.getsize(dst) / 1e6:.1f} MB, {s['title']} by {s['author']} ({time.time() - t0:.0f} s)", flush=True)
        except Exception as e:
            print(f"{s['id']}: failed: {e}", flush=True)
        time.sleep(1.0)
    print(f"thunder: {ok} of {len(spec['strikes'])} recordings ready in {out}", flush=True)


if __name__ == "__main__":
    main()
