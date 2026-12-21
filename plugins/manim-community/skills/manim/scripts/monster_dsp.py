"""Optional offline effects for a dry bass recording.

The dry signal supplies all timing and all speech. WORLD estimates a vocal
source and spectral envelope. Keep a comprehensible voice in the centre
and build extra throats, whispers, room reflections and unstable subtones
around it. Parameters are creative choices. No external samples are used.

Internal rate is 24 kHz to match the local narrator. Files are exported
as stereo at 48 kHz. Process speech before music and effects.
"""

import warnings

import numpy as np
import parselmouth as pm
import pyloudnorm as pyln
from scipy import ndimage, signal

with warnings.catch_warnings():
    warnings.filterwarnings("ignore", message="pkg_resources is deprecated as an API.*", category=UserWarning)
    import pyworld as pw

F = 24000


def samples(sec):
    return round(F * sec)


def amp(db):
    return 10 ** (db / 20)


def rms(x):
    return max(1e-10, np.sqrt(np.mean(x * x)))


def env(x, d=0.042):
    return np.sqrt(np.maximum(1e-14, ndimage.uniform_filter1d(x * x, size=samples(d))))


def matched(x, reference, ratio=1):
    return x * (ratio * rms(reference) / rms(x))


def band(x, lo=None, hi=None, order=2):
    if lo and hi:
        b = (lo, hi)
        mode = "bandpass"
    elif lo:
        b = lo
        mode = "highpass"
    elif hi:
        b = hi
        mode = "lowpass"
    else:
        return x
    return signal.sosfilt(signal.butter(order, b, btype=mode, fs=F, output="sos"), x, axis=0)


def bell(x, fq, db, q):
    a = 10 ** (db / 40)
    w = 2 * np.pi * fq / F
    u = np.sin(w) / (2 * q)
    k = -2 * np.cos(w)
    return signal.lfilter([1 + u * a, k, 1 - u * a], [1 + u / a, k, 1 - u / a], x, axis=0)


def eq(x, *settings):
    for setting in settings:
        x = bell(x, *setting)
    return x


def timelag(x, t):
    count = round(t * F / 1000)
    if count == 0:
        return x
    z = np.roll(x, count, axis=0)
    if count > 0:
        z[:count] = 0
    else:
        z[count:] = 0
    return z


def wobble(x, t0, depth, rate, rng):
    phase = rng.random() * np.pi * 2
    t = np.arange(len(x)) / F
    delay = (
        (t0 + depth * (0.59 * np.sin(t * rate * 6.28 + phase) + 0.41 * np.sin(t * rate * 16 + phase * 2)))
        * F
        / 1000
    )
    return np.interp(t * F - delay, np.arange(len(x)), x, left=0, right=0)


def drive(x, gain=2.0, bias=0.1):
    level = env(x, 0.04)
    y = x / (0.07 + level * 1.6)
    return matched((np.tanh(y * gain + bias) - np.tanh(bias)) * (0.08 + level), x)


def compress(x, threshold=-19, ratio=3, win=0.06):
    d = 20 * np.log10(env(x, win) + 1.0e-7)
    attenuation = (1 - 1 / ratio) * 2.5 * np.logaddexp(0, (d - threshold) / 2.5)
    return x * amp(-ndimage.uniform_filter1d(attenuation, samples(0.022)))


def smoothnoise(n, hz, rng):
    b = signal.sosfilt(signal.butter(2, hz, fs=F, output="sos"), rng.standard_normal(n))
    return b / rms(b)


class Voice:
    """Estimate the pitch and timbre of a single clean speech take."""

    def __init__(self, x):
        self.x = x
        snd = pm.Sound(x, F)
        ac = snd.to_pitch_ac(
            time_step=0.005,
            pitch_floor=45,
            pitch_ceiling=240,
            silence_threshold=0.034,
            voicing_threshold=0.37,
        )
        times = np.arange(0, len(x) / F, 0.005)
        track = ac.selected_array["frequency"]
        f = np.interp(times, ac.xs(), track, left=0, right=0)
        f[f < 46] = 0
        self.f = f
        self.sp = pw.cheaptrick(x, f, times, F, fft_size=2048)
        self.ap = pw.d4c(x, f, times, F, fft_size=2048)
        self.rms = env(x, 0.04)

    def head(self, ratio, throat, noise=0, rough=0, seed=1):
        """Resynthesize a second delivery with independent pitch, formants and breathiness."""
        rng = np.random.default_rng(seed)
        f0 = self.f.copy()
        p = ndimage.gaussian_filter1d(rng.standard_normal(len(f0)), 0.87)
        p2 = ndimage.gaussian_filter1d(rng.standard_normal(len(f0)), 8)
        f0 *= ratio * np.maximum(0.75, 1 + rough * (0.10 * p + 0.3 * p2))
        f0 = np.where(f0 > 0, np.clip(f0, 44, 255), 0)
        bins = self.sp.shape[1]
        idx = np.clip(np.arange(bins) / throat, 0, bins - 1)
        ix = idx.astype(int)
        a = idx - ix
        sp = (1 - a) * self.sp[:, ix] + a * self.sp[:, np.minimum(ix + 1, bins - 1)]
        sp[:, idx >= bins - 1] = 1e-15
        aper = self.ap * (1 - noise) + noise
        y = pw.synthesize(f0, np.ascontiguousarray(sp), np.ascontiguousarray(aper), F, frame_period=5.0)
        y = y[: len(self.x)]
        y = np.pad(y, (0, max(0, len(self.x) - len(y))))
        y *= np.clip((self.rms + 0.001) / (env(y, 0.04) + 0.001), 0.12, 8)
        return matched(y, self.x)

    def psola(self, ratio, throat, extent=1):
        y = pm.praat.call(
            pm.Sound(self.x, F), "Change speaker", 46.0, 250.0, throat, ratio, extent, 1.0
        ).values[0]
        if len(y) < len(self.x):
            y = np.pad(y, (0, len(self.x) - len(y)))
        return matched(y[: len(self.x)], self.x)


def layers(x, preset):
    voice = Voice(np.ascontiguousarray(x, dtype=float))
    strands = {"raw": x}
    # pitch ratio, vocal-tract resonances, turbulence, irregularity, random seed
    strands["beast"] = voice.head(1.19, 0.865, 0.32, 0.82, 13)
    strands["high"] = voice.head(1.37, 1.075, 0.62, 0.75, 17)
    if preset == "iron":
        strands["steel"] = voice.head(1.53, 0.975, 0.10, 0.27, 18)
        strands["snarl"] = voice.psola(1.37, 0.92, 1.18)
    else:
        strands["gut"] = voice.head(0.84, 0.80, 0.25, 0.83, 12)
        strands["shadow"] = voice.head(0.69, 0.755, 0.14, 0.53, 14)
        strands["scorch"] = voice.head(1.43, 0.95, 0.18, 0.46, 15)
        strands["breath"] = voice.head(0.91, 0.855, 0.96, 0.30, 16)
        strands["throat"] = voice.psola(1.09, 0.86, 1.08)
    return strands


def stereo(m, s):
    return np.stack([m + s, m - s], axis=1)


def reflection(x, settings):
    y = np.zeros_like(x)
    for t, level in settings:
        y += timelag(x, t) * level
    return y


def air(x, seconds, pre, seed, lo=110, hi=7100):
    # Diffuse frequency-dependent decays, with independent seeds for the two ears.
    rng = np.random.default_rng(seed)
    t = np.arange(samples(seconds + pre)) / F - pre
    k = rng.normal(size=len(t))
    build = np.clip(t / 0.019, 0, 1) ** 0.65
    h = (
        band(k, lo, 680) * np.exp(-7 * np.maximum(t, 0) / seconds)
        + band(k, 680, 3200) * np.exp(-9 * np.maximum(t, 0) / seconds)
        + band(k, 3200, hi) * np.exp(-13 * np.maximum(t, 0) / seconds) * 0.62
    ) * build
    h = band(h, lo, hi)
    return signal.fftconvolve(x, h / np.linalg.norm(h))[: len(x)]


def whisper(x, rng):
    # Sustained air shaped by the changing spectral envelope of the words.
    f, t, s = signal.stft(x, F, nperseg=1024, noverlap=896)
    env = ndimage.gaussian_filter(np.abs(s), sigma=(2.7, 0.78))
    shift = np.arange(len(f)) / 0.95
    env = ndimage.map_coordinates(
        env,
        [np.tile(shift[:, None], (1, len(t))), np.tile(np.arange(len(t))[None, :], (len(f), 1))],
        order=1,
        mode="nearest",
    )
    z = env * np.exp(1j * rng.uniform(0, 2 * np.pi, s.shape))
    w = signal.istft(z, F, nperseg=1024, noverlap=896)[1][: len(x)]
    return matched(band(w, 285, 7900), x)


def grains(y, rng, g=1.0):
    # Two irregular vocal-fold pulses, with an unstable lower beat.
    n = len(y)
    z = env(y, 0.037)
    amp = np.clip((z - 0.018) / 0.13, 0, 1)
    hz = 24 + amp * 9 + smoothnoise(n, 7, rng) * 5 + smoothnoise(n, 23, rng) * 3
    phi = np.cumsum(hz * 2 * np.pi / F)
    g1 = 1 + 0.78 * np.sin(phi) + 0.3 * np.sin(2 * phi + 1.6) + 0.29 * np.sin(phi * 0.5)
    g2 = 1 + 0.22 * smoothnoise(n, 70, rng) + 0.15 * smoothnoise(n, 160, rng)
    return y * (1 + (g1 * g2 - 1) * g)


def master(y, lufs=-16.0):
    y = band(y, 40, 10400)
    lu = pyln.Meter(F).integrated_loudness(y)
    if not np.isfinite(lu):
        return np.zeros_like(y)
    y *= amp(lufs - lu)
    k = 0.88
    # Linked look-ahead limiter. Avoid flat-topped peaks.
    e = np.max(abs(signal.resample_poly(y, 3, 1, axis=0)).reshape(-1, 3, 2), axis=(1, 2))
    peak = ndimage.maximum_filter1d(e, samples(0.014))
    gain = np.minimum(k / np.maximum(peak, 1.0e-6), 1.0)
    y *= ndimage.uniform_filter1d(gain, samples(0.011))[:, None]
    return y


def decor(x, ms=1.08):
    return (timelag(x, ms) - timelag(x, -ms)) * 0.5


def rumble(tone, rng, k):
    lo = band(tone, 52, 2400)
    n = len(tone)
    z = env(tone, 0.070)
    f = 22 + np.clip(z / 0.22, 0, 1) * 18 + 3.1 * smoothnoise(n, 5, rng) + 2.5 * smoothnoise(n, 17, rng)
    u = 2 * np.pi * np.cumsum(f) / F
    z = (
        0.70 * np.sin(u)
        + 0.28 * np.sin(1.9 * u + 0.58)
        + 0.21 * np.cos(3 * u)
        + 0.27 * smoothnoise(n, 56, rng)
    )
    return matched(drive(lo, 2.0, 0.085) * z, tone) * k


def sword(s):
    """Breathy, layered low voice with a distinct but ducked 796 ms answer."""
    rng = np.random.default_rng(3495)
    x = s["raw"]
    airvoice = whisper(x, rng)
    f = s["throat"]
    p = s["beast"]
    tone = 0.70 * f + 0.32 * p
    gritty = drive(band(tone, 80, 2650), 1.85, 0.19)
    grain = rumble(tone, rng, 0.31)
    low = wobble(s["gut"], 8.7, 3.8, 0.72, rng)
    bright = wobble(s["scorch"], -7.5, 2.38, 0.67, rng)
    shadow = band(wobble(s["shadow"], 19.0, 2.8, 0.65, rng), 49, 830)
    snarl = matched(band(grains(0.75 * s["breath"] + 0.5 * s["high"], rng, 0.67), 200, 8400), x)
    body = (
        tone
        + 0.28 * gritty
        + 0.14 * airvoice
        + grain
        + 0.29 * low
        + 0.20 * bright
        + 0.17 * shadow
        + 0.165 * snarl
    )
    body = matched(body, x)
    mid = compress(body + 0.31 * drive(body, 1.35, 0.17), -18, 2.22, 0.070)
    mid = eq(
        band(mid, 58, 9000),
        (93, 2.75, 0.95),
        (190, -3.55, 1.42),
        (365, 2.1, 1.3),
        (680, 5.22, 0.76),
        (1250, 1.68, 1.25),
        (2380, -0.7, 1.35),
        (5600, 3.7, 1.0),
    )
    mid = matched(mid, x)
    early = reflection(mid, [(16.04, 0.061), (38.34, -0.03), (65.0, 0.029)])
    hiss = band(airvoice, 210, 7100)
    forward = air(mid, 1.23, 0.019, 12)
    reverse = air((0.52 * mid + 0.48 * hiss)[::-1], 0.21, 0.007, 193)[::-1]
    ears = air(mid, 1.13, 0.027, 13)
    echo = band(0.77 * mid + 0.16 * s["breath"] + 0.19 * s["high"], 130, 6050)
    echo = timelag(echo, 796) + 0.14 * timelag(echo, 1592)
    where = np.clip(env(mid, 0.088) * 9, 0, 1)
    ghost = band(airvoice, 500, 6800) * 0.39 + band(s["high"], 210, 5500) * 0.21
    wraith = wobble(ghost, -37.0, 8, 0.21, rng) - wobble(ghost, 35.0, 6, 0.46, rng)
    cen = mid + early + 0.023 * reverse + 0.162 * forward + (0.123 - 0.064 * where) * echo
    side = (
        0.121 * decor(mid)
        + 0.103 * ears
        + 0.108 * band(low - bright, 130, 6700)
        + 0.115 * wraith
        + 0.033 * timelag(echo, 7)
    )
    return master(stereo(cen, side), -15.7)


def iron(s):
    """Denser, more projected voice. Keep transients on the 19.2 ms reflection grid."""
    raw = s["raw"]
    rng = np.random.default_rng(141)
    combine = 0.91 * s["steel"] + 0.17 * s["snarl"] + 0.14 * raw
    x = band(combine, 93, 7200)
    x = compress(x + 0.41 * drive(x, 1.94, 0.18), -19, 2.7, 0.045)
    body = x + reflection(x, [(19.20, 0.69), (38.40, 0.256), (57.60, 0.073), (23.25, 0.134), (42.45, 0.108)])
    body = matched(body, raw)
    double = matched(
        band(wobble(s["beast"], 7.3, 1.95, 1.07, rng) + wobble(s["high"], 32, 5, 0.3, rng), 115, 4200), raw
    )
    centre = (
        body
        + 0.126 * double
        + 0.164 * air(body, 1.29, 0.018, 4)
        + 0.011 * air(body[::-1], 0.23, 0.015, 8)[::-1]
    )
    sides = (
        0.22 * decor(body) + 0.078 * double + 0.193 * air(body, 1.25, 0.016, 2) + 0.174 * timelag(body, 13.7)
    )
    return master(
        eq(
            band(stereo(centre, sides), 80, 7900),
            (178, -2.35, 0.99),
            (480, 1.2, 1.1),
            (925, 3.1, 1.05),
            (1645, 5.6, 0.89),
            (2350, 2.2, 1.6),
            (4770, -4.6, 1.8),
        ),
        -15.0,
    )


def breaths(total, events, seed=711):
    # Filter a turbulent airstream through time-varying resonances.
    rng = np.random.default_rng(seed)
    texture = np.zeros(total)
    for start, length, level, kind in events:
        n = samples(length)
        t = np.linspace(0, 1, n)
        a = rng.standard_normal(n)
        airflow = band(a, 180, 8880, 3)
        f1 = band(a, 452, 708, 2)
        f2 = band(a, 890, 1440, 3)
        f3 = band(a, 1780, 2250, 2)
        f4 = band(a, 3440, 5400, 2)
        f5 = band(a, 155, 287, 2)
        if kind == "in":
            shape = np.interp(t, [0, 0.09, 0.43, 0.67, 0.95, 1], [0, 0.35, 0.92, 0.89, 0.16, 0])
            b = (
                2.2 * (1 - t) * f1
                + 2.35 * f2
                + 2.03 * t * f3
                + 1.1 * (0.64 + t * 0.7) * f4
                + 0.86 * airflow
                + 2.25 * f5
            )
        else:
            shape = np.interp(t, [0, 0.14, 0.26, 0.61, 0.8, 1], [0, 0.88, 0.95, 0.43, 0.28, 0])
            b = 2.3 * t * f1 + 1.7 * f2 + 0.83 * (1 - t) * f3 + 0.7 * f4 + 0.58 * airflow + 3.1 * f5
        shape = ndimage.gaussian_filter1d(shape, samples(0.008))
        shape *= np.clip(t * 50, 0, 1) * np.clip((1 - t) * 23, 0, 1)
        shape *= np.clip(1 + 0.16 * smoothnoise(n, 7, rng) + 0.19 * smoothnoise(n, 29, rng), 0.04, 1.8)
        phase = np.cumsum(2 * np.pi * (37 + 8 * np.sin(4 * t) + 11 * smoothnoise(n, 9, rng)) / F)
        b *= 1 + 0.34 * np.cos(phase) + 0.17 * np.sin(1.7 * phase)
        b = band(b, 110, 7400)
        b = shape * b / rms(b)
        texture[samples(start) : samples(start) + n] += amp(level) * b
    return stereo(texture + airroom(texture), 0.2 * decor(texture) + 0.22 * air(texture, 1.1, 0.035, 112))


def airroom(x):
    return 0.25 * air(x, 1.22, 0.023, 53)


def smoothstep(t, start, stop):
    u = np.clip((t - start) / (stop - start), 0, 1)
    return u * u * (3 - 2 * u)


def room_mix(s, preset, events):
    y = iron(s) if preset == "iron" else sword(s)
    if events:
        y += breaths(len(y), events)
    return master(y, -16)


def process(x, preset="daemon", *, wet=1.0, turn=None, events=(), intimate=None, tail=True):
    """Apply one preset. Optional ramps are relative to the dry take, in seconds."""
    x = np.asarray(x, dtype=np.float64)
    if preset not in ("daemon", "possession", "iron"):
        raise ValueError("Choose daemon, possession or iron")
    if x.ndim != 1 or not np.isfinite(x).all() or len(x) < samples(0.10) or not np.max(abs(x)) > 1.0e-6:
        raise ValueError("Expected finite, audible mono speech lasting at least 0.1 s")
    if not 0 <= wet <= 1:
        raise ValueError("Mix must be between zero and one")
    length = len(x)
    duration = length / F
    for ramp in (turn, intimate):
        if ramp is not None and (len(ramp) != 2 or not 0 <= ramp[0] < ramp[1] <= duration):
            raise ValueError("A ramp needs two increasing times inside the dry take")
    for start, span, db, direction in events:
        if not (
            0 <= start
            and 0.03 <= span
            and (start + span) <= duration
            and -90 <= db <= -18
            and direction in ("in", "out")
        ):
            raise ValueError("Invalid breath cue")
    raw = np.pad(x, (0, samples(2.4)))
    t = np.arange(len(raw)) / F
    mix = wet
    if turn is not None or preset == "possession":
        start, end = turn if turn is not None else (duration * 0.09, duration * 0.72)
        mix = wet * (0.02 + 0.98 * smoothstep(t, start, end))[:, None]
    dry = stereo(raw, np.zeros_like(raw))
    if wet == 0:
        y = dry
    else:
        s = layers(raw, preset)
        y = room_mix(s, preset, events)
        if intimate is not None:
            # Surround the last line with a little more air, pulling it forward.
            if preset == "iron":
                raise ValueError("The intimate finish is for the daemon")
            w = whisper(raw, np.random.default_rng(600))
            mirror = 0.47 * wobble(s["high"], -22, 3.8, 0.7, np.random.default_rng(311)) + 0.53 * wobble(
                w, 23, 4, 0.32, np.random.default_rng(313)
            )
            presence = band(mirror, 195, 8400)
            a = 0.043 + 0.185 * smoothstep(t, *intimate)
            y += stereo(presence * 0.52, presence * 0.83) * a[:, None]
            if turn is None:
                mix = (0.48 + 0.50 * smoothstep(t, 1.4, 6.6))[:, None] * wet
        if wet < 1 or turn is not None or preset == "possession" or intimate is not None:
            clean = master(dry, -16.0)
            y = master(clean * np.cos(mix * np.pi / 2) + y * np.sin(mix * np.pi / 2), -16)
    if not np.isfinite(y).all():
        raise ValueError("Invalid samples in the rendered voice")
    if not tail:
        y = y[:length].copy()
        n = min(samples(0.03), len(y))
        y[-n:] *= np.linspace(1.0, 0.0, n)[:, None]
    return y
