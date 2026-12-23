#!/usr/bin/env python3
"""Split artwork polygons into hole-free simple polygons suitable for KiCad
custom pad gr_poly primitives. Polygons with holes are triangulated with
earcut and adjacent triangles are greedily merged while the union remains a
simple polygon without holes.
"""
from __future__ import annotations
import heapq
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / '.deps'))
import mapbox_earcut
import numpy as np
import shapely
from shapely.geometry import Polygon, Point


def triangulate(g: Polygon) -> list[Polygon]:
    rings = [np.asarray(g.exterior.coords[:-1], dtype=np.float64)]
    rings += [np.asarray(r.coords[:-1], dtype=np.float64) for r in g.interiors]
    coords = np.vstack(rings)
    ends = np.cumsum([len(r) for r in rings], dtype=np.uint32)
    idx = mapbox_earcut.triangulate_float64(coords, ends).reshape(-1, 3)
    out = []
    for a, b, c in idx:
        tri = Polygon([coords[a], coords[b], coords[c]])
        if tri.is_valid and tri.area > 1e-9:
            out.append(tri)
    return out


def q(pt):
    return (round(float(pt[0]), 3), round(float(pt[1]), 3))


def clean_coords(coords):
    pts = [q(p) for p in coords[:-1]]
    out = []
    for p in pts:
        if not out or p != out[-1]:
            out.append(p)
    if len(out) > 1 and out[0] == out[-1]:
        out.pop()
    return out


def make_poly(pts):
    return Polygon(pts)


def merge_triangles(tris: list[Polygon], max_vertices: int = 220) -> list[Polygon]:
    """Greedily merge adjacent triangles, never producing a hole."""
    polys = {}
    active = set()
    edge_map = {}
    heap = []
    next_id = 0

    def add_edges(pid, points):
        n = len(points)
        for i in range(n):
            a = points[i]; b = points[(i + 1) % n]
            key = (a, b) if a < b else (b, a)
            edge_map.setdefault(key, set()).add(pid)
            heapq.heappush(heap, (-math.dist(a, b), key))

    def add(poly):
        nonlocal next_id
        pts = clean_coords(poly.exterior.coords)
        if len(pts) < 3:
            return None
        p = Polygon(pts)
        if not p.is_valid or p.area <= 1e-9:
            return None
        pid = next_id; next_id += 1
        polys[pid] = p; active.add(pid); add_edges(pid, pts)
        return pid

    for t in tris:
        add(t)

    while heap:
        _, key = heapq.heappop(heap)
        ids = [i for i in edge_map.get(key, set()) if i in active]
        if len(ids) != 2:
            continue
        a, b = ids
        pa, pb = polys[a], polys[b]
        u = shapely.unary_union([pa, pb])
        if u.geom_type != 'Polygon' or len(u.interiors) != 0 or not u.is_valid:
            continue
        pts = clean_coords(u.exterior.coords)
        if len(pts) > max_vertices or len(pts) < 3:
            continue
        # commit merge; old edge-map entries become stale and are skipped
        active.discard(a); active.discard(b)
        polys.pop(a, None); polys.pop(b, None)
        pid = next_id; next_id += 1
        npoly = Polygon(pts)
        polys[pid] = npoly; active.add(pid); add_edges(pid, pts)
    return [polys[i] for i in active]

def decompose(g: Polygon) -> list[Polygon]:
    if not g.interiors:
        return [Polygon(clean_coords(g.exterior.coords))]
    tris = triangulate(g)
    return merge_triangles(tris)


def main():
    art = json.loads((ROOT / 'artwork.json').read_text())
    out_groups = []
    for group in ('glyph', 'meander', 'inner_line', 'outer_line'):
        items = [a for a in art['artwork'] if a['kind'] == group]
        pads = []
        for a in items:
            g = Polygon(a['polygon']['exterior'], a['polygon']['holes'])
            parts = decompose(g)
            pads.extend(parts)
        area = sum(p.area for p in pads)
        verts = sum(len(p.exterior.coords) - 1 for p in pads)
        print(f'{group}: pads={len(pads)}, vertices={verts}, area={area:.2f} mm2')
        pad_records = []
        for g in pads:
            pts = [list(q(p)) for p in clean_coords(g.exterior.coords)]
            gp = Polygon(pts)
            anchor = gp.representative_point()
            aq = q((anchor.x, anchor.y))
            if not gp.contains(Point(aq)):
                # extremely thin corner: nudge toward the centroid by a tiny bit
                c = gp.centroid
                for t in (0.05, 0.2, 0.5):
                    cand = q((aq[0] + (c.x - aq[0]) * t, aq[1] + (c.y - aq[1]) * t))
                    if gp.contains(Point(cand)):
                        aq = cand
                        break
            pad_records.append({'anchor': list(aq), 'points': pts})
        out_groups.append({'name': group, 'pads': pad_records})
    (ROOT / 'pads.json').write_text(json.dumps({'groups': out_groups}, ensure_ascii=False))
    print('wrote', ROOT / 'pads.json')


if __name__ == '__main__':
    main()
