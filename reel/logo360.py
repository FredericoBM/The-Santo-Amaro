"""Logo REDE360 redesenhada em vetor (símbolo de 6 triângulos + wordmark)."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont


def _sdf_tri(px, py, A, B, C):
    """Signed distance from points to triangle ABC (negative inside)."""
    def seg(ax, ay, bx, by):
        ex, ey = bx - ax, by - ay
        wx, wy = px - ax, py - ay
        t = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey), 0, 1)
        dx, dy = wx - ex * t, wy - ey * t
        return np.sqrt(dx * dx + dy * dy), ex * wy - ey * wx
    d1, c1 = seg(*A, *B)
    d2, c2 = seg(*B, *C)
    d3, c3 = seg(*C, *A)
    d = np.minimum(np.minimum(d1, d2), d3)
    inside = ((c1 >= 0) & (c2 >= 0) & (c3 >= 0)) | ((c1 <= 0) & (c2 <= 0) & (c3 <= 0))
    return np.where(inside, -d, d)


def symbol(size=600):
    """Gold 6-triangle symbol, RGBA, square `size`."""
    ss = 2
    N = size * ss
    k = N / 560.0  # design space 560
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    px, py = xx / k - 280, yy / k - 280
    alpha = np.zeros((N, N), np.float32)
    R, TH = 30.0, 44.0
    petals = [(-90, -152, -1), (90, -152, 1), (-170, 0, 1), (170, 0, -1), (-90, 152, -1), (90, 152, 1)]
    for cx, cy, d in petals:  # d=1 -> vertex points right (▷)
        A = (cx + d * 83, cy)
        B = (cx - d * 42, cy - 75)
        C = (cx - d * 42, cy + 75)
        s = _sdf_tri(px, py, A, B, C)
        ring = np.clip((R - s) * k / 1.0, 0, 1) * np.clip((s - (R - TH)) * k / 1.0, 0, 1)
        alpha = np.maximum(alpha, ring)
    # metallic shading: height from blurred alpha, light from top-left
    a_img = Image.fromarray((alpha * 255).astype(np.uint8))
    h = np.asarray(a_img.filter(ImageFilter.GaussianBlur(6 * ss))).astype(np.float32) / 255
    gy, gx = np.gradient(h)
    shade = (-gx * 0.7 - gy * 0.7) * 18
    base_t = (yy / N)  # vertical gradient
    c_light = np.array([255, 236, 160], np.float32)
    c_mid = np.array([228, 170, 40], np.float32)
    c_dark = np.array([160, 104, 10], np.float32)
    t = np.clip(0.45 + 0.25 * np.sin(base_t * 9 + xx / N * 4) + shade, 0, 1)[..., None]
    col = np.where(t > 0.5, c_mid + (c_light - c_mid) * (t - 0.5) * 2, c_dark + (c_mid - c_dark) * t * 2)
    out = np.dstack([np.clip(col, 0, 255), alpha * 255]).astype(np.uint8)
    return Image.fromarray(out, 'RGBA').resize((size, size), Image.LANCZOS)


def _grad_fill(mask, stops):
    w, h = mask.size
    ys = np.linspace(0, 1, h)
    cols = np.stack([np.interp(ys, [s[0] for s in stops], [s[1][c] for s in stops]) for c in range(3)], -1)
    arr = np.repeat(cols[:, None, :], w, 1).astype(np.uint8)
    im = Image.fromarray(arr).convert('RGBA')
    im.putalpha(mask)
    return im


GOLD = [(0.15, (255, 232, 150)), (0.5, (226, 166, 36)), (0.9, (160, 104, 10))]
GOLD_DEEP = [(0.1, (196, 136, 20)), (0.55, (150, 96, 6)), (0.95, (96, 60, 0))]


def wordmark(font_dir, height=200, dark=True, tagline=True):
    """REDE (escuro ou claro) + 360 dourado + tagline."""
    f = ImageFont.truetype(os.path.join(font_dir, 'playfair-display-latin-700-normal.woff'), height)
    ft = ImageFont.truetype(os.path.join(font_dir, 'montserrat-latin-500-normal.woff'), int(height * 0.165))
    b1, b2 = f.getbbox('REDE'), f.getbbox('360', features=['lnum'])
    w1, w2 = b1[2] - b1[0], b2[2] - b2[0]
    gap = int(height * 0.02)
    top = min(b1[1], b2[1])
    capH = max(b1[3], b2[3]) - top
    tag = 'POLÍTICA  •  NEGÓCIOS  •  CONEXÕES'
    track = height * 0.075
    tw = sum(ft.getlength(c) for c in tag) + track * (len(tag) - 1)
    W = int(max(w1 + w2 + gap, tw)) + 20
    tagH = int(height * 0.35) if tagline else 0
    H = capH + tagH + 20
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    x0 = (W - (w1 + w2 + gap)) // 2
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).text((x0 - b1[0], 10 - top), 'REDE', font=f, fill=255)
    if dark:
        out.alpha_composite(_grad_fill(m, [(0, (40, 32, 26)), (1, (8, 6, 5))]))
    else:
        out.alpha_composite(_grad_fill(m, [(0, (255, 255, 255)), (1, (255, 244, 220))]))
    m2 = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m2).text((x0 + w1 + gap - b2[0], 10 - top), '360', font=f, fill=255, features=['lnum'])
    out.alpha_composite(_grad_fill(m2, GOLD_DEEP if dark else GOLD))
    if tagline:
        m3 = Image.new('L', (W, H), 0)
        d = ImageDraw.Draw(m3)
        x = (W - tw) / 2
        y = 10 + capH + int(height * 0.14)
        for c in tag:
            d.text((x, y), c, font=ft, fill=255)
            x += ft.getlength(c) + track
        col = (40, 30, 20) if dark else (255, 240, 205)
        out.alpha_composite(Image.merge('RGBA', [Image.new('L', (W, H), v) for v in col] + [m3]))
    return out


def full_logo(font_dir, width=600, dark=True, tagline=True, shadow=True):
    wm = wordmark(font_dir, 200, dark, tagline)
    sym = symbol(int(wm.width * 0.56))
    gap = int(wm.width * 0.04)
    W, H = wm.width, sym.height + gap + wm.height
    out = Image.new('RGBA', (W + 60, H + 60), (0, 0, 0, 0))
    lay = Image.new('RGBA', out.size, (0, 0, 0, 0))
    lay.alpha_composite(sym, ((out.width - sym.width) // 2, 30))
    lay.alpha_composite(wm, (30, 30 + sym.height + gap))
    if shadow:
        if dark:
            a = lay.getchannel('A').filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.35))
            sc = (255, 250, 230)
        else:
            a = lay.getchannel('A').filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(16))
            a = a.point(lambda v: min(255, int(v * 1.1)))
            sc = (30, 18, 0)
        sh = Image.merge('RGBA', [Image.new('L', out.size, c) for c in sc] + [a])
        out.alpha_composite(sh, (0, 6))
    out.alpha_composite(lay)
    s = width / out.width
    return out.resize((width, int(out.height * s)), Image.LANCZOS)


if __name__ == '__main__':
    import sys
    fd = sys.argv[1]
    a = full_logo(fd, 600, dark=True)
    b = full_logo(fd, 600, dark=False)
    bg = Image.new('RGBA', (1260, max(a.height, b.height) + 40), (236, 222, 200, 255))
    bg.alpha_composite(a, (10, 20))
    dk = Image.new('RGBA', (620, bg.height), (70, 45, 10, 255))
    bg.alpha_composite(dk, (640, 0))
    bg.alpha_composite(b, (650, 20))
    bg.convert('RGB').save(sys.argv[2])
