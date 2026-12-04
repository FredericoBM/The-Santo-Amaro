"""Edição REDE360 – vídeo vertical 9:16 (1080x1920), estilo jornalístico.
Uso: python3 render.py <video_concatenado.mp4> <words.json> <saida_video_sem_audio.mp4> [logo.png]
Todos os elementos gráficos são desenhados aqui (preto, branco e dourado)."""
import json, math, subprocess, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SRC, WORDS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
LOGO = sys.argv[4] if len(sys.argv) > 4 and os.path.exists(sys.argv[4]) else None
W, H, FPS = 1080, 1920, 30
SW, SH = 512, 910
DUR = 44.9
NF = int(round(DUR * FPS))

GOLD = (212, 175, 55)
GOLD_L = (240, 208, 110)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

FD = "/usr/share/fonts/opentype/inter/"
SERIF_BI = "/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf"
SERIF_I = "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"
_fc = {}
def F(name, size):
    k = (name, size)
    if k not in _fc:
        path = name if name.startswith("/") else FD + name
        _fc[k] = ImageFont.truetype(path, size)
    return _fc[k]

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x):  # easeInOutCubic
    x = clamp(x)
    return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def eout(x):
    x = clamp(x); return 1 - (1 - x) ** 3
def lerp(a, b, x): return a + (b - a) * x
def fade(t, a, b, fi=0.25, fo=0.2):
    if t < a or t > b: return 0.0
    return clamp((t - a) / fi) * clamp((b - t) / fo)

# ---------------------------------------------------------------- transcrição
raw = json.load(open(WORDS))
words = []
i = 0
while i < len(raw):
    s, e, w = raw[i]
    # correções do reconhecimento automático
    if w.lower().startswith("rei") and i + 2 < len(raw) and raw[i + 2][2].startswith("360"):
        words.append([s, raw[i + 2][1], "REDE360"]); i += 3; continue
    w = {"reconhecimentos,": "reconhecimento,", "autoridades.": "autoridade."}.get(w, w)
    words.append([s, e, w]); i += 1
words[0][0] = 0.25  # "Você" começa ~0.25 s (whisper colou ao 0)

KEY = {"melhor", "produto", "serviço", "ninguém", "marca", "oportunidades", "perdendo",
       "4", "dezembro", "mundial", "propaganda", "anunciar", "aparecer", "construir",
       "reconhecimento", "confiança", "conquistar", "espaço", "mercado", "2027",
       "despercebida", "rede360", "informação", "posicionamento", "autoridade"}
def is_key(w): return w.lower().strip(",.?!") in KEY

# blocos de legenda (máx. ~18 caracteres / 3 palavras, quebra em pontuação)
chunks, cur = [], []
for wd in words:
    cur.append(wd)
    txt = " ".join(x[2] for x in cur)
    if wd[2][-1] in ",.?!" or len(cur) >= 3 or len(txt) >= 16:
        chunks.append(cur); cur = []
if cur: chunks.append(cur)
for k, c in enumerate(chunks):
    nxt = chunks[k + 1][0][0] if k + 1 < len(chunks) else DUR
    c_end = min(nxt, c[-1][1] + 0.6)
    chunks[k] = (c[0][0], c_end, c)

# ---------------------------------------------------------------- roteiro
# (início, fim, tipo)  -> cortes secos entre plano da apresentadora e artes de apoio
CARDS = [
    (8.15, 11.95, "oportunidades"),
    (11.95, 15.0, "calendario"),
    (22.2, 24.9, "reconhecimento"),
    (26.75, 29.4, "espaco"),
]
def card_at(t):
    for a, b, k in CARDS:
        if a <= t < b: return a, b, k
    return None

CAPTIONS_OFF = [(0, 3.0), (30.6, 42.0), (42.0, 99)]  # há texto de tela próprio
def caps_on(t): return not any(a <= t < b for a, b in CAPTIONS_OFF)

FACE = (0.455, 0.40)  # centro aproximado do rosto (fração do quadro)
def zoom_at(t):
    if t < 3: return lerp(1.0, 1.20, ease(t / 3))               # zoom suave de abertura
    if t < 8.15: return lerp(1.20, 1.12, ease((t - 3) / 5.15))
    if t < 15: return 1.10
    if t < 22.2: return lerp(1.0, 1.18, ease((t - 15) / 7.2))   # retorno com aproximação
    if t < 30.6: return 1.24                                     # plano fechado entre artes
    if t < 38.0: return lerp(1.04, 1.12, (t - 30.6) / 7.4)
    if t < 42: return lerp(1.16, 1.32, ease((t - 38) / 4))      # rosto em destaque
    return 1.32

# ---------------------------------------------------------------- utilidades de desenho
def vgrad(h, top_a, bot_a, w=W):
    a = np.linspace(top_a, bot_a, h)[:, None].repeat(w, 1)
    m = np.zeros((h, w, 4), np.uint8); m[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(m, "RGBA")

yy, xx = np.mgrid[0:H, 0:W]
_d = np.sqrt(((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H * 0.42) / (H * 0.62)) ** 2)
VIG = np.clip((_d - 0.55) / 0.6, 0, 1)[..., None] ** 1.6  # vinheta

def text_w(d, s, f): return d.textlength(s, font=f)

def draw_text(img, xy, s, f, fill, anchor="mm", shadow=True, alpha=1.0, stroke=0):
    if alpha <= 0: return
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    if shadow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
        ds.text((xy[0], xy[1] + 5), s, font=f, fill=(0, 0, 0, 200), anchor=anchor,
                stroke_width=stroke + 6, stroke_fill=(0, 0, 0, 200))
        sh = sh.filter(ImageFilter.GaussianBlur(8))
        lay = Image.alpha_composite(lay, sh); d = ImageDraw.Draw(lay)
    d.text(xy, s, font=f, fill=fill + (255,), anchor=anchor, stroke_width=stroke,
           stroke_fill=(0, 0, 0, 255))
    if alpha < 1:
        a = np.array(lay); a[..., 3] = (a[..., 3] * alpha).astype(np.uint8); lay = Image.fromarray(a)
    img.alpha_composite(lay)

def gold_rule(d, cx, y, half, alpha=1.0, th=3):
    d.line([(cx - half, y), (cx + half, y)], fill=GOLD + (int(255 * alpha),), width=th)

def tag(img, cx, y, s, alpha=1.0, size=34):
    """etiqueta jornalística: caixa dourada, texto preto"""
    f = F("Inter-Bold.otf", size); d = ImageDraw.Draw(img)
    tw = text_w(d, s, f); pad = 22
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    dl.rectangle([cx - tw / 2 - pad, y - size * 0.85, cx + tw / 2 + pad, y + size * 0.85],
                 fill=GOLD + (int(255 * alpha),))
    dl.text((cx, y), s, font=f, fill=(0, 0, 0, int(255 * alpha)), anchor="mm")
    img.alpha_composite(lay)

# ---------------------------------------------------------------- legenda dinâmica
def draw_caption(img, t):
    if not caps_on(t): return
    ch = None
    for a, b, c in chunks:
        if a <= t < b: ch = (a, b, c)
    if not ch: return
    a, b, c = ch
    pop = eout((t - a) / 0.16)
    size = int(78 * lerp(0.9, 1.0, pop))
    f = F("Inter-ExtraBold.otf", size)
    d = ImageDraw.Draw(img)
    toks = [w[2].upper() for w in c]
    space = size * 0.28
    widths = [text_w(d, s, f) for s in toks]
    lines, line, lw = [], [], 0
    for k, wv in enumerate(widths):
        if line and lw + space + wv > W * 0.84:
            lines.append(line); line, lw = [], 0
        lw += (space if line else 0) + wv; line.append(k)
    lines.append(line)
    y0 = 1330 - (len(lines) - 1) * size * 0.6
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
    for li, line in enumerate(lines):
        tw = sum(widths[k] for k in line) + space * (len(line) - 1)
        x = W / 2 - tw / 2; y = y0 + li * size * 1.18
        for k in line:
            ws, we, wt = c[k]
            spoken = t >= ws - 0.05
            col = GOLD_L if is_key(wt) else WHITE
            al = 255 if spoken else 110
            if is_key(wt) and spoken:
                col = GOLD_L
            ds.text((x, y + 6), toks[k], font=f, fill=(0, 0, 0, 210), anchor="lm",
                    stroke_width=10, stroke_fill=(0, 0, 0, 210))
            dl.text((x, y), toks[k], font=f, fill=col + (al,), anchor="lm",
                    stroke_width=4, stroke_fill=(0, 0, 0, 255))
            # sublinhado dourado na palavra-chave em fala
            if is_key(wt) and ws - 0.05 <= t <= we + 0.25:
                p = eout((t - ws) / 0.2)
                dl.rectangle([x, y + size * 0.62, x + widths[k] * p, y + size * 0.62 + 7], fill=GOLD + (255,))
            x += widths[k] + space
    sh = sh.filter(ImageFilter.GaussianBlur(10))
    img.alpha_composite(sh); img.alpha_composite(lay)

# ---------------------------------------------------------------- artes de apoio
def card_bg(frame_small, t, a):
    """fundo: a própria cena desfocada e escurecida + textura de linhas douradas"""
    bg = frame_small.resize((108, 192), Image.BILINEAR).filter(ImageFilter.GaussianBlur(4))
    bg = bg.resize((W, H), Image.BILINEAR)
    arr = np.asarray(bg).astype(np.float32) * 0.22
    img = Image.fromarray(arr.astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(img)
    # grade fina dourada animada (sutil)
    off = (t - a) * 40
    for k in range(-2, 14):
        x = (k * 110 + off) % (W + 220) - 110
        d.line([(x, 0), (x + 600, H)], fill=GOLD + (14,), width=1)
    # moldura
    d.rectangle([40, 40, W - 40, H - 40], outline=GOLD + (90,), width=2)
    return img

def card_oportunidades(img, t, a, b):
    d = ImageDraw.Draw(img); p = t - a
    tag(img, W / 2, 250, "MERCADO", alpha=clamp(p / 0.25))
    # gráfico: oportunidades escapando (linha descendente com pontos que somem)
    cx0, cy0, cw, chh = 150, 360, 780, 420
    gold_rule(d, W / 2, cy0 + chh, 390, 0.5, 2)
    d.line([(cx0, cy0), (cx0, cy0 + chh)], fill=GOLD + (120,), width=2)
    pts = [(0, .15), (.18, .22), (.32, .18), (.48, .42), (.62, .38), (.78, .66), (1, .86)]
    prog = eout(p / 2.2)
    poly = []
    for k in range(len(pts) - 1):
        x1, y1 = pts[k]; x2, y2 = pts[k + 1]
        for s in np.linspace(0, 1, 12):
            fx = x1 + (x2 - x1) * s
            if fx <= prog: poly.append((cx0 + fx * cw, cy0 + (y1 + (y2 - y1) * s) * chh))
    if len(poly) > 1:
        d.line(poly, fill=GOLD + (255,), width=8, joint="curve")
        ex, ey = poly[-1]; d.ellipse([ex - 14, ey - 14, ex + 14, ey + 14], fill=GOLD_L + (255,))
    for k, (fx, fy) in enumerate(pts[1:-1]):
        if fx < prog:
            al = int(255 * clamp(1 - (p - 0.4 - k * 0.3) / 1.2, 0.25, 1))
            X, Y = cx0 + fx * cw, cy0 + fy * chh
            d.ellipse([X - 22, Y - 22, X + 22, Y + 22], outline=WHITE + (al,), width=4)
    draw_text(img, (W / 2, 915), "QUANTAS", F("InterDisplay-Black.otf", 92), WHITE, alpha=clamp((p - .2) / .3))
    draw_text(img, (W / 2, 1020), "OPORTUNIDADES", F("InterDisplay-Black.otf", 100), GOLD_L, alpha=clamp((p - .45) / .3))
    draw_text(img, (W / 2, 1130), "você está perdendo?", F(SERIF_I, 72), WHITE, alpha=clamp((p - 1.6) / .4))

def card_calendario(img, t, a, b):
    d = ImageDraw.Draw(img); p = t - a
    s = eout(p / 0.45)
    cx, cy = W / 2, 520
    w2, h2 = 300 * lerp(0.85, 1, s), 340 * lerp(0.85, 1, s)
    al = int(255 * clamp(p / 0.25))
    d.rounded_rectangle([cx - w2, cy - h2, cx + w2, cy + h2], 26, fill=(14, 14, 14, al), outline=GOLD + (al,), width=4)
    d.rounded_rectangle([cx - w2, cy - h2, cx + w2, cy - h2 + 150], 26, fill=GOLD + (al,))
    d.rectangle([cx - w2, cy - h2 + 110, cx + w2, cy - h2 + 150], fill=GOLD + (al,))
    for dx in (-170, 170):
        d.rounded_rectangle([cx + dx - 14, cy - h2 - 40, cx + dx + 14, cy - h2 + 40], 10, fill=(230, 230, 230, al))
    d.text((cx, cy - h2 + 78), "DEZEMBRO", font=F("Inter-Black.otf", 64), fill=(0, 0, 0, al), anchor="mm")
    # número com contagem até 04
    n = min(4, 1 + int(p / 0.12))
    d.text((cx, cy + 80), f"{n:02d}", font=F("InterDisplay-Black.otf", 330), fill=WHITE + (al,), anchor="mm")
    draw_text(img, (W / 2, 945), "Dia Mundial da", F(SERIF_BI, 84), WHITE, alpha=clamp((p - 1.2) / .35))
    draw_text(img, (W / 2, 1055), "PROPAGANDA", F("InterDisplay-Black.otf", 118), GOLD_L, alpha=clamp((p - 1.6) / .35))
    gold_rule(d, W / 2, 1140, 260 * eout((p - 1.8) / .5), 1)

def card_reconhecimento(img, t, a, b):
    d = ImageDraw.Draw(img); p = t - a
    cx, cy = W / 2, 500
    # ondas de alcance da marca a partir de um núcleo
    for k in range(5):
        r = ((p * 160 + k * 90) % 450) + 60
        al = int(200 * (1 - (r - 60) / 450) * clamp(p / .3))
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=GOLD + (al,), width=4)
    R = 110 * eout(p / .4)
    d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=GOLD + (255,))
    d.text((cx, cy), "★", font=F("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", int(max(1, R * 1.2))), fill=(0, 0, 0, 255), anchor="mm")
    draw_text(img, (W / 2, 915), "CONSTRUIR", F("InterDisplay-Black.otf", 88), WHITE, alpha=clamp((p - .3) / .3))
    draw_text(img, (W / 2, 1020), "RECONHECIMENTO", F("InterDisplay-Black.otf", 98), GOLD_L, alpha=clamp((p - .9) / .3))

def card_espaco(img, t, a, b):
    d = ImageDraw.Draw(img); p = t - a
    base = 800; x0 = 190; bw = 120; gap = 60
    hs = [120, 190, 280, 380, 500]
    for k, hh in enumerate(hs):
        g = eout((p - k * 0.12) / 0.6)
        h = hh * g; x = x0 + k * (bw + gap)
        col = GOLD + (255,) if k == len(hs) - 1 else (255, 255, 255, 60 + 40 * k)
        d.rectangle([x, base - h, x + bw, base], fill=col)
    gold_rule(d, W / 2, base + 4, 400, 0.6, 3)
    # seta de crescimento
    pr = eout((p - .6) / .8)
    if pr > 0:
        x1, y1, x2, y2 = x0 - 20, base - 120, x0 + 4 * (bw + gap) + bw + 30, base - 600
        ex, ey = lerp(x1, x2, pr), lerp(y1, y2, pr)
        d.line([(x1, y1), (ex, ey)], fill=GOLD_L + (255,), width=9)
        ang = math.atan2(ey - y1, ex - x1)
        L = 42
        d.polygon([(ex + 10 * math.cos(ang), ey + 10 * math.sin(ang)),
                   (ex - L * math.cos(ang - .45), ey - L * math.sin(ang - .45)),
                   (ex - L * math.cos(ang + .45), ey - L * math.sin(ang + .45))], fill=GOLD_L + (255,))
    draw_text(img, (W / 2, 915), "CONQUISTAR", F("InterDisplay-Black.otf", 88), WHITE, alpha=clamp((p - .2) / .3))
    draw_text(img, (W / 2, 1020), "ESPAÇO NO MERCADO", F("InterDisplay-Black.otf", 88), GOLD_L, alpha=clamp((p - .5) / .3))

CARD_FN = {"oportunidades": card_oportunidades, "calendario": card_calendario,
           "reconhecimento": card_reconhecimento, "espaco": card_espaco}

# ---------------------------------------------------------------- assinatura REDE360
logo_img = None
if LOGO:
    logo_img = Image.open(LOGO).convert("RGBA")
    s = min(760 / logo_img.width, 520 / logo_img.height)
    logo_img = logo_img.resize((int(logo_img.width * s), int(logo_img.height * s)), Image.LANCZOS)

def draw_signature(img, t):
    p = t - 42.0
    d = ImageDraw.Draw(img)
    cx, cy = W / 2, 820
    if logo_img is not None:
        al = clamp(p / .5)
        li = logo_img.copy(); arr = np.array(li); arr[..., 3] = (arr[..., 3] * al).astype(np.uint8)
        sc = lerp(0.92, 1.0, eout(p / .8)); li = Image.fromarray(arr)
        li = li.resize((int(li.width * sc), int(li.height * sc)), Image.LANCZOS)
        img.alpha_composite(li, (int(cx - li.width / 2), int(cy - li.height / 2)))
    else:
        # marca tipográfica provisória: anel 360° + REDE360
        R = 250
        sweep = 360 * eout(p / 1.0)
        d.arc([cx - R, cy - R, cx + R, cy + R], -90, -90 + sweep, fill=GOLD + (255,), width=10)
        d.arc([cx - R + 26, cy - R + 26, cx + R - 26, cy + R - 26], -90, -90 + sweep, fill=GOLD + (70,), width=2)
        if sweep > 3:
            a = math.radians(-90 + sweep)
            d.ellipse([cx + R * math.cos(a) - 16, cy + R * math.sin(a) - 16, cx + R * math.cos(a) + 16, cy + R * math.sin(a) + 16], fill=GOLD_L + (255,))
        al = clamp((p - .25) / .4)
        f1 = F("InterDisplay-Black.otf", 132); f2 = F("InterDisplay-Black.otf", 132)
        tw1, tw2 = text_w(d, "REDE", f1), text_w(d, "360", f2)
        x = cx - (tw1 + tw2) / 2
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        dl.text((x, cy), "REDE", font=f1, fill=WHITE + (int(255 * al),), anchor="lm")
        dl.text((x + tw1, cy), "360", font=f2, fill=GOLD_L + (int(255 * al),), anchor="lm")
        img.alpha_composite(lay)
    gold_rule(d, cx, 1170, 300 * eout((p - .5) / .6), 1, 3)
    draw_text(img, (cx, 1250), "INFORMAÇÃO  ·  POSICIONAMENTO  ·  AUTORIDADE",
              F("Inter-SemiBold.otf", 36), WHITE, alpha=clamp((p - .8) / .4), shadow=False)
    draw_text(img, (cx, 1340), "Anuncie com quem tem credibilidade.", F(SERIF_I, 54), GOLD_L,
              alpha=clamp((p - 1.2) / .4), shadow=False)

# ---------------------------------------------------------------- telas de texto sobre a apresentadora
def hook(img, t):
    if t >= 3.0: return
    al = clamp(t / 0.12) * clamp((3.0 - t) / 0.2)
    img.alpha_composite(vgrad(760, 0.85, 0.0), (0, 0))
    d = ImageDraw.Draw(img)
    tag(img, W / 2, 210, "REDE360  |  ESPECIAL", alpha=al, size=32)
    s1 = eout((t - 0.05) / 0.35); s2 = eout((t - 0.35) / 0.35)
    draw_text(img, (W / 2, 330 + 30 * (1 - s1)), "SUA MARCA", F("InterDisplay-Black.otf", 120), WHITE, alpha=al * s1)
    draw_text(img, (W / 2, 470 + 30 * (1 - s2)), "ESTÁ SENDO VISTA?", F("InterDisplay-Black.otf", 86), GOLD_L, alpha=al * s2)
    gold_rule(d, W / 2, 560, 330 * eout((t - .6) / .5), al)

MAIN_LINES = [
    (30.75, [("EM", WHITE), ("2027,", GOLD_L)]),
    (32.70, [("NÃO DEIXE", WHITE)]),
    (33.50, [("SUA MARCA", WHITE)]),
    (34.10, [("PASSAR", WHITE)]),
    (34.60, [("DESPERCEBIDA.", GOLD_L)]),
]
def main_message(img, t):
    if not (30.6 <= t < 38.95): return
    img.alpha_composite(vgrad(900, 0.0, 0.92), (0, H - 900))
    d = ImageDraw.Draw(img)
    phase2 = t >= 36.55
    if not phase2:
        y = 1110
        sizes = [100, 88, 88, 88, 98]
        for (st, parts), sz in zip(MAIN_LINES, sizes):
            if t >= st - 0.05:
                pr = eout((t - st + 0.05) / 0.22)
                f = F("InterDisplay-Black.otf", sz)
                tw = sum(text_w(d, s, f) for s, _ in parts) + sz * 0.3 * (len(parts) - 1)
                x = W / 2 - tw / 2
                for s, col in parts:
                    draw_text(img, (x, y + 24 * (1 - pr)), s, f, col, anchor="lm", alpha=pr)
                    x += text_w(d, s, f) + sz * 0.3
            y += sizes[MAIN_LINES.index((st, parts))] * 1.06
        gold_rule(d, W / 2, 1035, 320 * eout((t - 30.7) / .5), 1)
    else:
        p = t - 36.55
        gold_rule(d, W / 2, 1150, 320 * eout(p / .4), 1)
        draw_text(img, (W / 2, 1250), "SEJA", F("InterDisplay-Black.otf", 110), WHITE, alpha=eout(p / .2))
        f = F("InterDisplay-Black.otf", 170)
        sc = lerp(1.15, 1.0, eout((p - .5) / .3))
        f = F("InterDisplay-Black.otf", int(170 * sc))
        tw1, tw2 = text_w(d, "REDE", f), text_w(d, "360", f)
        x = W / 2 - (tw1 + tw2) / 2
        al = eout((p - .5) / .2)
        draw_text(img, (x, 1400), "REDE", f, WHITE, anchor="lm", alpha=al)
        draw_text(img, (x + tw1, 1400), "360", f, GOLD_L, anchor="lm", alpha=al)
        draw_text(img, (W / 2, 1540), "você também", F(SERIF_I, 76), WHITE, alpha=eout((p - 1.5) / .3))

PILLARS = [(39.96, "INFORMAÇÃO"), (41.24, "POSICIONAMENTO"), (42.54, "AUTORIDADE")]
def conclusion(img, t):
    if not (38.95 <= t < 42.0): return
    img.alpha_composite(vgrad(700, 0.0, 0.85), (0, H - 700))
    d = ImageDraw.Draw(img)
    y = 1330
    for st, s in PILLARS[:2]:
        if t >= st - 0.05:
            pr = eout((t - st + .05) / .25)
            draw_text(img, (W / 2, y), s, F("InterDisplay-Black.otf", 96), GOLD_L, alpha=pr)
            gold_rule(d, W / 2, y + 62, 120 * pr, pr, 3)
        y += 150

# ---------------------------------------------------------------- loop principal
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", SRC, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-vf", "eq=contrast=1.06:saturation=0.96:gamma=0.98,unsharp=5:5:0.45",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", OUT],
                       stdin=subprocess.PIPE)
last = None
for fi in range(NF):
    t = fi / FPS
    buf = dec.stdout.read(SW * SH * 3)
    if len(buf) == SW * SH * 3:
        last = Image.frombytes("RGB", (SW, SH), buf)
    src = last

    if t >= 42.0:
        # encerramento: fundo preto com leve dissolve do último quadro (0.3 s)
        img = Image.new("RGBA", (W, H), BLACK + (255,))
        k = clamp((t - 42.0) / 0.3)
        if k < 1:
            z = 1.32; cw, chh = SW / z, SH / z
            cx = clamp(FACE[0] * SW, cw / 2, SW - cw / 2); cy = clamp(FACE[1] * SH, chh / 2, SH - chh / 2)
            fr = src.resize((W, H), Image.LANCZOS, box=(cx - cw / 2, cy - chh / 2, cx + cw / 2, cy + chh / 2))
            fr = Image.fromarray((np.asarray(fr) * (1 - k)).astype(np.uint8)).convert("RGBA")
            img = fr
        d = ImageDraw.Draw(img)
        draw_signature(img, t)
    else:
        c = card_at(t)
        if c:
            a, b, kind = c
            img = card_bg(src, t, a)
            CARD_FN[kind](img, t, a, b)
        else:
            z = zoom_at(t)
            cw, chh = SW / z, SH / z
            cx = clamp(FACE[0] * SW, cw / 2, SW - cw / 2); cy = clamp(FACE[1] * SH, chh / 2, SH - chh / 2)
            fr = src.resize((W, H), Image.LANCZOS, box=(cx - cw / 2, cy - chh / 2, cx + cw / 2, cy + chh / 2))
            arr = np.asarray(fr).astype(np.float32)
            vs = 0.55 if 38 <= t < 42 else 0.38   # vinheta mais forte no destaque final
            arr = arr * (1 - VIG * vs)
            img = Image.fromarray(arr.astype(np.uint8)).convert("RGBA")
            hook(img, t)
            main_message(img, t)
            conclusion(img, t)
        draw_caption(img, t)
        # selo discreto da marca no canto superior (fora da abertura e do encerramento)
        if 3.0 <= t < 42.0:
            dd = ImageDraw.Draw(img)
            f = F("Inter-Black.otf", 34)
            x0 = 70; y0 = 105
            dd.text((x0, y0), "REDE", font=f, fill=WHITE + (225,), anchor="lm")
            dd.text((x0 + text_w(dd, "REDE", f), y0), "360", font=f, fill=GOLD_L + (235,), anchor="lm")
            dd.line([(x0, y0 + 30), (x0 + 120, y0 + 30)], fill=GOLD + (200,), width=3)
    enc.stdin.write(img.convert("RGB").tobytes())
    if fi % 150 == 0: print(f"{t:5.1f}s", flush=True)
enc.stdin.close(); enc.wait(); dec.wait()
print("ok", OUT)
