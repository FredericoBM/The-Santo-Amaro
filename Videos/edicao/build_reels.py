#!/usr/bin/env python3
"""Monta o Reels de lançamento da edição de dezembro da Revista Rede360.

Uso: python3 build_reels.py <video_fonte> <pasta_paginas> <pasta_fontes> <pasta_trabalho> <saida.mp4>

O vídeo-fonte é Videos/video_completo.mp4 (as 8 partes unidas). Todos os tempos
abaixo estão em segundos no vídeo-fonte e foram tirados da transcrição + detecção
de silêncio.
"""
import math, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SRC, PAGES, FONTS, WORK, OUT = sys.argv[1:6]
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
    ("cartao", 77.10, 2.0, True, True),        # "não vou contar aqui"
]
DISS = 0.3

CREAM = (250, 240, 222)


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def page_canvas(name, fullscreen):
    """Quadro estático 2x (2160x3840) da página."""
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

# ------------------------------------------------------------------ tela final
logo = Image.open(os.path.join(PAGES, "editorial.jpg")).convert("RGB").crop((235, 58, 812, 200))
lw = 820
logo = logo.resize((lw, int(logo.height * lw / logo.width)), Image.LANCZOS)
lmask = Image.new("L", logo.size, 255)
ImageDraw.Draw(lmask).rectangle((0, 0, logo.width - 1, logo.height - 1), outline=0, width=1)
lmask = Image.new("L", logo.size, 0)
ImageDraw.Draw(lmask).rectangle((14, 14, logo.width - 14, logo.height - 14), fill=255)
lmask = lmask.filter(ImageFilter.GaussianBlur(10))

end_bg = Image.new("RGB", (W, H), CREAM)
yy = np.linspace(-1, 1, H)[:, None]; xx = np.linspace(-1, 1, W)[None, :]
r = np.sqrt(xx ** 2 * 0.8 + yy ** 2 * 0.55)
shade = np.clip(1 - 0.10 * r ** 2, 0, 1)
arr = (np.array(end_bg, np.float32) * shade[..., None]).astype(np.uint8)
end_bg = Image.fromarray(arr)
lx, ly = (W - logo.width) // 2, 560
end_bg.paste(logo, (lx, ly), lmask)

GOLD, BROWN = (190, 145, 52), (70, 48, 30)
f_sub = font("f1.ttf", 58)      # Crimson Text Italic
f_cta = font("f2.ttf", 104)     # Crimson Text SemiBold Italic
f_small = font("f1.ttf", 50)


def ctext(d, y, txt, f, fill):
    w = d.textlength(txt, font=f)
    d.text(((W - w) / 2, y), txt, font=f, fill=fill)


layers = []
for draw_fn in [
    lambda d: (d.line((W / 2 - 170, 860, W / 2 + 170, 860), fill=GOLD, width=3),
               ctext(d, 890, "Edição de Dezembro · 2026", f_sub, BROWN)),
    lambda d: (ctext(d, 1060, "Comente", f_small, BROWN),
               ctext(d, 1120, "DEZEMBRO", f_cta, GOLD),
               ctext(d, 1260, "e receba à meia-noite", f_small, BROWN)),
]:
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); draw_fn(ImageDraw.Draw(L)); layers.append(L)

end_n = round(END_DUR * FPS)


def end_frame(i):
    t = i / FPS
    im = end_bg.copy().convert("RGBA")
    for L, t0 in zip(layers, (0.9, 1.8)):
        a = min(1, max(0, (t - t0) / 0.8))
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

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""")
    for a, b, txt in CAPS:
        s, e = o(a), min(o(b), SPEECH - 0.05)
        # halo escuro desfocado (sombra suave) + texto
        halo = txt.replace(GO, "").replace(CR, "")
        over_page = any(t_in < e and s < t_in + d for _, t_in, d, _ in broll_inputs)
        hb, ha = ("30", "38") if over_page else ("22", "68")
        f.write(f"Dialogue: 0,{ts(s)},{ts(e)},Fala,,0,0,0,,{{\\pos(540,1248)\\fad(120,120)\\1a&HFF&\\bord{hb}\\3c&H120A05&\\3a&H{ha}&\\blur28}}{halo}\n")
        f.write(f"Dialogue: 1,{ts(s)},{ts(e)},Fala,,0,0,0,,{{\\pos(540,1248)\\fad(120,120)\\blur1.5}}{txt}\n")

# ---------------------------------------------------------------------- trilha
SR = 48000
n = int((TOTAL + 0.5) * SR)
t = np.arange(n) / SR
music = np.zeros(n)
# progressão quente e lenta: Dmaj9 - Bm7 - Gmaj7 - A6/9  (4 s cada)
chords = [[50, 57, 62, 66, 69, 76], [47, 54, 59, 62, 66, 69], [43, 50, 55, 59, 62, 66], [45, 52, 57, 61, 64, 71]]
mid = lambda m: 440 * 2 ** ((m - 69) / 12)
CH = 4.0
for k in range(int(TOTAL / CH) + 2):
    notes = chords[k % 4]; st = k * CH
    i0 = int(st * SR); i1 = min(n, int((st + CH + 1.5) * SR))
    if i0 >= n: break
    tt = t[i0:i1] - st
    env = np.clip(tt / 1.2, 0, 1) * np.clip((CH + 1.5 - tt) / 1.5, 0, 1)
    for m in notes:
        fr = mid(m)
        tone = np.sin(2 * np.pi * fr * tt) + 0.25 * np.sin(2 * np.pi * 2 * fr * tt + 0.3) + 0.08 * np.sin(2 * np.pi * 3 * fr * tt)
        music[i0:i1] += 0.05 * env * tone * (1 + 0.15 * np.sin(2 * np.pi * 0.3 * tt + m))
    # notas de piano suaves no arpejo
    for j, m in enumerate([notes[3] + 12, notes[4] + 12, notes[5] + 12, notes[4] + 12]):
        ps = st + j * 1.0; p0 = int(ps * SR)
        if p0 >= n: break
        L = min(n - p0, int(3.0 * SR)); pt = np.arange(L) / SR; fr = mid(m)
        pl = (np.sin(2 * np.pi * fr * pt) + 0.3 * np.sin(4 * np.pi * fr * pt)) * np.exp(-pt * 2.2) * np.clip(pt / 0.01, 0, 1)
        music[p0:p0 + L] += 0.045 * pl
music /= np.max(np.abs(music)) + 1e-9
# volume: discreto sob a voz, sobe na tela final, fade final
end_start = SPEECH - XF
vol = np.where(t < end_start - 0.8, 0.13, np.clip(0.13 + (t - (end_start - 0.8)) / 1.6 * 0.6, 0.13, 0.73))
vol *= np.clip(t / 1.0, 0, 1)
vol *= np.clip((TOTAL - t) / 2.5, 0, 1)
music = music * vol
mwav = os.path.join(WORK, "musica_raw.wav")
with wave.open(mwav, "w") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((np.clip(music, -1, 1) * 32767 * 0.9).astype(np.int16).tobytes())

# --------------------------------------------------------------------- ffmpeg
GRADE = ("colortemperature=temperature=5000:mix=0.55:pl=0.4,"
         "curves=all='0/0.03 0.5/0.52 1/0.98',colorbalance=rh=0.02:bh=-0.03,eq=saturation=0.94")
inputs = ["-i", SRC]
fc = []
for k, (a, b) in enumerate(SEGMENTS):
    fc.append(f"[0:v]trim={a}:{b},setpts=PTS-STARTPTS[v{k}]")
    fc.append(f"[0:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.025,afade=t=out:st={b - a - 0.05:.3f}:d=0.05[a{k}]")
fc.append("".join(f"[v{k}][a{k}]" for k in range(len(SEGMENTS))) + f"concat=n={len(SEGMENTS)}:v=1:a=1[vc][ac]")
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
inputs += ["-i", end_path, "-i", mwav]
fc.append(f"[{end_idx}:v]fps={FPS},format=yuv420p[endv]")
fc.append(f"[main][endv]xfade=transition=fade:duration={XF}:offset={SPEECH - XF:.3f},"
          f"vignette=angle=PI/5.5,fade=t=out:st={TOTAL - 1.0:.3f}:d=1.0[vout]")
fc.append("[ac]highpass=f=80,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120,"
          f"apad=whole_dur={TOTAL:.3f}[voice]")
fc.append(f"[{end_idx + 1}:a]aformat=sample_rates=48000:channel_layouts=stereo,"
          "aecho=0.8:0.6:60|110:0.3|0.2,lowpass=f=7000[mus]")
fc.append("[voice]aformat=sample_rates=48000:channel_layouts=stereo[vo];"
          "[vo][mus]amix=inputs=2:duration=first:normalize=0,"
          f"loudnorm=I=-14:TP=-1.5:LRA=9,atrim=0:{TOTAL:.3f}[aout]")

cmd = ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(fc),
       "-map", "[vout]", "-map", "[aout]", "-c:v", "libx264", "-preset", "slow", "-crf", "18",
       "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "aac", "-b:a", "192k",
       "-ar", "48000", "-movflags", "+faststart", "-t", f"{TOTAL:.3f}", OUT]
print(f"fala editada: {SPEECH:.2f}s | total: {TOTAL:.2f}s")
subprocess.run(cmd, check=True)
