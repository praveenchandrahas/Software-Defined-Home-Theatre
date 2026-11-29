"""Synthesise every sound and pan it to 5.1.2 along the score's paths. Writes a 7.1-ordered 24-bit WAV."""
import math, sys, wave
import numpy as np
from scipy import signal
from scipy.io import wavfile
import score as S
from vbap import Vbap

FS = S.FS
N = int(S.OLD_DUR * FS)                     # the scenes are built on the first 60 s cut; the clips are spliced in after
rng = np.random.default_rng(5)

# Two speaker layouts. "rig": the room's own 5.1.2, as measured (the film's normal track). "916": a standard Dolby
# 9.1.6 layout, the channel-based input for a Dolby Atmos (DD+ JOC) encode. In "916" the scenes' sounds are panned to
# those 15 speakers instead, and a sound the score sends straight to one of the room's speakers is panned from that
# speaker's direction, so every sound keeps its place.
ATMOS916 = [("L", -30, 0), ("R", 30, 0), ("C", 0, 0), ("Ls", -100, 0), ("Rs", 100, 0), ("Lrs", -145, 0), ("Rrs", 145, 0),
            ("Lw", -60, 0), ("Rw", 60, 0), ("Ltf", -45, 45), ("Rtf", 45, 45), ("Ltm", -90, 60), ("Rtm", 90, 60),
            ("Ltr", -135, 45), ("Rtr", 135, 45)]
ATMOS916_FILE = ["L", "R", "C", "LFE", "Ls", "Rs", "Lrs", "Rrs", "Lw", "Rw", "Ltf", "Rtf", "Ltm", "Rtm", "Ltr", "Rtr"]


def configure(layout):
    """Set the speaker layout everything below pans to."""
    global LAYOUT, NAMES, IDX, vb, NSPK, NCH, DIRECT, WEIGHT
    LAYOUT = layout
    if layout == "rig":
        spk = [(n, S.SPEAKERS[n]) for n in S.VBAP_ORDER]
    else:
        spk = [(n, S.polar(az, el, 1.0)) for n, az, el in ATMOS916]
    NAMES = [n for n, _ in spk] + ["LFE"]
    IDX = {n: i for i, n in enumerate(NAMES)}
    vb = Vbap(np.array([d for _, d in spk]))
    NSPK, NCH = len(spk), len(spk) + 1
    # the score names the room's speakers; on another layout each becomes a gain vector from its direction
    DIRECT = {n: vb.gains(np.array(S.SPEAKERS[n])) for n in S.VBAP_ORDER} if layout != "rig" else None
    w = []
    for n, d in spk:                                 # BS.1770: 1.41 for channels to the side (60-120 degrees), 0 for LFE
        az = abs(np.degrees(np.arctan2(d[0], d[1])))
        w.append(1.41 if 60 <= az <= 120 and d[2] < 0.5 else 1.0)
    WEIGHT = np.array(w + [0.0])
    if layout == "rig":                              # the room's surrounds count as side channels, as before
        WEIGHT = np.array([1, 1, 1, 1, 1, 1.41, 1.41, 0.0])


configure("rig")


def bus(n):
    return np.zeros((n, NCH))


def tt(d):
    return np.arange(int(d * FS)) / FS


def env(n, a, r):
    e = np.ones(n)
    na, nr = min(int(a * FS), n), min(int(r * FS), n)
    e[:na] *= np.sin(np.linspace(0, np.pi / 2, na)) ** 2
    e[n - nr:] *= np.sin(np.linspace(np.pi / 2, 0, nr)) ** 2
    return e


def filt(x, kind, f, order=4):
    return signal.sosfilt(signal.butter(order, f, kind, fs=FS, output="sos"), x)


def noise(d):
    return rng.standard_normal(int(d * FS))


def place(bus, mono, t0, posfn, gain=1.0, spread=0.0, block=512):
    """Pan a mono sound along posfn(time). Gains ramp across each block."""
    i0 = int(t0 * FS)
    n = min(len(mono), len(bus) - i0)
    edges = list(range(0, n, block)) + [n]

    def g_at(k):
        p = posfn(t0 + k / FS)
        r = max(np.linalg.norm(p), 0.5)
        return vb.gains_spread(p, spread) * min(1.35, (2.4 / r) ** 0.6)

    prev = g_at(0)
    for a, b in zip(edges[:-1], edges[1:]):
        cur = g_at(b)
        ramp = np.linspace(0, 1, b - a, endpoint=False)[:, None]
        bus[i0 + a:i0 + b, :NSPK] += gain * mono[a:b, None] * (prev * (1 - ramp) + cur * ramp)
        prev = cur


def direct(bus, mono, t0, names, gain=1.0):
    i0 = int(t0 * FS)
    n = min(len(mono), len(bus) - i0)
    for nm in names:
        if DIRECT is None or nm == "LFE":
            bus[i0:i0 + n, IDX[nm]] += gain * mono[:n]
        else:
            bus[i0:i0 + n, :NSPK] += gain * mono[:n, None] * DIRECT[nm][None, :]


def static(p):
    p = np.array(p, float)
    return lambda t: p


def bell(f, d, decay=1.6):
    t = tt(d)
    x = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * decay * (1 + 0.9 * k))
            for k, (m, a) in enumerate([(1, 1.0), (2.01, 0.35), (3.02, 0.16), (4.17, 0.08)]))
    return x * env(len(t), 0.008, 0.2)


def pad(bus, t0, d, freqs, names, gain, a=2.0, r=2.0, lp=2500):
    """A wide pad: each speaker gets its own detune and phase, so the channels are decorrelated."""
    t = tt(d)
    for nm in names:
        x = 0
        for f in freqs:
            for det in (-1, 1):
                fd = f * (1 + det * rng.uniform(0.001, 0.004))
                x = x + np.sin(2 * np.pi * fd * t + rng.uniform(0, 6.28)) + 0.25 * np.sin(4 * np.pi * fd * t + rng.uniform(0, 6.28))
        x = filt(x / (2 * len(freqs)), "low", lp, 2) * env(len(t), a, r)
        direct(bus, x, t0, [nm], gain)


# ---------------------------------------------------------------- scenes, each on its own bus so its loudness can be set
def scene_open():
    b = bus(N)
    for t0, f, g in [(0.6, 523.25, .8), (2.1, 783.99, .5), (3.4, 659.25, .6), (4.7, 1046.5, .35), (5.6, 587.33, .4)]:
        direct(b, bell(f, 2.6), t0, ["C"], g)
    air = filt(noise(7.0), "bandpass", [600, 3000], 2) * env(int(7 * FS), 3.0, 1.0)
    direct(b, air, 0.0, ["C"], 0.012)
    return b


def scene_orbit():
    b = bus(N)
    notes = [261.63, 329.63, 392.0, 493.88, 587.33, 739.99, 880.0, 1174.66]
    d = 10.8
    t = tt(d)
    for i in range(S.VOICES):
        f = notes[i]
        rate = 1.5 + 0.35 * i
        gate = np.exp(-6 * ((t * rate + i * 0.37) % 1.0))
        x = (np.sin(2 * np.pi * f * t + 1.8 * gate * np.sin(2 * np.pi * f * 2 * t)) * gate
             + 0.28 * np.sin(2 * np.pi * f * t))
        x *= env(len(t), 0.8, 1.2) * (330.0 / max(f, 330.0)) ** 0.4
        place(b, x, 7.0, lambda tm, i=i: S.voice_pos(i, tm), 0.5)
    pad(b, 7.0, 11.0, [65.41, 98.0, 130.81], ["FL", "FR", "SL", "SR"], 0.28, 2.5, 2.5, 900)
    whoosh = filt(noise(2.4), "bandpass", [250, 2500], 2) * np.sin(np.linspace(0, np.pi, int(2.4 * FS))) ** 3
    place(b, whoosh, 6.6, static([0, 3, 0.2]), 0.35, spread=40)
    return b


def scene_rain():
    b = bus(N)
    # a rise from the screen to the ceiling
    d = 3.0
    t = tt(d)
    f = 220 * 2 ** (2.2 * (t / d) ** 1.5)
    rise = (np.sin(2 * np.pi * np.cumsum(f) / FS) + 0.5 * filt(noise(d), "high", 1500, 2) * (t / d)) * env(len(t), 1.5, 0.5)
    place(b, rise, 16.8, lambda tm: np.array([0.0, 3.0 - 1.8 * S.smooth(16.8, 19.8, tm), 0.1 + 2.5 * S.smooth(16.8, 19.8, tm)]), 0.28, spread=15)
    scale = [1046.5, 1174.66, 1318.5, 1568.0, 1760.0, 2093.0, 2349.3, 2637.0, 3136.0, 3520.0]
    for dr in S.DROPS:
        t0, _, _, note = dr
        x = bell(scale[note], 1.1, 5.0)
        tick = filt(noise(0.012), "high", 3000, 2) * np.linspace(1, 0, int(0.012 * FS)) ** 2
        x[:len(tick)] += 0.7 * tick
        place(b, x, t0, lambda tm, dr=dr: S.drop_pos(dr, tm), 0.34)
    for nm in ["TFL", "TFR"]:
        sh = filt(noise(10.5), "bandpass", [1200, 7000], 2) * env(int(10.5 * FS), 3.0, 2.5)
        direct(b, sh, 17.8, [nm], 0.035)
    pad(b, 17.5, 11.0, [220.0, 329.63, 493.88], ["TFL", "TFR"], 0.13, 3.0, 3.0, 3000)
    pad(b, 17.5, 11.0, [73.42, 110.0], ["FL", "FR", "SL", "SR"], 0.17, 3.0, 3.0, 700)
    return b


def scene_frame():
    """The swell under the opening frame: air spreading to every speaker and a low rise in the sub."""
    b = bus(N)
    t0, t1 = S.OPEN
    d = t1 - t0 + 1.2
    t = tt(d)
    shape = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2
    for nm in ["FL", "FR", "SL", "SR", "TFL", "TFR"]:
        direct(b, filt(noise(d), "bandpass", [120, 1800], 2) * shape * (t / d), t0 - 0.3, [nm], 0.1)
    pad(b, t0 - 0.3, d, [87.31, 130.81, 174.61, 261.63], ["FL", "FR", "SL", "SR", "TFL", "TFR"], 0.2, 2.0, 1.6, 1800)
    f = 34 + 24 * S.smooth(0.0, d, t)
    direct(b, np.sin(2 * np.pi * np.cumsum(f) / FS) * shape, t0 - 0.3, ["LFE"], 1.0)
    return b


def scene_gamut():
    b = bus(N)
    for t0, f, names in zip(S.GAMUT_T, [392.0, 493.88, 587.33], [["FL"], ["TFL", "TFR"], ["FR"]]):
        direct(b, bell(f, 3.2, 1.2), t0, names, 0.45 if len(names) == 1 else 0.3)
    for f in [783.99, 987.77, 1174.66]:                  # all three together: white
        direct(b, bell(f, 3.0, 1.2), S.GAMUT_T[3], ["C", "FL", "FR"], 0.14)
    pad(b, 28.0, 7.2, [98.0, 146.83, 196.0], ["FL", "FR", "SL", "SR"], 0.2, 1.5, 1.5, 900)
    return b


def scene_hdr():
    """One tone per patch, each higher and louder than the last."""
    b = bus(N)
    for k, (t0, f) in enumerate(zip(S.HDR_T, [293.66, 369.99, 440.0, 587.33, 880.0])):
        direct(b, bell(f, 1.8, 2.2), t0, [["FL"], ["C"], ["FR"], ["SR"], ["TFL", "TFR"]][k][0:2], 0.18 + 0.1 * k)
    pad(b, 35.0, 5.0, [73.42, 110.0, 220.0], ["FL", "FR", "SL", "SR"], 0.16, 1.0, 1.0, 1200)
    return b


def thump(f_hi, f_lo, d, sweep_rate, decay):
    t = tt(d)
    f = f_lo + (f_hi - f_lo) * np.exp(-t * sweep_rate)
    return np.sin(2 * np.pi * np.cumsum(f) / FS) * np.exp(-t * decay) * env(len(t), 0.004, 0.25)


def scene_hit():
    """Returns (sound for the satellites and heights, LFE) in one bus; the LFE is level-set separately."""
    b = bus(N)
    d = 2.1
    t = tt(d)
    rush = filt(noise(d), "bandpass", [180, 4000], 2) * (t / d) ** 2.2
    tone = np.sin(2 * np.pi * np.cumsum(300 - 160 * (t / d)) / FS) * (t / d) ** 2
    place(b, (rush + 0.6 * tone) * env(len(t), 0.05, 0.12), 43.0, S.flyover_pos, 0.55)
    # the hit
    body = thump(190, 55, 2.6, 14, 1.9)
    direct(b, body, S.HIT, ["FL", "FR", "C"], 0.50)
    for nm in ["FL", "FR", "SL", "SR", "TFL", "TFR"]:
        crack = filt(noise(2.4), "bandpass", [160, 6000], 2) * np.exp(-tt(2.4) * 3.0)
        direct(b, crack * env(len(crack), 0.002, 0.3), S.HIT, [nm], 0.12)
    direct(b, thump(95, 38, 3.2, 3.5, 1.3), S.HIT, ["LFE"], 1.0)
    for i, tp in enumerate(S.PULSES):
        direct(b, thump(120, 47 if i % 4 != 3 else 41, 0.62, 28, 4.2), tp, ["LFE"], 0.72)
        click = thump(900, 160, 0.09, 90, 40)
        direct(b, click, tp, ["FL", "FR"], 0.20)
        hat = filt(noise(0.07), "high", 6000, 2) * np.exp(-tt(0.07) * 60)
        direct(b, hat, tp + 1.0 / 3.0, ["SL" if i % 2 else "SR"], 0.10)
    pad(b, S.HIT, 8.0, [73.42, 110.0, 146.83, 220.0, 369.99], ["FL", "FR", "SL", "SR", "TFL", "TFR"], 0.17, 0.05, 3.0, 2200)
    return b


def scene_title():
    b = bus(N)
    pad(b, 51.6, 7.4, [146.83, 220.0, 293.66, 440.0], ["FL", "FR", "SL", "SR", "TFL", "TFR"], 0.18, 1.2, 4.0, 2400)
    for t0, f in [(52.6, 587.33), (53.1, 880.0), (53.6, 1174.66)]:
        direct(b, bell(f, 3.4, 1.2), t0, ["C"], 0.45)
    direct(b, bell(1046.5, 2.2, 2.0), 57.4, ["C"], 0.25)
    return b


# ---------------------------------------------------------------- the two spliced clips, each on a bus of its own length
def clip_colour(d=8.0):
    """The triangle bursts open: a bright chord opens out to every speaker, sparks of bells all round; while the colours
    turn, a slow arpeggio circles the room with them; then everything draws back in."""
    b = bus(int(d * FS))
    t = tt(1.4)
    whoosh = filt(noise(1.4), "bandpass", [1500, 9000], 2) * np.sin(np.pi * t / 1.4) ** 2
    place(b, whoosh, 0.3, lambda u: S.polar(-40 + 80 * S.smooth(0.3, 1.7, u), 15 + 40 * S.smooth(0.3, 1.7, u), 2.4), 0.05, 0.4)
    pad(b, 0.35, 7.4, [587.33, 739.99, 880.0, 1174.66], ["C"], 0.16, 0.25, 1.6, 6000)
    pad(b, 0.6, 7.1, [587.33, 739.99, 880.0, 1174.66, 1479.98], ["FL", "FR", "TFL", "TFR"], 0.13, 0.9, 1.6, 7000)
    pad(b, 1.0, 6.6, [293.66, 440.0, 587.33], ["SL", "SR"], 0.15, 1.0, 1.6, 4000)
    g = np.random.default_rng(23)
    scale = [1174.66, 1318.51, 1479.98, 1760.0, 1975.53, 2349.32, 2637.02, 2959.96]
    for k in range(46):                              # sparks, thinning out as they fly
        t0 = 0.35 + 2.6 * g.random() ** 1.6
        p = S.polar(g.uniform(-180, 180), g.uniform(-5, 70), 2.5)
        place(b, bell(float(g.choice(scale)), 1.2, 3.5), t0, static(p), 0.05 * (1 - (t0 - 0.35) / 3.2))
    arp = [880.0, 1108.73, 1318.51, 1760.0, 1318.51, 1108.73]
    for k in range(14):                              # the arpeggio turns round the room as the colours turn
        t0 = 2.6 + 0.26 * k
        az = -60 - 26 * k
        place(b, bell(arp[k % len(arp)], 1.6, 2.2), t0, static(S.polar(az, 20 + 10 * math.sin(k), 2.4)), 0.07)
    t = tt(1.4)                                      # drawing back in: a reversed whoosh to the centre
    back = filt(noise(1.4), "bandpass", [1200, 7000], 2) * np.sin(np.pi * t / 1.4) ** 2
    place(b, back, 5.9, lambda u: S.polar(0, 50 * (1 - S.smooth(5.9, 7.3, u)), 2.4), 0.04, 0.5)
    return b


def clip_shadow(d=7.0):
    """Quiet: one soft note as each square appears, rising."""
    b = bus(int(d * FS))
    for k, t0 in enumerate(S.SHADOW_T):
        direct(b, bell([392.0, 440.0, 493.88, 587.33, 659.25, 783.99][k], 2.4, 1.4), t0, [["FL", "C", "FR"][k % 3]], 0.3)
    air = filt(noise(d), "bandpass", [500, 2500], 2) * env(int(d * FS), 1.0, 1.0)
    direct(b, air, 0.0, ["SL", "SR"], 0.006)
    return b


def clip_sunset(d=10.0):
    """Waves round the seat and a warm chord, muffled while the picture is clipped, opening up as the line crosses
    (half open while the frame is split), and a tone that rides the line across the front."""
    b = bus(int(d * FS))
    n = int(d * FS)
    now = np.arange(n) / FS
    wipe = S.sunset_wipe(now)
    for nm, ph in [("FL", 0.0), ("FR", 1.3), ("SL", 2.6), ("SR", 3.9)]:
        w = filt(noise(d), "low", 900, 2) + 0.35 * filt(noise(d), "bandpass", [1500, 6000], 2) * wipe
        swell = 0.55 + 0.45 * np.sin(2 * np.pi * now / 3.1 + ph) ** 2
        direct(b, w * swell * env(n, 0.8, 0.8), 0.0, [nm], 0.05)
    chord = [110.0, 164.81, 220.0, 277.18, 329.63, 440.0]
    for nm in ["FL", "FR", "C", "SL", "SR", "TFL", "TFR"]:
        x = 0
        for f in chord:
            x = x + np.sin(2 * np.pi * f * (1 + rng.uniform(-0.003, 0.003)) * now + rng.uniform(0, 6.28))
        x = x / len(chord) * env(n, 0.8, 1.0)
        dull = filt(x, "low", 450, 2)                # cut off: the top of the chord is missing
        x = dull * (1 - wipe) + filt(x, "low", 5000, 2) * wipe
        direct(b, x, 0.0, [nm], 0.12 if nm in ("C", "FL", "FR") else 0.08)
    for t0, f in [(3.0, 880.0), (7.2, 1318.51)]:     # a tone rides the line each time it moves
        glide = bell(f, 2.6, 0.9) + 0.6 * bell(f * 1.5, 2.6, 1.1)
        place(b, glide, t0, lambda u: S.polar(-60 + 120 * float(S.sunset_wipe(u)), 12, 2.4), 0.12)
    return b


# ---------------------------------------------------------------- loudness (BS.1770 K-weighting), heights weighted 1.0
KB1 = [1.53512485958697, -2.69169618940638, 1.19839281085285]; KA1 = [1.0, -1.69065929318241, 0.73248077421585]
KB2 = [1.0, -2.0, 1.0]; KA2 = [1.0, -1.99004745483398, 0.99007225036621]


def short_term_max(x, t0, t1):
    seg = x[int(t0 * FS):int(t1 * FS)]
    k = signal.lfilter(KB2, KA2, signal.lfilter(KB1, KA1, seg, axis=0), axis=0)
    p = (k ** 2) @ WEIGHT
    w = min(int(3 * FS), len(p))
    c = np.concatenate([[0], np.cumsum(p)])
    return -0.691 + 10 * np.log10(np.max((c[w:] - c[:-w]) / w) + 1e-20)


def true_peak_db(x):
    return 20 * np.log10(max(np.max(np.abs(signal.resample_poly(x[:, i], 4, 1))) for i in range(x.shape[1])) + 1e-20)


def to_file_order(x):
    return x[:, [IDX[n] for n in S.FILE_ORDER]]


def write24(path, x):
    d = np.clip(np.round(x * 8388607), -8388608, 8388607).astype("<i4")
    raw = d.reshape(-1, 1).view(np.uint8)[:, :3].tobytes()
    with wave.open(path, "wb") as w:
        w.setnchannels(x.shape[1]); w.setsampwidth(3); w.setframerate(FS); w.writeframes(raw)


def line_loudness(x):
    k = signal.lfilter(KB2, KA2, signal.lfilter(KB1, KA1, x))
    return -0.691 + 10 * np.log10(np.mean(k ** 2) + 1e-20)


def voice_track(folder, n):
    """The generated lines (voice.py) on the centre speaker, and the gain that ducks everything else under them."""
    v = np.zeros(n)
    duck = np.ones(n)
    now = np.arange(n) / FS
    for i, (t0, t1, _, _, lufs) in enumerate(S.all_captions()):
        sr, x = wavfile.read("%s/%02d.wav" % (folder, i))
        x = x.astype(float) / (np.iinfo(x.dtype).max if x.dtype.kind == "i" else 1)
        x = filt(signal.resample_poly(x, FS, sr), "high", 70, 2)
        x *= 10 ** ((lufs - line_loudness(x)) / 20) * env(len(x), 0.01, 0.05)
        i0 = int((t0 + 0.1) * FS)
        assert len(x) / FS <= t1 - t0, "voice line %d is longer than its caption" % i
        v[i0:i0 + len(x)] += x
        end = t0 + 0.1 + len(x) / FS
        duck = np.minimum(duck, 1 - 0.5 * (S.smooth(t0 - 0.2, t0 + 0.15, now) - S.smooth(end, end + 0.45, now)))
    return v, duck


CLIPS = {"colour": (clip_colour, -26.0), "shadow": (clip_shadow, -33.0), "sunset": (clip_sunset, -28.0)}
XF = 0.25                                            # crossfade at each splice, seconds


def splice(old, clips):
    """Cut the clips into the first cut's mix at the splice points (score.SPLICES), crossfading XF at each join."""
    out = np.zeros((int(round(S.DUR * FS)), old.shape[1]))
    xf = int(XF * FS)
    up = np.sin(np.linspace(0, np.pi / 2, xf))[:, None] ** 2
    cuts = [(a, start) for (a, _, _, _), (start, _, _) in zip(S.SPLICES, S.clip_spans())]
    resumes = [0.0] + [b for _, b, _, _ in S.SPLICES]
    for k, r in enumerate(resumes):                  # each stretch of the old film, from one resume to the next cut
        i0 = max(int(round(r * FS)) - (xf if k else 0), 0)
        if k < len(cuts) and cuts[k][0] <= r:          # two clips back to back: no old film between them
            continue
        i1 = int(round(cuts[k][0] * FS)) + xf if k < len(cuts) else len(old)
        o0 = int(round(S.film_time(r) * FS)) - (xf if k else 0)
        seg = old[i0:i1].copy()
        if k:
            seg[:xf] *= up
        if k < len(cuts):
            seg[-xf:] *= up[::-1]
        seg = seg[:len(out) - o0]
        out[o0:o0 + len(seg)] += seg
    for (a, _, _, name), (start, _, _) in zip(S.SPLICES, S.clip_spans()):
        c = clips[name]
        s0 = int(round(start * FS))
        out[s0:s0 + len(c)] += c[:len(out) - s0]
    return out


def build(voice="vo", gains=None):
    """The whole mix on the current layout. gains: the scene and film gains of an earlier build (another layout),
    used instead of measuring, so that both layouts carry the same balance."""
    used = {}
    # (scene, window used to measure it, target short-term loudness in LUFS, LFE peak in dBFS or None)
    plan = [(scene_open, (0, 7), -33.0, None), (scene_orbit, (8, 16), -23.0, None), (scene_frame, (16, 19.6), -23.0, -17.0),
            (scene_rain, (19, 27), -27.0, None), (scene_gamut, (28, 35), -28.0, None), (scene_hdr, (35, 39.2), -27.0, None),
            (scene_hit, (44.5, 50), -14.0, -9.0), (scene_title, (52, 58), -24.0, None)]
    mix = np.zeros((N, NCH))
    report = []
    for fn, (a, b), target, lfe_peak in plan:
        bus = fn()
        L = IDX["LFE"]
        lfe = bus[:, L].copy(); bus[:, L] = 0
        g = gains[fn.__name__] if gains else 10 ** ((target - short_term_max(bus, a, b)) / 20)
        used[fn.__name__] = g
        bus *= g
        if lfe_peak is not None:                     # LFE set by peak: it does not count towards loudness
            bus[:, L] = filt(lfe * (10 ** (lfe_peak / 20) / np.max(np.abs(lfe))), "high", 30, 4)
        mix += bus
        report.append((fn.__name__, target, round(20 * np.log10(g), 1)))
    # true silence before the fly-over: everything earlier fades by 40.0, the hit scene starts at 43.0
    fade = 1 - S.smooth(39.2, 40.0, np.arange(N) / FS)
    fade[int(43.0 * FS):] = 1
    mix *= fade[:, None]
    # resume each splice XF early, so the old mix needs XF of fade-in material before each resume point
    clips = {}
    for name, (fn, target) in CLIPS.items():
        bus = fn()
        g = gains[fn.__name__] if gains else 10 ** ((target - short_term_max(bus, 0, len(bus) / FS)) / 20)
        used[fn.__name__] = g
        clips[name] = bus * g
        report.append((fn.__name__, target, round(20 * np.log10(g), 1)))
    mix = splice(mix, clips)
    if voice:
        v, duck = voice_track(voice, len(mix))
        mix *= duck[:, None]
        mix[:, IDX["C"]] += v
    mix[-int(0.4 * FS):] *= np.linspace(1, 0, int(0.4 * FS))[:, None]
    tp = true_peak_db(mix)
    film = gains["film"] if gains else (10 ** ((-3.0 - tp) / 20) if tp > -3.0 else 1.0)   # one gain for the whole film, no limiter
    if tp + 20 * np.log10(film) > -3.0:              # never over -3 dBTP on this layout either
        film = 10 ** ((-3.0 - tp) / 20)
    mix *= film
    used["film"] = film
    return mix, report, used


def write_atmos916(folder, voice="vo"):
    """The channel-based 9.1.6 master for a Dolby Atmos encode: 16 mono 24-bit WAVs in MediaConvert's order
    (L R C LFE Ls Rs Lrs Rrs Lw Rw Ltf Rtf Ltm Rtm Ltr Rtr), balanced exactly as the room's own mix."""
    import os
    configure("rig")
    _, _, gains = build(voice)
    configure("916")
    mix, report, used = build(voice, gains)
    os.makedirs(folder, exist_ok=True)
    for k, name in enumerate(ATMOS916_FILE):
        write24(os.path.join(folder, "%02d-%s.wav" % (k + 1, name)), mix[:, [IDX[name]]])
    write24(os.path.join(folder, "all-16ch.wav"), mix[:, [IDX[n] for n in ATMOS916_FILE]])
    print("9.1.6 master in %s: true peak %.2f dBTP, film gain %+.1f dB (room mix %+.1f dB)"
          % (folder, true_peak_db(mix), 20 * np.log10(used["film"]), 20 * np.log10(gains["film"])))
    print("peak per channel (dBFS):", {n: round(float(20 * np.log10(np.max(np.abs(mix[:, IDX[n]])) + 1e-12)), 1) for n in ATMOS916_FILE})
    return mix


if __name__ == "__main__":
    voice = sys.argv[2] if len(sys.argv) > 2 else "vo"      # "" for a track without the voice
    if sys.argv[1] == "--atmos916":                 # audio.py --atmos916 FOLDER [voice folder]
        write_atmos916(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "vo")
        sys.exit()
    mix, report, _ = build(voice)
    write24(sys.argv[1], to_file_order(mix))
    for r in report:
        print("scene %-14s target %5.1f LUFS, gain %+.1f dB" % r)
    print("true peak %.2f dBTP" % true_peak_db(mix))
    F = S.film_time
    spans = dict((nm, (st, st + n)) for st, n, nm in S.clip_spans())
    for name, a, b in [("open", 0, 7), ("orbit", 8, 16), ("rain", 19, 27), ("frame", 16, 19.6), ("gamut", 28, 34.8)] + \
            [("colour",) + spans["colour"], ("shadow",) + spans["shadow"]] + [("hdr", F(35), F(39.2))] + [("sunset",) + spans["sunset"]] + \
            [("hit", F(44.5), F(50)), ("title", F(52), F(58))]:
        print("  %-8s %5.1f-%5.1f s  short-term max %.1f LUFS" % (name, a, b, short_term_max(mix, a, b)))
    print("silence %.2f-%.2f s peak:" % (F(42.2), F(42.95)), np.max(np.abs(mix[int(F(42.2) * FS):int(F(42.95) * FS)])))
    print("peak per channel (dBFS):", {n: round(float(20 * np.log10(np.max(np.abs(mix[:, i])) + 1e-12)), 1) for i, n in enumerate(NAMES)})
