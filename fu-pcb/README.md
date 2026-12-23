# 福 · 沉金裝飾 PCB（90 × 90 mm，KiCad 10）

依參考圖製作的菱形「福」字裝飾電路板：**金黃色區域全部是裸露銅焊盤，以 ENIG 沉金呈現；沒有 LED、沒有元件、沒有訊號走線，也不需要 BOM。**

![正面 KiCad 3D 預覽](renders/fu-plaque-preview.png)

> **Rev B：已由 120 × 120 mm 等比縮小至 90 × 90 mm**，面積為原本的 56.25%。90 × 90 mm 的菱形外框可落入 JLCPCB 的 **100 × 100 mm 價格級距**（實際價格與級距以 JLCPCB 即時報價為準）。

## 直接使用

| 用途 | 檔案 |
|---|---|
| KiCad 專案（主版，附 Ø3.2 mm 沉金吊孔） | [`fu-plaque.kicad_pcb`](fu-plaque.kicad_pcb) · [`fu-plaque.kicad_pro`](fu-plaque.kicad_pro) |
| 打樣 Gerber 包（主版） | [`manufacturing/fu-plaque-gerbers.zip`](manufacturing/fu-plaque-gerbers.zip) |
| 一頁式規格／尺寸圖 | [`fu-plaque-spec.pdf`](fu-plaque-spec.pdf) |
| 依原圖的無孔版 | [`variants/fu-plaque-no-hole.kicad_pcb`](variants/fu-plaque-no-hole.kicad_pcb) · [`variants/fu-plaque-no-hole-gerbers.zip`](variants/fu-plaque-no-hole-gerbers.zip) |
| 暖色調設計示意圖（非 KiCad 截圖） | [`renders/fu-artwork-proof.png`](renders/fu-artwork-proof.png) |

用 **KiCad 10** 開啟 `.kicad_pcb`。在 3D 檢視器中勾選 **「使用板疊顏色 / Use board stackup colors」**，即可看到深紅阻焊 + 金色焊盤；2D 編輯器的一般圖層顏色會跟隨你目前的 KiCad 主題。

### 打樣設定

- 板材：**FR4，1.6 mm，2 層**，外層銅厚 35 µm（1 oz）
- 阻焊：**紅色，正反兩面**
- 表面處理：**沉金 ENIG（裸露銅區不噴錫）**
- 板框：**90.0 × 90.0 mm 菱形**（旋轉 45° 的正方形，邊長 63.64 mm；板框線寬 0.10 mm，Gerber 包絡為 90.1 mm）
- 主版吊孔：**Ø3.2 mm PTH**，焊盤 Ø4.2 mm（0.5 mm 沉金環），位置在板中心上方 27.4 mm；吊孔與沉金環維持原尺寸，方便穿繩
- 鑽孔：1 個 PTH（主版）；無孔版沒有鑽孔
- 貼片／插件：**無**。不需要 Paste 層、BOM、座標檔或鋼網
- 組裝：裸板即可，不需焊接；可用細繩穿過吊孔，或貼雙面膠掛起

Gerber 包內含 `F.Cu`、`B.Cu`、`F.Mask`、`B.Mask`、`F.Silkscreen`（空）、`B.Silkscreen`、`Edge.Cuts`、Excellon 鑽孔檔及 KiCad Gerber Job。`F.Paste` 不需要，因此未輸出。螺絲孔／CNC 槽皆無；主版的孔是標準 PTH 鑽孔。

## 設計摘要

| 項目 | 內容 |
|---|---|
| 金色圖案 | 100 個自訂多邊形 SMD 焊盤（`F.Cu` + `F.Mask` 開窗，沉金），分為 ART1 福字、ART2 回紋、ART3 內框、ART4 外框 |
| 福字 | 由參考圖提取輪廓、保留 4 個主要字腔、平滑及簡化為約 372 個外輪廓頂點；以 19 個無孔多邊形焊盤組成（孔洞已拆分為多個焊盤） |
| 回紋 | 依參考圖比例重新規則化的 D4 對稱方形回紋，線寬 1.06 mm；在對角線處自然拼接 |
| 框線 | 內框線寬 0.94 mm、外框線寬 0.46 mm；外框線外緣距板邊 1.72 mm |
| 最小金面特徵 | 約 0.46 mm（外框線）；相鄰金面最小間距約 0.45 mm，仍高於一般 ENIG 製程能力許多 |
| 電氣 | 只有一個網絡 `ART`：正面銅面、全部金色焊盤、背面銅面（僅主版）及沉金吊孔。**0 條 tracks / vias / 元件** |
| DRC | KiCad 10.0.6：**0 violations、0 unconnected items、0 footprint errors**（報告見 [`manufacturing/drc-report.txt`](manufacturing/drc-report.txt)） |
| 背面 | 紅色阻焊＋白色絲印製程說明（無電子零件） |

> 背面銅面只是讓雙面紅漆外觀一致；主版經沉金吊孔與正面導通，避免出現孤立銅 DRC 警告。這不是功能電路。無孔版只保留正面銅面，背面沒有銅箔。

### 與參考圖的差異

1. 參考圖的立體浮雕、陰影和金屬反光不是 PCB 結構；成品是平面 ENIG 焊盤 + 紅色阻焊。
2. 福字輪廓按參考圖自動分割及平滑，保留書法筆勢，但邊緣細節不是逐像素手工描摹。
3. 回紋邊框依原圖的圖案比例**重建為乾淨對稱的幾何回紋**，便於製造及保持四邊一致；與原圖逐點對比會有少許差異。
4. **主版加了一個實用吊孔**（原圖沒有）。若想完全跟隨原圖的純菱形外觀，請用 [`variants/fu-plaque-no-hole.kicad_pcb`](variants/fu-plaque-no-hole.kicad_pcb)。無孔版只少了吊孔與背面銅面／連接孔，正面圖案相同。
5. 金色區以 **ENIG 沉金**呈現，不是 LED；若日後想改成 LED，需另外加元件、預留焊接面及驅動電路。

## 資料夾內容

```text
fu-pcb/
├─ fu-plaque.kicad_pcb / .kicad_pro      KiCad 10 主版專案（附吊孔）
├─ fu-plaque-spec.pdf                    A4 橫式規格／尺寸圖
├─ README.md
├─ manufacturing/
│  ├─ fu-plaque-gerbers.zip              主版 Gerber + 鑽孔包（上傳這個）
│  ├─ gerbers/                           未壓縮的 Gerber / Excellon / job 檔
│  ├─ drc-report.txt / drc-report.json   KiCad DRC 報告（0 違規）
│  └─ drill-report.txt                   鑽孔統計（1 個 3.2 mm PTH）
├─ variants/
│  ├─ fu-plaque-no-hole.kicad_pcb/.kicad_pro   無孔版（更貼近原圖）
│  ├─ fu-plaque-no-hole-gerbers.zip
│  ├─ fu-plaque-no-hole-preview.png
│  ├─ gerbers/                          無孔版 Gerber + 空鑽孔檔
│  └─ no-hole-drc-report.txt            無孔版 DRC（0 違規）
├─ renders/
│  ├─ fu-plaque-preview.png             主版 KiCad 3D 正面（合成暖色背景）
│  ├─ fu-top-render.png                 主版 KiCad 3D 正面（透明背景）
│  ├─ fu-back-preview.png / fu-bottom-render.png  背面
│  ├─ fu-artwork-proof.png              依原圖配色繪製的 2D 設計示意
│  └─ fu-plaque-spec-preview.png        規格 PDF 的點陣預覽
├─ reference/fu-reference.jpg           使用者提供的參考圖副本
├─ artwork.json                         最終向量圖案（mm，板中心為原點）
├─ pads.json                            拆分後的無孔焊盤多邊形
└─ scripts/                             可重現的產生腳本
```

## 重新產生

所有產生步驟均在 macOS + KiCad 10.0.6 驗證（Rev B：90 × 90 mm）。重新產生 PCB 需使用 KiCad 內建的 Python：

```bash
# 1) 影像分割、回紋重建 → artwork.json
python3 scripts/build_geometry.py
# 2) 孔洞拆分 → 可用於 custom pad 的無孔多邊形 → pads.json
python3 scripts/pads_from_artwork.py
# 3) 產生 KiCad 主版（KiCad 內建 Python 3.9）
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3.9 \
  scripts/build_kicad.py --output fu-plaque.kicad_pcb
# 4) 無孔版
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3.9 \
  scripts/build_kicad.py --hole-diameter 0 --output variants/fu-plaque-no-hole.kicad_pcb
# 5) 暖色設計示意、規格 PDF
python3 scripts/render_artwork_proof.py
python3 scripts/make_spec_pdf.py
```

`build_geometry.py` 需要 `numpy`、`Pillow`、`contourpy`、`shapely`；`pads_from_artwork.py` 另需 `mapbox-earcut`。執行前可先安裝：`python3 -m pip install --target .deps numpy pillow contourpy shapely mapbox-earcut`；腳本會優先從 `.deps/` 載入（此資料夾未隨交付包附上）。`make_spec_pdf.py` 需要 `rsvg-convert`（macOS 可用 Homebrew 安裝 librsvg）。

`.kicad_pcb` 是 KiCad 10（檔案版本 20260206）格式；舊版 KiCad 未必能直接開啟。焊盤是 footprint 內的 `gr_poly` custom-pad primitives，所有 footprint 皆為 `board_only`，不依賴任何外部 footprint library。圖案為裝飾用途，不是經認證的安規或工業產品。
