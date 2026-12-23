#!/usr/bin/env python3
"""Extract clean vector artwork from the reference image and write artwork.json.

Coordinates in artwork.json are millimetres in board-local coordinates:
origin = board centre, +X right, +Y down (KiCad convention).
Gold regions are later emitted as ENIG exposed-copper pads by build_kicad.py.
"""
from __future__ import annotations
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / '.deps'))

import contourpy
import numpy as np
import shapely
from shapely import affinity
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from PIL import Image, ImageFilter

REF = ROOT / 'reference' / 'fu-reference.jpg'
OUT = ROOT / 'artwork.json'

# Reference geometry (measured from the 640 px image)
CX = CY = 319.5       # board centre in reference pixels
R_PX = 296.5          # diamond half diagonal in reference pixels

# Board geometry
R_MM = 45.0           # half diagonal: overall 90 x 90 mm diamond
SCALE = R_MM / R_PX   # mm per reference pixel
BOARD_CENTER = (148.5, 105.0)  # A4 landscape centre, KiCad page coordinates (mm)
HOLE_Y = -27.375       # local mm; scaled from -36.5 at 120 mm (clear red field above glyph)
HOLE_D = 3.2          # NPTH hanging hole, mm
# Set to None to skip the practical hanging hole.

def gold_score(rgb: np.ndarray) -> np.ndarray:
    """Soft 0..1 segmentation score for yellow metal (red and grey score ~0)."""
    r, g, b = rgb.transpose(2, 0, 1).astype(np.float32)
    z = np.clip((g - 0.35 * r) / 45.0, 0, 1)
    z *= np.clip((r - b - 20.0) / 35.0, 0, 1)
    z *= np.clip((r - 90.0) / 50.0, 0, 1)
    return z


def blur01(z: np.ndarray, radius: float) -> np.ndarray:
    im = Image.fromarray(np.uint8(np.clip(z, 0, 1) * 255))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(radius))).astype(np.float32) / 255.0


def filled_polygons(mask: np.ndarray, min_area: float = 4.0) -> list[Polygon]:
    """Trace a boolean raster mask into shapely polygons (with holes)."""
    cg = contourpy.contour_generator(
        z=np.pad(mask.astype(np.uint8), 1),
        fill_type=contourpy.FillType.OuterOffset,
    )
    pts_list, offs_list = cg.filled(0.5, 1.5)
    out: list[Polygon] = []
    for pts, offs in zip(pts_list, offs_list):
        rings = []
        # contour_generator has no x0/y0 offset arg; shift back after tracing
        for a, b in zip(offs[:-1], offs[1:]):
            ring = [(float(px) - 1.0, float(py) - 1.0) for px, py in pts[a:b]]
            if len(ring) >= 3:
                rings.append(ring)
        if not rings:
            continue
        g = Polygon(rings[0], rings[1:])
        if not g.is_valid:
            g = g.buffer(0)
        if g.is_empty:
            continue
        parts = list(g.geoms) if g.geom_type == 'MultiPolygon' else [g]
        for q in parts:
            if q.geom_type == 'Polygon' and q.area >= min_area:
                out.append(q)
    return out



def clean_polygon(g: Polygon, close_r: float, simplify_tol: float,
                  min_hole: float) -> Polygon | None:
    """Morphological clean-up, hole-noise removal and outline simplification."""
    g = g.buffer(close_r, join_style='round').buffer(-close_r, join_style='round')
    if g.is_empty:
        return None
    if g.geom_type == 'MultiPolygon':
        g = max(g.geoms, key=lambda q: q.area)
    holes = [r for r in g.interiors if Polygon(r).area >= min_hole]
    g = Polygon(g.exterior.coords, holes)
    g = g.simplify(simplify_tol, preserve_topology=True)
    if not g.is_valid:
        g = g.buffer(0)
    if g.geom_type == 'MultiPolygon':
        g = max(g.geoms, key=lambda q: q.area)
    if g.geom_type != 'Polygon' or g.area <= 0:
        return None
    # remove tiny slivers created by simplification
    holes = [r for r in g.interiors if Polygon(r).area >= min_hole * 0.65]
    return Polygon(g.exterior.coords, holes)


def round_ring(coords, nd: int = 3):
    pts = [(round(float(x), nd), round(float(y), nd)) for x, y in coords]
    if pts and pts[0] == pts[-1]:
        pts = pts[:-1]
    # drop consecutive duplicates
    cleaned = []
    for p in pts:
        if not cleaned or p != cleaned[-1]:
            cleaned.append(p)
    if len(cleaned) > 1 and cleaned[0] == cleaned[-1]:
        cleaned.pop()
    return cleaned


def borderStripToLocal(g: Polygon) -> Polygon:
    """(p,q) reference px -> board-local mm.  x=(p+q)/2, y=(p-q)/2."""
    ext = [((x + y) * 0.5 * SCALE, (x - y) * 0.5 * SCALE) for x, y in g.exterior.coords[:-1]]
    hs = []
    for r in g.interiors:
        hs.append([((x + y) * 0.5 * SCALE, (x - y) * 0.5 * SCALE) for x, y in r.coords[:-1]])
    return Polygon(ext, hs)


def square_frame_polys(lo: float, hi: float, rmax: float = 500.0) -> list[Polygon]:
    """Four clean bars forming a square frame band lo < max(|p|,|q|) < hi."""
    bars = [
        box(-hi, lo, hi, hi),      # q = +hi side
        box(-hi, -hi, hi, -lo),    # q = -hi
        box(lo, -lo, hi, lo),      # p = +hi
        box(-hi, -lo, -lo, lo),    # p = -hi
    ]
    return bars


def extract_glyph(score: np.ndarray) -> Polygon:
    z = blur01(score, 1.05)
    h, w = z.shape
    yy, xx = np.mgrid[0:h, 0:w]
    u = np.maximum(np.abs(xx - CX + yy - CY), np.abs(xx - CX - (yy - CY)))
    mask = (z > 0.415) & (u < 196.0)
    polys = filled_polygons(mask, min_area=40.0)
    polys = [clean_polygon(g, close_r=0.6, simplify_tol=0.48, min_hole=22.0) for g in polys]
    polys = [g for g in polys if g is not None]
    if not polys:
        raise RuntimeError('No glyph polygons extracted')
    glyph_px = unary_union(polys)
    if glyph_px.geom_type != 'Polygon':
        glyph_px = max(glyph_px.geoms, key=lambda q: q.area)
    # pixel -> board-local mm
    glyph = affinity.affine_transform(
        glyph_px, [SCALE, 0, 0, SCALE, -CX * SCALE, -CY * SCALE]
    )
    glyph = clean_polygon(glyph, close_r=0.0, simplify_tol=0.025, min_hole=0.25)
    return glyph


def design_meander() -> list[Polygon]:
    """Clean, D4-symmetric 回紋 (Greek-key) frame designed from measured motif
    proportions of the reference. Coordinates below are reference pixels in
    side space (v along side, u from centre); the four sides are clipped at
    the diagonals so they meet as a perfect square frame in (p,q) space.

    The pattern is deliberately geometric (not auto-traced) so corners are
    crisp, gaps are uniform, and every stroke is comfortably manufacturable.
    """
    U_TOP, LOOP_BOT, U_BASE, U_END = 242.0, 262.0, 269.0, 278.0
    STROKE, GAP_C, LOOP_W, GAP_STEM, STEM_W, PERIOD = 7.0, 3.0, 44.0, 5.0, 7.0, 120.0
    parts: list[Polygon] = []
    for k in range(-4, 5):
        c = k * PERIOD
        for s in (1, -1):
            def xr(a, b, s=s, c=c):
                return (c + a, c + b) if s == 1 else (c - b, c - a)
            x0, x1 = xr(GAP_C, GAP_C + LOOP_W)
            loop = box(x0, U_TOP, x1, LOOP_BOT)
            hx0, hx1 = xr(GAP_C + STROKE, GAP_C + LOOP_W - STROKE)
            hole = box(hx0, U_TOP + STROKE, hx1, LOOP_BOT - STROKE)
            loop = loop.difference(hole)
            ex0, ex1 = xr(GAP_C, GAP_C + STROKE)
            ext = box(ex0, LOOP_BOT - 1.0, ex1, U_BASE + 0.3)
            sx0, sx1 = xr(GAP_C + LOOP_W + GAP_STEM, GAP_C + LOOP_W + GAP_STEM + STEM_W)
            stem = box(sx0, U_TOP, sx1, U_BASE + 0.3)
            parts += [loop, ext, stem]
    parts.append(box(-500, U_BASE, 500, U_END))
    canonical = unary_union(parts)
    canonical = canonical.buffer(1.3, join_style='round').buffer(-1.3, join_style='round')
    # wedge |v| <= u: every generated side contributes only where it is the
    # outermost of |p|,|q|; adjacent sides then meet cleanly at the diagonals
    wedge = Polygon([(-U_TOP, U_TOP), (U_TOP, U_TOP), (U_END, U_END), (-U_END, U_END)])
    canonical = canonical.intersection(wedge)
    sides = [
        canonical,                                                        # q=+u, p=v
        affinity.affine_transform(canonical, [0, 1, 1, 0, 0, 0]),       # p=+u, q=v
        affinity.affine_transform(canonical, [-1, 0, 0, -1, 0, 0]),      # q=-u, p=-v
        affinity.affine_transform(canonical, [0, -1, -1, 0, 0, 0]),      # p=-u, q=-v
    ]
    frame_pq = unary_union(sides)
    geoms = list(frame_pq.geoms) if frame_pq.geom_type == 'MultiPolygon' else [frame_pq]
    return [g for g in geoms if g.geom_type == 'Polygon' and g.area > 20.0]

def main():
    rgb = np.asarray(Image.open(REF).convert('RGB'))
    score = blur01(gold_score(rgb), 0.9)

    glyph = extract_glyph(score)
    meander = design_meander()

    # Clean continuous frame bars designed directly in (p,q) then mapped.
    INNER_LO, INNER_HI = 230.2, 236.4
    OUTER_LO, OUTER_HI = 282.2, 285.2
    inner_bars_pq = square_frame_polys(INNER_LO, INNER_HI)
    outer_bars_pq = square_frame_polys(OUTER_LO, OUTER_HI)
    inner_bars = [borderStripToLocal(b) for b in inner_bars_pq]
    outer_bars = [borderStripToLocal(b) for b in outer_bars_pq]
    meander_local = [borderStripToLocal(g) for g in meander]

    art = [('glyph', glyph)] + [('meander', g) for g in meander_local] + \
          [('inner_line', g) for g in inner_bars] + [('outer_line', g) for g in outer_bars]

    # sanity / stats
    print(f'glyph: area={glyph.area:.2f} mm2, holes={len(glyph.interiors)}, vertices={len(glyph.exterior.coords)-1}')
    print(f'meander polygons: {len(meander_local)}, area={sum(g.area for g in meander_local):.2f} mm2')
    for nm, g in art:
        if not g.is_valid or g.is_empty:
            raise RuntimeError(f'Invalid polygon in {nm}')

    # ---------------------------------------------------------------- JSON
    def enc(g: Polygon):
        return {
            'exterior': [[round(x, 3), round(y, 3)] for x, y in list(g.exterior.coords)[:-1]],
            'holes': [[[round(x, 3), round(y, 3)] for x, y in list(r.coords)[:-1]] for r in g.interiors],
        }

    data = {
        'units': 'mm',
        'coordinate_system': 'board-local; origin at board centre; +X right, +Y down',
        'board_half_diagonal_mm': R_MM,
        'board_side_mm': R_MM * math.sqrt(2),
        'board_thickness_mm': 1.6,
        'scale_mm_per_reference_px': SCALE,
        'page_center_mm': list(BOARD_CENTER),
        'hole': {'center_local_mm': [0.0, HOLE_Y], 'diameter_mm': HOLE_D},
        'artwork': [{'kind': nm, 'polygon': enc(g)} for nm, g in art],
        'stats': {
            'glyph_area_mm2': round(glyph.area, 2),
            'gold_area_mm2': round(sum(g.area for _, g in art), 2),
            'meander_count': len(meander_local),
        },
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    print('wrote', OUT, OUT.stat().st_size, 'bytes')



if __name__ == '__main__':
    main()
