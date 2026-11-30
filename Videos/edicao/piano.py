"""Trilha original de piano solo (composta e sintetizada aqui, sem direitos de terceiros).

Ré maior, ~66 bpm: acompanhamento em arpejo na mão esquerda e uma melodia simples na direita.
"""
import numpy as np

SR = 48000


def _midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def _note(m, vel, dur, sr=SR):
    """Nota de piano: parciais levemente inarmônicas, duas cordas, ataque de martelo."""
    f0 = _midi(m)
    n = int((dur + 0.4) * sr)
    t = np.arange(n) / sr
    B = 0.00025 * (1 + (m - 60) / 40)          # inarmonicidade
    base_decay = 3.2 * 2 ** (-(m - 60) / 24)    # graves soam mais tempo
    out = np.zeros(n)
    bright = 0.55 + 0.45 * vel
    for k in range(1, 11):
        fk = k * f0 * np.sqrt(1 + B * k * k)
        if fk > 9000:
            break
        amp = (1 / k ** 1.35) * bright ** (k - 1)
        tau = base_decay / (1 + 0.55 * (k - 1))
        for det in (-0.0004, 0.0004):            # duas cordas, ~0,7 cents
            out += amp * np.sin(2 * np.pi * fk * (1 + det) * t + k) * np.exp(-t / tau)
    # duas fases de decaimento (prompt + residual), como num piano real
    out *= 0.65 * np.exp(-t / (0.25 * base_decay)) + 0.35
    att = np.clip(t / 0.004, 0, 1)
    rel = np.clip((dur + 0.4 - t) / 0.4, 0, 1)    # abafador soltando
    thump = np.exp(-t / 0.012) * np.sin(2 * np.pi * 140 * t) * 0.04  # martelo
    return (out * att * rel + thump * att) * vel * 0.12


# progressão (acorde por compasso): baixo, notas do arpejo, melodia (tempo, nota, duração em tempos)
BARS = [
    (38, [50, 57, 62, 66], [(0, 74, 2), (2, 73, 1), (3, 71, 1)]),          # D
    (37, [45, 52, 57, 64], [(0, 69, 3), (3, 71, 1)]),                       # A/C#
    (35, [47, 54, 59, 62], [(0, 66, 2), (2, 69, 2)]),                       # Bm
    (31, [43, 50, 55, 59], [(0, 67, 3), (3, 66, 1)]),                       # G
    (30, [42, 50, 54, 57], [(0, 64, 2), (2, 66, 1), (3, 69, 1)]),           # D/F#
    (31, [43, 50, 55, 59], [(0, 71, 2), (2, 69, 2)]),                       # G
    (40, [52, 55, 59, 62], [(0, 67, 2), (2, 66, 1), (3, 64, 1)]),           # Em7
    (33, [45, 52, 57, 61], [(0, 64, 3), (3, 62, 1)]),                       # A
]


def piano_track(total_sec, bpm=66, seed=7):
    rng = np.random.default_rng(seed)
    beat = 60 / bpm
    bar = 4 * beat
    n = int((total_sec + 3) * SR)
    L = np.zeros(n); R = np.zeros(n)

    def put(sig, start, pan):
        i = max(0, int(start * SR))
        if i >= n:
            return
        j = min(n, i + len(sig))
        L[i:j] += sig[: j - i] * (1 - 0.35 * pan)
        R[i:j] += sig[: j - i] * (1 + 0.35 * pan)

    k = 0
    while k * bar < total_sec + bar:
        bass, arp, mel = BARS[k % len(BARS)]
        st = k * bar
        hum = lambda: rng.normal(0, 0.008)                     # leve humanização
        put(_note(bass, 0.38, bar * 1.05), st + abs(hum()), -0.5)
        pattern = [0, 1, 2, 3, 2, 1, 2, 3]                     # colcheias
        for e, idx in enumerate(pattern):
            v = 0.32 + (0.06 if e % 2 == 0 else 0) + rng.uniform(-0.03, 0.03)
            put(_note(arp[idx], v, bar - e * beat / 2 + 0.2), st + e * beat / 2 + hum(), -0.15 + 0.1 * idx)
        for b, m, d in mel:
            put(_note(m, 0.5 + rng.uniform(-0.04, 0.04), d * beat + 0.3), st + b * beat + hum(), 0.35)
        k += 1
    st = np.stack([L, R], 1)
    return st / (np.max(np.abs(st)) + 1e-9) * 0.8
