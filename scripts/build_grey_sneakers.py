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

ONE = .62 * 1.15   # 한 짝의 길이 = 지금 그림에서 두 짝 너비의 몫. .62 가 지금 운동화 한 짝, 거기서 15% 키웠다(1/2 정오님)
# 놓는 모양: 뒤에 놓이는 짝부터 (기울기, 좌우 뒤집기, 가운데 x, 가운데 y). x·y 는 지금 운동화 자리의 왼쪽 아래에서 잰 값(두 짝 너비 = 1)
POSE = ((-30, True, .69, .575), (6, False, .483, .22))   # 뒤 짝은 오른쪽 아래로 기울고 앞 짝은 왼쪽을 본다(1/2 정오님이 시안 4번을 고름)


def turned(a, angle, flip, length):
    """한 짝을 길이 length 로 줄이고 뒤집고 돌린다"""
    if flip: a = a[:, ::-1]
    h, w = a.shape[:2]; p = w // 2; a = cv2.copyMakeBorder(a, p, p, p, p, cv2.BORDER_CONSTANT, value=(40, 40, 40, 0))
    f = length / w
    M = cv2.getRotationMatrix2D((w / 2 + p, h / 2 + p), angle, 1); a = cv2.warpAffine(a, M, (a.shape[1], a.shape[0]), flags=cv2.INTER_CUBIC, borderValue=(40, 40, 40, 0))
    a = cv2.resize(a, None, fx=f, fy=f, interpolation=cv2.INTER_AREA); ys, xs = np.where(a[..., 3] > 127)
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


def swap(a, m, n, one, pose=None):
    """코디 원본(그림, 칸 지도)에서 n번 칸 운동화를 새 신발로 바꾼다"""
    a, m = a.copy(), m.copy(); k = m[..., 2] == n; grp = int(np.median(m[..., 1][k])); ys, xs = np.where(k); x0, y1, w = xs.min(), max(1504, ys.max() + 1), min(315, xs.max() + 1 - xs.min())   # 315: f-coat-cotton 만 신발이 크게 그려져 있어 다른 그림과 같은 크기로
    a[k] = np.median(a[:20, :20].reshape(-1, 3), 0); m[k] = 0
    put = [(turned(one, angle, flip, w * ONE), cx, cy) for angle, flip, cx, cy in pose or POSE]
    left = min(round(cx * w - s.shape[1] / 2) for s, cx, _ in put)      # 왼쪽 끝은 지금 운동화와 같게: 그래야 옷 전체가 밀리지 않는다
    for s, cx, cy in put:
        h, v = s.shape[:2]; x, y = x0 + round(cx * w - v / 2) - left, min(a.shape[0] - 30, round(y1 - cy * w + h / 2)) - h
        q = s[..., 3] > 127; old = m[y:y + h, x:x + v, 2]; assert not (q & (old > 0) & (old != n)).any(), '신발이 옷과 겹친다'
        a[y:y + h, x:x + v][q] = s[..., :3][q]; m[y:y + h, x:x + v][q] = (0, grp, n)
    return a, m


def main():
    path = base.OUT / 'looks.json'; reg = json.loads(path.read_text(encoding='utf-8')); one = cv2.imread(str(base.ROOT / 'grey-sneaker/shoe.png'), cv2.IMREAD_UNCHANGED)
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
        # build 는 그림 전체를 가운데로 맞추므로 신발 끝이 1~2픽셀만 달라도 옷이 밀린다: 옷이 똑같이 겹치는 만큼 되돌린다
        dx = min(range(-12, 13), key=lambda d: (np.roll(after[1], d, 1)[:1000] != before[1][:1000]).sum()); after = [np.roll(z, dx, 1) for z in after]
        # 신발 자리 밖은 원래 그림 그대로 쓴다. 다르면 안 되고, 그림 끝에 닿는 그림자만 아주 조금(투명도 12 이하) 다를 수 있다
        out = np.ones(after[1].shape[:2], bool); out[1120:, :600] = False; inner = out.copy(); inner[:, :12] = inner[:, -12:] = False
        assert (after[1][inner] == before[1][inner]).all() and np.abs(after[0][..., 3].astype(int) - before[0][..., 3])[inner].max() <= 12, e['id']
        for z, o in zip(after, before): z[out] = o[out]
        diff = (before[0] != after[0]).any(-1) | (before[1] != after[1]).any(-1); ys, xs = np.where(diff); x0, y0, x1, y1 = (int(v) for v in (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
        assert x1 - x0 < 420 and y1 - y0 < 400, (e['id'], x0, y0, x1, y1)      # 신발 밖은 그대로여야 한다
        cut = np.s_[y0:y1, x0:x1]
        Image.fromarray(after[0][cut], 'RGBA').save(base.OUT / f"{e['id']}-grey-shoes.webp", quality=92, method=6)
        Image.fromarray(after[1][cut]).save(base.OUT / f"{e['id']}-grey-shoes-layers.png", optimize=True)
        e['grey_shoes'] = [x0, y0]; print(e['id'], x0, y0, x1 - x0, y1 - y0, flush=True)
    path.write_text(json.dumps(reg, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


if __name__ == '__main__': main()
