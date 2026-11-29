"""A channel test for a 5.1.4 Dolby Digital Plus path (made for a soundbar such as the Samsung HW-Q930F).

Part 1, each channel in turn: a spoken callout in that channel alone, then pink noise in it.
Part 2, height check: pink noise alternates between a bed channel and the height channel above it, so you can
hear whether the height really comes from above. Part 3: "end of test".
The picture names the channel and lights it on a map of the room.

usage: python3 channel_test.py OUT.mkv
Writes 10 channels of 24-bit PCM in this order (give the same to make_eac3.sh):
    FL,FR,FC,LFE,SL,SR,TFL,TFR,TSL,TSR
Needs ffmpeg, espeak-ng with the mbrola us2 voice (or plain espeak-ng), numpy, scipy, soundfile, Pillow."""
import os
import subprocess
import sys
import tempfile

import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import butter, resample_poly, sosfilt

FS = 48000
ORDER = ["FL", "FR", "FC", "LFE", "SL", "SR", "TFL", "TFR", "TSL", "TSR"]
NAMES = {"FL": "front left", "FR": "front right", "FC": "centre", "LFE": "subwoofer", "SL": "surround left",
         "SR": "surround right", "TFL": "top front left", "TFR": "top front right", "TSL": "top rear left",
         "TSR": "top rear right"}
# where each one sits on the map (x right, y forward; heights drawn as rings)
POS = {"FL": (-0.5, 0.85), "FC": (0, 0.95), "FR": (0.5, 0.85), "SL": (-0.9, -0.5), "SR": (0.9, -0.5),
       "LFE": (0.25, 0.95), "TFL": (-0.35, 0.45), "TFR": (0.35, 0.45), "TSL": (-0.35, -0.3), "TSR": (0.35, -0.3)}
NOISE_DB = -20.0          # pink noise, RMS dBFS, as in the usual calibration practice
VOICE_DB = -14.0          # callout peak, dBFS


def speak(text, tmp):
    path = os.path.join(tmp, "v.wav")
    for voice in ("mb-us2", "en-us"):
        r = subprocess.run(["espeak-ng", "-v", voice, "-s", "145", "-w", path, text], capture_output=True)
        if r.returncode == 0 and os.path.getsize(path) > 1000:
            break
    x, fs = sf.read(path, dtype="float64")
    x = resample_poly(x, FS, fs) if fs != FS else x
    return x / (np.abs(x).max() + 1e-9) * 10 ** (VOICE_DB / 20)


def pink(n, rng, band):
    w = rng.standard_normal(n + FS)
    f = np.fft.rfftfreq(len(w), 1 / FS)
    spec = np.fft.rfft(w) / np.sqrt(np.maximum(f, 1.0))
    x = np.fft.irfft(spec, len(w))[FS:]
    x = sosfilt(butter(4, band, "bandpass", fs=FS, output="sos"), x)
    x /= np.sqrt(np.mean(x ** 2))
    ramp = int(0.02 * FS)
    x[:ramp] *= np.linspace(0, 1, ramp); x[-ramp:] *= np.linspace(1, 0, ramp)
    return x * 10 ** (NOISE_DB / 20)


def main(out):
    rng = np.random.default_rng(1)
    tmp = tempfile.mkdtemp()
    track, labels = [], []          # pieces: (channel -> samples); labels: (start s, end s, title, active channels)
    t = [0.0]

    def add(chans, title, length_s=None, voice=None, noise=None, band=(80, 20000)):
        n = int((length_s or 0) * FS)
        parts = {}
        if voice is not None:
            n = max(n, len(voice))
            for c in chans:
                parts[c] = np.pad(voice, (0, n - len(voice)))
        if noise is not None:
            n = int(noise * FS)
            for c in chans:
                parts[c] = pink(n, rng, band)
        block = np.zeros((n, len(ORDER)))
        for c, x in parts.items():
            block[:len(x), ORDER.index(c)] = x
        track.append(block)
        labels.append((t[0], t[0] + n / FS, title, chans))
        t[0] += n / FS

    def gap(s, title="", chans=()):
        add(list(chans), title, length_s=s)

    print("channel test: part 1, each channel", flush=True)
    gap(1.0, "5.1.4 channel test")
    add(["FC"], "5.1.4 channel test", voice=speak("Five one four channel test.", tmp))
    gap(1.0, "5.1.4 channel test")
    for c in ["FL", "FC", "FR", "SR", "SL", "TFL", "TFR", "TSR", "TSL", "LFE"]:
        title = NAMES[c].upper()
        print("  %-4s %s" % (c, NAMES[c]), flush=True)
        if c == "LFE":   # the callout comes from the centre; the sub gets band-limited noise
            add(["FC"], title, voice=speak("Subwoofer.", tmp))
            gap(0.4, title, [c])
            add([c], title, noise=3.0, band=(30, 120))
        else:
            add([c], title, voice=speak(NAMES[c].capitalize() + ".", tmp))
            gap(0.4, title, [c])
            add([c], title, noise=2.5)
        gap(0.8, title, [c])
    print("channel test: part 2, height check (bed, then the height above it, three times)", flush=True)
    add(["FC"], "HEIGHT CHECK", voice=speak("Height check. Each pair: ear level, then above.", tmp))
    gap(0.8, "HEIGHT CHECK")
    for bed, top in [("FL", "TFL"), ("FR", "TFR"), ("SL", "TSL"), ("SR", "TSR")]:
        title = "%s  /  %s" % (NAMES[bed].upper(), NAMES[top].upper())
        print("  %s / %s" % (bed, top), flush=True)
        add([bed], title, voice=speak(NAMES[bed].capitalize() + ", then above.", tmp))
        gap(0.4, title)
        for _ in range(3):
            add([bed], title, noise=0.7); gap(0.15, title)
            add([top], title, noise=0.7); gap(0.15, title)
        gap(0.8, title)
    add(["FC"], "END OF TEST", voice=speak("End of test.", tmp))
    gap(1.5, "END OF TEST")
    audio = np.vstack(track)
    print("channel test: %.1f s of audio, peak %.1f dBFS" % (len(audio) / FS, 20 * np.log10(np.abs(audio).max())), flush=True)
    wav = os.path.join(tmp, "a.wav")
    sf.write(wav, audio, FS, subtype="PCM_24")

    print("channel test: drawing the picture", flush=True)
    W, H = 1920, 1080
    try:
        big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 84)
        small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 30)
    except OSError:
        big = small = ImageFont.load_default()
    lst = []
    for k, (a, b, title, chans) in enumerate(labels):
        im = Image.new("RGB", (W, H), (0, 0, 0)); d = ImageDraw.Draw(im)
        d.text((W // 2, 150), title, font=big, fill=(235, 235, 235), anchor="mm")
        cx, cy, r = W // 2, 640, 330
        d.rectangle([cx - r, cy - r, cx + r, cy + r], outline=(70, 70, 70), width=3)
        d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=(90, 90, 90))          # the seat
        for c, (x, y) in POS.items():
            px, py = cx + x * r * 0.95, cy - y * r * 0.95
            on = c in chans
            col = (255, 190, 60) if on else (110, 110, 110)
            if c.startswith("T"):
                d.ellipse([px - 30, py - 30, px + 30, py + 30], outline=col, width=6 if on else 3)
            else:
                d.rectangle([px - 26, py - 26, px + 26, py + 26], fill=col if on else None, outline=col, width=3)
            d.text((px, py + 52), c, font=small, fill=col, anchor="mm")
        d.text((W // 2, H - 60), "squares: ear level   rings: heights   order FL FR FC LFE SL SR TFL TFR TSL TSR",
               font=small, fill=(90, 90, 90), anchor="mm")
        p = os.path.join(tmp, "f%03d.png" % k); im.save(p)
        lst.append("file '%s'\nduration %.4f\n" % (p, b - a))
    lst.append("file '%s'\n" % os.path.join(tmp, "f%03d.png" % (len(labels) - 1)))
    open(os.path.join(tmp, "list.txt"), "w").write("".join(lst))
    print("channel test: encoding %s" % out, flush=True)
    subprocess.run(["ffmpeg", "-v", "error", "-stats", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(tmp, "list.txt"),
                    "-i", wav, "-map", "0:v", "-map", "1:a", "-vf", "fps=24,format=yuv420p", "-c:v", "libx264", "-crf", "18",
                    "-tune", "stillimage", "-c:a", "pcm_s24le", "-shortest",
                    "-metadata:s:a:0", "title=10 ch: " + ",".join(ORDER), out], check=True)
    print("channel test: done", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
