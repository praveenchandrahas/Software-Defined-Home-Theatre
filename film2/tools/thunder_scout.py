"""Fetch candidate thunder recordings (Freesound previews) and measure them, to choose by numbers and by ear.

For each sound ID: reads the Freesound page for its title, author and licence, downloads the high-quality
preview, and measures duration, how fast the first crack rises, and where the energy sits
(below 120 Hz / 120 Hz-1 kHz / above 1 kHz). Writes a spectrogram per sound and report.json.
Only CC0 sounds are marked usable: the film carries no credits list.

usage: python3 thunder_scout.py ID [ID ...] --out DIR
Prints a line per sound so a run shows progress."""
import argparse
import json
import os
import re
import subprocess
import time
import urllib.request

import numpy as np

UA = {"User-Agent": "Mozilla/5.0 (sdht film2 thunder scout)"}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()


def licence(html):
    m = re.search(r'creativecommons\.org/(publicdomain/zero|licenses/[a-z\-]+)/([0-9.]+)', html)
    if not m:
        return "unknown"
    kind = m.group(1)
    return "CC0" if "zero" in kind else "CC " + kind.split("/")[1].upper() + " " + m.group(2)


def bands(x, fs):
    spec = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    f = np.fft.rfftfreq(len(x), 1 / fs)
    tot = spec[f > 20].sum() + 1e-12
    return [round(float(spec[(f > lo) & (f <= hi)].sum() / tot), 3) for lo, hi in [(20, 120), (120, 1000), (1000, 20000)]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rep = []
    for sid in a.ids:
        t0 = time.time()
        r = dict(id=sid, url=f"https://freesound.org/s/{sid}/")
        try:
            html = get(r["url"]).decode("utf-8", "replace")
            r["licence"] = licence(html)
            t = re.search(r"<title>(.*?)</title>", html, re.S)
            r["title"] = re.sub(r"\s+", " ", t.group(1)).strip() if t else ""
            m = re.search(r'https://cdn\.freesound\.org/previews/\d+/' + sid + r'_\d+-hq\.mp3', html)
            if not m:
                raise RuntimeError("no preview link on the page")
            mp3 = os.path.join(a.out, f"{sid}.mp3")
            open(mp3, "wb").write(get(m.group(0)))
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", mp3, "-ac", "1", "-ar", "48000", "-f", "f32le", "-"],
                                 capture_output=True, check=True).stdout
            x = np.frombuffer(raw, np.float32)
            fs = 48000
            r["seconds"] = round(len(x) / fs, 1)
            envl = np.sqrt(np.convolve(x ** 2, np.ones(480) / 480, "same"))
            pk = int(np.argmax(envl))
            on = int(np.argmax(envl > 0.1 * envl[pk]))
            r["peak_at"] = round(pk / fs, 2)
            r["rise_ms"] = round((pk - on) / fs * 1000)
            r["bands_low_mid_high"] = bands(x[on:on + 6 * fs], fs)
            r["first_second_bands"] = bands(x[on:on + fs], fs)
            r["peak_dbfs"] = round(float(20 * np.log10(np.abs(x).max() + 1e-9)), 1)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-lavfi",
                            "showspectrumpic=s=900x300:scale=log:fscale=log:legend=1", os.path.join(a.out, f"{sid}-spec.png")], check=False)
            r["usable"] = r["licence"] == "CC0"
        except Exception as e:  # keep going: one bad page should not stop the scout
            r["error"] = str(e)
            r["usable"] = False
        rep.append(r)
        print(f"{sid}: {r.get('licence', '?'):10s} {r.get('seconds', '?')} s rise {r.get('rise_ms', '?')} ms "
              f"bands {r.get('bands_low_mid_high', '?')} {r.get('title', r.get('error', ''))[:70]} ({time.time() - t0:.0f} s)", flush=True)
        time.sleep(1.0)
    json.dump(rep, open(os.path.join(a.out, "report.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
