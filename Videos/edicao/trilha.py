"""Trilha original (composta e sintetizada aqui, sem direitos de terceiros): suspense + emoção.

Si menor. Seções sincronizadas com o vídeo:
  suspense  -> drone grave de cordas, batida tipo coração, notas agudas tensas no piano
  emoção    -> progressão Bm - G - D - A com piano em arpejo e cordas
  build     -> cordas crescendo, pulso grave em colcheias
  resolução -> cadência G - A - D (acorde maior) na tela final
"""
import numpy as np
from piano import _note, SR


def _mf(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def strings(notes, dur, amp, attack=1.6, release=1.8, sr=SR, seed=0):
    """Naipe de cordas: dentes-de-serra desafinados (aditivo, banda limitada), vibrato lento."""
    rng = np.random.default_rng(seed)
    n = int((dur + release) * sr)
    t = np.arange(n) / sr
    out = np.zeros(n)
    for m in notes:
        f0 = _mf(m)
        for v in range(3):                                  # 3 "músicos" por nota
            det = 1 + rng.uniform(-0.004, 0.004)
            vib = 1 + 0.0025 * np.sin(2 * np.pi * rng.uniform(4.6, 5.4) * t + rng.uniform(0, 6))
            ph = 2 * np.pi * f0 * det * np.cumsum(vib) / sr
            for k in range(1, 14):
                if k * f0 > 5000:
                    break
                out += np.sin(k * ph + rng.uniform(0, 6)) / k ** 1.6
    env = np.clip(t / attack, 0, 1) ** 1.5 * np.clip((dur + release - t) / release, 0, 1)
    return out * env * amp / max(1, len(notes))


def heartbeat(sr=SR):
    t = np.arange(int(0.7 * sr)) / sr

    def thump(t0, a):
        tt = np.clip(t - t0, 0, None)
        f = 48 + 30 * np.exp(-tt / 0.03)
        on = (t >= t0).astype(float)
        att = np.clip(tt / 0.003, 0, 1)                       # sem clique no ataque
        return a * np.sin(2 * np.pi * np.cumsum(f * on) / sr) * np.exp(-tt / 0.12) * on * att
    return thump(0, 1.0) + thump(0.24, 0.65)


def riser(dur, sr=SR, seed=5):
    rng = np.random.default_rng(seed)
    n = int(dur * sr); t = np.arange(n) / sr
    noise = rng.normal(0, 1, n)
    # filtro passa-baixa que abre ao longo do tempo (média móvel de janela decrescente)
    out = np.zeros(n); acc = 0.0
    for i in range(0, n, 256):
        a = 0.02 + 0.5 * (i / n) ** 2
        seg = noise[i:i + 256]
        y = np.empty_like(seg)
        for j, x in enumerate(seg):
            acc += a * (x - acc); y[j] = acc
        out[i:i + 256] = y
    return out * (t / dur) ** 2.5


def score(total, hook_end, susp2_start, susp2_end, build_start, end_start, bpm=64):
    n = int((total + 4) * SR)
    L = np.zeros(n); R = np.zeros(n)
    beat = 60 / bpm; bar = 4 * beat

    def put(sig, start, pan=0.0, gain=1.0):
        i = max(0, int(start * SR))
        if i >= n:
            return
        j = min(n, i + len(sig))
        L[i:j] += gain * sig[: j - i] * (1 - 0.4 * pan)
        R[i:j] += gain * sig[: j - i] * (1 + 0.4 * pan)

    def suspense(t0, t1, seed):
        put(strings([35, 42, 47], t1 - t0 + 0.6, 0.36, attack=1.2, seed=seed), t0, -0.1)    # B1 F#2 B2
        put(strings([71, 72], t1 - t0, 0.05, attack=2.5, seed=seed + 1), t0 + 0.8, 0.3)   # B4+C5: tensão
        hb = heartbeat(); t = t0 + 0.3
        while t < t1 - 0.3:
            put(hb, t, 0, 0.7); t += 1.15
        for k, m in enumerate([83, 84, 83, 78]):                                        # B5 C6 B5 F#5
            tt = t0 + 0.6 + k * 1.7
            if tt < t1 - 0.4:
                put(_note(m, 0.45, 2.2), tt, 0.35, 1.0)

    def emotion(t0, t1, prog, seed, pad_amp=0.32):
        k = 0
        while t0 + k * bar < t1:
            st = t0 + k * bar
            bass, arp, top = prog[k % len(prog)]
            d = min(bar, t1 - st + 0.6)
            put(_note(bass, 0.40, d + 0.2), st, -0.4)
            for e, idx in enumerate([0, 1, 2, 3, 2, 1, 2, 3]):
                if st + e * beat / 2 < t1:
                    put(_note(arp[idx], 0.30 + (0.05 if e % 4 == 0 else 0), bar - e * beat / 2 + 0.2), st + e * beat / 2, -0.1 + 0.08 * idx)
            put(_note(top, 0.48, 2 * beat + 0.4), st, 0.3)
            put(strings([bass + 12] + arp[1:3], d, pad_amp, attack=1.0, release=1.2, seed=seed + k), st, 0.0)
            k += 1

    PROG = [(35, [47, 54, 59, 62], 74),   # Bm
            (31, [43, 50, 55, 59], 71),   # G
            (38, [50, 57, 62, 66], 69),   # D
            (33, [45, 52, 57, 61], 73)]   # A

    suspense(0.0, hook_end + 0.4, 10)
    emotion(hook_end, susp2_start, PROG, 20)
    suspense(susp2_start, susp2_end, 30)
    # build: mesma progressão, cordas mais presentes + pulso grave em colcheias, crescendo
    emotion(susp2_end, end_start, PROG, 40, pad_amp=0.42)
    t = susp2_end
    while t < end_start:
        g = 0.25 + 0.6 * (t - susp2_end) / max(1e-6, end_start - susp2_end)
        put(_note(23 + 12, 0.35, beat / 2), t, -0.2, g); t += beat / 2
    put(riser(2.4), end_start - 2.4, 0, 0.10)
    # resolução: G - A - D maior, cordas abertas e piano
    res = [(31, [43, 50, 55, 59, 67, 71]), (33, [45, 52, 57, 61, 69, 73]), (38, [50, 57, 62, 66, 69, 74, 78])]
    st = end_start
    for k, (bass, notes) in enumerate(res):
        d = 1.4 if k < 2 else total - st + 0.5
        put(strings([bass, bass + 12] + notes, d, 0.85, attack=0.5 if k else 0.3, release=1.0 if k < 2 else 2.5, seed=60 + k), st, 0)
        put(_note(bass, 0.5, d), st, -0.4)
        for j, m in enumerate(notes[2:]):
            put(_note(m + 12, 0.42, d), st + j * 0.18, 0.3)
        st += d if k < 2 else 0
    out = np.stack([L, R], 1)
    return out / (np.max(np.abs(out)) + 1e-9) * 0.8
