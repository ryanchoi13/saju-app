"""구두 안쪽 다시 그리기 (2026-12-22, 정오님 검토).

구두·로퍼·플랫의 안쪽(발 옆을 감싸는 안쪽 벽 / 발바닥이 닿는 바닥)을 칸 지도에서 다각형으로 짐작하던 것을 바꾼다.
힉스필드(nano_banana_3)로 원본 그림의 신발만 다시 그리게 했다: 보는 각도에 맞게 신발 입구 안이 보이고,
안쪽 벽은 하늘색, 안쪽 바닥은 노랑 표시색으로 칠했다. 뒤꿈치·먼 쪽 벽이 가리는 만큼 바닥은 덜 보인다.
이 스크립트는 그 결과에서 신발 자리만 원래 그림에 옮겨 붙이고 칸을 표시색대로 정확히 나눈다.
  하늘색 → 99(안쪽 가죽, renderer LINING) · 노랑 → 98(안쪽 바닥, renderer INSOLE) · 나머지 신발 → 신발 칸
표시색과 선이 섞인 가장자리는 선 쪽이면 신발 칸의 선으로, 아니면 가까운 표시색 칸으로 둔다(우둘투둘하지 않게).

실행: python scripts/patch_shoe_interiors.py --edited /폴더 (안에 <원본 id>.png)
결과: assets/dalha-looks/sources/soles/<id>.webp, <id>-layers.png (build_codi_looks.load 가 먼저 읽는다)
"""
from pathlib import Path
import argparse, json, sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_codi_looks as B   # noqa: E402

OUT = ROOT / 'assets/dalha-looks/sources/soles'
LINING = np.array([198, 162, 122]); INSOLE = np.array([228, 211, 180])
JOBS = json.loads((Path(__file__).resolve().parent / 'shoe_interior_jobs.json').read_text())


def hues(E):
    hsv = np.asarray(Image.fromarray(E).convert('HSV')).astype(float)
    return hsv[..., 0] * 360 / 255, hsv[..., 1] / 255, hsv[..., 2]


def clean(k, area=30):
    l, n = nd.label(k); z = np.bincount(l.ravel()); z[0] = 0
    return z[l] > area


def patch(i, edited):
    s0, m0 = map(np.array, B.load(i, patched=False))
    E = np.asarray(Image.open(edited).convert('RGB').resize((768, 768), Image.Resampling.LANCZOS))
    r = B.sid(i, 'shoeColor')
    old = np.isin(m0[..., 0], [r, B.LIN, B.INSOLE])
    ys, xs = np.where(old); x0, y0, x1, y1 = xs.min() - 26, ys.min() - 26, xs.max() + 27, ys.max() + 27
    box = np.zeros(old.shape, bool); box[max(0, y0):y1, max(0, x0):x1] = True
    others = (m0[..., 0] > 0) & ~old
    h, sat, v = hues(E)
    near = box & ~others & nd.binary_dilation(old, iterations=10)
    cy = clean(near & (h >= 165) & (h < 205) & (sat > .40) & (v > 110))
    ye = clean(near & (h >= 42) & (h < 68) & (sat > .45) & (v > 120))
    mk = cy | ye
    changed = nd.binary_dilation(np.abs(E.astype(int) - s0).max(-1) > 26, iterations=3)
    R = box & (changed | nd.binary_dilation(old, iterations=4) | mk) & ~others
    s = s0.copy(); m = m0.copy(); s[R] = E[R]; m[R] = 0
    lum = E @ np.array([.2126, .7152, .0722])
    # 표시색 가장자리: 색조가 표시색에 가까운 점(선과 섞인 점)
    loose = ((h >= 160) & (h < 210) | (h >= 38) & (h < 72)) & (sat > .12)
    tint = loose & nd.binary_dilation(mk, iterations=4) & R & ~mk
    Lc = np.median(lum[cy]) if cy.any() else 180; Ly = np.median(lum[ye]) if ye.any() else 210
    dc = nd.distance_transform_edt(~cy); dy = nd.distance_transform_edt(~ye)
    toY = dy < dc
    t = np.clip((np.where(toY, Ly, Lc) - lum) / (np.where(toY, Ly, Lc) - 40), 0, 1)
    inside = nd.binary_fill_holes(mk | tint)
    soft = tint & (t < .55)
    cyA = cy | (soft & ~toY); yeA = ye | (soft & toY)
    lineA = tint & ~soft   # 표시색 둘레 선 → 신발 칸 선
    # 바깥 가죽(윗부분)
    bg = B.bgcol(s0)
    # 가죽(채도 있음)과 진한 선만. 배경과 섞인 바깥 가장자리 점은 원래 그림 그대로 둬서 테두리가 매끄럽게
    body = R & ~(cyA | yeA) & ((sat > .22) & (lum < 225) | (lum < 115))
    l, n = nd.label(body); z = np.bincount(l.ravel()); z[0] = 0
    body = np.isin(l, np.argsort(z)[-2:]) & (l > 0)
    body = nd.binary_opening(body, iterations=1) | (body & (lum < 115))
    l, n = nd.label(body); z = np.bincount(l.ravel()); z[0] = 0
    body = np.isin(l, np.argsort(z)[-2:]) & (l > 0)
    body = (nd.binary_fill_holes(body | cyA | yeA) & ~(cyA | yeA)) | lineA
    U = body
    med = np.median(lum[U & (lum > 60)]) if (U & (lum > 60)).any() else 110
    line = np.clip((med - lum - 6) / (med * .45), 0, 1)
    line[lineA] = np.maximum(line[lineA], .85)
    p85 = np.percentile(lum[U & (line < .2)], 85) if (U & (line < .2)).any() else med
    shade = np.clip((p85 - lum) / (p85 * .4), 0, 1) * (line < .3)
    edge = U & ~nd.binary_erosion(U, iterations=2)
    m[..., 0][U] = r; m[..., 1][U] = (line[U] * 255).astype('uint8'); m[..., 2][U] = (shade[U] * 127).astype('uint8') + edge[U] * 128
    for k, code, col in ((cyA, B.LIN, LINING), (yeA, B.INSOLE, INSOLE)):
        m[..., 0][k] = code; m[..., 1][k] = 0; m[..., 2][k] = 0
        s[k] = col
    s[lineA] = np.clip(E[lineA] * 0 + np.array([60, 48, 40]) * 1, 0, 255)   # 표시색이 남지 않게 선은 진한 갈색으로
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray(s).save(OUT / f'{i}.webp', lossless=True)
    Image.fromarray(m).save(OUT / f'{i}-layers.png')
    return int(U.sum()), int(cyA.sum()), int(yeA.sum())


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--edited', required=True); ap.add_argument('ids', nargs='*')
    a = ap.parse_args()
    for i in a.ids or list(JOBS):
        print(i, patch(i, Path(a.edited) / f'{i}.png'), flush=True)
