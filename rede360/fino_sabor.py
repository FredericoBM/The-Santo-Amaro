"""REDE360 visita Fino Sabor do Campo – Reels 9:16 com motion design, sem áudio.
Uso: python3 fino_sabor.py <video.mp4> <foto1.jpg> <foto2.jpg> <foto3.jpg> <saida.mp4> [logo.png]"""
import math, subprocess, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

VID, P1, P2, P3, OUT = sys.argv[1:6]
LOGO = sys.argv[6] if len(sys.argv) > 6 and os.path.exists(sys.argv[6]) else None
_A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
BUG_PATH = os.path.join(_A, "rede360_logo_negativo.png")   # selo do canto (REDE em branco)
PANEL_PATH = os.path.join(_A, "rede360_logo_painel.jpg")   # logo oficial em painel 9:16 (encerramento)
W, H, FPS = 1080, 1920, 30
GOLD, GOLD_L, WHITE, BLACK = (212, 175, 55), (240, 208, 110), (255, 255, 255), (0, 0, 0)
FD = "/usr/share/fonts/opentype/inter/"
SERIF_BI = "/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf"
SERIF_I = "/usr/share/fonts/truetype/liberation/LiberationSerif-Italic.ttf"
_fc = {}
def F(n, s):
    k = (n, s)
    if k not in _fc: _fc[k] = ImageFont.truetype(n if n.startswith("/") else FD + n, s)
    return _fc[k]
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease(x): x = clamp(x); return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def lerp(a, b, x): return a + (b - a) * x

# ------------------------------------------------------------- roteiro
# ("v", início_no_vídeo, duração, zoom_ini, zoom_fim, foco_x, foco_y)  |  ("p", foto, duração, ...)
SEG = [
    ("v", 3.0, 4.0, 1.00, 1.10, .55, .45, "abertura"),
    ("p", P1, 3.0, 1.05, 1.20, .50, .45, "produtos"),
    ("v", 24.0, 4.0, 1.08, 1.00, .45, .45, "anfitria"),
    ("p", P3, 2.6, 1.20, 1.05, .45, .55, "tradicao"),
    ("v", 44.0, 4.0, 1.00, 1.08, .40, .42, "celebre"),
    ("p", P2, 3.0, 1.05, 1.18, .55, .55, "presentear"),
    ("v", 55.0, 4.0, 1.00, 1.12, .45, .42, "encontro"),
    ("v", 60.5, 3.4, 1.10, 1.00, .40, .55, "estande"),
    ("end", None, 4.0, 0, 0, 0, 0, "assinatura"),
]
starts, t0 = [], 0.0
for s in SEG: starts.append(t0); t0 += s[2]
DUR = t0; NF = int(round(DUR * FPS))
CUTS = starts[1:]

# ------------------------------------------------------------- utilidades
def vgrad(h, ta, ba):
    a = np.linspace(ta, ba, h)[:, None].repeat(W, 1)
    m = np.zeros((h, W, 4), np.uint8); m[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(m, "RGBA")
GRAD_B = vgrad(900, 0, .88); GRAD_T = vgrad(520, .7, 0)
yy, xx = np.mgrid[0:H, 0:W]
_d = np.sqrt(((xx - W / 2) / (W * .62)) ** 2 + ((yy - H * .45) / (H * .62)) ** 2)
VIG = (np.clip((_d - .55) / .6, 0, 1) ** 1.6)[..., None] * .4

def txt(img, xy, s, f, fill, anchor="mm", alpha=1.0, shadow=True, track=0):
    if alpha <= 0.01: return
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    if shadow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((xy[0], xy[1] + 5), s, font=f, fill=(0, 0, 0, 190), anchor=anchor)
        lay = Image.alpha_composite(lay, sh.filter(ImageFilter.GaussianBlur(9))); d = ImageDraw.Draw(lay)
    d.text(xy, s, font=f, fill=fill + (255,), anchor=anchor)
    if alpha < 1:
        a = np.array(lay); a[..., 3] = (a[..., 3] * alpha).astype(np.uint8); lay = Image.fromarray(a)
    img.alpha_composite(lay)

def rule(img, cx, y, half, alpha=1.0, th=3):
    if half <= 0: return
    ImageDraw.Draw(img).line([(cx - half, y), (cx + half, y)], fill=GOLD + (int(255 * alpha),), width=th)

def tag(img, cx, y, s, p, size=32):
    if p <= 0: return
    f = F("Inter-Bold.otf", size); d = ImageDraw.Draw(img)
    tw = d.textlength(s, font=f) + 44
    w = tw * eout(p / .35)
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    dl.rectangle([cx - tw / 2, y - size * .85, cx - tw / 2 + w, y + size * .85], fill=GOLD + (255,))
    if p > .25: dl.text((cx, y), s, font=f, fill=(0, 0, 0, int(255 * clamp((p - .25) / .2))), anchor="mm")
    img.alpha_composite(lay)

def two_lines(img, p, l1, l2, y=1330, f1=None, f2=None, c1=WHITE, c2=GOLD_L, out_t=None):
    """título em duas linhas com subida + régua dourada; some no fim do plano"""
    f1 = f1 or F(SERIF_I, 76); f2 = f2 or F("InterDisplay-Black.otf", 96)
    a_out = 1.0 if out_t is None else clamp(out_t / .25)
    a1 = eout(p / .35) * a_out; a2 = eout((p - .2) / .35) * a_out
    txt(img, (W / 2, y + 30 * (1 - a1)), l1, f1, c1, alpha=a1)
    txt(img, (W / 2, y + 105 + 30 * (1 - a2)), l2, f2, c2, alpha=a2)
    rule(img, W / 2, y + 185, 230 * eout((p - .4) / .5) * a_out, a_out)

BUG = None
if os.path.exists(BUG_PATH):
    _b = Image.open(BUG_PATH).convert("RGBA"); _w = 190
    BUG = _b.resize((_w, int(_b.height * _w / _b.width)), Image.LANCZOS)
    _sh = Image.new("RGBA", (BUG.width + 60, BUG.height + 60), (0, 0, 0, 0))
    _sh.paste((0, 0, 0, 170), (30, 30), BUG.getchannel("A"))
    BUG_SH = _sh.filter(ImageFilter.GaussianBlur(10))

def bug(img):  # selo da revista no canto
    if BUG is not None:
        x0, y0 = 62, 70
        img.alpha_composite(BUG_SH, (x0 - 30, y0 - 26)); img.alpha_composite(BUG, (x0, y0))
        return
    d = ImageDraw.Draw(img); f = F("Inter-Black.otf", 34); x0, y0 = 70, 110
    d.text((x0, y0), "REDE", font=f, fill=WHITE + (230,), anchor="lm")
    d.text((x0 + d.textlength("REDE", font=f), y0), "360", font=f, fill=GOLD_L + (240,), anchor="lm")
    d.line([(x0, y0 + 30), (x0 + 120, y0 + 30)], fill=GOLD + (200,), width=3)
    f2 = F("Inter-SemiBold.otf", 22)
    d.text((x0, y0 + 56), "REVISTA", font=f2, fill=WHITE + (190,), anchor="lm")

def frame_box(img, p):  # moldura fina dourada que se desenha
    d = ImageDraw.Draw(img); m = 40; k = eout(p / .8)
    al = 110
    d.line([(m, m), (m + (W - 2 * m) * k, m)], fill=GOLD + (al,), width=2)
    d.line([(W - m, H - m), (W - m - (W - 2 * m) * k, H - m)], fill=GOLD + (al,), width=2)
    d.line([(m, H - m), (m, H - m - (H - 2 * m) * k)], fill=GOLD + (al,), width=2)
    d.line([(W - m, m), (W - m, m + (H - 2 * m) * k)], fill=GOLD + (al,), width=2)

# ------------------------------------------------------------- textos por plano
def overlay(img, kind, p, dur):
    rem = dur - p
    if kind != "assinatura":
        img.alpha_composite(GRAD_B, (0, H - 900)); img.alpha_composite(GRAD_T, (0, 0))
        frame_box(img, p); bug(img)
    if kind == "abertura":
        tag(img, W / 2, 1210, "REDE360 VISITA", p)
        a = eout((p - .3) / .4) * clamp(rem / .25)
        txt(img, (W / 2, 1320 + 30 * (1 - a)), "Fino Sabor", F(SERIF_BI, 132), WHITE, alpha=a)
        b = eout((p - .55) / .4) * clamp(rem / .25)
        txt(img, (W / 2, 1450 + 30 * (1 - b)), "DO  CAMPO", F("InterDisplay-Black.otf", 74), GOLD_L, alpha=b)
        rule(img, W / 2, 1520, 200 * eout((p - .8) / .5) * clamp(rem / .25))
    elif kind == "produtos":
        two_lines(img, p, "antepastos, geleias", "E CONSERVAS", out_t=rem)
        txt(img, (W / 2, 1565), "ARTESANAIS", F("Inter-Bold.otf", 42), WHITE,
            alpha=eout((p - .6) / .4) * clamp(rem / .25), shadow=False)
    elif kind == "anfitria":
        # lower third deslizante
        k = eout(p / .45) * clamp(rem / .3)
        x = lerp(-700, 90, k)
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        d.rectangle([x, 1300, x + 14, 1470], fill=GOLD + (int(255 * k),))
        img.alpha_composite(lay)
        txt(img, (x + 44, 1345), "Fino Sabor do Campo", F(SERIF_BI, 74), WHITE, anchor="lm", alpha=k)
        txt(img, (x + 46, 1430), "SABORES ARTESANAIS", F("Inter-Bold.otf", 40), GOLD_L, anchor="lm",
            alpha=eout((p - .3) / .4) * clamp(rem / .3))
    elif kind == "tradicao":
        two_lines(img, p, "tradição", "EM CADA POTE", out_t=rem)
    elif kind == "celebre":
        two_lines(img, p, "celebre a", "TRADIÇÃO", f2=F("InterDisplay-Black.otf", 120), out_t=rem)
    elif kind == "presentear":
        two_lines(img, p, "para provar", "E PRESENTEAR", out_t=rem)
    elif kind == "encontro":
        two_lines(img, p, "encontros que", "CELEBRAM O SABOR", f2=F("InterDisplay-Black.otf", 84), out_t=rem)
    elif kind == "estande":
        tag(img, W / 2, 1300, "CONHEÇA", p)
        a = eout((p - .3) / .4) * clamp(rem / .2)
        txt(img, (W / 2, 1420 + 25 * (1 - a)), "Fino Sabor do Campo", F(SERIF_BI, 96), WHITE, alpha=a)
        rule(img, W / 2, 1500, 260 * eout((p - .6) / .5) * clamp(rem / .2))

# ------------------------------------------------------------- assinatura
logo_img = None
if LOGO:
    logo_img = Image.open(LOGO).convert("RGBA")
    s = min(760 / logo_img.width, 520 / logo_img.height)
    logo_img = logo_img.resize((int(logo_img.width * s), int(logo_img.height * s)), Image.LANCZOS)

PANEL = Image.open(PANEL_PATH).convert("RGB").resize((W, H), Image.LANCZOS) if os.path.exists(PANEL_PATH) else None
_gx = np.arange(W)[None, :].repeat(H, 0); _gy = np.arange(H)[:, None].repeat(W, 1)

def signature(p, last):
    if PANEL is not None:
        # logo oficial: aproximação suave + reflexo de luz passando pelo dourado
        z = lerp(1.12, 1.0, ease(p / 3.4))
        cw, ch = W / z, H / z; cx = W / 2; cy = clamp(H * .42, ch / 2, H - ch / 2)
        fr = PANEL.resize((W, H), Image.BICUBIC, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))
        arr = np.asarray(fr).astype(np.float32)
        q = (p - .7) / 1.3
        if 0 <= q <= 1:
            pos = lerp(-700, W + 900, ease(q))
            band = np.exp(-(((_gx + _gy * .45) - pos - 300) / 120.0) ** 2)[..., None]
            arr = arr + (255 - arr) * band * .35
        return Image.fromarray(arr.clip(0, 255).astype(np.uint8)).convert("RGBA")
    img = Image.new("RGBA", (W, H), BLACK + (255,))
    if last is not None and p < .35:  # dissolve curto do último quadro
        k = p / .35
        img = Image.fromarray((np.asarray(last.convert("RGB")) * (1 - k)).astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(img); cx, cy = W / 2, 760
    if logo_img is not None:
        al = clamp(p / .5); li = logo_img.copy(); a = np.array(li)
        a[..., 3] = (a[..., 3] * al).astype(np.uint8); li = Image.fromarray(a)
        img.alpha_composite(li, (int(cx - li.width / 2), int(cy - li.height / 2)))
    else:
        R = 240; sw = 360 * eout(p / 1.0)
        d.arc([cx - R, cy - R, cx + R, cy + R], -90, -90 + sw, fill=GOLD + (255,), width=10)
        d.arc([cx - R + 26, cy - R + 26, cx + R - 26, cy + R - 26], -90, -90 + sw, fill=GOLD + (70,), width=2)
        if sw > 3:
            a = math.radians(-90 + sw)
            d.ellipse([cx + R * math.cos(a) - 16, cy + R * math.sin(a) - 16,
                       cx + R * math.cos(a) + 16, cy + R * math.sin(a) + 16], fill=GOLD_L + (255,))
        al = clamp((p - .25) / .4); f = F("InterDisplay-Black.otf", 128)
        t1, t2 = d.textlength("REDE", font=f), d.textlength("360", font=f); x = cx - (t1 + t2) / 2
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
        dl.text((x, cy), "REDE", font=f, fill=WHITE + (int(255 * al),), anchor="lm")
        dl.text((x + t1, cy), "360", font=f, fill=GOLD_L + (int(255 * al),), anchor="lm")
        img.alpha_composite(lay)
    rule(img, cx, 1090, 300 * eout((p - .5) / .6))
    txt(img, (cx, 1170), "REVISTA REDE360", F("Inter-Bold.otf", 40), WHITE, alpha=clamp((p - .7) / .4), shadow=False)
    txt(img, (cx, 1260), "visita Fino Sabor do Campo", F(SERIF_I, 60), GOLD_L, alpha=clamp((p - 1.0) / .4), shadow=False)
    return img

# ------------------------------------------------------------- transição: faixa dourada diagonal
def wipe(img, t):
    for c in CUTS:
        q = (t - (c - .18)) / .36
        if 0 <= q <= 1:
            x = lerp(-900, W + 900, ease(q))
            lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            sk = 520
            d.polygon([(x - 160, 0), (x + 160, 0), (x + 160 - sk, H), (x - 160 - sk, H)], fill=GOLD + (235,))
            d.polygon([(x + 190, 0), (x + 214, 0), (x + 214 - sk, H), (x + 190 - sk, H)], fill=GOLD_L + (200,))
            img.alpha_composite(lay)

# ------------------------------------------------------------- fontes de imagem
def video_reader(start, dur):
    # o arquivo é 1024x576 com rotação: o ffmpeg já gira para 576x1024
    return subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(start), "-i", VID, "-t", str(dur + .2),
                             "-vf", "fps=30,scale=1080:1920:flags=lanczos,hqdn3d=1.5:1.5:4:4",
                             "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)

def kb(src, z, fx, fy):
    """recorte com zoom (Ken Burns) a partir de imagem 1080x1920"""
    cw, ch = W / z, H / z
    cx = clamp(fx * W, cw / 2, W - cw / 2); cy = clamp(fy * H, ch / 2, H - ch / 2)
    return src.resize((W, H), Image.BICUBIC, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))

enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                        "-r", str(FPS), "-i", "-", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                        "-vf", "eq=contrast=1.05:saturation=1.04:gamma=0.98,unsharp=5:5:0.35",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", OUT],
                       stdin=subprocess.PIPE)
last = None
for si, (typ, src, dur, z0, z1, fx, fy, kind) in enumerate(SEG):
    n = int(round((starts[si] + dur) * FPS)) - int(round(starts[si] * FPS))
    rd = video_reader(src, dur) if typ == "v" else None
    photo = Image.open(src).convert("RGB").resize((W, H), Image.LANCZOS) if typ == "p" else None
    cur = None
    for k in range(n):
        p = k / FPS; t = starts[si] + p
        if typ == "end":
            img = signature(p, last)
        else:
            if typ == "v":
                b = rd.stdout.read(W * H * 3)
                if len(b) == W * H * 3: cur = Image.frombytes("RGB", (W, H), b)
                base = cur
            else:
                base = photo
            fr = kb(base, lerp(z0, z1, ease(p / dur)), fx, fy)
            arr = np.asarray(fr).astype(np.float32) * (1 - VIG)
            img = Image.fromarray(arr.astype(np.uint8)).convert("RGBA")
            overlay(img, kind, p, dur)
            last = img
        wipe(img, t)
        enc.stdin.write(img.convert("RGB").tobytes())
    if rd: rd.kill()
    print(f"{kind} ok", flush=True)
enc.stdin.close(); enc.wait()
print("ok", OUT, f"{DUR:.1f}s")
