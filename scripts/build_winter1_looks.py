"""겨울 새 그림(1차 2026-12-28, 2차 2026-12-29 정오님 확정)을 앱 그림으로 바꾼다.

원본: assets/dalha-looks/sources/winter1(1차)·winter2(2차)/<이름>.webp (1024×1536) 와 <이름>-map.png
      (빨강 = 칸 번호, 255 = 그린 색 그대로 두는 곳: 단추·버클·가방 장식·양털·코듀로이 깃 / 초록 = 밝기 기준을 같이 쓰는 묶음)
결과: <이름>.webp (500×768, 투명 배경) 와 <이름>-layers.png
      빨강 = 칸 번호(0 = 그대로), 초록 = 천 바탕보다 얼마나 밝은지(0~1.35 를 0~255 로), 파랑 = 1 이면 원래 어두운 천
looks.json 에는 "tone": "ratio" 를 적는다. 이 표시가 있는 그림만 renderer.js 의 새 칠하기(paintRatio)를 쓴다.
실행: python scripts/build_winter1_looks.py [이름 ...]
"""
from pathlib import Path
import json, sys
import cv2
import numpy as np

OUT = Path(__file__).resolve().parents[1] / 'assets/dalha-looks'
ROOT = OUT / 'sources'
SETS = ('winter1', 'winter2', 'winter3')
W, H, FIX, TOP = 500, 768, 255, 1.35
# 앱 이름이 달라도 같은 그림을 쓰는 것
SAME = {'m-suit-open': 'm-suit', 'm-summersuit': 'm-suit'}
FLAT = {'m-coat-turtleneck', 'm-coat-cotton-lsnk', 'm-coat-muffler'}   # 거의 검은 남색 코트: 밝은 색을 입혀도 얼룩지지 않게 바탕을 고르게
# 구두·로퍼·플랫슈즈 안쪽: 구두 색과 상관없이 연한 베이지 가죽(12/29 정오님). 발 넣는 곳의 모양(원본 좌표)
LINING = json.loads((ROOT / 'shoe-lining.json').read_text(encoding='utf-8'))
LEATHER = np.array([156, 193, 220.])   # BGR
LUM = np.array([.114, .587, .299])


def ratio(lum, k, flat):
    """그 천의 바탕 밝기를 1 로 본 밝기. (비율, 어두운 천인지)"""
    ref = np.percentile(lum[k], 62); f = lum.astype('float32')
    if ref < 62: f = cv2.bilateralFilter(f, 7, 14, 2.2)
    if flat and ref < 44:
        m = np.where(k, lum, ref).astype('float32'); s = cv2.GaussianBlur(cv2.medianBlur(cv2.bilateralFilter(m, 9, 10, 3), 5), (0, 0), 1.6)
        v = s[k][::17]; v = v[v > ref * .45].reshape(-1, 1).astype('float32'); cv2.setRNGSeed(1)
        c = np.sort(cv2.kmeans(v, 2, None, (3, 40, .05), 3, cv2.KMEANS_PP_CENTERS)[2].ravel())
        q = cv2.medianBlur(cv2.medianBlur(c[np.abs(s[..., None] - c).argmin(-1)].astype('float32'), 5), 5); q = cv2.GaussianBlur(q, (3, 3), 0)
        soft = cv2.GaussianBlur(m, (3, 3), 0); near = cv2.GaussianBlur(m, (0, 0), 6)
        ink = np.clip((near * .7 - soft) / (near * .2 + 1e-3), 0, 1) * (soft < c[0] * .86); f = q * (1 - ink) + np.minimum(f, q * .3) * ink
    return np.clip(f / ref, 0, TOP), ref <= 70


def shrink(x, w):
    """w 로 무게를 둔 2×2 평균"""
    a = lambda z: cv2.resize(z.astype('float32'), (H * 2 // 3, H), interpolation=cv2.INTER_AREA)
    n = a(w); return (a(x * (w[..., None] if x.ndim == 3 else w)) / np.maximum(n, 1e-4)[..., None] if x.ndim == 3 else a(x * w) / np.maximum(n, 1e-4)), n


def line_shoes(a, ids, lum, shapes):
    """구두 안쪽을 베이지 가죽으로. 그린 선과 그늘의 밝기는 그대로 쓴다."""
    a, ids = a.astype('float32'), ids.copy()
    for shape in shapes:
        k = np.zeros(ids.shape, 'uint8'); cv2.fillPoly(k, [np.int32(shape)], 1); k = (k > 0) & (ids > 0)
        r = np.clip(lum / np.percentile(lum[k], 60), .2, 1.12)[k][:, None]
        a[k] = LEATHER * np.where(r < 1, r ** .8, r); ids[k] = FIX
    return a.clip(0, 255), ids


def build(name, sub):
    a = cv2.imread(str(ROOT / sub / f'{name}.webp')); m = cv2.imread(str(ROOT / sub / f'{name}-map.png')); ids, grp = m[..., 2], m[..., 1]; lum = a @ LUM
    if name in LINING:
        a, ids = line_shoes(a, ids, lum, LINING[name])
    n, lab, st, _ = cv2.connectedComponentsWithStats((ids > 0).astype('uint8')); A = np.isin(lab, [i for i in range(1, n) if st[i, 4] > 150]); ids = np.where(A, ids, 0)
    val = np.ones(ids.shape, 'float32'); dark = np.zeros(ids.shape, 'uint8')
    for g in sorted({int(g) for g in np.unique(grp[A & (ids < FIX)])}):   # 같은 천(정장 위아래)은 밝기 기준도 하나
        k = A & (ids < FIX) & (grp == g)
        if k.sum() < 40: val[k] = 1; continue
        r, d = ratio(lum, k, name in FLAT and g == 1); val[k] = r[k]; dark[k] = d
    # 맨 가장자리 두 줄은 배경색이 섞여 있으니 바로 안쪽의 짙은 선을 이어 쓴다
    rim = A & ~(cv2.erode(A.astype('uint8'), np.ones((3, 3), 'uint8'), iterations=2) > 0); val[rim] = cv2.erode(val, np.ones((5, 5), 'uint8'))[rim]
    codes = [int(c) for c in np.unique(ids) if c]; best = np.zeros((H, H * 2 // 3)); I = best.astype('uint8'); V = best + 0.; D = I.copy(); C = np.zeros(I.shape + (3,))
    for c in codes:
        k = (ids == c).astype('float32'); v, w = shrink(val, k); up = w > best; best[up] = w[up]; I[up] = c; V[up] = v[up]
        D[up] = (shrink(dark, k)[0] > .5)[up]
        if c == FIX: C[up] = shrink(a[..., ::-1], k)[0][up]
    cov = cv2.resize(A.astype('float32'), I.shape[::-1], interpolation=cv2.INTER_AREA); xs = np.where(cov.max(0) > .1)[0]; cx = (xs[0] + xs[-1]) // 2
    assert xs[-1] - xs[0] < W - 14, (name, xs[-1] - xs[0]); x0 = cx - W // 2; pad = max(0, -x0, x0 + W - I.shape[1])
    cut = lambda q: np.pad(q, [(0, 0), (pad, pad)] + [(0, 0)] * (q.ndim - 2))[:, x0 + pad:x0 + pad + W]
    I, V, D, C, cov = map(cut, (I, V, D, C, cov)); fix = I == FIX
    lay = np.dstack([np.where(fix, 0, I), np.where(fix | (I == 0), 0, np.rint(V / TOP * 255)), np.where(fix, 0, D)]).astype('uint8')
    # 그림자는 예전 그림과 같은 방식·같은 세기(build_vertical_looks.finish)
    s = cv2.GaussianBlur(cv2.warpAffine(cov, np.float32([[1, 0, 4], [0, 1, 6]]), (W, H)), (0, 0), 4.5) * .20; al = cov + s * (1 - cov)
    rgb = np.where(fix[..., None], C, 128); col = (rgb * cov[..., None] + np.array([92, 80, 52.]) * (s * (1 - cov))[..., None]) / np.maximum(al, 1e-4)[..., None]
    lay[cov < .02] = 0
    return np.dstack([np.clip(np.rint(col), 0, 255), np.rint(al * 255)]).astype('uint8'), lay


def main(only=()):
    from PIL import Image
    path = OUT / 'looks.json'; reg = json.loads(path.read_text(encoding='utf-8')); have = {p.stem: sub for sub in SETS for p in (ROOT / sub).glob('*.webp')}
    for e in reg:
        src = SAME.get(e['id'], e['id'])
        if src not in have: continue
        e['source'] = f'{have[src]}/{src}'; e['tone'] = 'ratio'
        if only and e['id'] not in only: continue
        im, lay = build(src, have[src]); Image.fromarray(im, 'RGBA').save(OUT / f"{e['id']}.webp", quality=92, method=6); Image.fromarray(lay).save(OUT / f"{e['id']}-layers.png", optimize=True); print(e['id'], flush=True)
    path.write_text(json.dumps(reg, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


if __name__ == '__main__': main(sys.argv[1:])
