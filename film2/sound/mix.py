"""The rough mix: every sound of film II from the timeline, panned with Spatial-Lab's VBAP engine, on one bus per
scene so each scene's loudness can be set; then one gain for the whole film (true peak -3 dBTP, no limiter).

usage: python3 mix.py OUT.wav        (8 channels, 24-bit, 48 kHz, 7.1 file order)
"""
import sys
import numpy as np
from scipy import signal
from dsp import (T, FS, N, IDX, LFE, bus, tt, env, expdecay, filt, noise, pink, place, direct, doppler, bell, saw,
                 thump, pad, room, short_term_max, true_peak_db, to_file_order, write24, rng)


def spk(name, r=2.4):
    return np.array(T.SPEAKERS[name]) * r


def lfe(b, x, t0, gain):
    direct(b, filt(x, "low", 110, 4), t0, ["LFE"], gain)


# ------------------------------------------------------------------ 0-8 s: black
def s_open():
    b = bus()
    a0, a1 = T.AIR
    air = filt(pink(a1 - a0), "bandpass", [300, 3000], 2) * env(int((a1 - a0) * FS), 1.5, 1.2)
    place(b, air, a0, lambda t: T.polar(-60 + 50 * (t - a0), 25, 2.4), 1.0, spread=30)
    return b


# ------------------------------------------------------------------ the drop's motif
def motif():
    """The drop's plink: the same sound each time we find the drop again (leaving the room, the river, home)."""
    t = tt(1.2)
    f = 900 + 900 * (1 - np.exp(-t * 40))
    return np.sin(2 * np.pi * np.cumsum(f) / FS) * np.exp(-t * 9) * env(len(t), 0.001, 0.2)


# ------------------------------------------------------------------ 8-18 s: echoes
def ping_sound():
    t = tt(1.4)
    x = np.sin(2 * np.pi * 1320 * t) * np.exp(-t * 5) + 0.4 * np.sin(2 * np.pi * 1320 * 2.76 * t) * np.exp(-t * 9)
    x += 0.25 * np.sin(2 * np.pi * 330 * t) * np.exp(-t * 3)
    return x * env(len(t), 0.002, 0.2)


def s_echo():
    b = bus()
    send = np.zeros(N)
    w, d, h, f = T.ROOM["width"], T.ROOM["depth"], T.ROOM["height"], T.ROOM["front"]
    sx, sy, sz = T.ROOM["seat"]
    walls = [("x", -w / 2), ("x", w / 2), ("y", f - d), ("y", f), ("z", 0.0), ("z", h)]
    for tp, name in T.PINGS:
        src = np.array(sx, float) + 0, None
        dirv = np.array(T.SPEAKERS[name])
        x = ping_sound()
        direct(b, x, tp, [name], 0.8)
        i0 = int(tp * FS)
        send[i0:i0 + len(x)] += x * 0.5
        # an echo from each wall, when the drawn wave reaches it, from that wall's direction
        s = np.array([sx, sy, sz]) + dirv * 1.8
        for axis, pos in walls:
            k = "xyz".index(axis)
            dist = abs(pos - s[k])
            hit = s.copy(); hit[k] = pos
            rel = hit - np.array([sx, sy, sz])
            delay = dist / T.WAVE_SPEED
            e = filt(x, "low", 3500, 2) * 0.32
            place(b, e, tp + delay, lambda t, rel=rel: rel, 1.0, dist_gain=False)
    room(b, send, 2.6, 0.22)
    # the drop lifts off the screen with its plink and rises over our heads: a rising shimmer that climbs into the heights
    g0, g1 = T.GLINT
    d = g1 - g0 + 1.0
    t = tt(d)
    shimmer = np.sin(2 * np.pi * np.cumsum(2800 + 2400 * (t / d) ** 2) / FS) * env(len(t), 0.15, 0.6) * 0.25
    place(b, shimmer, g0, lambda t_: T.polar(0, 5 + 80 * min(1.0, (t_ - g0) / (g1 - g0)) ** 1.5, 2.4), 0.5, dist_gain=False)
    m = motif()
    place(b, m, T.PLINKS[0], lambda _t: T.polar(0, 5, 2.4), 0.45, dist_gain=False)
    send = np.zeros(N); i0 = int(T.PLINKS[0] * FS); send[i0:i0 + len(m)] += m
    room(b, send, 4.0, 0.2, predelay=40, damp=4000)
    return b


# ------------------------------------------------------------------ 18-30 s: drops landing in water, on the picture
def plink(f0, rng_):
    """A drop entering water: a short splash and the ringing bubble below it (its pitch rises as it closes)."""
    d = 0.16
    t = tt(d)
    bubble = np.sin(2 * np.pi * np.cumsum(f0 * (1 + 3.5 * t)) / FS) * np.exp(-t * rng_.uniform(28, 45))
    splash = filt(noise(0.03), "bandpass", [2500, 11000], 2) * expdecay(int(0.03 * FS), 0.004)
    out = 0.9 * bubble
    out[:len(splash)] += 0.5 * splash
    return out * env(len(t), 0.0008, 0.03)


def s_water():
    """Rain landing on water, following the picture: a dense texture of small drops for each third of the screen,
    as busy as that third of the picture is (tools/stock_events.py), plus a louder drop for each clear impact,
    placed where it lands. The 104 inch screen spans about 60 degrees from the seat."""
    b = bus()
    import json, os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", T.WATER_EVENTS)
    s0, s1 = [(s[2], s[3]) for s in T.STOCK if s[0] == "water"][0]
    if os.path.exists(path):
        info = json.load(open(path))
        events, act = info["events"], np.array(info["activity"])
        print("water: %d impacts and an activity curve from %s" % (len(events), path))
    else:
        print("water: no analysis (%s); an even texture instead" % path)
        events, act = [], np.full((3, int((s1 - s0) * 24)), 0.5)
    times = s0 + (np.arange(act.shape[1]) + 1) / 24.0
    for k, az in enumerate((-20.0, 0.0, 20.0)):
        for tk in np.arange(s0 + 0.05, s1, 0.012):
            a = np.interp(tk, times, act[k])
            if rng.random() > 0.08 + 0.9 * a:
                continue
            g = rng.uniform(0.03, 0.09) * (0.3 + a)
            pos = T.polar(az + rng.uniform(-10, 10), rng.uniform(-6, 4), 2.4)
            place(b, plink(rng.uniform(1400, 4200), rng), tk, lambda _t, pos=pos: pos, g, dist_gain=False)
    if events:
        smax = max(e["strength"] for e in events)
        for e in events:
            if s0 <= e["t"] < s1:
                az, el = (e["x"] - 0.5) * 60.0, 4.0 - (e["y"] - 0.5) * 12.0
                place(b, plink(rng.uniform(800, 1800), rng), e["t"], lambda _t, az=az, el=el: T.polar(az, el, 2.4),
                      0.2 + 0.4 * e["strength"] / smax, dist_gain=False)
    d = s1 - s0
    for nm in ["FL", "FR", "SL", "SR"]:
        direct(b, filt(pink(d), "bandpass", [400, 6000], 2) * env(int(d * FS), 1.0, 1.0), s0, [nm], 0.01)
    room(b, b[:, :7].sum(axis=1), 1.4, 0.15, predelay=12, damp=7000)
    return b


# ------------------------------------------------------------------ 23-36 s: rain overhead, building to a downpour under the storm
def s_rain():
    b = bus()
    r0, r1 = T.RAIN
    dur = r1 - r0
    t = tt(dur)
    dens = np.clip((t / 6.0) ** 2, 0, 1) * (1 - np.clip((t - (dur - 3)) / 3, 0, 1))       # builds 23-29 s, peaks under the storm
    # the hiss of a lot of rain: its own noise in every speaker, heights strongest
    for nm, g in [("TFL", 1.0), ("TFR", 1.0), ("FL", 0.6), ("FR", 0.6), ("SL", 0.7), ("SR", 0.7), ("C", 0.3)]:
        x = filt(pink(dur), "bandpass", [1500, 12000], 2) * dens
        direct(b, x, r0, [nm], 0.09 * g)
    # single drops, placed mostly above: a short falling tone and a click
    count = 0
    for tk in np.arange(r0 + 0.2, r1, 0.01):
        p = np.interp(tk - r0, t[::480], dens[::480])
        if rng.random() > 0.02 + 0.9 * p * 0.5:
            continue
        f = rng.uniform(1400, 5200)
        n = int(0.05 * FS)
        tn = np.arange(n) / FS
        drop = np.sin(2 * np.pi * np.cumsum(f * (1 - 0.5 * tn / 0.05)) / FS) * np.exp(-tn * 90)
        drop[:24] += rng.standard_normal(24) * 0.5
        pos = T.polar(rng.uniform(-150, 150), rng.uniform(25, 85), 2.4)
        place(b, drop, tk, lambda _t, pos=pos: pos, rng.uniform(0.05, 0.16))
        count += 1
    return b


# ------------------------------------------------------------------ 30-42 s: storm
def thunder_synth(b, t0, az, el):
    """Fallback only (no recordings on disk): the old synthesised strike."""
    crack = filt(noise(0.35), "high", 900, 2) * expdecay(int(0.35 * FS), 0.05)
    crack += 0.6 * filt(noise(0.35), "bandpass", [200, 1600], 2) * expdecay(int(0.35 * FS), 0.12)
    place(b, crack, t0 + 0.02, lambda t: T.polar(az, el, 3.0), 1.2)
    d = 5.5
    n = int(d * FS)
    am = filt(np.abs(noise(d)), "low", 6, 2)
    am = am / am.max()
    roll = filt(noise(d), "low", 380, 3) * am * env(n, 0.15, 2.5) * expdecay(n, 2.2) * 2.2
    target = 180 if az >= 0 else -180
    place(b, roll, t0 + 0.12, lambda t: T.polar(az + (target - az) * min(1.0, (t - t0) / d) * 0.8, el, 3.0), 1.0, spread=40)
    lfe(b, filt(noise(d), "bandpass", [46, 58], 2) * am * expdecay(n, 1.6) * 4.0, t0 + 0.1, 1.0)


def load_recording(path):
    """Decode a recording to stereo float at the film's rate."""
    import subprocess
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "2", "-ar", str(FS), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64)


def onset(x):
    """Where the first clap starts: the first 5 ms block within 26 dB of the loudest, backed up to where it left the floor."""
    m = x.mean(1)
    blk = int(0.005 * FS)
    e = np.sqrt(np.convolve(m ** 2, np.ones(blk) / blk, "same"))
    first = int(np.argmax(e > e.max() * 0.05))
    floor = np.median(e[:max(first, blk)]) * 2 + 1e-9
    i = first
    while i > 0 and e[i] > floor and first - i < int(0.25 * FS):
        i -= blk // 2
    return max(0, i)


def thunder_real(b, t0, az, el, x, gain):
    """A recorded strike, placed in the room. The crack (up to just past the loudest clap) comes from where the bolt
    hit; the rumble that follows rolls from there over the ceiling towards the back, wide (the recording's own
    left-right difference goes to the sides and heights), and its weight goes to the LFE."""
    i = onset(x)
    x = x[max(0, i - int(0.03 * FS)):]
    x = x * env(len(x), 0.02, 0.4)[:, None]
    w4 = int(0.4 * FS)
    mom = np.sqrt(np.convolve(x[:int(3 * FS)].mean(1) ** 2, np.ones(w4) / w4, "valid")).max()   # loudest 0.4 s
    x = x / (mom + 1e-9) * 0.08 * gain
    mid, side = x.mean(1), (x[:, 0] - x[:, 1]) / 2
    t1 = t0 + 0.02 - 0.03                       # the sound leaves the floor 20 ms after the flash
    blk = int(0.005 * FS)
    e = np.sqrt(np.convolve(mid[:int(3 * FS)] ** 2, np.ones(blk) / blk, "same"))
    nc, xf = min(int(1.8 * FS), int(np.argmax(e)) + int(0.35 * FS)), int(0.2 * FS)   # the crack: up to just past the loudest clap
    fade_out = np.ones(nc); fade_out[-xf:] = np.linspace(1, 0, xf)
    crack = mid[:nc] * fade_out
    place(b, crack, t1, lambda t: T.polar(az, el, 3.0), 1.3, spread=12)
    body = mid.copy(); body[:nc - xf] = 0; body[nc - xf:nc] *= np.linspace(0, 1, xf)
    d = len(body) / FS
    target = 180 if az >= 0 else -180

    def path(t):
        k = min(1.0, max(0.0, (t - t1) / min(d, 8.0)))
        return T.polar(az + (target - az) * k * 0.7, el + (75 - el) * np.sin(np.pi * k) * 0.5, 3.0)

    place(b, body, t1, path, 1.0, spread=45)
    w = side * np.r_[np.zeros(nc - xf), np.linspace(0, 1, xf), np.ones(len(side) - nc)][:len(side)]
    lag = int(0.011 * FS)
    direct(b, w, t1, ["SL", "TFL"], 0.55)
    direct(b, -np.r_[np.zeros(lag), w[:-lag]], t1, ["SR", "TFR"], 0.55)
    lfe(b, filt(mid, "low", 120, 4), t1, 1.2)


def thunder(b, t0, az, el, k=None):
    import json, os
    here = os.path.dirname(os.path.abspath(__file__))
    spec = json.load(open(os.path.join(here, "thunder.json")))
    s = spec["strikes"][k] if k is not None and k < len(spec["strikes"]) else None
    path = os.path.join(here, "..", "..", spec["dir"], s["id"] + ".mp3") if s else ""
    if s and os.path.exists(path):
        print("storm: strike at %.1f s from recording %s (%s)" % (t0, s["id"], s["author"]))
        thunder_real(b, t0, az, el, load_recording(path), s["gain"])
    else:
        print("storm: strike at %.1f s SYNTHESISED (no recording at %s; run tools/fetch_thunder.py)" % (t0, path))
        thunder_synth(b, t0, az, el)


def s_storm():
    b = bus()
    for k, (t0, az, el) in enumerate(T.STRIKES):
        thunder(b, t0, az, el, k)
    # wind under it all: a bed, well under the thunder (it was 9 dB over the loudest clap and buried the strikes)
    d = T.DROP_HIT - 26.0
    for nm in ["FL", "FR", "SL", "SR", "TFL", "TFR"]:
        x = filt(pink(d), "bandpass", [120, 900], 2) * filt(np.abs(noise(d)), "low", 0.4, 1) * 3
        direct(b, x * env(len(x), 3.0, 0.01), 26.0, [nm], 0.015)
    return b


# ------------------------------------------------------------------ 42-50 s: one drop
def s_drop():
    b = bus()
    h = T.DROP_HIT
    f0 = T.DROP_FALL[0]
    d = h - f0
    rush = filt(pink(d), "bandpass", [250, 5000], 2) * np.linspace(0.2, 1.0, int(d * FS)) ** 2 * env(int(d * FS), 0.4, 0.05)
    place(b, rush, f0, lambda t_: T.polar(0, 75 - 70 * min(1.0, (t_ - f0) / d), 2.4), 0.5, spread=60, dist_gain=False)
    plink = motif()
    direct(b, plink, h, ["C"], 0.5)
    body = thump(90, 50, 2.4, 6, 1.4)
    direct(b, body, h, ["C"], 0.5)
    lfe(b, body, h, 1.0)
    send = np.zeros(N)
    i0 = int(h * FS)
    send[i0:i0 + len(plink)] += plink
    room(b, send, 5.5, 0.25, predelay=40, damp=4000)
    # small ripples ticking outward, a little later
    for k in range(6):
        ripple = bell(2600 + 400 * k, 0.4, 14)
        place(b, ripple, h + 0.35 + 0.28 * k, lambda _t, k=k: T.polar(-70 + 28 * k, 5, 2.4), 0.05)
    return b


# ------------------------------------------------------------------ 50-65 s: canyon
def shepard(d, f_lo=40.0, octaves=7, rate=0.11):
    """Endless rise: octave-spaced tones gliding up, faded in at the bottom and out at the top."""
    t = tt(d)
    x = np.zeros(len(t))
    for k in range(octaves):
        pos = (k + rate * t) % octaves
        f = f_lo * 2 ** pos
        amp = np.exp(-0.5 * ((pos - octaves / 2) / (octaves / 5)) ** 2)
        x += amp * np.sin(2 * np.pi * np.cumsum(f) / FS)
    return x / octaves


def s_gorge():
    """Down the river gorge: the river's roar all round, the walls' slap-back, rock buttresses and a chockstone
    rushing past (Doppler), an endless rise; at the end the walls part and it all opens into daylight."""
    b = bus()
    t0, t1 = T.CANYON_ENTRY, T.SCENES["gorge"][1]
    d = t1 - t0
    n = int(d * FS)
    # into the river: a thump and a rush
    lfe(b, thump(80, 50, 1.6, 5, 1.8), t0, 1.0)
    direct(b, filt(noise(1.2), "bandpass", [200, 6000], 2) * expdecay(int(1.2 * FS), 0.25), t0, ["C", "FL", "FR"], 0.4)
    # the river: a roar under us and a bright churn, decorrelated in every speaker; louder ahead
    for nm, g in [("FL", 1.0), ("FR", 1.0), ("C", 0.7), ("SL", 0.8), ("SR", 0.8), ("TFL", 0.45), ("TFR", 0.45)]:
        roar = filt(pink(d), "bandpass", [70, 1400], 2)
        churn = filt(pink(d), "bandpass", [1200, 9000], 2) * (0.6 + 0.4 * filt(np.abs(noise(d)), "low", 6, 1) / 0.8)
        direct(b, (roar + 0.35 * churn) * env(n, 0.3, 0.6), t0, [nm], 0.12 * g)
    lfe(b, filt(pink(d), "bandpass", [46, 58], 2) * env(n, 0.5, 0.6) * 3, t0, 0.5)
    rise = shepard(T.GORGE_EXIT[0] - t0 + 1.0) * env(int((T.GORGE_EXIT[0] - t0 + 1.0) * FS), 2.0, 1.0)
    for nm in ["FL", "FR", "C", "SL", "SR"]:
        direct(b, rise, t0, [nm], 0.16)
    # the passes: air shoved aside by rock, with Doppler; the chockstone overhead is deeper
    send = np.zeros(N)
    for i, (tp, side) in enumerate(T.PASSES):
        a = tp - 1.2
        dd = 2.0
        lo, hi = ([120, 2200] if side == "UP" else [300, 5000])
        whoosh = filt(noise(dd), "bandpass", [lo, hi], 2) * env(int(dd * FS), 0.4, 0.5)
        y, r = doppler(whoosh, a, lambda t: T.pass_pos(t, tp, side))
        y = y / (1 + (r / 3) ** 1.6)
        place(b, y, a, lambda t: T.pass_pos(t, tp, side), 1.6, dist_gain=False)
        i0 = int(tp * FS); send[i0:i0 + int(0.4 * FS)] += y[int(1.2 * FS):int(1.6 * FS)]
        if side == "UP":
            lfe(b, thump(70, 48, 0.8, 6, 3), tp, 0.6)
    room(b, send, 1.2, 0.35, predelay=60, damp=5000)          # slap-back off the walls
    # out into the light: the roar falls away, air and a chord open up
    o0, o1 = T.GORGE_EXIT
    sw = o1 - o0 + 0.6
    for nm in ["FL", "FR", "SL", "SR", "TFL", "TFR", "C"]:
        x = filt(pink(sw), "bandpass", [300, 9000], 2) * np.linspace(0, 1, int(sw * FS)) ** 2
        direct(b, x * env(len(x), 0.01, 0.5), o0, [nm], 0.12)
    pad(b, o0, sw + 0.4, [146.83, 220.0, 293.66, 369.99], ["FL", "FR", "SL", "SR", "TFL", "TFR"], 0.2, 1.2, 0.8, 4000, 0.5)
    fade = np.ones(N); i = int((t1 - 0.8) * FS); j = int((t1 + 0.4) * FS)
    fade[i:j] = np.linspace(1, 0, j - i); fade[j:] = 0
    return b * fade[:, None]


# ------------------------------------------------------------------ 65-77 s: valleys
def birdsong(rng_):
    """A short phrase of chirps: quick upward sweeps, synthesised (no recordings)."""
    out = []
    for _ in range(rng_.integers(2, 6)):
        d = rng_.uniform(0.04, 0.12)
        t = tt(d)
        f0 = rng_.uniform(2600, 4200)
        out.append(np.sin(2 * np.pi * np.cumsum(f0 * (1 + rng_.uniform(0.2, 0.6) * t / d)) / FS) * env(len(t), 0.005, 0.02))
        out.append(np.zeros(int(rng_.uniform(0.03, 0.09) * FS)))
    return np.concatenate(out)


def s_valleys():
    """Open country: wide wind, grass close by in the surrounds, the river far below, birds here and there,
    and a broad chord that opens out; at the end a rising rush of air carries us up to orbit."""
    b = bus()
    v0, v1 = T.VALLEYS
    d = v1 - v0 + 0.8
    n = int(d * FS)
    t0 = v0 - 0.4
    for nm, band, g in [("FL", [150, 2500], 1.0), ("FR", [150, 2500], 1.0), ("TFL", [400, 5000], 0.7), ("TFR", [400, 5000], 0.7),
                        ("SL", [1500, 9000], 0.9), ("SR", [1500, 9000], 0.9)]:
        gust = 0.55 + 0.45 * filt(np.abs(noise(d)), "low", 0.35, 1) / 0.6
        direct(b, filt(pink(d), "bandpass", band, 2) * gust * env(n, 0.8, 0.8), t0, [nm], 0.1 * g)
    direct(b, filt(pink(d), "bandpass", [80, 700], 2) * env(n, 1.0, 1.0), t0, ["C"], 0.05)     # the river, far off
    for _ in range(9):
        tb = rng.uniform(v0 + 0.5, v1 - 1.5)
        pos = T.polar(rng.uniform(-150, 150), rng.uniform(5, 45), 3.0)
        place(b, birdsong(rng), tb, lambda _t, pos=pos: pos, rng.uniform(0.03, 0.07))
    pad(b, v0, v1 - v0, [146.83, 220.0, 293.66, 369.99, 440.0], ["FL", "FR", "SL", "SR", "TFL", "TFR"], 0.18, 3.0, 1.0, 3500, 0.4)
    up = 2.2
    rush = filt(pink(up), "bandpass", [400, 8000], 2) * np.linspace(0, 1, int(up * FS)) ** 2
    for nm in ["SL", "SR", "TFL", "TFR"]:
        direct(b, rush * env(len(rush), 0.01, 0.3), v1 - up + 0.2, [nm], 0.12)
    return b


# ------------------------------------------------------------------ 79-86.2 s: orbit (real footage)
def s_orbit():
    b = bus()
    t0, t1 = T.ORBIT[0], T.FADE_OUT[1]
    pad(b, t0, t1 - t0, [73.42, 110.0, 146.83, 220.0, 277.18], ["TFL", "TFR", "SL", "SR", "FL", "FR"], 0.3, 2.5, 1.0, 1800)
    for k, f in enumerate([1174.66, 1479.98, 1760.0, 2217.46]):
        x = bell(f, 4.5, 0.6)
        place(b, x, T.SUN_CREST + 0.12 * k, lambda _t, k=k: T.polar(-12 + 8 * k, 18, 2.4), 0.12)
    fade = np.ones(N); i, j = int(T.FADE_OUT[0] * FS), int(T.FADE_OUT[1] * FS)
    fade[i:j] = np.linspace(1, 0, j - i) ** 2; fade[j:] = 0
    return b * fade[:, None]


# ------------------------------------------------------------------ 78-90 s: pressure wave
def braam(d, f=55.0):
    t = tt(d)
    x = sum(saw(f * m * (1 + det), t) for m in (1, 2) for det in (-0.006, -0.002, 0.003, 0.007))
    x = np.tanh(1.8 * x / 4)
    out = np.zeros_like(x)
    blocks = int(np.ceil(len(x) / 4800))
    for k in range(blocks):
        a, c = k * 4800, min(len(x), (k + 1) * 4800)
        fc = 250 + 3200 * np.exp(-(a / FS) * 0.9)
        out[a:c] = filt(x[max(0, a - 4800):c], "low", fc, 2)[-(c - a):]
    return out * env(len(x), 0.03, 1.5) * expdecay(len(x), 2.6)


def s_landing():
    """Home. Silence while it falls; it lands on the glass with the plink and a thump. Then four thumps alone, one
    for each ring, nothing else sounding. On the fifth beat the crown bursts: a wall of sound, droplets flying out
    past and over the listener, and the thumps carry on under it."""
    b = bus()
    h = T.HIT
    m = motif()
    direct(b, m, h, ["C"], 0.45)
    body = thump(90, 50, 1.6, 6, 2.2)
    lfe(b, body, h, 1.0)
    direct(b, body, h, ["C"], 0.4)
    send = np.zeros(N); i0 = int(h * FS); send[i0:i0 + len(m)] += m
    room(b, send, 1.0, 0.12, predelay=20, damp=4000)          # short: the room is quiet again before the first ring
    for t in T.RINGS:                                          # the solo thumps
        kick = thump(80, 48, 1.0, 7, 3.2)
        lfe(b, kick, t, 1.0)
        direct(b, kick, t, ["C"], 0.3)
    br = T.BURST
    x = braam(6.0)
    for nm in ["FL", "FR", "C", "SL", "SR", "TFL", "TFR"]:
        direct(b, x * rng.uniform(0.9, 1.1), br + rng.uniform(0, 0.004), [nm], 0.22)
    imp = filt(noise(1.2), "low", 2500, 2) * expdecay(int(1.2 * FS), 0.12)
    for nm in ["FL", "FR", "C", "TFL", "TFR"]:
        direct(b, imp, br, [nm], 0.5)
    lfe(b, np.sin(2 * np.pi * np.cumsum(48 + 30 * np.exp(-tt(2.5) * 1.6)) / FS) * env(int(2.5 * FS), 0.005, 0.6), br, 1.0)
    # droplets flying out past the listener, all round and overhead
    for k in range(160):
        t0 = br + rng.uniform(0.02, 2.0)
        g = plink(rng.uniform(1400, 4200), rng) if k % 2 else bell(rng.uniform(2400, 7000), 0.12, 30, ((1, 1.0), (2.7, 0.3)))
        az = rng.uniform(-50, 50)
        el = rng.uniform(-5, 60)
        place(b, g, t0, lambda t, az=az, el=el, t0=t0: T.polar(az + (180 if az > 0 else -180) * min(1, (t - t0) * 2.5), el, 2.4),
              rng.uniform(0.03, 0.08))
    send = np.zeros(N); i0 = int(br * FS); send[i0:i0 + len(imp)] += imp
    room(b, send, 4.0, 0.3, predelay=30, damp=3000)
    order = ["FL", "FR", "SR", "SL", "TFL", "TFR"]
    for k, t in enumerate(x for x in T.THUMPS if x >= br):
        kick = thump(95, 50, 0.6, 9, 4.5)
        lfe(b, kick, t, 0.9)
        direct(b, kick, t, ["C"], 0.35)
        direct(b, filt(noise(0.08), "bandpass", [600, 4000], 2) * expdecay(int(0.08 * FS), 0.015), t, [order[k % 6]], 0.35)
    pad(b, br, 8.0, [55.0, 82.41, 110.0], ["FL", "FR", "SL", "SR"], 0.25, 2.0, 2.0, 900)
    return b


# ------------------------------------------------------------------ 102-112 s: title
def s_title():
    """The title: the droplets are drawn in (a sub swell and a shimmer that closes from all round to the centre);
    the point is born with the drop's plink; a held breath; a chord opens outward with the line, under a three-note
    figure in the heights; WAVEFRONT lands on a deep thump and a wide chord (D major, every speaker); the tagline gets
    one high bell; it all draws back in with the line and goes out with the point."""
    b = bus()
    g0, pt = T.GATHER[0] - 0.6, T.POINT
    # gathering: a slow sub swell in the clean band, and air that closes in from wide to the centre
    d = pt - g0
    swell = np.sin(2 * np.pi * np.cumsum(np.linspace(50.0, 54.0, int(d * FS))) / FS) * np.linspace(0, 1, int(d * FS)) ** 2.2
    lfe(b, swell * env(len(swell), 0.3, 0.12), g0, 0.55)
    for k, (az, el) in enumerate([(-110, 10), (110, 10), (-45, 60), (45, 60), (-30, 5), (30, 5)]):
        wide = filt(pink(d), "bandpass", [3500, 9000], 2) * np.linspace(0.3, 1.0, int(d * FS)) * env(int(d * FS), 0.6, 0.15)
        place(b, wide, g0, lambda t_, az=az, el=el: T.polar(az * (1 - min(1.0, (t_ - g0) / d)) ** 1.5, el * (1 - min(1.0, (t_ - g0) / d)), 2.4),
              0.12, dist_gain=False)
    # the point: the drop's plink, from the centre of the screen
    place(b, motif(), pt, lambda _t: T.polar(0, 2, 2.4), 0.5, dist_gain=False)
    # the line: a chord that opens outward as it stretches (front first, then sides and heights)
    l0, l1 = T.LINE
    end = T.COLLAPSE[1]
    chord_lo = [73.42, 110.0, 146.83]
    chord_hi = [220.0, 293.66, 369.99, 440.0, 554.37]
    pad(b, l0, end - l0, chord_hi, ["C"], 0.06, 0.8, 0.5, 2600, 0.3)
    pad(b, l0 + 0.5, end - l0 - 0.5, chord_hi, ["FL", "FR"], 0.06, 1.0, 0.5, 2600, 0.3)
    pad(b, l1 - 0.3, end - l1 + 0.3, chord_hi + chord_lo, ["SL", "SR", "TFL", "TFR"], 0.05, 0.6, 0.5, 2200, 0.3)
    # three notes in the heights, climbing to the name: the plink's pitch first
    for tn, f, az, el in [(l0 + 0.3, 1760.0, -35, 55), (l0 + 0.75, 2217.46, 35, 55), (l1 - 0.2, 2637.02, 0, 70)]:
        place(b, bell(f, 2.5, 2.2), tn, lambda _t, az=az, el=el: T.polar(az, el, 2.4), 0.09, dist_gain=False)
    # the name: a deep thump (centre and LFE) and the full chord on every speaker
    h = T.NAME_HIT
    body = thump(88, 50, 2.6, 6, 1.3)
    direct(b, filt(body, "low", 220, 2), h, ["C"], 0.55)
    lfe(b, thump(80, 50, 2.2, 5, 1.2), h, 1.4)
    pad(b, h, end - h, chord_lo + chord_hi, ["FL", "FR", "C", "SL", "SR", "TFL", "TFR"], 0.09, 0.04, 0.6, 3200, 0.45)
    # the tagline: one soft, high bell from the right height
    place(b, bell(3520.0, 2.0, 2.6), T.TAG_IN[0] + 0.2, lambda _t: T.polar(30, 50, 2.4), 0.08, dist_gain=False)
    # drawing back in with the line, and out with the point
    c0, c1 = T.COLLAPSE
    n0, n1 = int(c0 * FS), int(c1 * FS)
    fade = np.ones(len(b)); fade[n0:n1] = np.linspace(1.0, 0.0, n1 - n0) ** 1.5; fade[n1:] = 0.0
    b *= fade[:, None]
    return b


def s_ticks():
    """The first and last sound: one small tick in each ceiling speaker, at a fixed level (peak -24 dBFS)."""
    b = bus()
    n = int(0.12 * FS)
    for t0, name, f in [(T.TICK_L, "TFL", 920), (T.TICK_R, "TFR", 980)]:
        tick = filt(noise(0.12), "bandpass", [1800, 5200], 2) * expdecay(n, 0.006) + 0.6 * np.sin(2 * np.pi * f * tt(0.12)) * expdecay(n, 0.03)
        direct(b, tick / np.max(np.abs(tick)) * 10 ** (-24 / 20), t0, [name])
    return b


# The room, from the rattle sweep (2026-11-28): a cabinet in the room buzzes at 60-67 Hz even at -21 dBFS in the LFE;
# the sub's cabinet buzzes at 30-38 Hz from -15 dBFS and up to 45 Hz from -9 dBFS. Clean at every level tried:
# 47-57 Hz and 71-99 Hz. So the low end is built there: a notch at 63.6 Hz on everything, and the LFE high-passed at 45 Hz.
RATTLE_HZ = 63.6
SUB_FLOOR_HZ = 45.0


def protect(x):
    b, a = signal.iirnotch(RATTLE_HZ, 2.5, FS)
    y = signal.filtfilt(b, a, x, axis=0)
    return y


# (function, window to measure, target short-term LUFS, LFE peak dBFS or None)
PLAN = [(s_open, (2.0, 5.6), -38.0, None), (s_echo, (5.0, 15.0), -29.0, None),
        (s_rain, (20.0, 33.0), -25.0, None),
        (s_storm, (27.0, 39.0), -16.0, -8.0), (s_drop, (41.0, 45.0), -24.0, -10.0), (s_gorge, (43.6, 58.6), -19.0, -8.0),
        (s_valleys, (58.6, 76.2), -26.0, None), (s_orbit, (76.6, 84.0), -30.0, None), (s_landing, (86.9, 99.0), -12.0, -6.0),
        (s_title, (101.6, 107.0), -20.0, -9.0),
        (s_ticks, None, None, None)]


def build():
    mix = np.zeros((N, 8))
    report = []
    for fn, win, target, lfe_peak in PLAN:
        a, c = win or (0, 0)
        b = fn()
        l = b[:, LFE].copy(); b[:, LFE] = 0
        g = 1.0 if target is None else 10 ** ((target - short_term_max(b, a, c)) / 20)
        b *= g
        if lfe_peak is not None and np.max(np.abs(l)) > 0:
            b[:, LFE] = filt(l, "high", 28, 4) * (10 ** (lfe_peak / 20) / np.max(np.abs(l)))
        mix += b
        report.append((fn.__name__, target, round(20 * np.log10(g), 1)))
    mix = protect(mix)
    mix[:, LFE] = filt(mix[:, LFE], "high", SUB_FLOOR_HZ, 4)
    mix[:, LFE] *= 10 ** (-6 / 20) / np.max(np.abs(mix[:, LFE]))      # the filters took some level: back to -6 dBFS peak
    # digital zero where the film says so
    for a, c in [(0.0, T.TICK_L - 0.01), T.SILENCE, (T.COLLAPSE[1], T.TICK_R - 0.01),
                 (T.TICK_R + 0.2, T.DUR)]:
        mix[int(a * FS):int(c * FS)] = 0
    tp = true_peak_db(mix)
    if tp > -3.0:
        mix *= 10 ** ((-3.0 - tp) / 20)
    return mix, report


if __name__ == "__main__":
    out = sys.argv[1]
    mix, report = build()
    for r in report:
        print("%-9s target %6s LUFS  gain %+6.1f dB" % (r[0], "fixed" if r[1] is None else "%.1f" % r[1], r[2]))
    for name, (a, c) in [("open", (2.0, 5.6)), ("echo", (5.0, 15.0)), ("rise", (16.0, 27.0)), ("storm", (27.0, 38.0)), ("fall", (38.0, 44.0)),
                         ("gorge", (43.6, 58.6)), ("sea", (58.6, 76.2)), ("space", (76.6, 84.0)), ("rings", (87.5, 90.9)),
                         ("burst", (91.0, 99.0)), ("title", (101.6, 107.7))]:
        print("%-7s short-term max %6.1f LUFS" % (name, short_term_max(mix, a, c)))
    print("true peak %.2f dBTP, LFE peak %.1f dBFS" % (true_peak_db(mix), 20 * np.log10(np.max(np.abs(mix[:, LFE])) + 1e-12)))
    write24(out, to_file_order(mix))
    print("wrote", out)
