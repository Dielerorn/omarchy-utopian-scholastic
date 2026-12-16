#!/usr/bin/env python3
"""Synthesise the Utopian Scholastic system sound theme for Omarchy.

Every cue is synthesized from scratch in pure NumPy + ffmpeg (48 kHz stereo
Ogg Vorbis, PipeWire's native rate, deterministic PRNG seeded per cue).

Sonic palette: 1990s Encarta, Dorling Kindersley Eyewitness Books CD-ROMs,
sunlit museum rotundas, botanical conservatories, and planetariums —
concert harp (Karplus-Strong), rosewood marimba, aluminum vibraphone,
crystalline D-50 celesta/fantasia bells, airy pan-flute, Lydian atrium pads,
archival parchment page sweeps, and a crisp 35mm museum shutter.

Usage:
    python3 tools/forge-sounds.py [output-dir] [event ...]
"""

import math
import pathlib
import subprocess
import sys
import zlib

import numpy as np

SR = 48000
ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_OUT = ROOT / "sounds" / "utopian-scholastic"

THEME_NAME = "Utopian Scholastic"
THEME_COMMENT = (
    "1990s encyclopedia & museum chimes: concert harp, rosewood marimba, "
    "vibraphone, celesta bells, and warm Lydian planetarium pads"
)

RECIPES = {}
rng = np.random.default_rng(0)

NOTE_OFFSETS = {"C": -9, "D": -7, "E": -5, "F": -4, "G": -2, "A": 0, "B": 2}


# -------------------------------------------------------------------- basics

def hz(name):
    """'A4' -> 440.0; supports sharps (#) and flats (b)."""
    letter, rest = name[0], name[1:]
    shift = 0
    while rest and rest[0] in "#b":
        shift += 1 if rest[0] == "#" else -1
        rest = rest[1:]
    semitones = NOTE_OFFSETS[letter] + shift + (int(rest) - 4) * 12
    return 440.0 * 2.0 ** (semitones / 12.0)


def timeline(seconds):
    return np.arange(int(round(seconds * SR))) / SR


def fade_in(t, seconds):
    if seconds <= 0:
        return np.ones_like(t)
    x = np.clip(t / seconds, 0.0, 1.0)
    return 0.5 - 0.5 * np.cos(np.pi * x)


def fft_filter(x, lo=None, hi=None, order=2):
    """Zero-phase Butterworth-shaped frequency-domain filter."""
    n = x.shape[-1]
    if n < 2:
        return x
    size = 1 << max(1, (n - 1).bit_length())
    spectrum = np.fft.rfft(x, size, axis=-1)
    f = np.fft.rfftfreq(size, 1.0 / SR)
    gain = np.ones_like(f)
    if lo:
        with np.errstate(divide="ignore"):
            gain *= 1.0 / np.sqrt(1.0 + (lo / np.maximum(f, 1e-6)) ** (2 * order))
    if hi:
        gain *= 1.0 / np.sqrt(1.0 + (f / hi) ** (2 * order))
    return np.fft.irfft(spectrum * gain, size, axis=-1)[..., :n]


def noise(n):
    return rng.standard_normal(n)


def partials(f, spec, seconds, onset=0.0015):
    t = timeline(seconds)
    y = np.zeros_like(t)
    for ratio, amp, tau in spec:
        fr = f * ratio
        if fr < SR * 0.45:
            y += amp * np.sin(2.0 * np.pi * fr * t) * np.exp(-t / tau)
    return y * fade_in(t, onset)


# --------------------------------------------------------------- instruments

def harp(f, seconds=1.6, bright=0.68, decay=0.9965):
    """Concert harp string: Karplus-Strong waveguide + warm spruce soundboard bloom."""
    n = int(round(seconds * SR))
    period = max(8, int(round(SR / f)))
    # Soft fingertip pluck excitation (warm low-passed noise burst)
    excite = fft_filter(noise(period), lo=max(80.0, f * 0.5), hi=min(14000.0, f * (5.0 + 8.0 * bright)))
    excite /= (np.abs(excite).max() + 1e-9)
    # Vectorized-ish ring buffer Karplus-Strong with fractional pitch correction
    buf = np.zeros(n + period, dtype=np.float64)
    buf[:period] = excite
    damp = 0.50 + 0.16 * (1.0 - bright)
    # Tight Python loop is ~15ms per note at 48kHz; keep decay musical and smooth
    # Use block recurrence per period for 100x NumPy speedup!
    cur = excite.copy()
    pos = period
    # Slight low-pass kernel across one period at a time:
    # y[k] = decay * ((1-a)*x[k] + a*x[k-1])
    a = 0.34 + 0.24 * (1.0 - bright)
    while pos < n:
        nxt = np.empty_like(cur)
        nxt[0] = decay * ((1.0 - a) * cur[0] + a * cur[-1])
        nxt[1:] = decay * ((1.0 - a) * cur[1:] + a * cur[:-1])
        take = min(period, n - pos)
        buf[pos:pos + take] = nxt[:take]
        cur = nxt
        pos += period
    y = buf[:n]
    # Layer a gentle pure-harmonic fundamental & octave for pristine concert intonation
    t = timeline(seconds)
    tau = 0.72 * (440.0 / f) ** 0.45
    body = (
        0.55 * np.sin(2.0 * np.pi * f * t) * np.exp(-t / tau)
        + 0.22 * np.sin(2.0 * np.pi * 2.0 * f * t) * np.exp(-t / (tau * 0.55))
        + 0.08 * np.sin(2.0 * np.pi * 3.0 * f * t) * np.exp(-t / (tau * 0.32))
    )
    out = (0.62 * y + 0.48 * body) * fade_in(t, 0.0025)
    return fft_filter(out, lo=110.0, hi=12000.0)


def marimba(f, seconds=0.9, hard=0.42, tau=None):
    """Warm rosewood concert marimba bar with woody mallet transient."""
    tau = tau or 0.38 * (440.0 / f) ** 0.55
    y = partials(
        f,
        [
            (1.0, 1.00, tau),
            (3.99, 0.28 * hard, tau * 0.22),
            (9.92, 0.08 * hard, tau * 0.07),
        ],
        seconds,
        onset=0.0014,
    )
    n = min(len(y), int(0.0055 * SR))
    hit = fft_filter(noise(n), lo=f * 1.8, hi=min(f * 7.5, 11000.0))
    y[:n] += hit / (np.abs(hit).max() + 1e-9) * np.exp(-np.arange(n) / (0.0011 * SR)) * 0.18 * hard
    return y


def vibraphone(f, seconds=1.4, tau=None, trem_hz=4.8, trem_depth=0.14):
    """Mellow museum-hall aluminum vibraphone with gentle motor shimmer."""
    tau = tau or 0.78 * (440.0 / f) ** 0.42
    t = timeline(seconds)
    y = partials(
        f,
        [
            (1.0, 1.00, tau),
            (1.0008, 0.14, tau * 0.85),
            (4.00, 0.18, tau * 0.28),
            (10.02, 0.04, tau * 0.09),
        ],
        seconds,
        onset=0.002,
    )
    trem = 1.0 - trem_depth * 0.5 * (1.0 - np.cos(2.0 * np.pi * trem_hz * t))
    return y * trem


def celesta(f, seconds=1.3, tau=0.55, sparkle=0.55):
    """Crystalline celesta / Encarta glass bell with silky felt-hammer onset."""
    t = timeline(seconds)
    y = partials(
        f,
        [
            (1.0, 1.00, tau),
            (1.0014, 0.16, tau * 0.85),
            (2.00, 0.22 * sparkle, tau * 0.45),
            (2.756, 0.24 * sparkle, tau * 0.28),
            (5.404, 0.10 * sparkle, tau * 0.13),
            (8.93, 0.03 * sparkle, tau * 0.06),
        ],
        seconds,
        onset=0.001,
    )
    # Soft felt hammer tap
    n = min(len(y), int(0.004 * SR))
    tap = fft_filter(noise(n), lo=2200.0, hi=9500.0)
    y[:n] += tap / (np.abs(tap).max() + 1e-9) * np.exp(-np.arange(n) / (0.0009 * SR)) * 0.08 * sparkle
    return y


def fantasia_bell(f, seconds=1.5, tau=0.72):
    """1990s Roland D-50 'Fantasia' aesthetic: glassy FM bell + airy breath halo."""
    t = timeline(seconds)
    # Crystalline Chowning-style bell attack
    mod = 2.6 * np.exp(-t / (tau * 0.26)) * np.sin(2.0 * np.pi * f * 2.0 * t)
    bell = np.sin(2.0 * np.pi * f * t + mod) * np.exp(-t / tau) * fade_in(t, 0.0012)
    # Subtle detuned glass octave overtone
    shimmer = 0.28 * np.sin(2.0 * np.pi * f * 2.0015 * t) * np.exp(-t / (tau * 0.65)) * fade_in(t, 0.003)
    # Warm airy pad tail swelling gently behind the chime
    halo_env = fade_in(t, 0.08) * np.exp(-t / (tau * 1.35))
    halo = (
        0.22 * np.sin(2.0 * np.pi * f * 0.5 * t)
        + 0.15 * np.sin(2.0 * np.pi * f * 0.5012 * t + 0.6)
        + 0.12 * np.sin(2.0 * np.pi * f * 1.5 * t + 1.2)
    ) * halo_env
    return bell * 0.72 + shimmer + halo


def pan_flute(f, hold=0.55, release=0.45, onset=0.06, breath=0.22):
    """Warm 1990s world-music / National Geographic breathy pan-flute."""
    seconds = hold + release
    t = timeline(seconds)
    # Subtle vibrato blooming after attack
    vib_env = fade_in(np.maximum(t - 0.12, 0.0), 0.18)
    vib = 1.0 + 0.0038 * vib_env * np.sin(2.0 * np.pi * 5.3 * t)
    phase = 2.0 * np.pi * np.cumsum(f * vib) / SR
    tone = (
        1.00 * np.sin(phase)
        + 0.16 * np.sin(2.0 * phase)
        + 0.11 * np.sin(3.0 * phase)
        + 0.04 * np.sin(5.0 * phase)
    )
    # Initial lip chiff + continuous airy breath band around f..3f
    chiff_n = min(len(t), int(0.065 * SR))
    chiff = fft_filter(noise(chiff_n), lo=max(600.0, f * 1.2), hi=min(9000.0, f * 5.0))
    chiff /= (np.abs(chiff).max() + 1e-9)
    air = fft_filter(noise(len(t)), lo=max(400.0, f * 0.9), hi=min(7500.0, f * 3.8))
    air /= (np.abs(air).max() + 1e-9)

    tail = np.clip((t - hold) / release, 0.0, 1.0)
    env = fade_in(t, onset) * (0.5 + 0.5 * np.cos(np.pi * tail))
    y = (tone * 0.78 + air * breath * 0.34) * env
    y[:chiff_n] += chiff * breath * 0.38 * np.sin(np.pi * np.arange(chiff_n) / chiff_n)
    return fft_filter(y, lo=160.0, hi=8500.0)


def atrium_pad(notes, hold=1.2, onset=0.45, release=1.2, bright=0.58, opening=True):
    """Lush sunlit museum / planetarium Lydian chord pad with stereo chorusing."""
    t = timeline(hold + release)
    y = np.zeros_like(t)
    for name in notes:
        f = hz(name)
        for cents in (-7.0, 0.0, 7.0):
            fc = f * 2.0 ** (cents / 1200.0)
            ph = rng.uniform(0.0, 2.0 * np.pi)
            for k in range(1, 7):
                if fc * k < 11000.0:
                    y += np.sin(2.0 * np.pi * fc * k * t + ph * k) / (k ** 1.65)
    cutoff = 650.0 + 2800.0 * bright
    if opening:
        dark = fft_filter(y, hi=cutoff * 0.35)
        light = fft_filter(y, hi=cutoff)
        mix = np.clip(t / max(0.05, onset * 1.7), 0.0, 1.0)
        y = dark * (1.0 - mix) + light * mix
    else:
        y = fft_filter(y, hi=cutoff)
    tail = np.clip((t - hold) / release, 0.0, 1.0)
    env = fade_in(t, onset) * (0.5 + 0.5 * np.cos(np.pi * tail))
    return y * env / (len(notes) * 3.0)


def brass_chime(f, seconds=1.1, tau=0.55):
    """Warm museum astrolabe / brass bell for vault & alert accents."""
    t = timeline(seconds)
    mod = 3.2 * np.exp(-t / (tau * 0.30)) * np.sin(2.0 * np.pi * f * 1.414 * t)
    y = np.sin(2.0 * np.pi * f * t + mod) * np.exp(-t / tau) * fade_in(t, 0.0012)
    warm = 0.45 * np.sin(2.0 * np.pi * f * 0.5 * t) * np.exp(-t / (tau * 0.85)) * fade_in(t, 0.002)
    return fft_filter(y * 0.72 + warm, hi=9500.0)


def harmonic_sweep(f0, f1, glide=0.14, seconds=0.42, tau=0.14):
    """Silky rising/falling harmonic tone for power & docking cues."""
    t = timeline(seconds)
    freq = f0 * (f1 / f0) ** np.clip(t / glide, 0.0, 1.0)
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    y = np.sin(phase) + 0.28 * np.sin(2.0 * phase) + 0.08 * np.sin(3.0 * phase)
    return y * fade_in(t, 0.005) * np.exp(-np.maximum(t - glide, 0.0) / tau)


def page_turn(seconds=0.58):
    """Crisp archival encyclopedia page sweep & gentle folio close for trash-empty."""
    n = int(round(seconds * SR))
    t = np.arange(n) / SR
    # Silky rising-then-settling parchment whoosh
    env = (np.sin(np.pi * np.clip(t / (seconds * 0.78), 0.0, 1.0)) ** 1.3)
    body = fft_filter(noise(n), lo=600.0, hi=4800.0) * 0.22 * env
    sheen = fft_filter(noise(n), lo=3200.0, hi=10500.0) * 0.14 * (env ** 1.8)
    y = body + sheen
    # Delicate archival paper fibers (subtle micro-crackles, refined not harsh)
    for _ in range(42):
        at = rng.uniform(0.04, seconds * 0.74)
        length = int(rng.uniform(0.0012, 0.0045) * SR)
        fc = math.exp(rng.uniform(math.log(1800.0), math.log(6500.0)))
        burst = fft_filter(noise(length), lo=fc / 1.5, hi=fc * 1.5)
        burst *= np.exp(-np.arange(length) / (length * 0.35)) * rng.uniform(0.15, 0.45)
        s = int(at * SR)
        e = min(n, s + length)
        y[s:e] += burst[: e - s]
    # Gentle soft folio settle thump near the end
    thump_at = int(seconds * 0.72 * SR)
    thump_len = min(n - thump_at, int(0.09 * SR))
    if thump_len > 10:
        kt = np.arange(thump_len) / SR
        thump = (
            np.sin(2.0 * np.pi * 135.0 * kt * np.exp(-kt * 4.5)) * np.exp(-kt / 0.022) * 0.48
            + fft_filter(noise(thump_len), lo=180.0, hi=900.0) * np.exp(-kt / 0.012) * 0.18
        )
        y[thump_at:thump_at + thump_len] += thump * fade_in(kt, 0.002)
    return y


def slr_shutter():
    """Crisp vintage 35mm museum camera shutter + whisper optical prism glint."""
    def blade(pitch, scale):
        n = int(0.032 * SR)
        k = np.arange(n) / SR
        snap = fft_filter(noise(n), lo=2400.0, hi=9500.0) * np.exp(-k / 0.0009)
        mech = sum(
            a * np.sin(2.0 * np.pi * pitch * r * k) * np.exp(-k / d)
            for r, a, d in ((1.0, 1.0, 0.0055), (1.76, 0.55, 0.0032), (2.94, 0.30, 0.0018))
        )
        return (snap * 0.62 + mech * 0.46) * scale

    y = np.zeros(int(0.18 * SR))
    b1, b2 = blade(1850.0, 1.0), blade(1480.0, 0.72)
    y[:len(b1)] += b1
    at = int(0.068 * SR)
    y[at:at + len(b2)] += b2[: len(y) - at]
    # Brief spring wind whir between curtains
    w_len = int(0.055 * SR)
    span = np.arange(w_len) / w_len
    y[int(0.01 * SR):int(0.01 * SR) + w_len] += (
        fft_filter(noise(w_len), lo=900.0, hi=3200.0) * 0.045 * np.sin(np.pi * span)
    )
    return y


# -------------------------------------------------------------------- mixing

class Mix:
    def __init__(self):
        self.buf = np.zeros((2, 0))

    def add(self, voice, at=0.0, gain=1.0, pan=0.0):
        fade = min(len(voice) // 4, int(0.035 * SR))
        voice = voice.copy()
        if fade > 1:
            voice[len(voice) - fade:] *= np.cos(np.linspace(0.0, np.pi / 2.0, fade)) ** 2
        angle = (pan + 1.0) * np.pi / 4.0
        stereo = np.vstack([voice * math.cos(angle), voice * math.sin(angle)]) * gain * math.sqrt(2.0)
        start = int(round(at * SR))
        end = start + stereo.shape[1]
        if end > self.buf.shape[1]:
            self.buf = np.pad(self.buf, ((0, 0), (0, end - self.buf.shape[1])))
        self.buf[:, start:end] += stereo


def impulse_response(rt60, bright):
    """Spacious museum rotunda stereo reverb IR with natural air absorption."""
    n = int((rt60 * 1.15 + 0.025) * SR)
    t = np.arange(n) / SR
    low = fft_filter(noise((2, n)), hi=2400.0) * np.exp(-6.91 * t / rt60)
    high = fft_filter(noise((2, n)), lo=2400.0) * np.exp(-6.91 * t / (rt60 * 0.42))
    ir = low + high * bright
    ir[:, :int(0.014 * SR)] = 0.0  # crisp early-reflection pre-delay
    return ir / (np.sqrt((ir ** 2).sum(axis=1, keepdims=True)) + 1e-12)


def reverb(dry, rt60, wet, bright=0.6):
    if wet <= 0:
        return dry
    ir = impulse_response(rt60, bright)
    n = dry.shape[1] + ir.shape[1] - 1
    size = 1 << (n - 1).bit_length()
    tail = np.fft.irfft(np.fft.rfft(dry, size) * np.fft.rfft(ir, size), size)[:, :n]
    out = np.pad(dry, ((0, 0), (0, n - dry.shape[1])))
    return out + tail * wet


def loudness_db(x):
    mono = fft_filter(x.mean(axis=0), lo=200.0)
    window = int(0.1 * SR)
    power = (
        np.convolve(mono ** 2, np.ones(window) / window, mode="valid")
        if len(mono) > window
        else [np.mean(mono ** 2)]
    )
    return 10.0 * math.log10(max(float(np.max(power)), 1e-12))


def finish(buf, loud):
    buf = buf - buf.mean(axis=1, keepdims=True)
    buf *= 10.0 ** ((loud - loudness_db(buf)) / 20.0)
    peak = np.abs(buf).max()
    ceiling = 10.0 ** (-1.0 / 20.0)
    if peak > ceiling:
        buf *= ceiling / peak
    level = np.abs(buf).max(axis=0)
    audible = np.nonzero(level > 10.0 ** (-60.0 / 20.0))[0]
    end = min(buf.shape[1], (int(audible[-1]) if len(audible) else 0) + int(0.025 * SR))
    buf = buf[:, :end]
    fade = min(end, int(0.04 * SR))
    if fade > 1:
        buf[:, end - fade:] *= np.cos(np.linspace(0.0, np.pi / 2.0, fade)) ** 2
    return buf


def sound(name, loud=-14.5, rt60=1.2, wet=0.20, bright=0.60, lowpass=None):
    def register(recipe):
        RECIPES[name] = dict(
            recipe=recipe, loud=loud, rt60=rt60, wet=wet, bright=bright, lowpass=lowpass
        )
        return recipe
    return register


def render(name):
    global rng
    spec = RECIPES[name]
    rng = np.random.default_rng(zlib.crc32(f"utopian-scholastic/{name}".encode()))
    mix = Mix()
    spec["recipe"](mix)
    buf = mix.buf
    if spec["lowpass"]:
        buf = fft_filter(buf, hi=spec["lowpass"])
    buf = reverb(buf, spec["rt60"], spec["wet"], spec["bright"])
    return finish(buf, spec["loud"])


def encode(buf, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    pcm = np.ascontiguousarray(buf.T, dtype="<f4").tobytes()
    subprocess.run(
        [
            "ffmpeg", "-loglevel", "error", "-y",
            "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
            "-c:a", "libvorbis", "-q:a", "6",
            "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a", "+bitexact",
            str(path),
        ],
        input=pcm,
        check=True,
    )


# =========================================== Utopian Scholastic (19 Events)
# Harmonic home: D Lydian / D Major 9 — luminous scientific wonder,
# warm acoustic museum halls, and optimistic 1990s edutainment nostalgia.

@sound("startup", loud=-14.0, rt60=2.6, wet=0.34, bright=0.68)
def _(m):
    # Encarta / Planetarium Lydian bloom: warm pad + harp gliss + pan-flute + D-50 chime
    m.add(
        atrium_pad(["D3", "A3", "E4", "F#4", "C#5"], hold=1.65, onset=0.75, release=1.45, bright=0.62, opening=True),
        at=0.0, gain=0.52,
    )
    harp_notes = [("D4", 0.06), ("A4", 0.16), ("E5", 0.27), ("F#5", 0.38), ("G#5", 0.50), ("A5", 0.62), ("D6", 0.80)]
    for i, (note, at) in enumerate(harp_notes):
        pan = -0.38 + 0.125 * i
        m.add(harp(hz(note), seconds=1.6, bright=0.72), at=at, gain=0.40 + 0.03 * i, pan=pan)
    m.add(pan_flute(hz("A5"), hold=0.55, release=0.65, onset=0.14, breath=0.20), at=0.58, gain=0.28, pan=-0.18)
    m.add(fantasia_bell(hz("D6"), seconds=1.8, tau=0.95), at=0.80, gain=0.42, pan=0.15)
    m.add(celesta(hz("A6"), seconds=1.3, tau=0.60, sparkle=0.65), at=1.08, gain=0.18, pan=0.28)


@sound("shutdown", loud=-15.0, rt60=2.4, wet=0.32, bright=0.55)
def _(m):
    # Closing the encyclopedia at dusk: gentle descending vibraphone & harp cadence
    m.add(
        atrium_pad(["D3", "A3", "F#4", "E5"], hold=0.95, onset=0.35, release=1.35, bright=0.38, opening=False),
        at=0.15, gain=0.42,
    )
    for i, (note, at) in enumerate((("A5", 0.00), ("F#5", 0.18), ("E5", 0.36), ("D5", 0.56), ("A4", 0.82))):
        pan = 0.28 - 0.14 * i
        m.add(vibraphone(hz(note), seconds=1.5, tau=0.75), at=at, gain=0.45, pan=pan)
        m.add(harp(hz(note), seconds=1.3, bright=0.52), at=at, gain=0.22, pan=-pan * 0.6)
    m.add(celesta(hz("D5"), seconds=1.4, tau=0.65, sparkle=0.38), at=0.82, gain=0.18)


@sound("bell", loud=-16.0, rt60=0.55, wet=0.14, bright=0.55)
def _(m):
    # Tactile rosewood marimba library desk tap — gentle, warm, fatigue-free
    m.add(marimba(hz("A4"), seconds=0.32, hard=0.30, tau=0.095))
    m.add(celesta(hz("A5"), seconds=0.22, tau=0.055, sparkle=0.35), gain=0.18)


@sound("audio-volume-change", loud=-17.0, rt60=0.42, wet=0.12, bright=0.60)
def _(m):
    # Silky celesta + marimba droplet for clean volume feedback
    m.add(marimba(hz("D5"), seconds=0.18, hard=0.34, tau=0.048), gain=0.72)
    m.add(celesta(hz("D6"), seconds=0.14, tau=0.036, sparkle=0.45), gain=0.24)


@sound("notification", loud=-14.0, rt60=1.7, wet=0.26, bright=0.65)
def _(m):
    # DK Eyewitness Discovery Chime: warm vibraphone base + rising celesta fifth
    m.add(vibraphone(hz("D5"), seconds=1.1, tau=0.52), at=0.00, gain=0.55, pan=-0.16)
    m.add(celesta(hz("A5"), seconds=1.0, tau=0.46, sparkle=0.58), at=0.00, gain=0.52, pan=-0.14)
    m.add(fantasia_bell(hz("E6"), seconds=1.2, tau=0.58), at=0.115, gain=0.56, pan=0.18)
    m.add(harp(hz("F#5"), seconds=1.0, bright=0.65), at=0.055, gain=0.22, pan=0.04)


@sound("reminder", loud=-14.0, rt60=1.9, wet=0.28, bright=0.68)
def _(m):
    # Museum rotunda hourglass chime: ascending D-major harp & celesta motif
    m.add(vibraphone(hz("D4"), seconds=1.5, tau=0.75), at=0.00, gain=0.36)
    for i, note in enumerate(("D5", "F#5", "A5", "D6")):
        at = 0.115 * i
        pan = -0.28 + 0.19 * i
        m.add(harp(hz(note), seconds=1.2, bright=0.72), at=at, gain=0.45, pan=pan)
        m.add(celesta(hz(note), seconds=1.0, tau=0.48, sparkle=0.62), at=at, gain=0.38 + 0.06 * i, pan=pan)
    m.add(fantasia_bell(hz("E6"), seconds=1.1, tau=0.52), at=0.46, gain=0.24, pan=0.26)


@sound("authentication", loud=-14.0, rt60=1.8, wet=0.26, bright=0.58)
def _(m):
    # Archival library vault / brass astrolabe lock: dignified fifth descent
    m.add(atrium_pad(["D4", "A4", "F#5"], hold=0.45, onset=0.10, release=0.85, bright=0.40, opening=False), gain=0.32)
    m.add(brass_chime(hz("A5"), seconds=1.1, tau=0.52), at=0.02, gain=0.58, pan=0.16)
    m.add(vibraphone(hz("D5"), seconds=1.2, tau=0.62), at=0.22, gain=0.62, pan=-0.16)
    m.add(celesta(hz("D6"), seconds=0.9, tau=0.40, sparkle=0.45), at=0.22, gain=0.22, pan=-0.12)


@sound("error", loud=-13.5, rt60=0.95, wet=0.16, bright=0.45, lowpass=3600.0)
def _(m):
    # Scholarly low rosewood & vibraphone minor-step cadence — clear, never harsh
    m.add(marimba(hz("A3"), seconds=0.65, hard=0.65, tau=0.34), at=0.00, gain=0.88, pan=-0.10)
    m.add(vibraphone(hz("E4"), seconds=0.65, tau=0.35), at=0.00, gain=0.55, pan=0.10)
    m.add(marimba(hz("G3"), seconds=0.78, hard=0.65, tau=0.42), at=0.145, gain=0.90, pan=-0.12)
    m.add(vibraphone(hz("D4"), seconds=0.78, tau=0.42), at=0.145, gain=0.55, pan=0.12)


@sound("device-added", loud=-14.0, rt60=1.1, wet=0.20, bright=0.62)
def _(m):
    # Warm rosewood marimba + celesta rising exhibit triad (left -> right)
    for i, note in enumerate(("D5", "F#5", "A5")):
        at = 0.068 * i
        pan = -0.24 + 0.24 * i
        m.add(marimba(hz(note), seconds=0.75, hard=0.46), at=at, gain=0.72, pan=pan)
        if i == 2:
            m.add(celesta(hz("A6"), seconds=0.65, tau=0.28, sparkle=0.55), at=at, gain=0.18, pan=0.28)


@sound("device-removed", loud=-14.0, rt60=1.1, wet=0.20, bright=0.58)
def _(m):
    # Descending rosewood marimba triad (right -> left)
    for i, note in enumerate(("A5", "F#5", "D5")):
        at = 0.068 * i
        pan = 0.24 - 0.24 * i
        m.add(marimba(hz(note), seconds=0.75, hard=0.46), at=at, gain=0.72, pan=pan)
        if i == 2:
            m.add(celesta(hz("D6"), seconds=0.55, tau=0.24, sparkle=0.45), at=at, gain=0.14, pan=-0.28)


@sound("bluetooth-connect", loud=-14.5, rt60=1.4, wet=0.24, bright=0.68)
def _(m):
    # Wireless celestial link: shimmering fantasia bell + pan-flute rising fifth
    m.add(fantasia_bell(hz("E5"), seconds=0.9, tau=0.42), at=0.00, gain=0.62, pan=-0.20)
    m.add(fantasia_bell(hz("B5"), seconds=1.0, tau=0.48), at=0.095, gain=0.68, pan=0.22)
    m.add(pan_flute(hz("B5"), hold=0.16, release=0.35, onset=0.05, breath=0.18), at=0.08, gain=0.22, pan=0.18)


@sound("bluetooth-disconnect", loud=-14.5, rt60=1.4, wet=0.24, bright=0.62)
def _(m):
    # Wireless release: descending celestial fifth
    m.add(fantasia_bell(hz("B5"), seconds=0.9, tau=0.42), at=0.00, gain=0.62, pan=0.22)
    m.add(fantasia_bell(hz("E5"), seconds=1.0, tau=0.48), at=0.095, gain=0.65, pan=-0.20)


@sound("screen-capture", loud=-14.0, rt60=0.35, wet=0.08, bright=0.65)
def _(m):
    # Vintage 35mm museum camera shutter + whisper prism celesta glint
    m.add(slr_shutter(), at=0.00, gain=0.95)
    m.add(celesta(hz("D6"), seconds=0.22, tau=0.075, sparkle=0.55), at=0.072, gain=0.14, pan=0.10)


@sound("trash-empty", loud=-15.5, rt60=0.45, wet=0.10, bright=0.55)
def _(m):
    # Archival encyclopedia parchment page turn & gentle folio settle
    m.add(page_turn(0.58), at=0.00, gain=1.0)


@sound("theme-change", loud=-14.5, rt60=2.3, wet=0.34, bright=0.70)
def _(m):
    # Kaleidoscope / Encyclopedia Chapter Turn: sweeping D Lydian concert harp gliss
    m.add(
        atrium_pad(["D4", "A4", "F#5"], hold=0.55, onset=0.22, release=1.05, bright=0.56, opening=True),
        at=0.0, gain=0.34,
    )
    scale = ("D5", "E5", "F#5", "G#5", "A5", "B5", "C#6", "D6")
    for i, note in enumerate(scale):
        at = 0.042 * i
        pan = -0.42 + 0.12 * i
        m.add(harp(hz(note), seconds=1.35, bright=0.74), at=at, gain=0.34 + 0.04 * i, pan=pan)
        if i % 2 == 1:
            m.add(celesta(hz(note), seconds=1.0, tau=0.42, sparkle=0.62), at=at, gain=0.20, pan=pan)


@sound("battery-low", loud=-13.5, rt60=1.2, wet=0.20, bright=0.58)
def _(m):
    # Calm planetarium two-note descent (vibraphone + breathy pan-flute)
    m.add(vibraphone(hz("F#5"), seconds=0.85, tau=0.42), at=0.00, gain=0.72, pan=0.14)
    m.add(pan_flute(hz("F#5"), hold=0.14, release=0.28, onset=0.04, breath=0.18), at=0.00, gain=0.24, pan=0.12)
    m.add(vibraphone(hz("D5"), seconds=0.95, tau=0.48), at=0.18, gain=0.75, pan=-0.14)


@sound("battery-critical", loud=-12.5, rt60=1.0, wet=0.16, bright=0.64)
def _(m):
    # Clear three-pulse observatory astrolabe alert
    for at, note in ((0.00, "A5"), (0.15, "A5"), (0.31, "F#5")):
        m.add(brass_chime(hz(note), seconds=0.65, tau=0.28), at=at, gain=0.78)
        m.add(marimba(hz(note), seconds=0.45, hard=0.62, tau=0.18), at=at, gain=0.42)


@sound("power-plug", loud=-14.5, rt60=1.1, wet=0.22, bright=0.65)
def _(m):
    # Solar energy bloom: silky rising fifth glide -> sparkling celesta chime
    m.add(harmonic_sweep(hz("D4"), hz("A4"), glide=0.13, seconds=0.40, tau=0.14), at=0.00, gain=0.58, pan=-0.10)
    m.add(celesta(hz("D6"), seconds=0.80, tau=0.35, sparkle=0.65), at=0.12, gain=0.52, pan=0.14)
    m.add(harp(hz("A5"), seconds=0.85, bright=0.68), at=0.10, gain=0.26, pan=0.08)


@sound("power-unplug", loud=-14.5, rt60=1.1, wet=0.20, bright=0.56)
def _(m):
    # Gentle falling fifth glide -> soft rosewood settle
    m.add(harmonic_sweep(hz("A4"), hz("D4"), glide=0.13, seconds=0.40, tau=0.14), at=0.00, gain=0.58, pan=0.10)
    m.add(marimba(hz("D5"), seconds=0.65, hard=0.35, tau=0.26), at=0.12, gain=0.48, pan=-0.12)


# ---------------------------------------------------------------------- main

def write_index(out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "index.theme").write_text(
        f"[Sound Theme]\nName={THEME_NAME}\nComment={THEME_COMMENT}\n",
        encoding="utf-8",
    )


def main(argv):
    out_dir = pathlib.Path(argv[0]).expanduser() if argv else DEFAULT_OUT
    only = set(argv[1:])
    write_index(out_dir)
    for name in sorted(RECIPES):
        if only and name not in only:
            continue
        buf = render(name)
        path = out_dir / f"{name}.ogg"
        encode(buf, path)
        dur = buf.shape[1] / SR
        peak_db = 20.0 * math.log10(max(float(np.abs(buf).max()), 1e-12))
        rms_db = loudness_db(buf)
        print(f"  {name + '.ogg':26s}  {dur:4.2f}s  loud {rms_db:5.1f} dB  peak {peak_db:5.1f} dBFS")


if __name__ == "__main__":
    main(sys.argv[1:])
