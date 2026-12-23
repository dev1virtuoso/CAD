#!/usr/bin/env python3
"""Build an A4 landscape specification sheet (SVG -> PDF) for the plaque."""
from __future__ import annotations
import base64, html, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
W, H = 297, 210


def b64img(path: Path) -> str:
    mime = 'image/png' if path.suffix.lower() == '.png' else 'image/jpeg'
    return f'data:{mime};base64,' + base64.b64encode(path.read_bytes()).decode()


def esc(s):
    return html.escape(str(s))


def main():
    front = b64img(ROOT / 'renders' / 'fu-plaque-preview.png')
    back = b64img(ROOT / 'renders' / 'fu-back-preview.png')
    serif = "'Songti TC', 'Songti SC', serif"
    sans = "'Hiragino Sans GB', 'PingFang TC', sans-serif"
    mono = "'Menlo', 'Courier New', monospace"

    specs = [
        ('外廓 <tspan class="en">OUTLINE</tspan>', '90.0 × 90.0 mm 菱形；邊長 63.64 mm'),
        ('板厚 <tspan class="en">STACKUP</tspan>', '1.6 mm FR4；2 層；外層銅厚 35 µm（1 oz）'),
        ('表面處理 <tspan class="en">FINISH</tspan>', '沉金 ENIG（裸露銅焊盤）；銅面不噴錫'),
        ('阻焊 <tspan class="en">SOLDER MASK</tspan>', '深紅色，正反兩面；無元件、無鋼網'),
        ('金色圖案 <tspan class="en">GOLD ART</tspan>', '100 個自訂多邊形焊盤；沉金呈現福字與回紋'),
        ('電氣 <tspan class="en">ELECTRICAL</tspan>', '單一 ART 銅面；0 條訊號走線、0 個元件、無 BOM'),
        ('吊孔 <tspan class="en">HANGING HOLE</tspan>', 'Ø3.2 mm PTH；Ø4.2 mm 沉金環；距中心 27.4 mm'),
        ('幾何淨空 <tspan class="en">GEOMETRY</tspan>', '板邊至外金線 1.72 mm；最細金線 0.46 mm'),
        ('相鄰金面 <tspan class="en">COSMETIC GAP</tspan>', '最小約 0.45 mm（同一 ART 網絡，非電氣間距）'),
        ('設計檢查 <tspan class="en">DRC</tspan>', '0 個違規、0 個未連線項目（KiCad 10.0.6）'),
        ('製程註記 <tspan class="en">FAB NOTES</tspan>', '選 ENIG + 紅色阻焊；裝飾板，無需貼片或外殼'),
    ]

    # dimensions on the main image: image occupies x=16,y=31,w=141,h=141; board is
    # the camera autofits the 90 mm board to the same square frame
    img_x, img_y, img_w = 16.0, 29.0, 141.0
    cx, cy = img_x + img_w / 2, img_y + img_w / 2
    half = img_w * 0.495
    vt, vb = cy - half, cy + half
    hl, hr = cx - half, cx + half

    parts = []
    a = parts.append
    a(f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="297mm" height="210mm" viewBox="0 0 {W} {H}">')
    a('''<defs>
      <linearGradient id="hdr" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0" stop-color="#70120d"/><stop offset="0.62" stop-color="#8e1c15"/><stop offset="1" stop-color="#a7261b"/>
      </linearGradient>
      <linearGradient id="gold" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stop-color="#f2d48c"/><stop offset="0.5" stop-color="#d4aa56"/><stop offset="1" stop-color="#b68b3d"/>
      </linearGradient>
      <clipPath id="clip"><rect x="0" y="0" width="297" height="210"/></clipPath>
      <style>
        .body { font-family: %s; fill: #2d2a26; }
        .serif { font-family: %s; }
        .mono { font-family: %s; }
        .en { font-family: %s; font-weight: normal; font-size: 2.35px; letter-spacing: 0.18px; fill: #8b7f6d; }
        .specrow { font-size: 3.0px; }
        .specno { fill: #a07e44; font-family: %s; font-size: 2.6px; }
      </style>
    </defs>''' % (sans, serif, mono, mono, mono))
    a('<g clip-path="url(#clip)">')
    a('<rect x="0" y="0" width="297" height="210" fill="#f7f3eb"/>')
    # faint decorative corner circle lines
    a('<circle cx="287" cy="201" r="42" fill="none" stroke="#e7dfd1" stroke-width="0.5"/>')
    a('<circle cx="287" cy="201" r="32" fill="none" stroke="#ece5d9" stroke-width="0.4"/>')

    # header
    a('<rect x="0" y="0" width="297" height="18.5" fill="url(#hdr)"/>')
    a('<rect x="0" y="18.5" width="297" height="1.0" fill="url(#gold)"/>')
    a('<text x="11" y="11.2" font-family="\'Songti TC\', serif" font-size="8.8" font-weight="bold" fill="#ffffff">福 · 沉金裝飾 PCB</text>')
    a('<text x="12" y="15.3" class="mono" font-size="2.8" letter-spacing="0.35" fill="#f2deb1">FU — ENIG ARTWORK PCB  /  DESIGN SPECIFICATION</text>')
    a('<text x="285" y="9.6" text-anchor="end" font-family="\'Songti TC\', serif" font-size="6.3" fill="#e7c678">福</text>')
    a('<text x="285" y="14.6" text-anchor="end" class="mono" font-size="2.5" letter-spacing="0.4" fill="#f4e4c4">90 × 90 MM  ·  REV B  ·  KiCad 10.0.6</text>')

    # main rendered board
    a(f'<image x="{img_x}" y="{img_y}" width="{img_w}" height="{img_w}" xlink:href="{front}"/>')
    # dimension lines (horizontal and vertical)
    dcol = '#8b5a2b'
    a(f'<g stroke="{dcol}" stroke-width="0.35" fill="none" marker-start="url(#a)" marker-end="url(#a)">')
    # arrows drawn manually as simple polylines so no marker dependency
    a(f'<line x1="{hl:.2f}" y1="187.5" x2="{hl:.2f}" y2="178.6"/>')
    a(f'<line x1="{hr:.2f}" y1="187.5" x2="{hr:.2f}" y2="178.6"/>')
    a(f'<line x1="{hl:.2f}" y1="184.7" x2="{hr:.2f}" y2="184.7"/>')
    a(f'<path d="M {hl+3.2:.2f} 183.5 L {hl:.2f} 184.7 L {hl+3.2:.2f} 185.9" fill="none"/>')
    a(f'<path d="M {hr-3.2:.2f} 183.5 L {hr:.2f} 184.7 L {hr-3.2:.2f} 185.9" fill="none"/>')
    a(f'<line x1="11.2" y1="{vt:.2f}" x2="19.6" y2="{vt:.2f}"/>')
    a(f'<line x1="11.2" y1="{vb:.2f}" x2="19.6" y2="{vb:.2f}"/>')
    a(f'<line x1="14.2" y1="{vt:.2f}" x2="14.2" y2="{vb:.2f}"/>')
    a(f'<path d="M 13.0 {vt+3.2:.2f} L 14.2 {vt:.2f} L 15.4 {vt+3.2:.2f}" fill="none"/>')
    a(f'<path d="M 13.0 {vb-3.2:.2f} L 14.2 {vb:.2f} L 15.4 {vb-3.2:.2f}" fill="none"/>')
    a('</g>')
    a(f'<rect x="{(hl+hr)/2-13:.2f}" y="181.6" width="26" height="5.4" rx="1.0" fill="#f7f3eb"/>')
    a(f'<text x="{(hl+hr)/2:.2f}" y="185.3" text-anchor="middle" class="mono" font-size="3.4" fill="#5d3c1c">90.0 mm</text>')
    # vertical dimension label, rotated
    a(f'<g transform="translate(8.2 {(vt+vb)/2:.2f}) rotate(-90)"><rect x="-14.5" y="-2.2" width="29" height="4.8" rx="1" fill="#f7f3eb"/>'
      f'<text x="0" y="1.2" text-anchor="middle" class="mono" font-size="3.4" fill="#5d3c1c">90.0 mm</text></g>')
    a(f'<text x="{img_x + img_w/2:.2f}" y="199.2" text-anchor="middle" class="body" font-size="2.8" fill="#6f6559">正面 · KiCad 3D 檢視器（使用板疊顏色） / FRONT — KiCad 3D VIEW, BOARD STACKUP COLOURS</text>')

    # vertical separator
    a('<line x1="165" y1="28" x2="165" y2="199" stroke="#d9cfbf" stroke-width="0.35"/>')

    # right-hand specification table
    x0 = 171.0; y0 = 31.0
    a(f'<text x="{x0}" y="{y0}" font-family="\'Songti TC\', serif" font-size="5.6" font-weight="bold" fill="#7b1710">設計規格 <tspan font-family="Menlo, monospace" font-weight="normal" font-size="3.4" letter-spacing="0.4" fill="#8a7560"> / SPECIFICATIONS</tspan></text>')
    a(f'<line x1="{x0}" y1="{y0+2.2}" x2="286" y2="{y0+2.2}" stroke="#b78a43" stroke-width="0.5"/>')
    row_y = y0 + 8.6
    step = 6.65
    for i, (lab, val) in enumerate(specs):
        if i % 2 == 0:
            a(f'<rect x="{x0-1}" y="{row_y-4.1:.2f}" width="116" height="{step:.2f}" fill="#f0eadf"/>')
        a(f'<text x="{x0}" y="{row_y-0.2:.2f}" class="body" font-size="3.0" fill="#41382e">{lab}</text>')
        a(f'<text x="{x0+33.0}" y="{row_y-0.2:.2f}" class="body" font-size="2.85" fill="#2d2a26">{esc(val)}</text>')
        a(f'<line x1="{x0}" y1="{row_y+2.4:.2f}" x2="286" y2="{row_y+2.4:.2f}" stroke="#e1d7c7" stroke-width="0.25"/>')
        row_y += step

    # bottom: back preview + usage / provenance notes
    by = 112.5
    a(f'<rect x="{x0}" y="{by}" width="115" height="1.0" fill="#8e1c15"/>')
    a(f'<text x="{x0}" y="{by+5.2}" class="body" font-size="3.6" font-weight="bold" fill="#7b1710">檔案與使用 <tspan font-family="Menlo, monospace" font-weight="normal" font-size="2.55" letter-spacing="0.15" fill="#8a7560">/ FILES &amp; USE</tspan></text>')
    back_x, back_y, back_w = x0, by + 8.2, 47.0
    a(f'<image x="{back_x}" y="{back_y}" width="{back_w}" height="{back_w}" xlink:href="{back}"/>')
    a(f'<text x="{back_x+back_w/2:.1f}" y="{back_y+back_w+3.5:.1f}" text-anchor="middle" class="body" font-size="2.3" fill="#776c60">背面 / BACK — 絲印說明</text>')
    nx = back_x + back_w + 5.0
    notes = [
        ('01', 'KiCad 10 開啟 fu-plaque.kicad_pcb；\n3D 檢視器選「使用板疊顏色」即可看到紅金配色。'),
        ('02', '打樣上傳 manufacturing/fu-plaque-gerbers.zip；\n指定 1.6 mm FR4、紅色阻焊、沉金 ENIG。'),
        ('03', '金色區全部是裸露銅焊盤，無 LED、無元件、無 BOM；\n背面銅面經沉金吊孔與正面導通。'),
        ('04', '福字由參考圖分割、平滑及簡化；回紋依原比例\n重建為對稱幾何，非逐像素描摹。'),
        ('05', '無孔版：variants/fu-plaque-no-hole.kicad_pcb；\n主版 Ø3.2 mm 吊孔為實用附加。\n90×90 mm 可套用 JLCPCB 100×100 mm；\n價格級距以即時報價為準。'),
    ]
    ty = back_y + 4.0
    for n, t in notes:
        a(f'<text x="{nx}" y="{ty}" class="mono" font-size="2.45" fill="#a07e44">{n}</text>')
        lines = t.split('\n')
        for j, ln in enumerate(lines):
            a(f'<text x="{nx+5.0}" y="{ty + j*4.25:.2f}" class="body" font-size="2.42" fill="#3a322a">{esc(ln)}</text>')
        ty += 4.25 * len(lines) + 1.55

    # footer
    a('<rect x="0" y="202.0" width="297" height="8.0" fill="#70120d"/>')
    a('<rect x="0" y="202.0" width="297" height="0.9" fill="url(#gold)"/>')
    a('<text x="11" y="207.4" class="mono" font-size="2.55" letter-spacing="0.25" fill="#f1dfbd">DRC 0 VIOLATIONS  ·  0 UNCONNECTED  ·  ENIG  ·  RED SOLDER MASK  ·  1.6 MM FR4  ·  90 MM DIAMOND  ·  JLCPCB 100 MM TIER</text>')
    a('<text x="286" y="207.4" text-anchor="end" class="mono" font-size="2.55" letter-spacing="0.25" fill="#f1dfbd">A4  ·  REV B  ·  2026-12-22</text>')
    a('</g></svg>')

    svg = ROOT / 'renders' / 'fu-plaque-spec.svg'
    pdf = ROOT / 'fu-plaque-spec.pdf'
    svg.write_text('\n'.join(parts), encoding='utf-8')
    subprocess.run(['rsvg-convert', '-f', 'pdf', '-o', str(pdf), str(svg)], check=True)
    print('wrote', pdf, pdf.stat().st_size, 'bytes')


if __name__ == '__main__':
    main()
