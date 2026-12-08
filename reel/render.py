"""Reel REDE360 — Edição de Janeiro. 1080x1920, 30fps, 30s.

Uso: python3 render.py <pasta_uploads> <pasta_fontes> <saida.mp4> [logo.png] [--preview]
"""
import math, os, subprocess, sys, random
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import logo360
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops

U, FD, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
LOGO_FILE = next((a for a in sys.argv[4:] if a.endswith('.png')), None)
PREVIEW = '--preview' in sys.argv

W, H, FPS, DUR = 1080, 1920, 30, 30.0
NF = int(DUR * FPS)

CREAM = (255, 248, 225)
GOLD = (212, 160, 23)
GOLD_L = (255, 213, 79)
GOLD_D = (168, 116, 10)
BRONZE = (107, 67, 0)
DEEP = (52, 33, 0)
WHITE = (255, 255, 255)

CAMILA = f'{U}/9c2909fb-video_parte_1.mp4'
IMG_QUEIJO = f'{U}/12f38696-image.jpg'
IMG_GELEIA = f'{U}/eae4e62a-image.jpg'
IMG_LORENZO = f'{U}/23059efa-image.jpg'
IMG_MULHERES = f'{U}/d2c5f1ac-image.jpg'


def F(name, size):
    files = {
        'serif': 'playfair-display-latin-900-normal.woff',
        'serif_i': 'playfair-display-latin-900-italic.woff',
        'serif7': 'playfair-display-latin-700-normal.woff',
        'sans9': 'montserrat-latin-900-normal.woff',
        'sans8': 'montserrat-latin-800-normal.woff',
        'sans7': 'montserrat-latin-700-normal.woff',
        'sans5': 'montserrat-latin-500-normal.woff',
        'script': 'great-vibes-latin-400-normal.woff',
    }
    return ImageFont.truetype(os.path.join(FD, files[name]), size)


# ---------------------------------------------------------------- helpers
def ease_out(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def ease_io(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def clamp01(x):
    return min(max(x, 0.0), 1.0)


def vgrad(w, h, stops):
    """Vertical gradient. stops = [(pos, (r,g,b)), ...]"""
    ys = np.linspace(0, 1, h)[:, None]
    out = np.zeros((h, 1, 3), np.float32)
    pos = [s[0] for s in stops]
    for c in range(3):
        out[:, 0, c] = np.interp(ys[:, 0], pos, [s[1][c] for s in stops])
    return np.repeat(out, w, axis=1)


def radial(w, h, cx, cy, r, inner, outer, power=1.0):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / r
    t = np.clip(d, 0, 1) ** power
    inner = np.array(inner, np.float32)
    outer = np.array(outer, np.float32)
    return inner * (1 - t[..., None]) + outer * t[..., None]


def glow_blob(r, color, strength=1.0):
    """RGBA soft round light."""
    s = 2 * r
    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    d = np.sqrt((xx - r) ** 2 + (yy - r) ** 2) / r
    a = np.clip(1 - d, 0, 1) ** 2 * 255 * strength
    arr = np.zeros((s, s, 4), np.uint8)
    arr[..., :3] = color
    arr[..., 3] = a.astype(np.uint8)
    return Image.fromarray(arr, 'RGBA')


def text_size(font, txt, tracking=0):
    b = font.getbbox(txt)
    return b[2] - b[0] + tracking * max(len(txt) - 1, 0), b[3] - b[1], b


def text_layer(txt, font, fill, tracking=0, shadow=None, glow=None, stroke=0,
               stroke_fill=None, pad=40, gradient=None):
    """Return RGBA image of text. fill: color; gradient: list of stops (vertical)."""
    tw, th, b = text_size(font, txt, tracking)
    w, h = tw + 2 * pad, th + 2 * pad
    mask = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(mask)
    x = pad - b[0]
    y = pad - b[1]
    if tracking:
        for ch in txt:
            d.text((x, y), ch, font=font, fill=255, stroke_width=stroke)
            x += font.getlength(ch) + tracking
    else:
        d.text((x, y), txt, font=font, fill=255, stroke_width=stroke)
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    if glow:
        gc, gr, ga = glow
        g = mask.filter(ImageFilter.GaussianBlur(gr)).point(lambda v: min(255, int(v * ga)))
        out.alpha_composite(Image.merge('RGBA', [Image.new('L', (w, h), c) for c in gc] + [g]))
    if shadow:
        sc, (sx, sy), sb, sa = shadow
        s = ImageChops.offset(mask, sx, sy).filter(ImageFilter.GaussianBlur(sb))
        s = s.point(lambda v: int(v * sa))
        out.alpha_composite(Image.merge('RGBA', [Image.new('L', (w, h), c) for c in sc] + [s]))
    if stroke and stroke_fill:
        out.alpha_composite(Image.merge('RGBA', [Image.new('L', (w, h), c) for c in stroke_fill] + [mask]))
        # inner (non-stroked) fill
        mask2 = Image.new('L', (w, h), 0)
        d2 = ImageDraw.Draw(mask2)
        x = pad - b[0]
        if tracking:
            for ch in txt:
                d2.text((x, y), ch, font=font, fill=255)
                x += font.getlength(ch) + tracking
        else:
            d2.text((x, y), txt, font=font, fill=255)
        mask = mask2
    if gradient:
        g = Image.fromarray(vgrad(w, h, gradient).astype(np.uint8), 'RGB').convert('RGBA')
        g.putalpha(mask)
        out.alpha_composite(g)
    else:
        out.alpha_composite(Image.merge('RGBA', [Image.new('L', (w, h), c) for c in fill] + [mask]))
    return out


GOLD_GRAD = [(0.2, (255, 236, 160)), (0.55, (230, 172, 30)), (0.9, (170, 112, 8))]
GOLD_GRAD_DARK = [(0.2, (222, 160, 20)), (0.6, (176, 118, 6)), (0.95, (120, 76, 0))]


def paste_center(canvas, layer, cx, cy, alpha=1.0, scale=1.0):
    if alpha <= 0.003:
        return
    if scale != 1.0:
        layer = layer.resize((max(1, int(layer.width * scale)), max(1, int(layer.height * scale))),
                             Image.BICUBIC)
    if alpha < 0.999:
        a = layer.getchannel('A').point(lambda v: int(v * alpha))
        layer = layer.copy()
        layer.putalpha(a)
    canvas.alpha_composite(layer, (int(cx - layer.width / 2), int(cy - layer.height / 2)))


def pill(w, h, fill, border=None, bw=4, radius=None):
    img = Image.new('RGBA', (w + 20, h + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = radius if radius is not None else h // 2
    if border:
        d.rounded_rectangle((10, 10, 10 + w, 10 + h), r, fill=border)
        d.rounded_rectangle((10 + bw, 10 + bw, 10 + w - bw, 10 + h - bw), r - bw, fill=fill)
    else:
        d.rounded_rectangle((10, 10, 10 + w, 10 + h), r, fill=fill)
    return img


def warm_grade(arr, amount=1.0):
    """arr float32 HxWx3 0..255 -> warm golden grade."""
    a = arr / 255.0
    # gentle S-curve contrast
    a = a + 0.10 * amount * (a - 0.5) * (1 - np.abs(2 * a - 1))
    mul = np.array([1.0 + 0.07 * amount, 1.0 + 0.015 * amount, 1.0 - 0.16 * amount], np.float32)
    lift = np.array([0.035, 0.02, -0.01], np.float32) * amount
    a = a * mul + lift
    # golden highlights
    lum = (0.3 * a[..., 0] + 0.59 * a[..., 1] + 0.11 * a[..., 2])[..., None]
    a = a + (lum ** 2) * np.array([0.05, 0.03, -0.02], np.float32) * amount
    return np.clip(a * 255, 0, 255)


def degreen(arr, amount=1.0):
    """Puxa verdes e roxos/magentas para o dourado (paleta sem verde)."""
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    lum = 0.3 * r + 0.59 * g + 0.11 * b
    m_green = np.clip((g - np.maximum(r, b)) / 40.0, 0, 1)
    m_mag = np.clip((np.minimum(r, b) - g) / 50.0, 0, 1)
    m = (np.maximum(m_green, m_mag) * amount)[..., None]
    gold = lum[..., None] * np.array([1.18, 0.95, 0.55], np.float32)
    return np.clip(arr * (1 - m) + gold * m, 0, 255)


def screen(base, light):
    """base, light float32 0..255"""
    return 255 - (255 - base) * (255 - light) / 255


# ---------------------------------------------------------------- logo
def make_logo(height=110, dark=False):
    """Logo: arquivo fornecido ou wordmark provisório REDE360."""
    if LOGO_FILE and os.path.exists(LOGO_FILE):
        lg = Image.open(LOGO_FILE).convert('RGBA')
        s = height / lg.height
        lg = lg.resize((int(lg.width * s), height), Image.LANCZOS)
        sh = Image.new('RGBA', (lg.width + 60, lg.height + 60), (0, 0, 0, 0))
        a = Image.new('L', sh.size, 0)
        a.paste(lg.getchannel('A'), (30, 34))
        a = a.filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * 0.35))
        sh.alpha_composite(Image.merge('RGBA', [Image.new('L', sh.size, c) for c in DEEP] + [a]))
        sh.alpha_composite(lg, (30, 30))
        return sh
    f1 = F('sans9', int(height * 0.82))
    f2 = F('serif_i', int(height * 0.95))
    c1 = DEEP if dark else WHITE
    shadow = None if dark else (DEEP, (0, 4), 8, 0.45)
    t1 = text_layer('REDE', f1, c1, tracking=2, shadow=shadow, pad=20)
    t2 = text_layer('360', f2, None, gradient=GOLD_GRAD if not dark else GOLD_GRAD_DARK,
                    shadow=(DEEP, (0, 4), 8, 0.35), pad=20)
    small = text_layer('R E V I S T A', F('sans7', int(height * 0.2)), BRONZE if dark else WHITE, pad=10,
                       shadow=shadow)
    w = t1.width + t2.width - 50
    h = max(t1.height, t2.height) + small.height - 10
    out = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    out.alpha_composite(small, ((w - small.width) // 2, 0))
    yb = small.height - 22
    out.alpha_composite(t1, (0, yb + (t2.height - t1.height) // 2 + 4))
    out.alpha_composite(t2, (t1.width - 50, yb))
    return out


# ---------------------------------------------------------------- sunflower
def make_sunflower(R=420):
    S = 2 * R + 40
    sc = 2  # supersample
    img = Image.new('RGBA', (S * sc, S * sc), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = S * sc / 2
    rng = random.Random(7)

    def petal(angle, length, width, color, edge):
        pts = []
        for i in range(41):
            t = i / 40
            # petal outline (pointed ellipse)
            r = length * (0.32 + 0.68 * t)
            wv = width * math.sin(math.pi * t) ** 0.8 * (1 - 0.25 * t)
            pts.append((r, wv))
        poly_l, poly_r = [], []
        for r, wv in pts:
            for side, lst in ((1, poly_l), (-1, poly_r)):
                ang = angle + side * math.atan2(wv, r)
                rr = math.hypot(r, wv)
                lst.append((c + rr * math.cos(ang), c + rr * math.sin(ang)))
        poly = poly_l + poly_r[::-1]
        d.polygon(poly, fill=edge)
        # inner lighter part
        inner = []
        for r, wv in pts:
            for side in (1,):
                pass
        poly2 = []
        for (r, wv) in pts:
            ang = angle + math.atan2(wv * 0.7, r)
            poly2.append((c + math.hypot(r, wv * .7) * math.cos(ang), c + math.hypot(r, wv * .7) * math.sin(ang)))
        for (r, wv) in pts[::-1]:
            ang = angle - math.atan2(wv * 0.7, r)
            poly2.append((c + math.hypot(r, wv * .7) * math.cos(ang), c + math.hypot(r, wv * .7) * math.sin(ang)))
        d.polygon(poly2, fill=color)

    L = R * sc
    n = 24
    for k in range(n):  # back layer
        a = 2 * math.pi * k / n + math.pi / n
        petal(a, L * (0.95 + 0.06 * rng.random()), L * 0.16, (240, 165, 0), (205, 128, 0))
    for k in range(n):  # front layer
        a = 2 * math.pi * k / n + rng.uniform(-0.04, 0.04)
        petal(a, L * (0.86 + 0.06 * rng.random()), L * 0.15, (255, 196, 20), (232, 150, 0))
    # disk
    dr = L * 0.36
    d.ellipse((c - dr * 1.06, c - dr * 1.06, c + dr * 1.06, c + dr * 1.06), fill=(150, 90, 10))
    d.ellipse((c - dr, c - dr, c + dr, c + dr), fill=(78, 46, 16))
    ga = math.pi * (3 - math.sqrt(5))
    N = 520
    for i in range(N):
        r = dr * 0.96 * math.sqrt(i / N)
        a = i * ga
        x, y = c + r * math.cos(a), c + r * math.sin(a)
        s = 3.2 * sc * (0.6 + 0.6 * r / dr)
        col = (52, 30, 10) if i % 2 else (112, 70, 24)
        if r > dr * 0.75:
            col = (120, 78, 20) if i % 3 else (60, 36, 12)
        d.ellipse((x - s, y - s, x + s, y + s), fill=col)
    img = img.resize((S, S), Image.LANCZOS)
    # soft shadow
    sh = img.getchannel('A').filter(ImageFilter.GaussianBlur(18)).point(lambda v: int(v * 0.35))
    out = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    out.alpha_composite(Image.merge('RGBA', [Image.new('L', (S, S), c_) for c_ in (120, 70, 0)] + [sh]), (0, 0))
    out = ImageChops.offset(out, 8, 14)
    out.alpha_composite(img)
    return out


# ---------------------------------------------------------------- sources
def cover(img, w, h):
    s = max(w / img.width, h / img.height)
    im = img.resize((math.ceil(img.width * s), math.ceil(img.height * s)), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


class Clip:
    """Camila — crop para remover marcas/legendas do vídeo original, escala para 1080x1920."""

    def __init__(self, start, nframes):
        vf = ('crop=306:545:52:20,scale=1080:1920:flags=lanczos,'
              'eq=saturation=1.05:contrast=1.04,unsharp=5:5:0.6')
        self.p = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{start:.3f}', '-i', CAMILA,
                                   '-vf', vf, '-frames:v', str(nframes + 2), '-f', 'rawvideo',
                                   '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
        self.last = None

    def next(self):
        buf = self.p.stdout.read(W * H * 3)
        if len(buf) == W * H * 3:
            self.last = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        return self.last


def photo_card(path, box, max_w=900, max_h=1180, rot=0.0):
    im = Image.open(path).convert('RGB').crop(box)
    s = min(max_w / im.width, max_h / im.height)
    im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    arr = warm_grade(degreen(np.asarray(im).astype(np.float32), 0.45), 0.8)
    im = Image.fromarray(arr.astype(np.uint8))
    b = 14
    card = Image.new('RGBA', (im.width + 2 * b, im.height + 2 * b))
    g = Image.fromarray(vgrad(card.width, card.height, [(0, (255, 230, 140)), (0.5, (214, 160, 30)),
                                                       (1, (255, 214, 100))]).astype(np.uint8))
    card.paste(g, (0, 0))
    card.paste(im, (b, b))
    pad = 60
    out = Image.new('RGBA', (card.width + 2 * pad, card.height + 2 * pad), (0, 0, 0, 0))
    sh = Image.new('L', out.size, 0)
    ImageDraw.Draw(sh).rectangle((pad + 6, pad + 18, pad + card.width + 6, pad + card.height + 18), fill=150)
    sh = sh.filter(ImageFilter.GaussianBlur(22))
    out.alpha_composite(Image.merge('RGBA', [Image.new('L', out.size, c) for c in (60, 35, 0)] + [sh]))
    out.alpha_composite(card, (pad, pad))
    if rot:
        out = out.rotate(rot, Image.BICUBIC, expand=True)
    bg = Image.open(path).convert('RGB').crop(box)
    bg = cover(bg, W // 4, H // 4).filter(ImageFilter.GaussianBlur(10)).resize((W, H), Image.BICUBIC)
    bga = warm_grade(degreen(np.asarray(bg).astype(np.float32), 1.0), 1.4)
    bga = bga * 0.45 + np.array([205, 145, 25], np.float32) * 0.55  # wash in gold
    return out, bga.astype(np.float32)


# ---------------------------------------------------------------- precompute
print('preparando elementos...', flush=True)
LOGO_D = logo360.full_logo(FD, 340, dark=False)      # cena D (sobre vídeo)
LOGO_E = logo360.full_logo(FD, 380, dark=True)       # cartaz final
LOGO_S = logo360.full_logo(FD, 270, dark=False)      # cena C (fixa)
LOGO_DARK = logo360.full_logo(FD, 360, dark=True)    # cena B
SYMBOL = logo360.symbol(240)
_wm = logo360.wordmark(FD, 200, dark=True, tagline=False)
WORDMARK_DARK = _wm.resize((560, int(_wm.height * 560 / _wm.width)), Image.LANCZOS)
SUN = make_sunflower(420)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
VIGNETTE = (1 - 0.38 * np.clip(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2, 0, 1))[..., None]
LEAK = glow_blob(700, (255, 190, 60), 0.9)
LEAK2 = glow_blob(520, (255, 225, 140), 0.8)

# sparkles (bokeh) positions
rng = np.random.default_rng(3)
SPARK = [(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(3, 9), rng.uniform(0, 6.28), rng.uniform(.5, 1.6))
         for _ in range(70)]


def draw_sparkles(canvas, t, alpha=1.0, color=(255, 240, 190), drift=40):
    d = ImageDraw.Draw(canvas)
    for (x, y, r, ph, sp) in SPARK:
        a = (0.5 + 0.5 * math.sin(t * 3 * sp + ph)) * alpha
        yy_ = (y - t * drift * sp) % H
        if a < 0.05:
            continue
        rr = r * (0.7 + 0.5 * a)
        d.ellipse((x - rr, yy_ - rr, x + rr, yy_ + rr), fill=color + (int(200 * a),))
        if r > 7:  # star cross
            L = rr * 3.2
            d.line((x - L, yy_, x + L, yy_), fill=color + (int(150 * a),), width=2)
            d.line((x, yy_ - L, x, yy_ + L), fill=color + (int(150 * a),), width=2)


def sun_rays(cx, cy, t, n=14, length=1600, color=(255, 236, 170), alpha=0.25, spread=0.09):
    layer = Image.new('RGBA', (W // 2, H // 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx2, cy2, L = cx / 2, cy / 2, length / 2
    for k in range(n):
        a = 2 * math.pi * k / n + t * 0.12
        p = [(cx2, cy2), (cx2 + L * math.cos(a - spread), cy2 + L * math.sin(a - spread)),
             (cx2 + L * math.cos(a + spread), cy2 + L * math.sin(a + spread))]
        d.polygon(p, fill=color + (int(255 * alpha),))
    return layer.filter(ImageFilter.GaussianBlur(12)).resize((W, H), Image.BILINEAR)


# ---- Scene A (call screen)
A_BG = vgrad(W, H, [(0, (255, 251, 236)), (0.55, (255, 236, 178)), (1, (242, 190, 72))])
A_TITLE = WORDMARK_DARK
A_CALL = [text_layer('chamando' + '.' * k, F('sans7', 54), GOLD_D) for k in range(4)]
A_SUB = text_layer('chamada de vídeo', F('sans5', 34), (150, 110, 30))
A_SLIDE_TXT = text_layer('deslize para atender', F('sans7', 40), (120, 80, 0))
A_PILL = pill(820, 150, (255, 255, 255, 150), border=(225, 175, 50, 255), bw=4)


def phone_icon(size=70, color=WHITE):
    img = Image.new('RGBA', (size * 4, size * 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = size * 4
    d.arc((s * .18, s * .18, s * .82, s * .82), 120, 240, fill=color, width=int(s * .16))
    d.ellipse((s * .16, s * .18, s * .40, s * .38), fill=color)
    d.ellipse((s * .16, s * .62, s * .40, s * .82), fill=color)
    img = img.resize((size, size), Image.LANCZOS).rotate(-45, Image.BICUBIC)
    return img


PHONE = phone_icon(72)


def avatar(size=330):
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    g = Image.fromarray(radial(size, size, size * 0.4, size * 0.35, size * 0.85,
                               (255, 255, 250), (246, 232, 200)).astype(np.uint8)).convert('RGBA')
    m = Image.new('L', (size, size), 0)
    ImageDraw.Draw(m).ellipse((0, 0, size - 1, size - 1), fill=255)
    g.putalpha(m)
    img.alpha_composite(g)
    ImageDraw.Draw(img).ellipse((0, 0, size - 1, size - 1), outline=(212, 160, 23, 255), width=6)
    lg = SYMBOL.resize((int(size * 0.72), int(size * 0.72)), Image.LANCZOS)
    img.alpha_composite(lg, ((size - lg.width) // 2, (size - lg.height) // 2))
    return img


AVATAR = avatar(330)

# ---- Scene B
B_T1 = text_layer('EDIÇÃO DE', F('serif', 120), DEEP, tracking=2,
                  shadow=((255, 255, 255), (0, 4), 3, 0.7))
B_T2 = text_layer('JANEIRO', F('serif', 205), None, gradient=GOLD_GRAD_DARK, tracking=4,
                  shadow=(DEEP, (0, 8), 10, 0.45), glow=((255, 255, 255), 18, 1.6))
_t = text_layer('OFICIALMENTE ABERTA', F('sans8', 52), WHITE, tracking=6)
B_PILL = pill(_t.width + 40, 120, (107, 67, 0, 245), border=(255, 213, 79, 255), bw=4)
B_PILL.alpha_composite(_t, ((B_PILL.width - _t.width) // 2, (B_PILL.height - _t.height) // 2))
B_BG = radial(W, H, W / 2, H * 0.47, 1300, (255, 246, 205), (226, 160, 30), power=1.1)

# ---- Scene C
_t = text_layer('EDIÇÃO DE JANEIRO  •  01 JAN', F('sans8', 40), GOLD_L, tracking=3)
C_PILL = pill(_t.width + 30, 96, (52, 33, 0, 200), border=(255, 213, 79, 255), bw=3)
C_PILL.alpha_composite(_t, ((C_PILL.width - _t.width) // 2, (C_PILL.height - _t.height) // 2))

cards = {
    'mulheres': photo_card(IMG_MULHERES, (0, 0, 1290, 1020), rot=-2.0),
    'lorenzo': photo_card(IMG_LORENZO, (380, 430, 905, 1400), max_h=1150, rot=1.8),
    'geleia': photo_card(IMG_GELEIA, (440, 1180, 1160, 1590), rot=-1.6),
    'geleia2': photo_card(IMG_GELEIA, (770, 60, 1290, 720), max_h=1000, rot=2.0),
    'queijo': photo_card(IMG_QUEIJO, (250, 612, 768, 1012), rot=1.5),
    'mulheres2': photo_card(IMG_MULHERES, (430, 100, 1120, 1020), max_h=1150, rot=-1.5),
}

# girassol scene background
GIR_BG = vgrad(W, H, [(0, (255, 226, 120)), (0.5, (250, 190, 60)), (1, (214, 130, 10))])

# (tipo, fonte/arg, duração em frames)
BEAT = 42  # ~1.4s por corte (ritmo ~86 bpm, 2 tempos)
C_CUTS = [
    ('cam', 0.3), ('card', 'mulheres'), ('cam', 2.2), ('card', 'lorenzo'), ('card', 'geleia'),
    ('cam', 4.2), ('card', 'queijo'), ('card', 'mulheres2'), ('gir', None), ('cam', 13.4),
]

# ---- Scene D
D_T1 = text_layer('CAMILA TELES', F('serif', 118), WHITE, tracking=2,
                  shadow=(DEEP, (0, 6), 10, 0.7), glow=((255, 196, 60), 22, 1.4))
_t = text_layer('É A CAPA DE JANEIRO', F('sans8', 54), DEEP, tracking=5)
D_PILL = pill(_t.width + 60, 116, (255, 213, 79, 255), border=(255, 245, 210, 255), bw=4)
D_PILL.alpha_composite(_t, ((D_PILL.width - _t.width) // 2, (D_PILL.height - _t.height) // 2 + 2))
D_KICK = text_layer('NA CAPA', F('sans7', 30), GOLD_L, tracking=12, shadow=(DEEP, (0, 2), 4, 0.8))
D_GRAD = vgrad(W, H, [(0, (0, 0, 0)), (0.55, (0, 0, 0)), (1, (1, 1, 1))])[..., :1]
D_GRAD_TOP = vgrad(W, H, [(0, (1, 1, 1)), (0.16, (0, 0, 0)), (1, (0, 0, 0))])[..., :1]

# ---- Scene E
E_BG = vgrad(W, H, [(0, (214, 150, 18)), (0.45, (246, 200, 70)), (1, (255, 243, 175))])
E_DATE = text_layer('01 JAN', F('serif', 250), WHITE, tracking=4,
                    shadow=(BRONZE, (0, 10), 12, 0.55), glow=((255, 240, 180), 20, 1.2))
E_ED = text_layer('EDIÇÃO DE JANEIRO', F('sans9', 62), DEEP, tracking=6)
E_CAPA = text_layer('CAMILA TELES NA CAPA', F('serif7', 66), BRONZE, tracking=2)
_t = text_layer('@revistarede360', F('sans8', 50), WHITE, tracking=1)
E_HANDLE = pill(_t.width + 70, 112, (107, 67, 0, 255), border=(255, 230, 150, 255), bw=4)
E_HANDLE.alpha_composite(_t, ((E_HANDLE.width - _t.width) // 2, (E_HANDLE.height - _t.height) // 2))
E_LINE = Image.new('RGBA', (420, 6), (0, 0, 0, 0))
ImageDraw.Draw(E_LINE).rounded_rectangle((0, 0, 419, 5), 3, fill=(107, 67, 0, 255))


# ---------------------------------------------------------------- scenes
def scene_A(t):  # 0..3s
    base = A_BG.copy()
    # sunrise
    sy = 2050 - 520 * ease_out(t / 3.0)
    base = screen(base, radial(W, H, W / 2, sy, 900, (255, 214, 110), (0, 0, 0), power=0.9) * 0.9)
    can = Image.fromarray(base.astype(np.uint8)).convert('RGBA')
    can.alpha_composite(sun_rays(W / 2, sy, t, alpha=0.22))
    sun = glow_blob(260, (255, 250, 220), 1.0)
    can.alpha_composite(sun, (int(W / 2 - 260), int(sy - 260)))
    draw_sparkles(can, t, alpha=0.8, color=(255, 230, 150), drift=20)
    # avatar + pulse rings
    cy = 560
    d = ImageDraw.Draw(can)
    for k in range(3):
        ph = ((t * 0.9) + k / 3) % 1.0
        r = 175 + 150 * ph
        a = int(170 * (1 - ph))
        d.ellipse((W / 2 - r, cy - r, W / 2 + r, cy + r), outline=(212, 160, 23, a), width=5)
    intro = ease_out(t / 0.6)
    paste_center(can, AVATAR, W / 2, cy, alpha=intro, scale=0.85 + 0.15 * intro + 0.02 * math.sin(t * 6))
    paste_center(can, A_SUB, W / 2, 860, alpha=intro)
    paste_center(can, A_TITLE, W / 2, 975, alpha=ease_out((t - 0.15) / 0.6))
    paste_center(can, A_CALL[int(t * 3) % 4], W / 2 + 0, 1090, alpha=ease_out((t - 0.3) / 0.6))
    # slider
    py = 1600
    sa = ease_out((t - 0.4) / 0.6)
    paste_center(can, A_PILL, W / 2, py, alpha=sa)
    shimmer = 0.55 + 0.45 * math.sin(t * 7)
    paste_center(can, A_SLIDE_TXT, W / 2 + 50, py, alpha=sa * shimmer * (1 - ease_io((t - 2.2) / 0.4)))
    kx0, kx1 = W / 2 - 410 + 75, W / 2 + 410 - 75
    k = ease_io((t - 2.25) / 0.6)
    kx = kx0 + (kx1 - kx0) * k + (math.sin(t * 9) * 8 if t < 2.2 else 0)
    knob = Image.new('RGBA', (140, 140), (0, 0, 0, 0))
    kg = Image.fromarray(radial(140, 140, 50, 45, 120, (255, 224, 120), (190, 128, 0)).astype(np.uint8)).convert('RGBA')
    m = Image.new('L', (140, 140), 0)
    ImageDraw.Draw(m).ellipse((4, 4, 135, 135), fill=255)
    kg.putalpha(m)
    knob.alpha_composite(kg)
    knob.alpha_composite(PHONE, (34, 34))
    paste_center(can, knob, kx, py, alpha=sa)
    return can


def flash(can, amount, color=(255, 246, 215)):
    if amount <= 0:
        return can
    ov = Image.new('RGBA', can.size, color + (int(255 * clamp01(amount)),))
    can.alpha_composite(ov)
    return can


def scene_B(t):  # local 0..3
    base = B_BG.copy()
    can = Image.fromarray(base.astype(np.uint8)).convert('RGBA')
    can.alpha_composite(sun_rays(W / 2, H * 0.47, t + 3, n=18, alpha=0.18, color=(255, 250, 220)))
    # light leaks
    lx = -200 + 300 * t
    can.alpha_composite(LEAK2, (int(lx), -300))
    draw_sparkles(can, t + 3, alpha=1.0, color=(255, 255, 235), drift=35)
    a1 = ease_out((t - 0.15) / 0.5)
    paste_center(can, B_T1, W / 2, 760 - 30 * (1 - a1), alpha=a1)
    a2 = ease_out((t - 0.3) / 0.6)
    paste_center(can, B_T2, W / 2, 935, alpha=a2, scale=1.25 - 0.25 * a2 + 0.012 * t)
    a3 = ease_out((t - 0.85) / 0.5)
    paste_center(can, B_PILL, W / 2, 1150 + 40 * (1 - a3), alpha=a3)
    paste_center(can, LOGO_DARK, W / 2, 330, alpha=ease_out(t / 0.5))
    # ornamental lines
    d = ImageDraw.Draw(can)
    lw = int(300 * ease_out((t - 0.6) / 0.6))
    if lw > 2:
        for side in (-1, 1):
            x0 = W / 2 + side * 60
            d.line((x0, 1290, x0 + side * lw, 1290), fill=(107, 67, 0, 220), width=4)
        d.polygon([(W / 2, 1276), (W / 2 + 14, 1290), (W / 2, 1304), (W / 2 - 14, 1290)], fill=(107, 67, 0, 230))
    flash(can, 1 - ease_out(t / 0.45))
    return can


_clips = {}


def cam_frame(start, i, nframes, key):
    if key not in _clips:
        _clips[key] = Clip(start, nframes)
    return _clips[key].next()


def kb(arr, z, ox=0.0, oy=0.0):
    """zoom an array (HxWx3) by z centred with offset (fraction)."""
    if z <= 1.0001 and ox == 0 and oy == 0:
        return arr
    im = Image.fromarray(arr.astype(np.uint8))
    w, h = W / z, H / z
    cx = min(max(W / 2 + ox * W, w / 2), W - w / 2)
    cy = min(max(H / 2 + oy * H, h / 2), H - h / 2)
    box = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
    return np.asarray(im.resize((W, H), Image.BILINEAR, box=box)).astype(np.float32)


def scene_C(t, f):  # local 0..14s ; f local frame
    idx = min(f // BEAT, len(C_CUTS) - 1)
    lf = f - idx * BEAT
    lt = lf / FPS
    p = lf / BEAT
    kind, arg = C_CUTS[idx]
    if kind == 'cam':
        fr = cam_frame(arg, lf, BEAT, ('C', idx)).astype(np.float32)
        fr = kb(fr, 1.04 + 0.06 * p, 0.0, -0.01)
        base = warm_grade(degreen(fr, 0.85), 1.0) * VIGNETTE
        can = Image.fromarray(base.astype(np.uint8)).convert('RGBA')
    elif kind == 'card':
        card, bg = cards[arg]
        bgz = kb(bg, 1.05 + 0.08 * p)
        can = Image.fromarray(bgz.astype(np.uint8)).convert('RGBA')
        draw_sparkles(can, t, alpha=0.6)
        s = 0.92 + 0.08 * ease_out(p * 1.4) + 0.03 * p
        paste_center(can, card, W / 2, H / 2 - 40 + 30 * (1 - ease_out(p * 2)), scale=s)
    else:  # girassol
        can = Image.fromarray(GIR_BG.astype(np.uint8)).convert('RGBA')
        can.alpha_composite(sun_rays(W / 2, H * 0.45, t, n=16, alpha=0.22, color=(255, 245, 200)))
        draw_sparkles(can, t, alpha=1.0)
        sf = SUN.rotate(-lt * 14, Image.BICUBIC)
        paste_center(can, sf, W / 2, H * 0.45, scale=1.0 + 0.10 * p)
    # light leak sweeping
    lx = -900 + (p * 1600)
    can.alpha_composite(LEAK, (int(lx), int(-200 + 300 * (idx % 3))))
    # cut flash
    flash(can, 0.55 * (1 - lf / 4) if lf < 4 else 0)
    # fixed overlays
    paste_center(can, LOGO_S, W / 2, 175)
    paste_center(can, C_PILL, W / 2, 1660, alpha=ease_out(t / 0.4))
    if t < 0.4:
        flash(can, 1 - t / 0.4)
    return can


def scene_D(t, f):  # local 0..6s
    fr = cam_frame(6.6, f, 6 * FPS, 'D').astype(np.float32)
    fr = kb(fr, 1.02 + 0.10 * (t / 6), 0.0, -0.02)
    base = warm_grade(degreen(fr, 0.9), 1.3) * VIGNETTE
    # golden gradient at bottom/top for legibility
    gold_bottom = np.array([70, 42, 0], np.float32)
    base = base * (1 - 0.82 * D_GRAD) + gold_bottom * 0.82 * D_GRAD
    base = base * (1 - 0.55 * D_GRAD_TOP) + gold_bottom * 0.55 * D_GRAD_TOP
    can = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert('RGBA')
    lx = -600 + 220 * t
    can.alpha_composite(LEAK, (int(lx), -500))
    draw_sparkles(can, t, alpha=0.7)
    # magazine frame
    fa = ease_out((t - 0.2) / 0.6)
    d = ImageDraw.Draw(can)
    m = 46
    d.rectangle((m, m, W - m, H - m), outline=(255, 213, 79, int(230 * fa)), width=4)
    paste_center(can, LOGO_D, W / 2, 230, alpha=fa)
    paste_center(can, D_KICK, W / 2, 1390, alpha=ease_out((t - 0.4) / 0.5))
    # name reveal (wipe)
    a = ease_out((t - 0.5) / 0.8)
    if a > 0:
        lay = D_T1.copy()
        wipe = Image.new('L', lay.size, 0)
        ImageDraw.Draw(wipe).rectangle((0, 0, int(lay.width * a), lay.height), fill=255)
        lay.putalpha(ImageChops.multiply(lay.getchannel('A'), wipe))
        paste_center(can, lay, W / 2, 1500, scale=1.0 + 0.01 * t)
    a2 = ease_out((t - 1.2) / 0.6)
    paste_center(can, D_PILL, W / 2, 1665 + 40 * (1 - a2), alpha=a2)
    flash(can, 0.9 * (1 - ease_out(t / 0.35)))
    return can


def scene_E(t):  # local 0..4s
    can = Image.fromarray(E_BG.astype(np.uint8)).convert('RGBA')
    can.alpha_composite(sun_rays(W / 2, 250, t, n=16, alpha=0.18, color=(255, 248, 210)))
    draw_sparkles(can, t + 20, alpha=0.9)
    sa = ease_out(t / 0.9)
    sf = SUN.rotate(-t * 8, Image.BICUBIC)
    paste_center(can, sf, W - 120 + 200 * (1 - sa), H - 130 + 200 * (1 - sa), scale=1.05)
    paste_center(can, LOGO_E, W / 2, 290, alpha=ease_out(t / 0.5))
    a = ease_out((t - 0.2) / 0.6)
    paste_center(can, E_DATE, W / 2, 680, alpha=a, scale=1.2 - 0.2 * a + 0.01 * t)
    a = ease_out((t - 0.55) / 0.5)
    paste_center(can, E_ED, W / 2, 900 + 30 * (1 - a), alpha=a)
    a = ease_out((t - 0.75) / 0.5)
    paste_center(can, E_LINE, W / 2, 985, alpha=a, scale=max(0.05, a))
    a = ease_out((t - 0.9) / 0.5)
    paste_center(can, E_CAPA, W / 2, 1070 + 30 * (1 - a), alpha=a)
    a = ease_out((t - 1.2) / 0.5)
    paste_center(can, E_HANDLE, W / 2, 1250 + 30 * (1 - a), alpha=a, scale=1 + 0.02 * math.sin(t * 4) * a)
    flash(can, 1 - ease_out(t / 0.4))
    return can


def render(f):
    t = f / FPS
    if t < 3:
        can = scene_A(t)
        if t > 2.75:
            flash(can, (t - 2.75) / 0.25)
    elif t < 6:
        can = scene_B(t - 3)
        if t > 5.85:
            flash(can, (t - 5.85) / 0.15)
    elif t < 20:
        can = scene_C(t - 6, f - 180)
        if t > 19.85:
            flash(can, (t - 19.85) / 0.15)
    elif t < 26:
        can = scene_D(t - 20, f - 600)
        if t > 25.75:
            flash(can, (t - 25.75) / 0.25)
    else:
        can = scene_E(t - 26)
    return can.convert('RGB')


if PREVIEW:
    for sec in [1.0, 2.7, 4.5, 6.5, 7.5, 9.5, 11.0, 15.5, 18.5, 22.5, 28.5]:
        f = int(sec * FPS)
        _clips.clear()
        # warm up clips correctly for preview by re-opening at offset
        render(f).save(f'{OUT}_{sec:05.1f}.jpg', quality=88)
        print('preview', sec, flush=True)
    sys.exit()

enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                        '-r', str(FPS), '-i', '-', '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo',
                        '-shortest', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17',
                        '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-movflags', '+faststart',
                        '-c:a', 'aac', '-b:a', '128k', OUT], stdin=subprocess.PIPE)
for f in range(NF):
    enc.stdin.write(render(f).tobytes())
    if f % 60 == 0:
        print(f'frame {f}/{NF}', flush=True)
enc.stdin.close()
enc.wait()
print('ok', OUT)
