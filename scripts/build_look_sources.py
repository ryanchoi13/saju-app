"""코디 새 엔진용 원본 그림 준비 (2026-12-21). 힉스필드 원본 PNG → 768px WebP + 칸 지도.

원본은 옷마다 다른 색(초록 겉옷 · 분홍 상의 · 파랑 바지 · 갈색 신발 · 노랑 머플러 · 보라 캡)으로 그려져 있어
색상 구간으로 칸을 나눈다. 나누는 법은 scripts/build_expanded_illustration_masks.py 와 같다.
실행: python scripts/build_look_sources.py --originals /폴더 (안에 <id>.png)
결과: assets/dalha-looks/sources/<id>.webp, <id>-layers.png. 칸 정보는 sources.json.
"""
from pathlib import Path
import argparse, io, json
import numpy as np
from PIL import Image
from scipy.ndimage import (grey_closing, gaussian_filter, binary_closing, binary_fill_holes, binary_dilation,
                           distance_transform_edt, label, median_filter)

OUT = Path(__file__).resolve().parents[1] / 'assets/dalha-looks/sources'
RANGES = {'green': (78, 163), 'rose': (330, 360), 'blue': (201, 245), 'brown': (10, 40), 'yellow': (40, 76),
          'violet': (245, 295), 'cyan': (163, 201), 'magenta': (295, 330), 'scarlet': (0, 10)}


def masks(path, slots, shoe):
    im = Image.open(path).convert('RGB').resize((768, 768), Image.Resampling.LANCZOS)
    a = np.asarray(im).astype(float); hsv = np.asarray(im.convert('HSV')).astype(float)
    h = hsv[:, :, 0] * 360 / 255; s = hsv[:, :, 1] / 255; v = hsv[:, :, 2]
    r, g, b = a.transpose(2, 0, 1); lum = .2126 * r + .7152 * g + .0722 * b; local = grey_closing(lum, size=(7, 7))
    layers = np.zeros((*r.shape, 3), dtype='uint8'); counts = []
    for i, slot in enumerate(slots):
        lo, hi = RANGES[slot['source']]; raw = (h >= lo) & (h < hi) & (s > .20) & (v > 25) & (v < 249)
        if slot['source'] == 'rose': raw |= (h < 8) & (s > .20) & (v > 25) & (v < 249)
        cc, n = label(raw); sizes = np.bincount(cc.ravel()); good = np.where(sizes > 20)[0]; good = good[good != 0]; raw = np.isin(cc, good)
        if raw.sum() < 60: raise ValueError((path.name, slot, int(raw.sum())))
        med = np.percentile(lum[raw], 65); closed = binary_closing(raw, iterations=1)
        holes = binary_fill_holes(closed) & ~closed; cc, n = label(holes); sizes = np.bincount(cc.ravel())
        good = np.where((sizes > 0) & (sizes < 160))[0]; good = good[good != 0]; m = closed | raw | np.isin(cc, good)
        m |= binary_dilation(m, iterations=1) & (lum < 190) & (s > .15)
        m &= layers[:, :, 0] == 0
        runner = slot['field'] == 'shoeColor' and shoe == '운동화'
        if runner:
            cc, n = label(m); sizes = np.bincount(cc.ravel()); good = np.where(sizes >= 300)[0]; good = good[good != 0]; m = np.isin(cc, good)
        outer = distance_transform_edt(m) <= 2.3
        ln = np.clip((local - lum - 1) / max(med * .33, 18), 0, 1); ln = np.maximum(ln, np.where(outer, np.clip((med - lum) / (med * .48), 0, 1), 0))
        clean = gaussian_filter(local * m, 1) / np.maximum(gaussian_filter(m.astype(float), 1), 1e-6)
        sh = median_filter(clean < med * (.80 if runner else .90), size=3).astype(float)
        layers[:, :, 0][m] = i + 1; layers[:, :, 1][m] = np.rint(ln[m] * 255).astype('uint8')
        layers[:, :, 2][m] = np.rint(sh[m] * 127).astype('uint8') + outer[m].astype('uint8') * 128
        counts.append(int(m.sum()))
    return im, layers, counts


def main():
    p = argparse.ArgumentParser(); p.add_argument('--originals', type=Path, required=True); p.add_argument('ids', nargs='*'); args = p.parse_args()
    reg = json.loads((OUT / 'sources.json').read_text(encoding='utf-8'))
    for q in reg:
        if args.ids and q['id'] not in args.ids: continue
        path = args.originals / f"{q['id']}.png"
        im, layers, counts = masks(path, q['slots'], q['shape'].get('shoe'))
        buf = io.BytesIO(); Image.fromarray(layers).save(buf, format='PNG'); (OUT / f"{q['id']}-layers.png").write_bytes(buf.getvalue())
        buf = io.BytesIO(); im.save(buf, format='WEBP', quality=94, method=4); (OUT / f"{q['id']}.webp").write_bytes(buf.getvalue())
        print(q['id'], counts)


if __name__ == '__main__':
    main()
