"""회색 운동화 그림(2027-01-02 정오님): 운동화가 회색인 날에는 달하가 새로 그린 무광 스웨이드 러닝화를 보여 준다.

원본: assets/dalha-looks/sources/grey-sneaker/shoe.png (한 짝, 투명 배경)
방법: 코디 원본에서 운동화만 지우고 같은 자리에 같은 크기로 두 짝을 놓은 뒤, build_winter1_looks.build 로 똑같이 만든다.
      (선 굵기·경계·그림자가 다른 옷과 같다) 달라진 네모만 잘라 <이름>-grey-shoes.webp / -grey-shoes-layers.png 로 저장하고,
      looks.json 의 "grey_shoes": [x, y] 에 놓을 자리를 적는다. 화면(screen.js)이 회색 운동화일 때만 그 위에 덮는다.
실행: python scripts/build_grey_sneakers.py
"""
from pathlib import Path
import json, shutil, sys, tempfile
import cv2
import numpy as np
from PIL import Image

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import build_winter1_looks as base
from fashion_v2.look_catalog import OUTFITS

TURN = 9        # 지금 운동화처럼 앞코가 아래로 향하게
SIZE = 1.0      # 한 짝의 너비 = 지금 운동화 한 짝의 너비 × SIZE
ONE = .62       # 지금 그림에서 두 짝 너비 가운데 한 짝의 몫


def shoe():
    a = cv2.imread(str(base.ROOT / 'grey-sneaker/shoe.png'), cv2.IMREAD_UNCHANGED); h, w = a.shape[:2]; p = 200
    a = cv2.copyMakeBorder(a, p, p, p, p, cv2.BORDER_CONSTANT, value=(255, 255, 255, 0))
    a = cv2.warpAffine(a, cv2.getRotationMatrix2D((w / 2 + p, h / 2 + p), TURN, 1), (w + 2 * p, h + 2 * p), flags=cv2.INTER_CUBIC, borderValue=(255, 255, 255, 0))
    ys, xs = np.where(a[..., 3] > 127); return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def swap(a, m, n, one):
    """코디 원본(그림, 칸 지도)에서 n번 칸 운동화를 새 신발로 바꾼다"""
    a, m = a.copy(), m.copy(); k = m[..., 2] == n; grp = int(np.median(m[..., 1][k])); ys, xs = np.where(k); x0, x1, y1 = xs.min(), xs.max() + 1, ys.max() + 1; top = ys.min()
    a[k] = np.median(a[:20, :20].reshape(-1, 3), 0); m[k] = 0
    w = round((x1 - x0) * ONE * SIZE); h = round(one.shape[0] * w / one.shape[1]); s = cv2.resize(one, (w, h), interpolation=cv2.INTER_AREA)
    drop = round((y1 - top) * .30)      # 두 짝의 높이 차이
    for x, y in ((x0, y1 - drop - h), (x1 - w, y1 - h)):
        q = s[..., 3] > 127; a[y:y + h, x:x + w][q] = s[..., :3][q]; m[y:y + h, x:x + w][q] = (0, grp, n)
    return a, m


def main():
    path = base.OUT / 'looks.json'; reg = json.loads(path.read_text(encoding='utf-8')); one = shoe()
    want = {o['drawing'] for o in OUTFITS if any(p['kind'] == 'sneaker' for p in o['parts'])}; root = base.ROOT
    for e in reg:
        e.pop('grey_shoes', None)
        if e['id'] not in want or e.get('tone') != 'ratio': continue
        sub, name = e['source'].split('/'); n = e['slots'].index('shoes') + 1
        a = cv2.imread(str(root / sub / f'{name}.webp')); m = cv2.imread(str(root / sub / f'{name}-map.png'))
        before = base.build(name, sub, e['slots'])
        with tempfile.TemporaryDirectory() as t:
            d = Path(t) / sub; d.mkdir(); a2, m2 = swap(a, m, n, one); Image.fromarray(a2[..., ::-1]).save(d / f'{name}.webp', lossless=True); cv2.imwrite(str(d / f'{name}-map.png'), m2)
            if (root / sub / f'{name}-line.png').exists(): shutil.copy(root / sub / f'{name}-line.png', d)
            base.ROOT = Path(t)
            try: after = base.build(name, sub, e['slots'])
            finally: base.ROOT = root
        diff = (before[0] != after[0]).any(-1) | (before[1] != after[1]).any(-1); ys, xs = np.where(diff); x0, y0, x1, y1 = (int(v) for v in (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
        assert x1 - x0 < 420 and y1 - y0 < 340, (e['id'], x0, y0, x1, y1)      # 신발 밖은 그대로여야 한다
        cut = np.s_[y0:y1, x0:x1]
        Image.fromarray(after[0][cut], 'RGBA').save(base.OUT / f"{e['id']}-grey-shoes.webp", quality=92, method=6)
        Image.fromarray(after[1][cut]).save(base.OUT / f"{e['id']}-grey-shoes-layers.png", optimize=True)
        e['grey_shoes'] = [x0, y0]; print(e['id'], x0, y0, x1 - x0, y1 - y0, flush=True)
    path.write_text(json.dumps(reg, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


if __name__ == '__main__': main()
