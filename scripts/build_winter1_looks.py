"""겨울 새 그림(1차 2026-12-28, 2차 2026-12-29 정오님 확정)을 앱 그림으로 바꾼다.

원본: assets/dalha-looks/sources/winter1(1차)·winter2(2차)/<이름>.webp (1024×1536) 와 <이름>-map.png
      (빨강 = 칸 번호, 255 = 그린 색 그대로 두는 곳: 단추·버클·가방 장식·양털·코듀로이 깃 / 초록 = 밝기 기준을 같이 쓰는 묶음)
결과: <이름>.webp (1000×1536, 투명 배경) 와 <이름>-layers.png  (12/30 정오님 "선이 까칠까칠": 500×768 → 원본 크기, 경계는 섞고 선은 결을 따라 다듬는다)
      빨강 = 칸 번호(0 = 그대로), 초록 = 천 바탕보다 얼마나 밝은지(0~1.35 를 0~255 로), 파랑 = 1의 자리 비트: 원래 어두운 천 / 다음 3비트: 옆 칸이 섞인 정도(0~7 → 0~0.5) / 위 4비트: 섞이는 옆 칸 번호(0 = 그린 색 그대로)
체크 줄(12/30): sources/<묶음>/<이름>-line.png 가 있으면 줄의 진하기(0~255)로 읽어 'check_line' 칸의 색을 겉옷에 섞는다. 줄 색은 앱이 겉옷 색을 보고 고른다.
looks.json 에는 "tone": "ratio" 를 적는다. 이 표시가 있는 그림만 renderer.js 의 새 칠하기(paintRatio)를 쓴다.
실행: python scripts/build_winter1_looks.py [이름 ...]
"""
from pathlib import Path
import json, sys
import cv2
import numpy as np
from scipy.ndimage import distance_transform_edt

OUT = Path(__file__).resolve().parents[1] / 'assets/dalha-looks'
ROOT = OUT / 'sources'
SETS = ('winter1', 'winter2', 'winter3', 'spring1')
W, H, FIX, TOP = 1000, 1536, 255, 1.35
# 앱 이름이 달라도 같은 그림을 쓰는 것
SAME = {'m-suit-open': 'm-suit', 'm-summersuit': 'm-suit'}
FLAT = {'m-coat-turtleneck', 'm-coat-cotton-lsnk', 'm-coat-muffler'}   # 거의 검은 남색 코트: 밝은 색을 입혀도 얼룩지지 않게 바탕을 고르게
# 구두·로퍼·플랫슈즈 안쪽: 구두 색과 상관없이 연한 베이지 가죽(12/29 정오님). 발 넣는 곳의 모양(원본 좌표)
LINING = json.loads((ROOT / 'shoe-lining.json').read_text(encoding='utf-8'))
LEATHER = np.array([156, 193, 220.])   # BGR
# 패딩 칸 사이 그늘이 너무 진한 그림(12/30 정오님): 그린 밝기 → 앱에서 쓸 밝기. 가는 박음선은 짙게 남긴다
_DEEP, _MILD = ((0, .22, .33, .43, .51, .60, .76, .95, TOP), (0, .24, .42, .70, .78, .82, .89, .97, TOP)), ((0, .3, .5, .57, .68, .86, .97, TOP), (0, .32, .55, .69, .79, .91, .98, TOP))
PADDING = {**{n: _DEEP for n in ('m-shortpuffer-wide', 'm-puffer-cardigan-denim', 'm-puffer-cardigan-cotton', 'm-puffer-cardigan-slacks', 'm-puffer-cardigan-lsnk')}, 'm-shortpuffer-hood': _MILD, 'm-shortpuffer-cap': _MILD}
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


def nearest(x, k):
    """k 가 아닌 자리를 가장 가까운 k 의 값으로 채운다"""
    if not k.any(): return x
    i = distance_transform_edt(~k, return_distances=False, return_indices=True)
    return x[i[0], i[1]]


def along(v, n=5):
    """선이 흐르는 방향으로만 고르게 한다. 선의 굵기와 또렷함은 그대로 두고 계단만 없앤다."""
    g = cv2.GaussianBlur(v, (0, 0), 1.); gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1); b = lambda z: cv2.GaussianBlur(z, (0, 0), 2.6)
    a, c, d = b(gx * gx), b(gx * gy), b(gy * gy); t = .5 * np.arctan2(2 * c, a - d) + np.pi / 2; root = np.sqrt((a - d) ** 2 + 4 * c * c); sure = root / (a + d + 1e-4)
    yy, xx = np.mgrid[:v.shape[0], :v.shape[1]].astype('float32'); ux, uy = np.cos(t).astype('float32'), np.sin(t).astype('float32'); total, weight = v.copy(), 1.
    for sign in (1, -1):
        x, y, px, py = xx.copy(), yy.copy(), ux * sign, uy * sign
        for step in range(1, n + 1):
            x, y = x + px, y + py; w = np.exp(-(step / n) ** 2 * 1.4); total += cv2.remap(v, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) * w; weight += w
            nx, ny = cv2.remap(ux, x, y, cv2.INTER_NEAREST), cv2.remap(uy, x, y, cv2.INTER_NEAREST); f = np.where(nx * px + ny * py < 0, -1, 1).astype('float32'); px, py = nx * f, ny * f
    m = np.clip((sure - .35) / .35, 0, 1) * np.clip(np.sqrt(a + d) / .12, 0, 1)      # 뚜렷한 선에만
    return v * (1 - m) + total / weight * m


def line_shoes(a, ids, lum, shapes):
    """구두 안쪽을 베이지 가죽으로. 그린 선과 그늘의 밝기는 그대로 쓴다."""
    a, ids = a.astype('float32'), ids.copy()
    for shape in shapes:
        k = np.zeros(ids.shape, 'uint8'); cv2.fillPoly(k, [np.int32(shape)], 1); k = (k > 0) & (ids > 0)
        r = np.clip(lum / np.percentile(lum[k], 60), .2, 1.12)[k][:, None]
        a[k] = LEATHER * np.where(r < 1, r ** .8, r); ids[k] = FIX
    return a.clip(0, 255), ids


def build(name, sub, slots):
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
    # 칸 경계를 매끈하게: 칸마다 살짝 번지게 해 가장 짙은 칸과 그다음 칸을 고른다. 머플러 무늬는 가늘어서 거의 그대로 둔다
    codes = [int(c) for c in np.unique(ids) if c]; soft = lambda z, q: cv2.GaussianBlur(z.astype('float32'), (0, 0), q); fine = [c for c in codes if c < FIX and slots[c - 1] in ('scarf', 'scarf_stripe', 'print_a', 'print_b', 'print_c')]
    filled = nearest(ids, A); group = np.where(np.isin(filled, fine), fine[0], filled) if len(fine) > 1 else filled
    near = np.stack([soft(group == c, 1.5) for c in codes])
    if len(fine) > 1:
        both = near[codes.index(fine[0])].copy(); part = np.stack([soft(np.where(np.isin(filled, fine), filled == c, 0), 1. if 'print_a' in slots else .6) for c in fine]); part /= part.sum(0) + 1e-4
        for c, q in zip(fine, part): near[codes.index(c)] = both * q
    order = np.argsort(-near, 0); one = np.array(codes)[order[0]]; w1 = np.take_along_axis(near, order[:1], 0)[0]
    two = np.array(codes)[order[1]] if len(codes) > 1 else one; w2 = np.take_along_axis(near, order[1:2], 0)[0] if len(codes) > 1 else w1 * 0
    mix = np.rint(np.clip(.5 - (w1 - w2) * 1.3, 0, .5) * 14).astype('uint8'); b, q = soft(A, 1.4), soft(A, 3.2)
    legs = soft(cv2.erode((filled == slots.index('bottom') + 1).astype('uint8'), np.ones((9, 9), 'uint8')), 3) if 'bottom' in slots else b * 0      # 바짓가랑이 옆선은 곧으니 더 매끈하게
    cov = np.clip(.5 + (b - .5) * 2.4, 0, 1) * (1 - legs) + np.clip(.5 + (q - .5) * 5.4, 0, 1) * legs
    V = np.ones(ids.shape, 'float32'); D = np.zeros(ids.shape, 'uint8'); fixed = nearest(a[..., ::-1], (ids == FIX) & (cv2.erode(A.astype('uint8'), np.ones((3, 3), 'uint8')) > 0)) if FIX in codes else np.full(a.shape, 128.)
    for c in codes:
        if c == FIX: continue
        k = ids == c; v = nearest(val, k); u = one == c; V[u] = v[u]; D[u] = np.median(dark[k]); t = (one == FIX) & (two == c); V[t] = v[t]
    if name in PADDING: u = one == slots.index('over' if 'over' in slots else 'outer') + 1; V[u] = np.interp(V[u], *PADDING[name])
    # 끊기거나 울퉁불퉁한 바깥 테두리를 고른 선으로 잇는다. 바탕을 고르게 한 겉옷(FLAT)은 안쪽 경계도
    inside = cov > .5; edge = np.clip((distance_transform_edt(inside) - 1.7) / 1.7, 0, 1) * 1.35 + .24
    if name in FLAT: u = (one == 1) & inside; edge = np.where(u, np.minimum(edge, np.clip((distance_transform_edt(u) - 1.6) / 1.6, 0, 1) * 1.35 + .22), edge)
    V = np.where(inside, np.minimum(V, edge), V).astype('float32')
    V = along(cv2.bilateralFilter(V, 5, .05, 2.)).clip(0, TOP); show = cov > .02
    xs = np.where(cov.max(0) > .1)[0]; cx = (xs[0] + xs[-1]) // 2
    assert xs[-1] - xs[0] < W - 28, (name, xs[-1] - xs[0]); x0 = cx - W // 2; pad = max(0, -x0, x0 + W - ids.shape[1])
    cut = lambda q: np.pad(q, [(0, 0), (pad, pad)] + [(0, 0)] * (q.ndim - 2))[:, x0 + pad:x0 + pad + W]
    one, two, mix, V, D, fixed, cov, show = map(cut, (one, two, mix, V, D, fixed, cov, show)); num = lambda z: np.where(z == FIX, 0, z)
    lay = np.dstack([num(one), np.rint(V / TOP * 85) * 3, D * (one != FIX) + mix * 2 + np.where(mix > 0, num(two), 0) * 16]).astype('uint8')
    line = ROOT / sub / f'{name}-line.png'
    if line.exists():
        o, c = slots.index('outer') + 1, slots.index('check_line') + 1; q = np.rint(cut(cv2.imread(str(line), 0)) / 255 * 14).astype('uint8'); u = (one == o) & (mix == 0) & (q > 0); t = u & (q > 7)
        lay[u, 2] = (lay[u, 2] & 1) + q[u] * 2 + c * 16; lay[t, 0] = c; lay[t, 2] = (14 - q[t]) * 2 + o * 16      # 줄이 반 넘게 진한 곳은 줄 칸이 주인
    # 그림자는 예전 그림과 같은 방식·같은 세기(build_vertical_looks.finish)
    s = cv2.GaussianBlur(cv2.warpAffine(cov, np.float32([[1, 0, 8], [0, 1, 12]]), (W, H)), (0, 0), 9) * .20; al = cov + s * (1 - cov)
    rgb = np.where(((one == FIX) | ((two == FIX) & (mix > 0)))[..., None], fixed, 128); shade = np.array([92, 80, 52.])
    col = (rgb * cov[..., None] + shade * (s * (1 - cov))[..., None]) / np.maximum(al, 1e-4)[..., None]
    lay[~show] = 0
    return np.dstack([np.clip(np.rint(col), 0, 255), np.rint(al * 255)]).astype('uint8'), lay


def main(only=()):
    from PIL import Image
    path = OUT / 'looks.json'; reg = json.loads(path.read_text(encoding='utf-8')); have = {p.stem: sub for sub in SETS for p in (ROOT / sub).glob('*.webp')}
    for e in reg:
        src = SAME.get(e['id'], e['id'])
        if src not in have: continue
        e['source'] = f'{have[src]}/{src}'; e['tone'] = 'ratio'
        if only and e['id'] not in only: continue
        im, lay = build(src, have[src], e['slots']); Image.fromarray(im, 'RGBA').save(OUT / f"{e['id']}.webp", quality=92, method=6); Image.fromarray(lay).save(OUT / f"{e['id']}-layers.png", optimize=True); print(e['id'], flush=True)
    path.write_text(json.dumps(reg, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


if __name__ == '__main__': main(sys.argv[1:])
