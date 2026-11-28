"""Split a multichannel mix into the inputs of a channel-based E-AC-3: a 5.1 core plus one extra 4-channel stream
per height pair. Each extra stream overrides two core channels, the way E-AC-3 dependent substreams work:
  front heights TFL/TFR ride with FL/FR  ->  extra stream [FL, FR, TFL, TFR]
  rear heights  TSL/TSR ride with SL/SR  ->  extra stream [SL, SR, TSL, TSR]
In the core, each height is folded into the channel below it at -3 dB, so a player that only decodes the core
still hears everything. In the extra stream, that bed channel is clean and the height is on its own.

usage: python3 split.py SRC WORKDIR [--order FL,FR,FC,LFE,TFL,TFR,SL,SR]
Writes WORKDIR/core.wav, WORKDIR/extra1.wav (and extra2.wav), and WORKDIR/layout.txt with the merge layout."""
import argparse
import os

import numpy as np
import soundfile as sf

PAIRS = [(("FL", "FR"), ("TFL", "TFR")), (("SL", "SR"), ("TSL", "TSR"))]
CORE = ["FL", "FR", "FC", "LFE", "SL", "SR"]

ap = argparse.ArgumentParser()
ap.add_argument("src")
ap.add_argument("work")
ap.add_argument("--order", default="FL,FR,FC,LFE,TFL,TFR,SL,SR", help="channel order of SRC (default: the film's mix)")
a = ap.parse_args()
order = [c.strip() for c in a.order.split(",")]
x, fs = sf.read(a.src, dtype="float64", always_2d=True)
print(f"split: {a.src}: {x.shape[1]} channels, {fs} Hz, {len(x) / fs:.2f} s; order {','.join(order)}", flush=True)
assert x.shape[1] == len(order), f"the file has {x.shape[1]} channels but the order names {len(order)}"
ch = {c: x[:, i] for i, c in enumerate(order)}
for c in CORE:
    ch.setdefault(c, np.zeros(len(x)))
g = 10 ** (-3 / 20)
core = {c: ch[c].copy() for c in CORE}
extras, layout = [], list(CORE)
for (b1, b2), (h1, h2) in PAIRS:
    if h1 in ch and h2 in ch:
        core[b1] += g * ch[h1]
        core[b2] += g * ch[h2]
        extras.append(np.stack([ch[b1], ch[b2], ch[h1], ch[h2]], axis=1))
        layout += [b1, b2, h1, h2]
        print(f"  extra stream {len(extras)}: {b1} {b2} {h1} {h2} (heights folded into {b1}/{b2} in the core)", flush=True)
core = np.stack([core[c] for c in CORE], axis=1)
CEIL = 10 ** (-1.5 / 20)   # the encoder overshoots by a few tenths of a dB: keep 1.5 dB clear of full scale
peak = np.abs(core).max()
scale = 1.0
if peak > CEIL:            # folding the heights in must not clip the core
    scale = CEIL / peak
    print(f"  core would peak at {20 * np.log10(peak):+.2f} dBFS: scaling everything by {20 * np.log10(scale):+.2f} dB", flush=True)
os.makedirs(a.work, exist_ok=True)
sf.write(os.path.join(a.work, "core.wav"), core * scale, fs, subtype="PCM_24")
print(f"  core: peak {20 * np.log10(np.abs(core * scale).max() + 1e-12):6.1f} dBFS", flush=True)
for i, e in enumerate(extras, 1):
    sf.write(os.path.join(a.work, f"extra{i}.wav"), e * scale, fs, subtype="PCM_24")
    print(f"  extra{i}: peak {20 * np.log10(np.abs(e * scale).max() + 1e-12):6.1f} dBFS", flush=True)
open(os.path.join(a.work, "layout.txt"), "w").write(",".join(layout) + "\n")
print(f"  merge layout: {','.join(layout)}", flush=True)
