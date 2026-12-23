#!/usr/bin/env python3
"""Build the KiCad plaque PCB using the bundled KiCad 10 pcbnew bindings.

Run with the Python shipped inside KiCad:
  /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3.9 \
      scripts/build_kicad.py --output fu-plaque.kicad_pcb
"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parents[1]
MM = pcbnew.FromMM
V = pcbnew.VECTOR2I

BOARD_CENTER = (148.5, 105.0)   # centre on A4 landscape, mm
R = 45.0                        # diamond half diagonal, mm (90 x 90 mm overall)
THICKNESS = 1.6
EDGE_WIDTH = 0.1
ZONE_INSET = 0.45
MASK_COLOR = '#7a120e'          # deep lacquer red for the 3D render preset

GROUP_META = {
    'glyph': ('ART1', 'FU - ENIG glyph'),
    'meander': ('ART2', 'KEY FRET - ENIG border'),
    'inner_line': ('ART3', 'INNER FRAME - ENIG'),
    'outer_line': ('ART4', 'OUTER FRAME - ENIG'),
}


def add_diamond_edges(board, center, r):
    cx, cy = center
    pts = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
    for i in range(4):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(V(MM(pts[i][0]), MM(pts[i][1])))
        s.SetEnd(V(MM(pts[(i + 1) % 4][0]), MM(pts[(i + 1) % 4][1])))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(MM(EDGE_WIDTH))
        board.Add(s)


def add_zone(board, layer, center, r, inset, net=None):
    cx, cy = center
    ri = r - inset
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    if net is not None:
        z.SetNet(net)
    z.SetLocalClearance(MM(0.2))
    z.SetMinThickness(MM(0.2))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetFillMode(pcbnew.ZONE_FILL_MODE_POLYGONS)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_NEVER)
    z.SetAssignedPriority(0)
    o = z.Outline()
    o.NewOutline()
    for x, y in [(cx, cy - ri), (cx + ri, cy), (cx, cy + ri), (cx - ri, cy)]:
        o.Append(MM(x), MM(y))
    board.Add(z)
    return z


def add_artwork_footprint(board, group, pads, center, net):
    cx, cy = center
    ref, value = GROUP_META[group]
    fp = pcbnew.FOOTPRINT(board)
    # Intentionally leave the footprint library id empty: this is embedded
    # board-only artwork, so no external footprint library is required.
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM |
                     pcbnew.FP_EXCLUDE_FROM_POS_FILES)
    fp.SetPosition(V(MM(cx), MM(cy)))
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    board.Add(fp)

    lset = pcbnew.LSET()
    lset.addLayer(pcbnew.F_Cu)
    lset.addLayer(pcbnew.F_Mask)

    for i, rec in enumerate(pads, 1):
        ax, ay = rec['anchor']
        pad = pcbnew.PAD(fp)
        pad.SetNumber(str(i))
        pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        pad.SetShape(pcbnew.PAD_SHAPE_CUSTOM)
        pad.SetAnchorPadShape(pcbnew.F_Cu, pcbnew.PAD_SHAPE_CIRCLE)
        pad.SetSize(V(MM(0.06), MM(0.06)))
        pad.SetPosition(V(MM(cx + ax), MM(cy + ay)))
        pad.SetLayerSet(lset)
        pad.SetLocalSolderMaskMargin(0)
        pad.SetNet(net)
        local = [V(MM(x - ax), MM(y - ay)) for x, y in rec['points']]
        pad.AddPrimitivePoly(pcbnew.F_Cu, local, 0, True)
        fp.Add(pad)
    return fp


def add_hanging_hole(board, center, local_y, diameter, net, ring=0.5):
    cx, cy = center
    hx, hy = cx, cy + local_y
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference('H1')
    fp.SetValue('HANGING HOLE 3.2mm PTH - ENIG ANNULAR RING')
    fp.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_BOM |
                     pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_THROUGH_HOLE)
    fp.SetPosition(V(MM(hx), MM(hy)))
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    board.Add(fp)
    pad = pcbnew.PAD(fp)
    pad.SetNumber('1')
    pad.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
    pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
    pad.SetSize(V(MM(diameter + 2 * ring), MM(diameter + 2 * ring)))
    pad.SetDrillSize(V(MM(diameter), MM(diameter)))
    pad.SetPosition(V(MM(hx), MM(hy)))
    pad.SetLayerSet(pad.PTHMask())
    pad.SetNet(net)
    fp.Add(pad)
    return fp



def add_back_notes(board, center):
    cx, cy = center
    lines = [
        (21.9, 1.95, 0.20, 'FU  /  ENIG ARTWORK'),
        (24.7, 1.30, 0.16, '90 mm DIAMOND - 1.6 mm FR4'),
        (26.8, 1.20, 0.16, 'RED MASK - IMMERSION GOLD (ENIG)'),
        (29.0, 1.10, 0.15, 'DECORATIVE PCB - NO CIRCUIT'),
    ]
    for y, size, thick, text in lines:
        t = pcbnew.PCB_TEXT(board)
        t.SetText(text)
        t.SetLayer(pcbnew.B_SilkS)
        t.SetMirrored(True)
        t.SetPosition(V(MM(cx), MM(cy + y)))
        t.SetTextSize(V(MM(size), MM(size)))
        t.SetTextThickness(MM(thick))
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
        t.SetVertJustify(pcbnew.GR_TEXT_V_ALIGN_CENTER)
        board.Add(t)


def inject_stackup(path: Path):
    s = path.read_text()
    if '(stackup' in s:
        return
    block = f'''\t\t(stackup
\t\t\t(layer "F.SilkS" (type "Top Silk Screen"))
\t\t\t(layer "F.Paste" (type "Top Solder Paste"))
\t\t\t(layer "F.Mask" (type "Top Solder Mask") (color "{MASK_COLOR}") (thickness 0.01))
\t\t\t(layer "F.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "dielectric 1" (type "core") (thickness 1.51) (material "FR4") (epsilon_r 4.5) (loss_tangent 0.02))
\t\t\t(layer "B.Cu" (type "copper") (thickness 0.035))
\t\t\t(layer "B.Mask" (type "Bottom Solder Mask") (color "{MASK_COLOR}") (thickness 0.01))
\t\t\t(layer "B.Paste" (type "Bottom Solder Paste"))
\t\t\t(layer "B.SilkS" (type "Bottom Silk Screen"))
\t\t\t(copper_finish "ENIG")
\t\t\t(dielectric_constraints no)
\t\t)
'''
    s2 = s.replace('\t(setup\n', '\t(setup\n' + block, 1)
    if s2 == s:
        raise RuntimeError('Could not find setup block for stackup injection')
    # Keep the board's fabrication metadata consistent
    s2 = s2.replace('\t\t(plot_on_all_layers_selection 0x00000000_00000000_00000000_00000000)\n',
                    '\t\t(plot_on_all_layers_selection 0x00000000_00000000_00000000_00000000)\n', 1)
    path.write_text(s2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--output', default=str(ROOT / 'fu-plaque.kicad_pcb'))
    ap.add_argument('--hole-diameter', type=float, default=3.2,
                    help='NPTH hanging hole diameter in mm; 0 omits the hole')
    ap.add_argument('--hole-y', type=float, default=-27.375)
    ap.add_argument('--pads', default=str(ROOT / 'pads.json'))
    args = ap.parse_args()
    out = Path(args.output)

    pads_data = json.loads(Path(args.pads).read_text())
    board = pcbnew.CreateEmptyBoard()
    board.GetDesignSettings().SetBoardThickness(MM(THICKNESS))
    # A4 is already the default page; the board is centred on it.
    net = pcbnew.NETINFO_ITEM(board, 'ART')
    board.Add(net)

    for grp in pads_data['groups']:
        add_artwork_footprint(board, grp['name'], grp['pads'], BOARD_CENTER, net)

    if args.hole_diameter and args.hole_diameter > 0:
        add_hanging_hole(board, BOARD_CENTER, args.hole_y, args.hole_diameter, net)

    add_diamond_edges(board, BOARD_CENTER, R)
    add_zone(board, pcbnew.F_Cu, BOARD_CENTER, R, ZONE_INSET, net=net)
    if args.hole_diameter and args.hole_diameter > 0:
        # the plated hanging hole links the back copper plane to the front art plane
        add_zone(board, pcbnew.B_Cu, BOARD_CENTER, R, ZONE_INSET, net=net)
    add_back_notes(board, BOARD_CENTER)

    filler = pcbnew.ZONE_FILLER(board)
    if not filler.Fill(board.Zones()):
        raise RuntimeError('Zone fill failed')
    pcbnew.SaveBoard(str(out), board)
    inject_stackup(out)

    count_pads = sum(len(g['pads']) for g in pads_data['groups'])
    print(f'wrote {out} ({out.stat().st_size} bytes); gold pads={count_pads}; '
          f'hole={args.hole_diameter} mm')


if __name__ == '__main__':
    main()
