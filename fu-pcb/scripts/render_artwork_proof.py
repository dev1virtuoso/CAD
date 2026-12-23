#!/usr/bin/env python3
"""Render a warm, reference-like 2D artwork proof from the final vector art.
This is an illustrative colour proof (not a KiCad 3D screenshot).
"""
from __future__ import annotations
import json, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / '.deps'))
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import numpy as np

W = 1800
PX_PER_MM = 16.2   # chosen so the 90 mm diamond fills the same 1800 px proof frame
C = W // 2
R = 45.0
BG = (239, 234, 225)

def tp(x, y):
    return (C + x * PX_PER_MM, C + y * PX_PER_MM)

def smoothstep(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)

def main():
    art = json.loads((ROOT / 'artwork.json').read_text())
    board_pts = [tp(0, -R), tp(R, 0), tp(0, R), tp(-R, 0)]

    # ---------- background with subtle vignette / paper tone
    yy, xx = np.mgrid[0:W, 0:W].astype(np.float32)
    d = np.sqrt((xx - C) ** 2 + (yy - C) ** 2) / C
    bg = np.zeros((W, W, 3), np.float32)
    for i, base in enumerate(BG):
        bg[..., i] = base - 28 * smoothstep((d - 0.25) / 0.95)
    # fine deterministic grain so the proof feels like a printed photo, not flat vector
    rng = np.random.default_rng(7)
    grain = rng.normal(0, 1.15, (W, W, 1)).astype(np.float32)
    bg += grain
    img = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).convert('RGBA')

    # ---------- soft drop shadow
    sh = Image.new('L', (W, W), 0)
    ds = ImageDraw.Draw(sh)
    ds.polygon([(x + 12, y + 24) for x, y in board_pts], fill=115)
    sh = sh.filter(ImageFilter.GaussianBlur(25))
    shadow = Image.new('RGBA', (W, W), (40, 28, 20, 0)); shadow.putalpha(sh)
    img = Image.alpha_composite(img, shadow)

    # ---------- board red, lacquer-like diagonal gradient
    board_mask = Image.new('L', (W, W), 0)
    ImageDraw.Draw(board_mask).polygon(board_pts, fill=255)
    yb, xb = np.mgrid[0:W, 0:W].astype(np.float32)
    t = np.clip((xb + yb - (C - R * PX_PER_MM * 1.25)) / (R * PX_PER_MM * 2.5), 0, 1)
    t = smoothstep(t)
    red_a = np.array([143, 24, 18], np.float32)
    red_b = np.array([174, 38, 28], np.float32)
    red = red_a[None, None, :] * (1 - t[..., None]) + red_b[None, None, :] * t[..., None]
    # gentle vignette + grain
    red *= (0.93 + 0.09 * (1 - smoothstep(d)))[..., None]
    red += rng.normal(0, 0.7, (W, W, 1))
    red_img = Image.fromarray(np.clip(red, 0, 255).astype(np.uint8)).convert('RGBA')
    img.paste(red_img, (0, 0), board_mask)

    # ---------- gold artwork mask
    gold_mask = Image.new('L', (W, W), 0)
    # rasterise each polygon with its own holes (even-odd), then union masks, so
    # holes of a later outer frame never erase the glyph underneath it
    for a in art['artwork']:
        p = a['polygon']
        layer = Image.new('L', (W, W), 0)
        dl = ImageDraw.Draw(layer)
        dl.polygon([tp(x, y) for x, y in p['exterior']], fill=255)
        for h in p['holes']:
            dl.polygon([tp(x, y) for x, y in h], fill=0)
        gold_mask = ImageChops.lighter(gold_mask, layer)

    # PTH hanging hole: ENIG ring + true hole (3.2 mm drill, 0.5 mm ring)
    hole = art['hole']; hx, hy = hole['center_local_mm']; hd = hole['diameter_mm']
    ring_outer = (hd / 2 + 0.5) * PX_PER_MM
    hc = tp(hx, hy)
    ring_layer = Image.new('L', (W, W), 0); drg = ImageDraw.Draw(ring_layer)
    drg.ellipse([hc[0] - ring_outer, hc[1] - ring_outer, hc[0] + ring_outer, hc[1] + ring_outer], fill=255)
    gold_mask = ImageChops.lighter(gold_mask, ring_layer)
    # soften the mask edge a hair (0.45 px) for an anti-aliased appearance
    gold_mask = gold_mask.filter(ImageFilter.GaussianBlur(0.45))

    # slightly warm metallic gradient with reflected highlight streaks
    tt = np.clip((xb * 0.55 + yb * 0.45 - (C - R * PX_PER_MM * 1.05)) / (R * PX_PER_MM * 2.1), 0, 1)
    tt = smoothstep(tt)
    g_hi = np.array([247, 224, 152], np.float32)
    g_lo = np.array([205, 157, 76], np.float32)
    gold = g_hi[None, None, :] * (1 - tt[..., None]) + g_lo[None, None, :] * tt[..., None]
    # add two wide subtle light bands reminiscent of brushed/reflective gold leaf
    band = 6.0 * np.exp(-((xb * 0.72 + yb * 0.28 - (C - 0.8 * PX_PER_MM * 40)) / 70) ** 2)
    band += 4.0 * np.exp(-((xb * 0.45 + yb * 0.55 - (C + 0.55 * PX_PER_MM * 40)) / 55) ** 2)
    gold += band[..., None] + rng.normal(0, 0.8, (W, W, 1))
    gold_img = Image.fromarray(np.clip(gold, 0, 255).astype(np.uint8)).convert('RGBA')

    # thin lower-right dark bevel contributes to a raised-gold look
    low = Image.new('L', (W, W), 0)
    low.paste(gold_mask, (2, 3))
    low = ImageChops.subtract(low, gold_mask).filter(ImageFilter.GaussianBlur(0.8))
    low = Image.fromarray((np.asarray(low).astype(np.float32) * 0.45).astype(np.uint8))
    dark = Image.new('RGBA', (W, W), (52, 22, 8, 0)); dark.putalpha(low)
    img = Image.alpha_composite(img, dark)
    img.paste(gold_img, (0, 0), gold_mask)

    # punch the hanging hole back to the background after gold + bevel
    d = ImageDraw.Draw(img)
    sh_px = 2
    d.ellipse([hc[0] - hd / 2 * PX_PER_MM - sh_px, hc[1] - hd / 2 * PX_PER_MM - sh_px,
               hc[0] + hd / 2 * PX_PER_MM - sh_px, hc[1] + hd / 2 * PX_PER_MM - sh_px], fill=(48, 37, 28, 255))
    d.ellipse([hc[0] - hd / 2 * PX_PER_MM, hc[1] - hd / 2 * PX_PER_MM,
               hc[0] + hd / 2 * PX_PER_MM, hc[1] + hd / 2 * PX_PER_MM], fill=tuple(int(v) for v in img.getpixel((hc[0] - 25, hc[1] - 25)))[:3] + (255,))

    # rim light on the upper-left board edge
    rim = Image.new('RGBA', (W, W), (0, 0, 0, 0)); dr = ImageDraw.Draw(rim)
    dr.line([tp(0, -R), tp(-R, 0)], fill=(255, 180, 150, 90), width=2)
    img = Image.alpha_composite(img, rim)

    out = ROOT / 'renders' / 'fu-artwork-proof.png'
    img.convert('RGB').save(out, optimize=True)
    print('wrote', out)

if __name__ == '__main__':
    main()
