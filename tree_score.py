"""Original 3/4 miniature for the WebGL tree. Render stereo at 48 kHz and mux."""
from importlib.metadata import distribution
from pathlib import Path
import struct
import subprocess

import numpy as np
from scipy import signal
from scipy.io import wavfile

RATE = 48000
DURATION = 18
BEAT = (9.55 - 2.22) / 12
START = 2.22 - 3 * BEAT
ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "render"
BANK = ROOT / "TimGM6mb.sf2"
if not BANK.is_file():
    BANK = distribution("pretty_midi").locate_file("pretty_midi/TimGM6mb.sf2")
rng = np.random.default_rng(1225)
mix = np.zeros((RATE * DURATION, 2))
tau = 2 * np.pi


def clock(length):
    return np.arange(round(length * RATE)) / RATE


def note_hz(key):
    return 440 * 2 ** ((key - 69) / 12)


def put(start, wave, level, pan=0):
    offset = round(start * RATE)
    count = min(len(wave), len(mix) - offset)
    if count <= 0:
        return
    angle = (1 + pan) * np.pi / 4
    mix[offset:offset + count] += level * wave[:count, None] * [np.cos(angle), np.sin(angle)]


def string_section():
    # Read the sustained string section, including each sample's original loop and fine tuning.
    bank = BANK.read_bytes()
    offset = bank.rindex(b"shdr") + 8
    length = struct.unpack_from("<I", bank, offset - 4)[0]
    headers = struct.iter_unpack("<20sIIIIIBbHH", bank[offset:offset + length])
    samples = np.frombuffer(bank, dtype="<i2", offset=bank.index(b"smpl") + 8)
    result = {}
    for name, start, end, left, right, rate, root, cents, _, _ in headers:
        if name.startswith(b"ensstrings"):
            pcm = samples[start:end].astype(float)
            pcm -= pcm.mean()
            result[root] = (pcm / pcm.std(), left - start, right - start, rate, cents)
    return result


strings = string_section()


def bow(start, key, duration, level, pan):
    root = min(strings, key=lambda n: abs(key - n))
    pcm, left, right, rate, cents = strings[root]
    t = clock(duration + .57)
    pos = t * rate * 2 ** ((key - root + cents / 100) / 12)
    pos = np.where(pos >= right, left + (pos - left) % (right - left), pos)
    wave = np.interp(pos, np.arange(len(pcm)), pcm)
    attack = np.minimum(1, t / .27)
    release = np.clip((duration + .57 - t) / .57, 0, 1)
    swell = .76 + .24 * np.sin(np.pi * np.minimum(1, t / duration))
    put(start, wave * attack * release**2 * swell, level, pan)


def chime(start, key, level, pan=0, soft=False):
    t = clock(2.9)
    phase = tau * note_hz(key) * t
    partials = [(1, 1, 1.04), (2.002, .35, .48), (3.004, .13, .23), (4.01, .06, .16)]
    if not soft:
        partials += [(2.756, .17, .24), (5.41, .065, .14), (1.002, .43, .82)]
    wave = sum(gain * np.sin(phase * ratio) * np.exp(-t / decay)
               for ratio, gain, decay in partials)
    env = (1 - np.exp(-t / .003)) * np.minimum(1, (2.9 - t) / .28)
    put(start, wave * env, level, pan)


def air(start, length, level, low, high, pan, rise):
    t = clock(length)
    noise = rng.normal(size=len(t))
    band = signal.butter(3, [low, high], "bandpass", fs=RATE, output="sos")
    wave = signal.sosfilt(band, noise)
    peak = length * rise
    env = np.where(t < peak, (t / peak)**2, np.exp(-5 * (t - peak) / (length - peak)))
    put(start, wave / wave.std() * env, level, pan)


def impact(start, key, level):
    t = clock(1.8)
    phase = tau * (note_hz(key) * t + 3.6 * (1 - np.exp(-t * 18)))
    put(start, np.sin(phase) * np.exp(-t * 3.6) * (1 - np.exp(-t * 260)), level)
    for pan in [-.56, .56]:
        air(start, 1.72, level * .082, 2650, 11200, pan, .035)
        air(start, 1.24, level * .18, 70, 280, pan, .024)


def jingle(start, level, pan):
    t = clock(.28)
    wave = np.zeros_like(t)
    for center in [2900, 3750, 4680, 5520, 7350, 9100]:
        for _ in range(4):
            freq = center * rng.uniform(.94, 1.06)
            age = np.maximum(0, t - rng.uniform(0, .028))
            wave += np.sin(tau * freq * age) * np.exp(-age * rng.uniform(16, 35))
    put(start, wave * .18, level, pan)


# Bass note, string voicing, harp pattern and top line. Each measure is
# three beats long, with the two starlight impacts four measures apart.
bars = [
    (33, [52, 57, 62, 64], [57, 64, 69, 74, 76, 81], [(0, 76), (1, 81), (2, 85)]),
    (38, [50, 57, 62, 66], [50, 57, 62, 66, 69, 76], [(0, 86), (1.5, 81), (2, 78)]),
    (35, [54, 59, 62, 69], [47, 54, 59, 62, 66, 69], [(0, 83), (1, 81), (2, 78)]),
    (31, [50, 55, 59, 66], [43, 50, 55, 59, 62, 69], [(0, 79), (1.5, 78), (2, 76)]),
    (33, [52, 57, 62, 64], [45, 52, 57, 62, 64, 73], [(0, 76), (1, 81), (2, 85), (2.5, 88)]),
    (38, [50, 57, 62, 66, 69], [50, 57, 62, 66, 69, 76], [(0, 90), (1.5, 88), (2, 86)]),
    (31, [50, 55, 59, 66, 71], [43, 50, 55, 59, 62, 66], [(0, 83), (1, 86), (2, 81)]),
    (33, [52, 57, 61, 67], [45, 52, 57, 61, 64, 67], [(0, 79), (1, 76), (2, 85)]),
    (38, [50, 57, 62, 66, 69], [50, 57, 62, 66, 69, 74], [(0, 86)]),
]


def compose():
    for bar, (bass, notes, arp, melody) in enumerate(bars):
        start = START + bar * 3 * BEAT
        dynamic = [.55, .82, .74, .82, .9, 1.08, .94, .98, .93][bar]
        length = 3 * BEAT if bar < 8 else 2.38
        for i, key in enumerate(notes):
            bow(start - .11 + rng.uniform(-.02, .02), key, length, .055 * dynamic,
                [-.28, .25, -.52, .45, .12][i])
        t = clock(length + .26)
        phase = tau * note_hz(bass) * t
        env = (1 - np.exp(-t * 20)) * np.exp(-t * .58) * np.minimum(1, (length + .26 - t) / .38)
        put(start, (.83 * np.sin(phase) + .24 * np.sin(2 * phase)) * env, .22 * dynamic)
        for i, key in enumerate(arp):
            onset = start + i * (.068 if bar == 8 else BEAT / 2)
            chime(onset, key, .104 * dynamic * (1 - i * .065), -.46 + i * .14, True)
        for beat, key in melody:
            onset = start + beat * BEAT
            strength = (.18 if beat == 0 else .135) * dynamic
            chime(onset, key, strength, .14)
            chime(onset + .009, key - 12, strength * .75, -.13, True)
        if 1 <= bar < 8:
            for beat in range(3):
                jingle(start + beat * BEAT, .047 if beat == 0 else .03, .42)
                jingle(start + (beat + .5) * BEAT, .018, -.46)

    # Glissandi follow the three comet tails and the rising crown.
    for onset, keys, gap in [(.04, [74, 76, 81, 86, 88, 93], .091),
                             (1.62, [93, 88, 85, 81, 76, 73], .093),
                             (8.83, [69, 73, 76, 81, 85, 88, 93], .096),
                             (15.44, [78, 81, 86, 90, 93, 98], .12)]:
        for i, key in enumerate(keys):
            chime(onset + gap * i, key, .053 - .003 * i, -.67 + i * .22)
    for onset, level in [(2.22, .41), (9.55, .49), (15.0475, .25)]:
        air(onset - .92, 1.5, .049, 350, 5200, -.28, .595)
        air(onset - .77, 1.45, .032, 1400, 8400, .48, .53)
        impact(onset, 38, level)
    for i, moment in enumerate([10.75,11.45,12.55,13.35,14.55,15.25,16.15,16.55]):
        side = -.65 if i % 2 == 0 else .65
        air(moment, .55, .023, 150, 900, side, .08)
        jingle(moment + .044, .038, side)


def master():
    # Stereo hall, early reflections, gentle bus compression and a clean tail.
    t = clock(2.55)
    dry = mix.mean(axis=1)
    for channel in range(2):
        ir = rng.normal(size=len(t)) * np.exp(-t * 2.95) * np.clip((t - .019) * 45, 0, 1)
        ir = signal.sosfilt(signal.butter(2, 6600, fs=RATE, output="sos"), ir)
        ir *= .27 / np.linalg.norm(ir)
        for delay, gain in [(.037, .12), (.061, .09), (.106, .074)]:
            ir[round((delay + channel * .009) * RATE)] += gain
        mix[:, channel] += signal.fftconvolve(dry, ir)[:len(mix)]
    audio = signal.sosfilt(signal.butter(2, 35, "highpass", fs=RATE, output="sos"), mix, axis=0)
    audio = .82 * np.tanh(audio * 1.38)
    time = clock(DURATION)
    audio *= np.sin(np.minimum(1, (DURATION - time) / .96) * np.pi / 2)[:, None]**2
    return audio


if __name__ == "__main__":
    OUTPUT.mkdir(exist_ok=True)
    compose()
    music = OUTPUT / "Starlit-Waltz.wav"
    wavfile.write(music, RATE, np.round(master() * 32767).astype(np.int16))
    print("Wrote", music.name)
    web_music = ROOT / "site" / "waltz.m4a"
    encoded = web_music.with_suffix(".partial.m4a")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(music),
                    "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", str(encoded)],
                   check=True)
    encoded.replace(web_music)
    video = OUTPUT / "tree-4k60.mp4"
    if video.exists():
        final = OUTPUT / "Christmas-Tree-4K60.mp4"
        temporary = final.with_suffix(".partial.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-i", str(web_music),
                        "-map", "0:v:0", "-map", "1:a:0", "-c", "copy",
                        "-movflags", "+faststart", str(temporary)], check=True)
        temporary.replace(final)
        print("Wrote", final.name)
