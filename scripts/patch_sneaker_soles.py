"""운동화 밑창 다시 그리기 (2026-12-22, 정오님 검토).

힉스필드(nano_banana_3)로 원본 그림의 운동화만 다시 그리게 했다: 윗부분은 그대로, 밑에 따로 떨어진 고무 밑창
(옆벽·앞코 범퍼), 밑창은 표시용 단색(하늘색, n06은 캡이 하늘색이라 노랑)으로 칠하게 했다.
이 스크립트는 그 결과에서 신발 자리만 원래 그림에 옮겨 붙이고, 표시색을 밝은 고무색(SOLE_RGB)으로 바꾼다.
밑창 칸(230+n)은 build_codi_looks.py 의 mark_sole 이 이 고무색으로 정확히 찾는다.

실행: python scripts/patch_sneaker_soles.py --edited /폴더 (안에 <원본 id>.png)
결과: assets/dalha-looks/sources/soles/<id>.webp, <id>-layers.png (build_codi_looks.load 가 먼저 읽는다)
원래 그림(assets/dalha-illustrations, 옛 엔진이 씀)은 건드리지 않는다.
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
SOLE_RGB = np.array([233, 229, 221])
MARK = {'n06': 'yellow'}   # 나머지는 하늘색
JOBS = json.loads((Path(__file__).resolve().parent / 'sneaker_sole_jobs.json').read_text())


def marker(E, kind, loose=False):
    hsv = np.asarray(Image.fromarray(E).convert('HSV')).astype(float)
    h, s, v = hsv[..., 0] * 360 / 255, hsv[..., 1] / 255, hsv[..., 2]
    if loose:   # 가장자리: 색조만 맞으면
        return ((h >= 40) & (h < 70) if kind == 'yellow' else (h >= 160) & (h < 210)) & (s > .12)
    if kind == 'yellow':
        return (h >= 42) & (h < 68) & (s > .45) & (v > 120)
    return (h >= 165) & (h < 205) & (s > .40) & (v > 110)


def patch(i, edited):
    s0, m0 = map(np.array, B.load(i, patched=False))
    E = np.asarray(Image.open(edited).convert('RGB').resize((768, 768), Image.Resampling.LANCZOS))
    r = B.sid(i, 'shoeColor')
    old = np.isin(m0[..., 0], [r, B.LIN])
    mk = marker(E, MARK.get(i, 'cyan'))
    l, n = nd.label(mk); z = np.bincount(l.ravel()); z[0] = 0; mk = z[l] > 40
    ys, xs = np.where(old | mk); x0, y0, x1, y1 = xs.min() - 26, ys.min() - 26, xs.max() + 27, ys.max() + 27
    box = np.zeros(old.shape, bool); box[max(0, y0):y1, max(0, x0):x1] = True
    others = (m0[..., 0] > 0) & ~old
    changed = nd.binary_dilation(np.abs(E.astype(int) - s0).max(-1) > 26, iterations=3)
    R = box & (changed | nd.binary_dilation(old, iterations=4) | mk) & ~others
    s = s0.copy(); m = m0.copy()
    s[R] = E[R]; m[R] = 0
    # 표시색 밑창 → 고무색. 표시색과 선 사이의 번진 점도 같이
    lum = E @ np.array([.2126, .7152, .0722])
    s[mk] = SOLE_RGB
    # 표시색 가장자리(표시색과 진한 선이 섞인 점): 색을 빼고 고무색↔진한 선 사이로 다시 칠한다
    tint = marker(E, MARK.get(i, 'cyan'), loose=True) & nd.binary_dilation(mk, iterations=5) & R & ~mk
    Lm = np.median(lum[mk]); t = np.clip((Lm - lum) / (Lm - 38), 0, 1)[..., None]
    t = np.clip((t - .2) / .8, 0, 1)   # 밝은 쪽은 고무색, 어두운 쪽은 선(부드럽게 이어지게)
    whole = nd.binary_fill_holes(mk | tint)
    inner = tint & nd.binary_erosion(whole, iterations=3)
    t = np.where(inner[..., None], t * .4, t)   # 밑창 안쪽 박음질·홈 선은 옅게(점처럼 보이지 않게)
    toned = (SOLE_RGB * (1 - t) + np.array([40, 40, 44]) * t)
    mk = mk | tint   # 밑창 안의 선·가장자리도 밑창 쪽(윗부분 칸에 넣지 않는다)
    # 윗부분(가죽) = 표시색이 아닌, 배경과 다른 칸. 진한 선 포함
    hsv = np.asarray(Image.fromarray(E).convert('HSV')).astype(float)
    sat = hsv[..., 1] / 255
    bg = B.bgcol(s0)
    body = R & ~mk & ((np.abs(E.astype(int) - bg).max(-1) > 22) | (lum < 150))
    l, n = nd.label(body); z = np.bincount(l.ravel()); z[0] = 0; body = np.isin(l, np.argsort(z)[-2:]) & (l > 0)
    body = nd.binary_fill_holes(body) & ~mk
    # 밑창 바깥 선(진한 선)은 밑창 쪽: 윗부분과 밑창 사이 선은 윗부분에 둔다
    sole_line = nd.binary_dilation(mk, iterations=3) & body & (lum < 150)
    up = nd.binary_erosion(body & ~sole_line, iterations=1)
    keep = nd.binary_dilation(up, iterations=2) & body
    upper = keep
    s[tint] = toned[tint]
    U = upper | (sole_line & ~mk)   # 윗부분과 밑창 사이 선도 신발 칸(선 색은 신발 색으로 칠해진다)
    med = np.median(lum[U & (lum > 70)]) if (U & (lum > 70)).any() else 120
    line = np.clip((med - lum - 6) / (med * .45), 0, 1)
    p85 = np.percentile(lum[U & (line < .2)], 85) if (U & (line < .2)).any() else med
    shade = np.clip((p85 - lum) / (p85 * .4), 0, 1) * (line < .3)
    edge = U & ~nd.binary_erosion(U, iterations=2)
    m[..., 0][U] = r
    m[..., 1][U] = (line[U] * 255).astype('uint8')
    m[..., 2][U] = (shade[U] * 127).astype('uint8') + edge[U] * 128
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray(s).save(OUT / f'{i}.webp', lossless=True)
    Image.fromarray(m).save(OUT / f'{i}-layers.png')
    return int(U.sum()), int(mk.sum())


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--edited', required=True); ap.add_argument('ids', nargs='*')
    a = ap.parse_args()
    for i in a.ids or list(JOBS):
        print(i, patch(i, Path(a.edited) / f'{i}.png'))
