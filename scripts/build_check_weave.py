"""체크 재킷(m-checkblazer-slacks-glen)의 글렌 체크 줄 그림을 만든다(2026-12-31 정오님: 아이비리그 재킷 사진처럼). 작은 체크(m-checkblazer-slacks)도 같이 쓴다.

결과: assets/dalha-looks/sources/winter3/m-checkblazer-slacks-glen-line.png (줄의 진하기 0~255). 그다음 build_winter1_looks.py m-checkblazer-slacks-glen 를 돌린다.
잔 하운드투스 칸과 가는 줄 칸이 번갈아 나오고, 몸판·소매·라펠·깃마다 천의 결 방향이 다르다.
"""
from pathlib import Path
import cv2
import numpy as np

SRC = Path(__file__).resolve().parents[1] / 'assets/dalha-looks/sources/winter3'
OUTER, REPEAT, SCALE = 1, 66, 3   # 겉옷 칸 번호 / 큰 칸 하나의 크기(px) / 매끈하게 그리려고 키우는 배수
# 천 조각: (결의 기울기, 테두리 좌표). 왼쪽만 적고 오른쪽은 가운데 줄(x=511)에서 뒤집는다
MIDDLE = 511
LEFT = {'sleeve': (-.2, [(0, 91), (296, 144), (308, 201), (321, 281), (333, 361), (338, 421), (334, 481), (322, 576), (312, 771), (0, 791)]),
        'lapel': (-16.6, [(444, 129), (409, 143), (378, 161), (401, 246), (426, 341), (451, 431), (459, 483), (472, 483), (472, 129)]),
        'collar': (32.1, [(511, 41), (456, 49), (416, 91), (389, 133), (416, 145), (444, 129), (449, 81), (511, 87)])}


def houndstooth(u, v, size):
    a, b = np.floor(u / size * 8).astype(int), np.floor(v / size * 8).astype(int)
    return np.where(((a + b) % 4) < 2, (a % 8) < 4, (b % 8) < 4).astype('float32')


def glen(u, v):
    p = REPEAT; cu, cv_ = (u % p) < p * .52, (v % p) < p * .52
    lu, lv = ((u % 5.5) < 2.4) * .75, ((v % 5.5) < 2.4) * .75
    z = np.where(cu & cv_, houndstooth(u, v, 11) * .95, np.where(cu, lu, np.where(cv_, lv, .13)))
    pane = lambda t: np.clip(1.6 - np.abs((t % p) - p * .76), 0, 1)
    return np.maximum(z, np.maximum(pane(u), pane(v)) * .62)


def main():
    outer = cv2.imread(str(SRC / 'm-checkblazer-slacks-glen-map.png'))[..., 2] == OUTER; h, w = outer.shape
    part = np.ones((h, w), 'int32'); tilt = {1: 0.}
    for deg, points in LEFT.values():
        for sign in (1, -1):
            n = len(tilt) + 1; tilt[n] = deg * sign
            cv2.fillPoly(part, [np.int32([(x if sign > 0 else 2 * MIDDLE - x, y) for x, y in points])], n)
    yy, xx = np.mgrid[:h * SCALE, :w * SCALE].astype('float32') / SCALE; out = np.zeros((h, w), 'float32')
    for n, deg in tilt.items():
        k = (part == n) & outer; ys, xs = np.where(k); t = np.radians(deg)
        cx, cy = (MIDDLE, 0) if n == 1 else (xs.mean(), ys.mean()); x, y = xx - cx, yy - cy
        z = glen(x * np.cos(t) + y * np.sin(t), y * np.cos(t) - x * np.sin(t)).reshape(h, SCALE, w, SCALE).mean((1, 3)); out[k] = z[k]
    cv2.imwrite(str(SRC / 'm-checkblazer-slacks-glen-line.png'), np.rint(cv2.GaussianBlur(out, (0, 0), .5) * 255 * outer).clip(0, 255).astype('uint8'))


if __name__ == '__main__': main()
