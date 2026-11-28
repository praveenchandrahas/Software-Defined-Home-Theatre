"""Split the film's 8-channel mix into the two inputs of a channel-based 5.1.2 E-AC-3:
  core.wav   5.1 (FL FR FC LFE SL SR) with the two height channels folded into the fronts at -3 dB,
             so a player that only decodes the core still hears everything;
  tops.wav   4 channels (FL FR TFL TFR): the bed fronts without the heights, plus the heights themselves.
             A decoder that reads this dependent substream replaces the core's FL and FR with these.
The mix file order is FL FR FC LFE TFL TFR SL SR (the heights ride in the 7.1 back slots)."""
import sys

import numpy as np
import soundfile as sf

src, core_out, tops_out = sys.argv[1:4]
x, fs = sf.read(src, dtype="float64", always_2d=True)
print(f"split: {src}: {x.shape[1]} channels, {fs} Hz, {len(x) / fs:.2f} s", flush=True)
assert x.shape[1] == 8, "expected the 8-channel film mix"
FL, FR, FC, LFE, TFL, TFR, SL, SR = x.T
g = 10 ** (-3 / 20)
core = np.stack([FL + g * TFL, FR + g * TFR, FC, LFE, SL, SR], axis=1)
tops = np.stack([FL, FR, TFL, TFR], axis=1)
CEIL = 10 ** (-1.5 / 20)   # the encoder overshoots by a few tenths of a dB: keep 1.5 dB clear of full scale
peak = np.abs(core).max()
if peak > CEIL:   # folding the heights in must not clip the core
    print(f"  core would peak at {20 * np.log10(peak):+.2f} dBFS: scaling everything by {20 * np.log10(CEIL / peak):+.2f} dB", flush=True)
    core *= CEIL / peak
    tops *= CEIL / peak
for name, y in [("core", core), ("tops", tops)]:
    print(f"  {name}: peak {20 * np.log10(np.abs(y).max() + 1e-12):6.1f} dBFS", flush=True)
sf.write(core_out, core, fs, subtype="PCM_24")
sf.write(tops_out, tops, fs, subtype="PCM_24")
print(f"  wrote {core_out} and {tops_out}", flush=True)
