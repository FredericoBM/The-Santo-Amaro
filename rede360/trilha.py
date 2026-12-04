"""Trilha instrumental original e crescente (pad + arpejo + pulso), gerada por síntese.
Saída: WAV estéreo 44.1 kHz com a duração do vídeo."""
import numpy as np, wave, sys
SR = 44100
DUR = float(sys.argv[2]) if len(sys.argv) > 2 else 44.9
out = sys.argv[1]
N = int(SR * DUR)
t = np.arange(N) / SR
rng = np.random.default_rng(7)

def hz(m): return 440.0 * 2 ** ((m - 69) / 12)
# Progressão em Lá menor: Am - F - C - G  (2 s por acorde, ciclo de 8 s)
chords = [[57, 60, 64], [53, 57, 60], [48, 55, 64], [55, 59, 62]]
bass = [45, 41, 48, 43]
CH = 2.0

def env_lin(x, a, b):  # rampa 0..1 entre a e b
    return np.clip((x - a) / (b - a), 0, 1)

# intensidade global crescente
grow = 0.35 + 0.65 * env_lin(t, 0, 38) ** 1.3
L = np.zeros(N); R = np.zeros(N)

# PAD: harmônicos cujo brilho cresce com o tempo
bright = 0.15 + 0.85 * env_lin(t, 0, 40)
for i in range(int(np.ceil(DUR / CH))):
    s0 = int(i * CH * SR); s1 = min(N, int((i + 1) * CH * SR + 0.6 * SR))
    if s0 >= N: break
    tt = t[s0:s1] - t[s0]
    seg_len = s1 - s0
    e = np.minimum(1, tt / 0.5) * np.exp(-np.maximum(0, tt - CH) / 0.25)
    for n in chords[i % 4]:
        for det, pan in ((-0.07, 0.3), (0.07, 0.7)):
            f = hz(n + 12) * (1 + det / 100)
            sig = np.zeros(seg_len)
            for h in range(1, 7):
                sig += (bright[s0:s1] ** (h - 1)) / h * np.sin(2 * np.pi * f * h * tt + h)
            L[s0:s1] += sig * e * (1 - pan) * 0.06
            R[s0:s1] += sig * e * pan * 0.06
    # baixo sustentado (entra aos 8 s)
    b = np.sin(2 * np.pi * hz(bass[i % 4]) * tt) * e * 0.10 * env_lin(t[s0:s1], 7, 12)
    L[s0:s1] += b; R[s0:s1] += b

# ARPEJO em colcheias (entra aos 12 s, cresce)
step = 60 / 96 / 2  # 96 bpm, colcheias
k = 0
while k * step < DUR - 2.5:
    st = k * step
    if st >= 12:
        ci = int(st // CH) % 4
        notes = chords[ci] + [chords[ci][0] + 12]
        m = notes[k % 4] + 24
        s0 = int(st * SR); s1 = min(N, s0 + int(0.6 * SR))
        tt = t[s0:s1] - st
        p = (np.sin(2 * np.pi * hz(m) * tt) + 0.3 * np.sin(4 * np.pi * hz(m) * tt)) * np.exp(-tt / 0.18)
        amp = 0.035 * env_lin(st, 12, 30) + 0.01
        pan = 0.5 + 0.35 * np.sin(k * 0.9)
        L[s0:s1] += p * amp * (1 - pan); R[s0:s1] += p * amp * pan
    k += 1

# PULSO grave (kick suave) a partir dos 22 s, para no fechamento
beat = 60 / 96
k = 0
while k * beat < DUR:
    st = k * beat
    if 22 <= st < 41.5:
        s0 = int(st * SR); s1 = min(N, s0 + int(0.35 * SR)); tt = t[s0:s1] - st
        f = 55 + 60 * np.exp(-tt / 0.03)
        kk = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.12) * 0.16 * env_lin(st, 22, 32)
        L[s0:s1] += kk; R[s0:s1] += kk
    k += 1

# RISER suave antes da mensagem principal (28-30 s) e antes do encerramento (40.5-42 s)
for a, b in ((28.0, 30.4), (40.4, 42.0)):
    s0, s1 = int(a * SR), int(b * SR)
    nz = rng.standard_normal(s1 - s0)
    nz = np.convolve(nz, np.ones(8) / 8, mode="same")
    e = env_lin(t[s0:s1], a, b) ** 2
    L[s0:s1] += nz * e * 0.05; R[s0:s1] += nz[::-1] * e * 0.05

# IMPACTO de abertura e de assinatura (sub + brilho)
for st, amp in ((0.0, 0.35), (42.0, 0.45)):
    s0 = int(st * SR); s1 = min(N, s0 + int(2.8 * SR)); tt = t[s0:s1] - st
    hit = np.sin(2 * np.pi * 41 * tt) * np.exp(-tt / 0.6) * amp
    shine = sum(np.sin(2 * np.pi * hz(m) * tt) for m in (81, 88, 93)) * np.exp(-tt / 1.0) * amp * 0.12
    L[s0:s1] += hit + shine; R[s0:s1] += hit + shine

# acorde final sustentado no encerramento
s0 = int(42.0 * SR); tt = t[s0:] - 42.0
for n in (57, 64, 69, 72, 76):
    v = np.sin(2 * np.pi * hz(n) * tt) * np.exp(-tt / 2.5) * 0.05
    L[s0:] += v; R[s0:] += v

L *= grow; R *= grow
# eco estéreo simples (sensação de espaço)
for d, g in ((0.23, 0.25), (0.37, 0.18)):
    D = int(d * SR)
    L[D:] += R[:-D] * g; R[D:] += L[:-D] * g
# fade final
fo = env_lin(t, DUR, DUR - 1.2)
L *= fo; R *= fo
mx = max(np.abs(L).max(), np.abs(R).max())
st = np.stack([L, R], 1) / mx * 0.9
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype("<i2").tobytes())
print("ok", out)
