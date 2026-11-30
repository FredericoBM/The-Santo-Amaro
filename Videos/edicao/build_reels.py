#!/usr/bin/env python3
"""Monta o Reels de lançamento da edição de dezembro da Revista Rede360.

Uso: python3 build_reels.py <video_fonte> <pasta_paginas> <pasta_fontes> <pasta_trabalho> <saida.mp4> [capa.jpg]

O vídeo-fonte é Videos/video_completo.mp4 (as 8 partes unidas). Todos os tempos
abaixo estão em segundos no vídeo-fonte e foram tirados da transcrição + detecção
de silêncio. Se existir <pasta_paginas>/janeiro.jpg (anúncio da garrafinha), ela
entra automaticamente na fala sobre a edição de janeiro.
"""
import math, os, subprocess, sys, wave
import numpy as np
import pyloudnorm as pyln
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from piano import piano_track, SR

SRC, PAGES, FONTS, WORK, OUT = sys.argv[1:6]
COVER = sys.argv[6] if len(sys.argv) > 6 else None
os.makedirs(WORK, exist_ok=True)
W, H, FPS = 1080, 1920, 30

# ---------------------------------------------------------------- cortes da fala
SEGMENTS = [
    (4.04, 7.95),    # Você sabe quem mandou o primeiro cartão de Natal da história?
    (8.40, 9.30),    # Eu sei.
    (9.58, 10.45),   # E você
    (10.86, 12.85),  # vai saber hoje, à meia-noite.
    (16.95, 21.55),  # A edição de dezembro da Revista Rede360 está pronta.
    (31.05, 31.95),  # Na capa,
    (32.15, 33.50),  # Patrícia Marra.
    (38.84, 42.75),  # Não se abaixe para caber em lugar nenhum.
    (46.18, 49.95),  # Tem a Ana Amélia Paulino contando o que viu na Colômbia,
    (50.86, 53.05),  # de flores à pecuária.
    (53.38, 61.00),  # Tem a FACIEG ... comércio goiano.
    (63.22, 65.38),  # Tem a retrospectiva do ano.
    (74.52, 79.10),  # E a resposta do cartão de Natal também está lá. Não vou contar aqui.
    (79.75, 80.45),  # (sorriso, depois do "não vou contar aqui")
    (86.85, 88.45),  # Quer ler primeiro?
    (89.25, 90.62),  # Comenta DEZEMBRO
    (90.98, 93.62),  # aqui embaixo que eu mando pra você à meia-noite.
    (96.15, 97.18),  # E se você
    (97.36, 101.86), # quer estar na próxima edição de janeiro, já está aberta.
    (103.08, 104.55),# Me chama aqui no direct.
]
offs, acc = [], 0.0
for a, b in SEGMENTS:
    offs.append(acc); acc += b - a
SPEECH = acc
END_DUR, XF = 7.0, 0.5               # tela final e dissolve de entrada nela
TOTAL = SPEECH - XF + END_DUR
END_START = SPEECH - XF


def o(t):
    """Tempo no vídeo-fonte -> tempo no vídeo editado."""
    for (a, b), off in zip(SEGMENTS, offs):
        if t < a:
            return off
        if t <= b:
            return off + (t - a)
    return SPEECH

# ------------------------------------------------- imagens de apoio (páginas)
# (página, início no fonte, duração, entra em dissolve?, tela cheia desfocada?)
BROLL = [
    ("cartao", None, 2.9, False, True),        # gancho, abre o vídeo
    ("capa", 31.05, 2.6, True, False),         # "Na capa, Patrícia Marra"
    ("patricia", 38.84, 2.8, True, False),     # "Não se abaixe para caber"
    ("ana", 46.30, 2.0, True, False),          # Ana Amélia, Colômbia
    ("facieg", 53.45, 2.0, True, False),       # FACIEG, IA
    ("retro", 63.30, 2.0, True, False),        # Retrospectiva
    ("cartao", 77.10, 2.0, True, True),        # "não vou contar aqui" -> volta sorrindo
]
if os.path.exists(os.path.join(PAGES, "janeiro.jpg")):
    BROLL.append(("janeiro", 98.50, 2.6, True, False))   # "...próxima edição de janeiro"
DISS = 0.3

CREAM = (250, 240, 222)
GOLD = (214, 170, 72)          # #D6AA48


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def page_canvas(name, fullscreen):
    """Quadro estático 2x (2160x3840) da página, com fundo desfocado preenchendo a tela."""
    S = 2
    im = Image.open(os.path.join(PAGES, name + ".jpg")).convert("RGB")
    cw, ch = W * S, H * S
    sc = max(cw / im.width, ch / im.height)
    bg = im.resize((math.ceil(im.width * sc), math.ceil(im.height * sc)), Image.LANCZOS)
    bg = bg.crop(((bg.width - cw) // 2, (bg.height - ch) // 2, (bg.width - cw) // 2 + cw, (bg.height - ch) // 2 + ch))
    if fullscreen:
        # desfocada de propósito: reconhece-se o cartão, não se lê a resposta
        return bg.filter(ImageFilter.GaussianBlur(14))
    bg = bg.filter(ImageFilter.GaussianBlur(70))
    bg = Image.blend(bg, Image.new("RGB", bg.size, (46, 32, 20)), 0.45)
    pw = int(0.70 * cw)
    ph = int(im.height * pw / im.width)
    page = im.resize((pw, ph), Image.LANCZOS)
    x, y = (cw - pw) // 2, int(0.335 * ch - ph / 2)   # página acima da área da legenda
    sh = Image.new("L", bg.size, 0)
    ImageDraw.Draw(sh).rectangle((x + 10, y + 30, x + pw + 10, y + ph + 40), fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(40))
    bg.paste(Image.new("RGB", bg.size, (15, 10, 6)), (0, 0), sh)
    bg.paste(page, (x, y))
    return bg


def render_clip(frames_fn, nframes, path):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "14",
                          "-preset", "medium", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for i in range(nframes):
        p.stdin.write(frames_fn(i).tobytes())
    p.stdin.close(); p.wait()


def push(canvas, z):
    """Aproximação lenta e suave (subpixel) para o centro."""
    cw, ch = canvas.size
    s = cw / W / z
    cx, cy = cw / 2, ch / 2
    data = (s, 0, cx - s * W / 2, 0, s, cy - s * H / 2)
    return canvas.transform((W, H), Image.AFFINE, data, resample=Image.BICUBIC)


broll_inputs = []
for k, (name, src_t, dur, dissolve, full) in enumerate(BROLL):
    start = 0.0 if src_t is None else o(src_t)
    clip_dur = dur + (DISS if dissolve else 0) + DISS   # caudas para os dissolves
    n = round(clip_dur * FPS)
    canvas = page_canvas(name, full)
    path = os.path.join(WORK, f"broll_{k}_{name}.mp4")
    render_clip(lambda i: push(canvas, 1.0 + 0.03 * i / n), n, path)
    t_in = start - (DISS if dissolve else 0)
    broll_inputs.append((path, max(0.0, t_in), clip_dur, dissolve))
    print(f"apoio {name:9s} {start:6.2f}s -> {start + dur:6.2f}s")

# ------------------------------------------- tela final: preta, logo dourada, botão
crop = np.array(Image.open(os.path.join(PAGES, "editorial.jpg")).convert("RGB").crop((235, 58, 812, 200)), np.float32)
dist = np.sqrt(((crop - np.array(CREAM, np.float32)) ** 2).sum(-1))
alpha = np.clip((dist - 18) / 90, 0, 1)
fade_edge = np.ones_like(alpha)
for ax in (0, 1):
    m = alpha.shape[ax]; r = np.minimum(np.arange(m), np.arange(m)[::-1]) / 10
    fade_edge *= np.clip(r, 0, 1)[:, None] if ax == 0 else np.clip(r, 0, 1)[None, :]
alpha *= fade_edge
grad = np.linspace(0, 1, alpha.shape[0])[:, None, None]
top, bot = np.array([246, 222, 150]), np.array([184, 134, 46])
gold_rgb = (top * (1 - grad) + bot * grad) * np.ones_like(crop)
logo = Image.fromarray(np.dstack([gold_rgb, alpha * 255]).astype(np.uint8), "RGBA")
lw = 800
logo = logo.resize((lw, int(logo.height * lw / logo.width)), Image.LANCZOS)

yy = np.linspace(-1, 1, H)[:, None]; xx = np.linspace(-1, 1, W)[None, :]
glow = np.exp(-((xx / 0.9) ** 2 + ((yy + 0.08) / 0.5) ** 2))
bg_arr = np.array([10, 8, 6], np.float32) + glow[..., None] * np.array([34, 24, 12], np.float32)
end_bg = Image.fromarray(bg_arr.astype(np.uint8)).convert("RGBA")

f_line = font("g2.ttf", 60)        # Playfair Display SemiBold Italic
f_btn = font("g3.ttf", 50)         # Playfair Display SemiBold


def ctext(d, y, txt, f, fill):
    w = d.textlength(txt, font=f)
    d.text(((W - w) / 2, y), txt, font=f, fill=fill)


L_logo = Image.new("RGBA", (W, H)); L_logo.alpha_composite(logo, ((W - logo.width) // 2, 600))
L_txt = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(L_txt)
d.line((W / 2 - 150, 860, W / 2 + 150, 860), fill=GOLD + (255,), width=2)
ctext(d, 900, "Edição de dezembro,", f_line, (246, 236, 214, 255))
ctext(d, 980, "hoje, à meia-noite", f_line, (246, 236, 214, 255))
L_btn = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(L_btn)
bw, bh, by = 700, 124, 1150
btn = Image.new("RGBA", (bw, bh))
g = np.linspace(0, 1, bh)[:, None, None]
btn_arr = (np.array([236, 200, 112]) * (1 - g) + np.array([196, 150, 58]) * g) * np.ones((bh, bw, 3))
btn = Image.fromarray(np.dstack([btn_arr, np.full((bh, bw), 255)]).astype(np.uint8), "RGBA")
mask = Image.new("L", (bw, bh)); ImageDraw.Draw(mask).rounded_rectangle((0, 0, bw - 1, bh - 1), radius=bh // 2, fill=255)
btn.putalpha(mask)
sh = Image.new("L", (W, H)); ImageDraw.Draw(sh).rounded_rectangle(((W - bw) // 2, by + 10, (W + bw) // 2, by + bh + 14), radius=bh // 2, fill=120)
L_btn.paste((0, 0, 0, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(16)))
L_btn.alpha_composite(btn, ((W - bw) // 2, by))
d = ImageDraw.Draw(L_btn)
label = 'COMENTE “DEZEMBRO”'
bb = d.textbbox((0, 0), label, font=f_btn)
d.text(((W - (bb[2] - bb[0])) / 2 - bb[0], by + (bh - (bb[3] - bb[1])) / 2 - bb[1]), label, font=f_btn, fill=(30, 20, 10, 255))

end_n = round(END_DUR * FPS)


def end_frame(i):
    t = i / FPS
    im = end_bg.copy()
    for L, t0 in ((L_logo, 0.3), (L_txt, 1.1), (L_btn, 1.9)):
        a = min(1, max(0, (t - t0) / 0.9))
        if a > 0:
            L2 = L.copy(); L2.putalpha(L.getchannel("A").point(lambda v: int(v * a)))
            im = Image.alpha_composite(im, L2)
    canvas = im.convert("RGB").resize((W * 2, H * 2), Image.BICUBIC)
    return push(canvas, 1.0 + 0.025 * i / end_n)


end_path = os.path.join(WORK, "end.mp4")
render_clip(end_frame, end_n, end_path)

# ------------------------------------------------------------------- legendas
GO, CR = r"{\c&H48AAD6&}", r"{\c&HD6ECF6&}"     # ASS usa BGR: #D6AA48 / #F6ECD6
CAPS = [
    (4.04, 5.92, "Você sabe quem mandou o primeiro"),
    (5.92, 7.95, f"{GO}cartão de Natal{CR} da história?"),
    (8.40, 9.30, "Eu sei."),
    (9.58, 12.85, f"E você vai saber hoje, à {GO}meia-noite{CR}."),
    (16.95, 18.34, f"A edição de {GO}DEZEMBRO{CR}"),
    (18.34, 21.55, "da Revista Rede360 está pronta."),
    (31.05, 33.50, f"Na capa, {GO}Patrícia Marra{CR}."),
    (38.84, 42.75, "“Não se abaixe para caber em lugar nenhum.”"),
    (46.18, 49.95, "Tem a Ana Amélia Paulino contando o que viu na Colômbia,"),
    (50.86, 53.05, "de flores à pecuária."),
    (53.38, 57.00, "Tem a FACIEG mostrando como a inteligência artificial"),
    (57.00, 61.00, "saiu do Vale do Silício e chegou ao comércio goiano."),
    (63.22, 65.38, "Tem a retrospectiva do ano."),
    (74.52, 77.75, f"E a resposta do {GO}cartão de Natal{CR} também está lá."),
    (77.85, 79.10, "Não vou contar aqui."),
    (86.85, 88.45, "Quer ler primeiro?"),
    (89.25, 90.62, f"Comenta {GO}DEZEMBRO{CR}"),
    (90.98, 93.62, f"aqui embaixo que eu mando pra você à {GO}meia-noite{CR}."),
    (96.15, 100.70, "E se você quer estar na próxima edição de janeiro,"),
    (100.70, 101.86, "já está aberta."),
    (103.08, 104.55, "Me chama aqui no direct."),
]
# texto fixo na tela durante o CTA
CTA = (89.25, 93.62)


def ts(t):
    cs = round(t * 100)
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


ass = os.path.join(WORK, "legendas.ass")
with open(ass, "w", encoding="utf-8") as f:
    f.write(f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Fala,Crimson Text SemiBold,90,&H00D6ECF6,&H00D6ECF6,&H40140C06,&H40140C06,0,1,0,0,100,100,0.5,0,1,2.2,0,5,140,140,0,1
Style: CTA,Playfair Display SemiBold,74,&H0048AAD6,&H0048AAD6,&H40140C06,&H40140C06,0,0,0,0,100,100,2,0,1,2,0,5,90,90,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""")
    for a, b, txt in CAPS:
        s, e = o(a), min(o(b), SPEECH - 0.05)
        halo = txt.replace(GO, "").replace(CR, "")
        over_page = any(t_in < e and s < t_in + d for _, t_in, d, _ in broll_inputs)
        hb, ha = ("30", "38") if over_page else ("22", "68")
        f.write(f"Dialogue: 0,{ts(s)},{ts(e)},Fala,,0,0,0,,{{\\pos(540,1248)\\fad(120,120)\\1a&HFF&\\bord{hb}\\3c&H120A05&\\3a&H{ha}&\\blur28}}{halo}\n")
        f.write(f"Dialogue: 1,{ts(s)},{ts(e)},Fala,,0,0,0,,{{\\pos(540,1248)\\fad(120,120)\\blur1.5}}{txt}\n")
    s, e = o(CTA[0]), o(CTA[1]) + 0.25
    cta = r'COMENTE “DEZEMBRO”\N{\fs50\c&HD6ECF6&}E RECEBA O LINK À MEIA-NOITE'
    cta_halo = r'COMENTE “DEZEMBRO”\N{\fs50}E RECEBA O LINK À MEIA-NOITE'
    f.write(f"Dialogue: 0,{ts(s)},{ts(e)},CTA,,0,0,0,,{{\\pos(540,430)\\fad(250,200)\\1a&HFF&\\bord26\\3c&H120A05&\\3a&H50&\\blur26}}{cta_halo}\n")
    f.write(f"Dialogue: 1,{ts(s)},{ts(e)},CTA,,0,0,0,,{{\\pos(540,430)\\fad(250,200)\\blur1}}{cta}\n")

# ------------------------------------------------------------------------ áudio
def run(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def read_wav(p):
    with wave.open(p) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float64) / 32768
        return x.reshape(-1, w.getnchannels())


def write_wav(p, x):
    with wave.open(p, "w") as w:
        w.setnchannels(x.shape[1]); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


# voz: cortes + limpeza leve de ruído + EQ/compressão suaves
afc = [f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.025,afade=t=out:st={b - a - 0.05:.3f}:d=0.05[a{k}]"
       for k, (a, b) in enumerate(SEGMENTS)]
afc.append("".join(f"[a{k}]" for k in range(len(SEGMENTS))) + f"concat=n={len(SEGMENTS)}:v=0:a=1,"
           "aresample=48000,afftdn=nr=10:nf=-50:tn=1,highpass=f=80,lowpass=f=14000,"
           "equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1.2:g=1.5,"
           "acompressor=threshold=-22dB:ratio=2.5:attack=8:release=150:makeup=2,pan=stereo|c0=c0|c1=c0[v]")
voice_wav = os.path.join(WORK, "voz.wav")
run("-i", SRC, "-filter_complex", ";".join(afc), "-map", "[v]", "-ar", str(SR), voice_wav)
voice = read_wav(voice_wav)
meter = pyln.Meter(SR)
voice *= 10 ** ((-14.0 - meter.integrated_loudness(voice)) / 20)          # voz em -14 LUFS

n = int(TOTAL * SR)
voice = np.vstack([voice, np.zeros((max(0, n - len(voice)), 2))])[:n]

# trilha: piano original + reverberação de sala
music = piano_track(TOTAL)
ir_t = np.arange(int(2.4 * SR)) / SR
rng = np.random.default_rng(3)
ir = rng.normal(0, 1, (len(ir_t), 2)) * np.exp(-ir_t / 0.55)[:, None]
ir[:, :] = np.array([np.convolve(ir[:, c], np.ones(24) / 24, "same") for c in range(2)]).T   # cauda mais escura
nf = 1 << int(np.ceil(np.log2(len(music) + len(ir))))
wet = np.stack([np.fft.irfft(np.fft.rfft(music[:, c], nf) * np.fft.rfft(ir[:, c], nf), nf)[:len(music)] for c in range(2)], 1)
music = music + 0.28 * wet / (np.max(np.abs(wet)) + 1e-9)
music = music[:n]
music *= 10 ** ((-34.0 - meter.integrated_loudness(music)) / 20)         # ~20 dB abaixo da voz

t = np.arange(n) / SR
rise = np.clip((t - (END_START - 0.6)) / 1.8, 0, 1)
gain_db = rise * 18.0                            # sobe ~18 dB na tela final (~-17 LUFS)
env = 10 ** (gain_db / 20)
env *= np.clip(t / 1.2, 0, 1)                    # entrada suave
env *= np.clip((TOTAL - t) / 3.0, 0, 1) ** 1.5   # fade final
mix = voice + music * env[:, None]
mix_wav = os.path.join(WORK, "mix.wav")
write_wav(mix_wav, mix / max(1.0, np.max(np.abs(mix)) / 0.98))
print(f"voz: {meter.integrated_loudness(voice[:int(SPEECH * SR)]):.1f} LUFS | "
      f"música sob a voz: {meter.integrated_loudness(music[:int(SPEECH * SR)] * env[:int(SPEECH * SR), None]):.1f} LUFS | "
      f"música na tela final: {meter.integrated_loudness(music[int(END_START * SR) + SR:] * env[int(END_START * SR) + SR:, None]):.1f} LUFS")

# --------------------------------------------------------------------- vídeo
GRADE = ("colortemperature=temperature=5000:mix=0.55:pl=0.4,"
         "curves=all='0/0.03 0.5/0.52 1/0.98',colorbalance=rh=0.02:bh=-0.03,eq=saturation=0.94")
inputs = ["-i", SRC]
fc = []
for k, (a, b) in enumerate(SEGMENTS):
    fc.append(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS[v{k}]")
fc.append("".join(f"[v{k}]" for k in range(len(SEGMENTS))) + f"concat=n={len(SEGMENTS)}:v=1:a=0[vc]")
fc.append(f"[vc]scale={W}:{H}:flags=lanczos,fps={FPS},{GRADE},format=yuv420p[base0]")
last = "base0"
for k, (path, t_in, dur, dissolve) in enumerate(broll_inputs):
    idx = 1 + k
    inputs += ["-i", path]
    fades = f"fade=t=out:st={dur - DISS:.3f}:d={DISS}:alpha=1"
    if dissolve:
        fades = f"fade=t=in:st=0:d={DISS}:alpha=1," + fades
    fc.append(f"[{idx}:v]format=yuva420p,{fades},setpts=PTS-STARTPTS+{t_in:.3f}/TB[b{k}]")
    fc.append(f"[{last}][b{k}]overlay=eof_action=pass:enable='between(t,{t_in:.3f},{t_in + dur:.3f})'[o{k}]")
    last = f"o{k}"
fontsdir = FONTS.replace(":", r"\:")
fc.append(f"[{last}]ass={ass}:fontsdir={fontsdir},trim=0:{SPEECH},setpts=PTS-STARTPTS[main]")
end_idx = 1 + len(broll_inputs)
inputs += ["-i", end_path, "-i", mix_wav]
fc.append(f"[{end_idx}:v]fps={FPS},format=yuv420p[endv]")
fc.append(f"[main][endv]xfade=transition=fade:duration={XF}:offset={END_START:.3f},"
          f"vignette=angle=PI/5.5,fade=t=out:st={TOTAL - 1.2:.3f}:d=1.2[vout]")
fc.append(f"[{end_idx + 1}:a]alimiter=limit=0.84:level=false[aout]")

cmd = ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc),
       "-map", "[vout]", "-map", "[aout]", "-c:v", "libx264", "-preset", "slow", "-crf", "18",
       "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "aac", "-b:a", "192k",
       "-ar", "48000", "-movflags", "+faststart", "-t", f"{TOTAL:.3f}", OUT]
print(f"fala editada: {SPEECH:.2f}s | total: {TOTAL:.2f}s")
subprocess.run(cmd, check=True)

# ------------------------------------------------------- imagem de capa do Reels
if COVER:
    SMILE = 10.25                                   # sorriso aberto em "e você vai saber"
    frame = os.path.join(WORK, "sorriso.png")
    run("-ss", str(SMILE), "-i", SRC, "-frames:v", "1", "-vf",
        f"scale={W}:{H}:flags=lanczos,{GRADE},vignette=angle=PI/5.5", frame)
    im = Image.open(frame).convert("RGBA")
    g = np.clip((np.arange(H) - 1050) / 600, 0, 1) ** 1.4 * 200
    shade = Image.fromarray(np.dstack([np.full((H, W, 3), (14, 9, 5)), np.repeat(g[:, None], W, 1)]).astype(np.uint8), "RGBA")
    im = Image.alpha_composite(im, shade)
    L = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(L)
    f_big = font("g2.ttf", 106); f_sm = font("g1.ttf", 40)
    ctext(d, 1290, "REVISTA  REDE360", f_sm, (246, 236, 214, 235))
    ctext(d, 1352, "Edição de dezembro", f_big, GOLD + (255,))
    d.line((W / 2 - 140, 1525, W / 2 + 140, 1525), fill=GOLD + (255,), width=3)
    glow = L.filter(ImageFilter.GaussianBlur(14)).getchannel("A").point(lambda v: int(v * 0.55))
    im.paste((10, 6, 2, 255), (0, 0), glow)
    im = Image.alpha_composite(im, L)
    im.convert("RGB").save(COVER, quality=95)
    print("capa:", COVER)
