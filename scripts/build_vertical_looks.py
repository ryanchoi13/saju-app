"""코디 그림 세로 배치판 만들기 (2026-12-23, dalha-research outbox/2026-12-22-13 · 2026-12-23-11).

힉스필드로 새로 그린 원본(assets/dalha-looks/sources/vertical)을 앱 그림으로 바꾼다.
- 옷은 세로로 입힌 한 벌, 신발은 왼쪽 아래 대각선, 가방·캡은 오른쪽.
- 원본은 옷마다 색이 다르다: 겉옷 초록 · 상의 분홍 · 하의 파랑 · 맨 겉 보라 · 넥타이 청록 · 머플러/가방 노랑 · 캡 청록+보라 챙.
- 배경은 투명, 그림자는 옷과 따로 계산해 모든 그림에 똑같이 넣는다(카드 배경 위에 상자가 떠 보이지 않게).
칸 지도 값은 renderer.js 와 같다: n = n번 칸, 200+n = 청바지 박음질, 230+n = 운동화 밑창, 99/98 = 구두 안쪽.
실행: python scripts/build_vertical_looks.py [그림 id ...]
"""
from pathlib import Path
import json, sys
import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as nd

OUT = Path(__file__).resolve().parents[1] / 'assets/dalha-looks'
SRC = OUT / 'sources/vertical'
H, W = 768, 500                   # 결과 크기. 옷·신발·소품을 묶어 가운데에 놓는다(12/23 정오님: 세로로 길게)
GAP = 15                         # 옷과 신발·소품 사이(1024 기준). 모든 그림이 같다(12/23 정오님: 너무 떨어져 어색하다)
S = 1024
HUE = {'outer': (78, 165), 'top': (322, 368), 'bottom': (203, 246), 'over': (246, 300), 'tie': (165, 203),
       'scarf': (24, 78), 'bag': (10, 78), 'cap': (246, 300), 'cap_crown': (165, 203)}
B4 = ['outer', 'top', 'bottom', 'shoes']; O5 = B4 + ['over']; T6 = O5 + ['tie']
# 그림 id: (칸 순서, 신발, 청바지 여부)
LOOKS = {
 'f-shearling-denim': (B4, 'fsnk', 1), 'f-shortpuffer-denim': (B4, 'fsnk', 1), 'f-shortpuffer-cotton': (B4, 'fsnk', 0),
 'f-midpuffer-cotton': (B4, 'fsnk', 0), 'f-longpuffer-cotton': (B4, 'fsnk', 0), 'f-coat-cotton': (B4, 'fsnk', 0),
 'f-coat-slacks': (B4, 'floafer', 0), 'f-puffer-cardigan': (O5, 'fboot', 0), 'f-quilted-slacks': (B4, 'fboot', 0),
 'f-coat-dress': (['outer', 'top', 'shoes', 'bag'], 'fboot', 0),
 'f-suit-longcoat': (['outer', 'top', 'bottom', 'shoes', 'bag', 'over'], 'pump', 0),
 'f-suit-coat-pumps': (['outer', 'top', 'bottom', 'shoes', 'bag', 'over'], 'pump', 0),
 'f-suit-coat-loafer': (['outer', 'top', 'bottom', 'shoes', 'bag', 'over'], 'floafer', 0),
 'f-dress-jacket': (['outer', 'top', 'shoes', 'bag'], 'flat', 0),
 'm-shortpuffer-hood': (B4, 'msnk', 0), 'm-longpuffer-hood': (B4, 'msnk', 0),
 'm-puffer-cardigan-denim': (O5, 'msnk', 1), 'm-puffer-cardigan-cotton': (O5, 'msnk', 0), 'm-puffer-cardigan-slacks': (O5, 'loafer', 0),
 'm-shearling-denim': (B4, 'mboot', 1), 'm-quilted-denim': (B4, 'mboot', 1), 'm-quilted-denim-snk': (B4, 'msnk', 1),
 'm-coat-denim': (B4, 'msnk', 1), 'm-coat-turtleneck': (B4, 'msnk', 0), 'm-coat-halfzip': (B4, 'loafer', 0), 'm-coat-slacks': (B4, 'loafer', 0),
 'm-coat-blazer': (O5, 'loafer', 0), 'm-coat-vest': (B4, 'loafer', 0), 'm-suit-coat': (T6, 'derby', 0),
 'm-blouson-knit': (B4, 'msnk', 0), 'm-blouson-hood': (B4, 'msnk', 0), 'm-blazer-slacks': (B4, 'loafer', 0), 'm-blouson-shirt-slacks': (B4, 'loafer', 0),
 'f-blouson-knit': (B4, 'fsnk', 0), 'f-blouson-denim': (B4, 'fsnk', 1), 'f-blazer-slacks': (B4, 'floafer', 0), 'f-cardigan-skirt': (B4, 'flat', 0),
 'm-shortpuffer-wide': (B4, 'msnk', 0), 'm-coat-wideslacks': (B4, 'derby', 0), 'm-longcoat-slacks': (B4, 'derby', 0),
 'm-coat-muffler': (['scarf'] + B4, 'loafer', 0), 'f-coat-muffler': (['scarf'] + B4, 'floafer', 0),
 'm-shortpuffer-cap': (['cap', 'cap_crown'] + B4, 'msnk', 0), 'm-suit-coat-derby': (T6, 'derby', 0), 'm-suit-longpuffer': (T6, 'derby', 0),
}
T3 = ['top', 'bottom', 'shoes']; DR = ['top', 'shoes']
# 12/23 겨울 추가 · 봄가을 · 여름(정오님: 필요한 만큼 다 그리자)
LOOKS.update({
 'm-coat-tote': (B4 + ['bag'], 'loafer', 0), 'm-fleece-cotton': (B4, 'msnk', 0), 'f-fleece-denim': (B4, 'fsnk', 1),
 'f-blazer-scarf': (['scarf'] + B4, 'floafer', 0), 'f-coat-wideslacks': (B4, 'floafer', 0), 'f-coat-longskirt': (B4, 'longboot', 0),
 'm-trench-slacks': (B4, 'derby', 0), 'm-suit-trench': (T6, 'derby', 0), 'm-cardigan-denim': (B4, 'loafer', 1), 'm-cardigan-slacks': (B4, 'loafer', 0),
 'm-windbreaker-cotton': (B4, 'msnk', 0), 'm-shirtjacket-cotton': (B4, 'msnk', 0), 'm-denimjacket-cotton': (B4, 'msnk', 0),
 'm-shirtknit-cotton': (T3, 'loafer', 0), 'm-suit': (B4 + ['tie'], 'derby', 0), 'm-suit-open': (B4 + ['tie'], 'derby', 0),
 'm-blazer-chino': (B4, 'loafer', 0), 'm-sweatshirt-denim': (T3, 'msnk', 1),
 'f-trench-denim': (B4, 'fsnk', 1), 'f-trench-slacks': (B4, 'floafer', 0), 'f-blazer-denim': (B4, 'floafer', 1), 'f-tweed-slacks': (B4, 'floafer', 0),
 'f-cardigan-slacks': (B4, 'flat', 0), 'f-suit-knit': (B4 + ['bag'], 'pump', 0), 'f-suit-skirt': (B4 + ['bag'], 'pump', 0),
 'f-shirt-denim': (T3, 'flat', 1), 'f-denimjacket-dress': (['outer', 'top', 'shoes'], 'fsnk', 0), 'f-blouse-skirt': (T3, 'flat', 0),
 'f-sweatshirt-cotton': (T3, 'fsnk', 0), 'f-suit-trench': (B4 + ['bag', 'over'], 'pump', 0),
 'm-polo-cotton': (T3, 'loafer', 0), 'm-polo-shorts': (T3, 'msandal', 0), 'm-openshirt-shorts': (B4, 'msnk', 0), 'm-ssshirt-slacks': (T3, 'loafer', 0),
 'm-knitpolo-slacks': (T3, 'loafer', 0), 'm-tee-denim': (T3, 'msnk', 1), 'm-openshirt-cotton': (B4, 'loafer', 0),
 'f-tee-skirt': (T3, 'fsandal', 0), 'f-ssshirt-slacks': (T3, 'floafer', 0), 'f-ssknit-slacks': (T3, 'flat', 0), 'f-tee-denim': (T3, 'fsnk', 1),
 'f-ssdress': (DR, 'fsandal', 0), 'f-openshirt-shorts': (B4, 'fsandal', 0), 'f-ssblouse-skirt': (T3, 'flat', 0),
 'f-summerjacket-slacks': (B4 + ['bag'], 'pump', 0), 'f-ssblouse-cotton': (T3, 'flat', 0),
 'm-summersuit': (B4 + ['tie'], 'derby', 0), 'm-shirt-cotton': (T3, 'loafer', 0), 'f-cardigan-denim': (B4, 'fsnk', 1),
 'f-windbreaker-denim': (B4, 'fsnk', 1), 'f-formaldress': (['top', 'shoes', 'bag'], 'pump', 0),
})
# 12/24 정오님: 오피스 캐주얼이 정장과 비슷하지 않게(체크 재킷 · 청바지 · 가죽 스니커즈)
LOOKS.update({
 'm-checkblazer-slacks': (B4, 'loafer', 0), 'm-coat-checkblazer-cotton': (O5, 'loafer', 0), 'm-blazer-denim': (B4, 'loafer', 1),
 'm-blazer-cotton-lsnk': (B4, 'lsnk', 0), 'm-coat-denim-loafer': (B4, 'loafer', 1), 'm-coat-cotton-lsnk': (B4, 'lsnk', 0),
 'm-puffer-cardigan-lsnk': (O5, 'lsnk', 0),
})
SAME = {'m-quilted-denim-snk': 'm-quilted-denim', 'm-coat-denim-loafer': 'm-coat-denim', 'm-coat-cotton-lsnk': 'm-coat-turtleneck',
        'm-puffer-cardigan-lsnk': 'm-puffer-cardigan-cotton'}      # 신발만 다른 그림
FROM = {}     # {그림: (다른 그림, 줄)} — 이 줄(1024 기준) 아래 바지를 같은 자리의 다른 그림 것으로 바꿔야 할 때
# 청바지 두 종류(12/23 정오님: 반반씩). 바랜 것 = 캐주얼, 안 바랜 것 = 점잖게(젊은 층은 오피스 캐주얼에도)
FADED = {'m-tee-denim', 'm-sweatshirt-denim', 'f-tee-denim', 'f-windbreaker-denim', 'm-puffer-cardigan-denim', 'm-quilted-denim-snk',
         'f-shortpuffer-denim', 'f-blouson-denim', 'f-fleece-denim'}
CLEAN = {'m-cardigan-denim', 'f-blazer-denim', 'f-trench-denim', 'f-shirt-denim', 'f-cardigan-denim', 'm-coat-denim', 'm-coat-denim-loafer', 'm-blazer-denim', 'm-quilted-denim', 'm-shearling-denim', 'f-shearling-denim'}
LEG = {'m': .488, 'f': .50}      # 가랑이~밑단이 옷 전체 길이에서 차지하는 몫. 이보다 짧게 그려진 청바지 차림은 다리를 늘린다
SCALE = {'m-polo-shorts': .91, 'm-openshirt-shorts': .92, 'f-openshirt-shorts': .92, 'f-formaldress': .92}   # 짧은 차림도 긴 차림과 같은 몸 크기로(12/23 정오님)
BUTTON = 97                      # 트렌치 단추: 옷 색과 상관없이 짙은 갈색
LUM = np.array([.2126, .7152, .0722])


def read(name):
    return np.array(Image.open(SRC / f'{name}.webp').convert('RGB').resize((S, S), Image.Resampling.LANCZOS))


def silhouette(a, keep_light=None):
    """배경과 원본의 옅은 그림자를 걷어 낸 옷 모양. keep_light: 밝아도 옷인 곳(양털·흰 셔츠)"""
    f = a.astype(float); bg = np.median(f[:14].reshape(-1, 3), 0); lum = f @ LUM; rng = f.max(-1) - f.min(-1)
    light = (lum > 172) & (rng < 46); lab, _ = nd.label(light)
    edge = np.setdiff1d(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]]), [0]); out = np.isin(lab, edge)
    near = np.abs(f - bg).max(-1) <= 12; n = np.bincount(lab.ravel()); q = np.bincount(lab.ravel(), weights=near.ravel()) / np.maximum(n, 1)
    hole = (n > 60) & (q > .3); hole[0] = False; hole = hole[lab]
    hue, sat = hsv(a); lab2, _ = nd.label((lum > 150) & (hue > 24) & (hue < 74) & (sat < .3) & ~out); n2 = np.bincount(lab2.ravel()); gap = (n2 > 40)[lab2] & (lab2 > 0)   # 소매와 몸통 사이의 좁은 틈
    gap[:170] = False; hole |= gap
    if keep_light is not None: hole &= ~keep_light
    hole = nd.binary_dilation(hole, iterations=2) & (lum > 120) | hole
    A = ~(out | hole); lab, _ = nd.label(A); n = np.bincount(lab.ravel()); n[0] = 0
    return n[lab] > 400


def hsv(a):
    h = cv2.cvtColor(a.astype('float32') / 255, cv2.COLOR_RGB2HSV); return h[..., 0], h[..., 1]


def tone(lum, ids, n):
    """그 칸의 바탕 밝기보다 얼마나 어두운지 → 음영(최대 13%)과 선"""
    k = ids == n; base = np.percentile(lum[k], 62); t = np.clip((1 - lum / base - .035) / .62, 0, 1)
    return np.clip(t / .16, 0, 1), np.clip((t - .16) / .72, 0, 1), base


def longer(a, name, slots):
    """다리가 짧게 그려진 그림: 윗옷을 조금 줄이고 그만큼 다리만 길게 늘린다. 전체 높이는 그대로"""
    _, A, ids, _, _ = garments(name, slots, 0, raw=True); n = slots.index('bottom') + 1; b = ids == n; ys = np.where(A.any(1))[0]; t, e = ys[0], ys[-1]; c = e
    for y in range(e - 20, t, -1):
        x = np.where(b[y])[0]
        if len(x) and (~b[y, x[0]:x[-1]]).sum() <= 3: c = y; break
    up = [k + 1 for k, s in enumerate(slots) if s in ('outer', 'over', 'top')]; hem = np.where((np.isin(ids, up)).sum(1) > 60)[0][-1]
    f, g = (e - c) / (e - t), LEG[name[0]]
    if name[0] == 'f':   # 여자 청바지 차림은 허리를 가장 많이, 엉덩이와 다리는 조금만 날씬하게(12/23 정오님)
        H1 = e - t; w = np.interp(np.arange(S), [t + .10 * H1, c - .19 * H1, c - .08 * H1, c + .05 * H1, e], [1, .90, .935, .94, .955]);
        if 'puffer' in name or 'fleece' in name: w = np.interp(np.arange(S), [hem - 6, hem + 6, e], [1, .945, .955])   # 풍성한 겉옷은 줄이지 않고 바지만
        w = nd.gaussian_filter1d(w, 14, mode='nearest').astype('float32')[:, None]
        a = cv2.remap(a, S / 2 + (np.tile(np.arange(S, dtype='float32'), (S, 1)) - S / 2) / w, np.repeat(np.arange(S, dtype='float32')[:, None], S, 1), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    if f >= g: return a
    s = max(c, hem) + 12; u = (e - t) * (1 - g) / (c - t); s2 = t + (s - t) * u; v = (e - s2) / (e - s); w = 1 - (1 - u) * .55   # 가로는 덜 줄여 어깨가 좁아지지 않게
    yy = np.arange(S, dtype='float32'); src = np.where(yy < t, yy, np.where(yy < s2, t + (yy - t) / u, np.where(yy < e, s + (yy - s2) / v, yy))).astype('float32')
    mx = np.tile((S / 2 + (np.arange(S) - S / 2) / w).astype('float32'), (S, 1)); out = cv2.remap(a, mx, np.repeat(src[:, None], S, 1), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    prop = [k + 1 for k, q in enumerate(slots) if q in ('bag', 'cap', 'cap_crown')]
    if prop:   # 가방·캡은 늘리지 않는다: 늘어난 것을 지우고 원래 것을 제자리에 얹는다
        m = nd.binary_dilation(nd.binary_fill_holes(np.isin(ids, prop)), iterations=9)
        gone = cv2.remap(m.astype('float32'), mx, np.repeat(src[:, None], S, 1), cv2.INTER_LINEAR) > .01
        out[gone] = np.median(a[:14].reshape(-1, 3), 0); out[m] = a[m]
    return out


# 겉옷 밑단이 옷 전체 높이에서 오는 자리(12/23 정오님: 숏패딩은 예전 플리스 길이쯤, 플리스는 그보다 조금 더 길고 풍성하게)
HEM = {'m-shortpuffer-hood': .447, 'm-shortpuffer-cap': .447, 'm-shortpuffer-wide': .447, 'm-puffer-cardigan-cotton': .447, 'm-puffer-cardigan-slacks': .452, 'm-puffer-cardigan-denim': .447, 'm-puffer-cardigan-lsnk': .447,
       'm-fleece-cotton': .475, 'f-shortpuffer-denim': .455, 'f-fleece-denim': .492}

WIDE = {'m-fleece-cotton': 1.08, 'f-fleece-denim': 1.06}     # 플리스는 박시하게 품을 넓힌다


def drop_hem(a, name, slots):
    """겉옷만 아래로 늘려 밑단을 HEM 자리에 맞춘다. 안쪽 옷과 바지는 그대로"""
    _, A, ids, _, _ = garments(name, slots, 0, raw=True, a=a); n = slots.index('over' if 'over' in slots else 'outer') + 1; k = ids == n
    ys = np.where(np.isin(ids, [i + 1 for i, s in enumerate(slots) if s in ('over', 'outer', 'top', 'bottom')]).any(1))[0]; t, e = ys[0], ys[-1]
    xs = np.where(k.any(0))[0]; cx = (xs[0] + xs[-1]) // 2; hem = np.where(k[:, cx - 92:cx + 92].sum(1) > 16)[0][-1]; D = round(t + HEM[name] * (e - t) - hem)
    if D < 3: return a
    y0 = t + .22 * (e - t); f = (hem + D - y0) / (hem - y0); yy = np.arange(S, dtype='float32'); src = np.where(yy < y0, yy, y0 + (yy - y0) / f).astype('float32')
    z = np.interp(yy, [t, t + .12 * (e - t)], [1, WIDE.get(name, 1)])[:, None]; mx, my = (cx + (np.tile(yy, (S, 1)) - cx) / z).astype('float32'), np.repeat(src[:, None], S, 1); k = nd.binary_dilation(k, iterations=1)
    g = nd.binary_dilation(k, iterations=3); _, (iy, ix) = nd.distance_transform_edt(g, return_indices=True); base = a.copy(); low = g & (np.arange(S)[:, None] > y0); base[low] = a[iy, ix][low]   # 겉옷을 걷어 낸 바탕
    w = cv2.remap(a, mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE); m = cv2.GaussianBlur(cv2.remap(k.astype('float32'), mx, my, cv2.INTER_LINEAR), (0, 0), .6)[..., None]
    return np.clip(base * (1 - m) + w * m, 0, 255).astype('uint8')


def garments(name, slots, denim, raw=False, a=None):
    src = SAME.get(name, name)
    if a is None: a = read(src)
    if not raw and (denim or name[0] == 'm' and name not in SCALE): a = longer(a, name, slots)   # 남자는 면바지·슬랙스·정장까지(12/23 정오님)
    if not raw and name in HEM: a = drop_hem(a, name, slots)
    if src in FROM:
        o, y = FROM[src]; a = a.copy(); a[y:] = read(o)[y:]
    yy, xx = np.mgrid[0:S, 0:S]; keep = None
    if 'shearling' in name: keep = yy < (690 if name[0] == 'm' else 520)
    elif name in ('m-coat-vest', 'm-shirtknit-cotton'): keep = yy < 230
    A = silhouette(a, keep); hue, sat = hsv(a); lum = a.astype(float) @ LUM
    ids = np.zeros((S, S), 'uint8')
    lab, _ = nd.label(A); c = np.bincount(lab.ravel()); c[0] = 0; right = A & (lab != c.argmax()) & (xx > 512)   # 옷과 떨어진 덩어리 = 가방·캡
    if not {'bag', 'cap'} & set(slots): right[:] = False
    names = [s for s in slots if s != 'shoes']
    for s in names:
        lo, hi = HUE[s]; h = np.where(hue < lo - 1, hue + 360, hue) if hi > 360 else hue
        k = A & (h >= lo) & (h < hi) & (sat > .17) & (lum > 34)
        if s in ('bag', 'cap', 'cap_crown'): k &= right
        else: k &= ~right
        ids[k] = slots.index(s) + 1
    if 'bag' in slots: ids[A & right] = slots.index('bag') + 1       # 가방은 통째로 한 칸
    # 잡티: 한 칸 안에 끼어든 다른 칸의 작은 조각을 지운다
    for n in np.unique(ids[ids > 0]):
        lab, _ = nd.label(ids == n); c = np.bincount(lab.ravel()); c[0] = 9999; ids[(c[lab] < 420)] = 0   # 단추·라벨까지
    # 옷 안의 선·음영처럼 색이 없는 곳은 가까운 칸으로. 밝은 양털·흰 셔츠·목 라벨과 단추(어두운 갈색 원)는 그대로 둔다
    rng = a.max(-1).astype(int) - a.min(-1); z = A & (ids == 0); pale = z & (lum > 150)
    if keep is not None:   # 양털·흰 셔츠: 밝은 덩어리와 그 안의 결까지
        lab, _ = nd.label(nd.binary_closing(A & (lum > 120) & ((hue < 75) | (sat < .17)) & keep, iterations=2)); c = np.bincount(lab.ravel()); c[0] = 0
        body = nd.binary_fill_holes(c[lab] > 260) & A; body = nd.binary_opening(body, iterations=2)
        ids[body] = 0; pale |= body
        if 'shearling' in name: a[body] = np.clip(lum[body, None] / 246 * np.array([249, 243, 228.]), 0, 255)   # 양털은 아이보리
    z &= ~pale; known = ids > 0
    _, (iy, ix) = nd.distance_transform_edt(~known, return_indices=True); ids = np.where(z, ids[iy, ix], ids)
    # 선 픽셀이 두 칸에 번갈아 붙지 않게 경계를 고른다
    ns = [n for n in np.unique(ids) if n]; g = np.stack([cv2.GaussianBlur((ids == n).astype('float32'), (0, 0), 1.8) for n in ns])
    ids = np.where((ids > 0) & (lum < 120), np.array(ns)[g.argmax(0)], ids).astype('uint8')
    sh = np.zeros((S, S)); ln = np.zeros((S, S))
    for n in ns:
        p, q, base = tone(lum, ids, n); k = ids == n; sh[k] = p[k]; ln[k] = q[k]
        if denim and slots[n - 1] == 'bottom' and not raw:
            # 요즘 청바지(12/23 정오님): 박음질은 튀지 않는다. 바랜 것만 허벅지 가운데를 바탕색으로 두고 옆선 쪽을 서서히 짙게, 안 바랜 것은 고른 한 색
            w = k & (lum > np.percentile(lum[k], 12)); f = lambda q, s: cv2.GaussianBlur(q.astype('float32'), (0, 0), s)
            low = f(lum * w, 13) / np.maximum(f(w, 13), 1e-3); hi = np.percentile(low[k], 96); lo = np.percentile(low[k], 6)
            fade = np.clip((hi - low) / max(hi - lo, 1), 0, 1); loc = np.clip((1 - lum / np.maximum(low, 1) - .05) / .5, 0, 1)
            ln[k] = np.clip(.62 * (name in FADED) * fade[k] ** 1.15 + .75 * np.clip((loc[k] - .12) / .6, 0, 1), 0, 1); sh[k] = np.clip(loc[k] / .16, 0, 1)
    main = slots.index('over') + 1 if 'over' in slots else slots.index('outer') + 1 if 'outer' in slots else 0
    if 'trench' in name:
        sh[(ids == main) & (yy > 430)] *= .15   # 코트 밑단의 각진 그림자 띠를 없앤다(12/23 정오님)
        # 다리 사이로 조각처럼 보이는 코트 뒤판은 지운다
        lab, c0 = nd.label(ids == main); box = nd.find_objects(lab)
        for q in range(1, c0 + 1):
            y, x = box[q - 1]; k = lab == q
            if 400 < k.sum() < 9000 and x.stop - x.start < 90 and y.start > 380 and abs((x.start + x.stop) / 2 - S / 2) < 60:
                k = nd.binary_dilation(k, iterations=3) & (ids != slots.index('bottom') + 1) | k; A = A & ~k; ids[k] = 0
        # 단추: 겉옷 안의 작고 둥근 짙은 점
        md = np.median(lum[ids == main]); coat = ids == main
        for dark in (nd.binary_fill_holes(coat & (lum < .75 * md)), coat & (lum < .62 * md)):
            lab, c0 = nd.label(nd.binary_opening(dark, iterations=3)); box = nd.find_objects(lab)
            for q in range(1, c0 + 1):
                y, x = box[q - 1]; h, w = y.stop - y.start, x.stop - x.start; n = (lab == q).sum()
                if 40 < n < 480 and .62 < w / h < 1.6 and n / (w * h) > .62: k = nd.binary_dilation(lab == q, iterations=2); ids[k] = BUTTON; ln[k] = 0; sh[k] = 0
    if name == 'm-shirtknit-cotton':   # 흰 깃의 검은 선을 옅은 회색으로
        k = nd.binary_dilation(keep & A & (ids == 0), iterations=2) & keep & (ids == 0); g = 250 - (250 - np.minimum(lum, 250)) * .42; a = a.copy(); a[k] = np.clip(g[k, None] * np.array([1, .997, .985]), 0, 255)
    return a, A, ids, sh, ln


def shoes(kind, n):
    """신발 한 켤레: 겉 = 칸 색, 운동화 밑창 = 230+n, 구두 안쪽 = 99(옆)·98(바닥)"""
    a = read('shoe-' + kind); lum = a.astype(float) @ LUM; hue, sat = hsv(a); snk = kind in ('msnk', 'fsnk', 'lsnk'); boot = kind in ('mboot', 'fboot', 'longboot')
    f = a.astype(float); bg = np.median(f[:14].reshape(-1, 3), 0); lab, _ = nd.label((lum > 172) & (f.max(-1) - f.min(-1) < 46))
    edge = np.setdiff1d(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]]), [0]); A = ~np.isin(lab, edge)
    lab, _ = nd.label(A); c = np.bincount(lab.ravel()); c[0] = 0; A = c[lab] > 5000
    ids = np.zeros((S, S), 'uint8'); inside = A & (((hue > 40) & (hue < 66) & (sat > .45) & (lum > 105)) | ((hue > 24) & (sat < .56) & (lum > 128) & (sat > .2)))
    lab, _ = nd.label(nd.binary_opening(inside)); c = np.bincount(lab.ravel()); c[0] = 0; inside = c[lab] > 150
    if kind == 'pump': inside = nd.binary_closing(inside, np.ones((3, 3)), iterations=9) & A   # 안쪽 바닥과 가죽 사이의 짙은 테두리까지 안쪽으로
    ids[A] = n
    sole = A & (sat < .17) & (lum > 140) if snk else np.zeros_like(A)
    if snk: sole = nd.binary_closing(sole, iterations=2) & A; lab, _ = nd.label(sole); c = np.bincount(lab.ravel()); c[0] = 0; sole = c[lab] > 200
    sh = np.zeros((S, S)); ln = np.zeros((S, S)); up = A & ~inside & ~sole; t = np.zeros_like(ids); t[up] = 1
    p, q, _ = tone(lum, t, 1); sh[up] = p[up]; ln[up] = q[up]
    if inside.any():
        t = np.zeros_like(ids); t[inside] = 1
        if snk or boot: sh[inside] = 1; ln[inside] = .42          # 운동화·부츠 안쪽은 겉과 같은 색을 어둡게
        else:
            bright = inside & (hue > 47) & (sat > .62) & (lum > 185); bright = nd.binary_opening(bright, iterations=2)
            ids[inside] = 99; ids[bright] = 98; p, q, _ = tone(lum, t, 1); sh[inside] = 0; ln[inside] = np.clip(q[inside] - .25, 0, 1)
            ln[bright] = 0
    if snk:
        # 밑창 테두리 선도 밑창 칸에 넣는다(안 넣으면 신발 색 선으로 칠해진다)
        near = nd.distance_transform_edt(~sole); u = nd.binary_opening(up & (lum > 78), iterations=2); ink = up & (near < 9) & (near < nd.distance_transform_edt(~u))
        ids[sole | ink] = 230 + n; ln[sole] = np.clip((228 - lum[sole]) / 190, 0, 1); ln[ink] = np.clip((190 - lum[ink]) / 120, 0, 1); sh[sole | ink] = 0
        a = a.copy(); a[up] = np.repeat((232 - 150 * ln[up])[:, None], 3, 1); a[ink] = np.repeat(np.clip(lum[ink] * .8 + 55, 0, 255)[:, None], 3, 1); a[inside] = 200; a[sole] = np.clip(np.c_[lum[sole], lum[sole], lum[sole]] * np.array([1, .99, .965]), 0, 255)
    return a, A, ids, sh, ln


def place(dst, part, box, at, f):
    """part 의 box(1024)를 f배로 줄여 dst(1024 기준 층)의 at 자리에 놓는다"""
    x0, y0, x1, y1 = box; w, h = round((x1 - x0) * f), round((y1 - y0) * f); X, Y = at
    a, A, ids, sh, ln = [p[y0:y1, x0:x1] for p in part]; area = cv2.INTER_AREA
    k = cv2.resize(A.astype('float32'), (w, h), interpolation=area) > .5
    r = [cv2.resize(a, (w, h), interpolation=area), k, cv2.resize(ids, (w, h), interpolation=cv2.INTER_NEAREST),
         cv2.resize(sh, (w, h), interpolation=area), cv2.resize(ln, (w, h), interpolation=area)]
    # 줄이며 생긴 가장자리의 칸 없는 점 채우기
    z = k & (r[2] == 0)
    if z.any(): _, (iy, ix) = nd.distance_transform_edt(r[2] == 0, return_indices=True); r[2] = np.where(z, r[2][iy, ix], r[2])
    for d, s in zip(dst, r): d[Y:Y + h, X:X + w][k] = s[k]


PAD = 300
PROP = {'m-coat-tote': 190}   # 남성 토트백은 서류가 들어가는 크기로(바지 길이와 견준 실제 비율, 12/23 정오님)
def bbox(A): ys, xs = np.where(A); return xs.min() - 3, ys.min() - 3, xs.max() + 4, ys.max() + 4


def build(name):
    prop = None; slots, kind, denim = LOOKS[name]; part = garments(name, slots, denim); a, A, ids, sh, ln = part
    extra = [s for s in ('bag', 'cap_crown') if s in slots]
    if extra:   # 오른쪽 소품을 액자 안으로 당겨 놓는다
        n = [slots.index(s) + 1 for s in slots if s in ('bag', 'cap', 'cap_crown')]; k = np.isin(ids, n); lab, _ = nd.label(k); q = np.bincount(lab.ravel()); q[0] = 0; dot = k & (lab != q.argmax()); k &= ~dot; A = A & ~dot; ids = np.where(dot, 0, ids).astype('uint8')   # 떨어진 점은 버린다
        P = [a.copy(), k.copy(), np.where(k, ids, 0).astype('uint8'), sh.copy(), ln.copy()]; b = bbox(k)
        A = A & ~k; lab, _ = nd.label(A); q = np.bincount(lab.ravel()); q[0] = 0; A = q[lab] > 4000; part = [np.where(k[..., None], 249, a).astype('uint8'), A, np.where(k, 0, ids).astype('uint8'), np.where(k, 0, sh), np.where(k, 0, ln)]
        prop = (P, b, min(1, (PROP.get(name) or (165 if 'cap' in slots else 182)) / (b[2] - b[0])))
    n = slots.index('shoes') + 1; sp = shoes(kind, n); b = bbox(sp[1]); f = min(236 / (b[3] - b[1]), 214 / (b[2] - b[0]))
    if kind in ('fsnk', 'floafer', 'pump', 'flat', 'fboot', 'fsandal'): f *= .94
    if kind == 'longboot': f = min(300 / (b[3] - b[1]), 214 / (b[2] - b[0]))   # 무릎까지 오는 부츠라 더 크게
    w, hh = round((b[2] - b[0]) * f), round((b[3] - b[1]) * f)
    if name in SCALE:
        z = SCALE[name]; M = np.float32([[z, 0, S / 2 * (1 - z)], [0, z, 28 * (1 - z)]]); part = list(part)
        for q, (fl, bd) in enumerate([(cv2.INTER_AREA, 249), (0, 0), (0, 0), (1, 0), (1, 0)]):
            u = part[q]; part[q] = cv2.warpAffine(u.astype('uint8') if u.dtype == bool else u, M, (S, S), flags=fl or cv2.INTER_NEAREST, borderValue=(bd,) * 3 if u.ndim == 3 else bd).astype(u.dtype)
    low = np.where(part[1].any(1))[0].max()
    if low < 860:   # 반바지처럼 짧은 차림: 신발을 옷 가까이 올리고 전체를 가운데로 내린다
        base = low + 150; dy = max(0, (S - base) // 2 - 10)
        part = [np.concatenate([np.full_like(q[:1], 249 if k == 0 else 0).repeat(dy, 0), q[:S - dy]]) for k, q in enumerate(part)]; bottom = base + dy
    else: bottom = 1000
    wide = [np.pad(q, [(0, 0), (PAD, PAD)] + [(0, 0)] * (q.ndim - 2), constant_values=249 if k == 0 else 0) for k, q in enumerate(part)]
    body = nd.binary_dilation(wide[1], np.ones((3, 3)), iterations=GAP)
    fit = lambda q, b, f: cv2.resize(q[1][b[1]:b[3], b[0]:b[2]].astype('uint8'), (round((b[2] - b[0]) * f), round((b[3] - b[1]) * f)), interpolation=cv2.INTER_NEAREST) > 0
    # 신발: 바짓단·치맛단 왼쪽에서 간격이 GAP 이 될 때까지 붙인다
    m = fit(sp, b, f); hh, w = m.shape; Y = bottom - hh; X = np.where(wide[1][Y:bottom].any(0))[0].min() - w // 3
    while (body[Y:Y + hh, X:X + w] & m).any(): X -= 1
    place(wide, sp, b, (X, Y), f)
    if prop:   # 가방·캡: 무릎 높이 근처에서 옷에 가장 가깝게
        P, b, f = prop; m = fit(P, b, f); hh, w = m.shape; best = None
        for Y in range(540, bottom - hh - 40, 8):
            X = np.where(wide[1][Y:Y + hh].any(0))[0].max() + GAP + 2
            while not (body[Y:Y + hh, X - 1:X - 1 + w] & m).any(): X -= 1
            cost = X + abs(Y + hh / 2 - 700) * .25
            if best is None or cost < best[0]: best = (cost, X, Y)
        left = np.where(wide[1].any(0))[0].min(); over = max(0, best[1] + w - left - (round(W * S / H) - 18))   # 긴 코트처럼 자리가 모자라면 옷자락 위에 살짝 얹는다
        place(wide, P, b, (best[1] - over, best[2]), f)
    part = wide
    return finish(part), slots


def finish(part):
    a, A, ids, sh, ln = part; w0 = round(W * S / H); xs = np.where(A.any(0))[0]; assert xs.max() - xs.min() < w0 - 16, xs.max() - xs.min(); x0 = (xs.min() + xs.max() - w0) // 2; cut = lambda q: q[:, x0:x0 + w0]
    a, A, ids, sh, ln = map(cut, part); R = lambda q: cv2.resize(q.astype('float32'), (W, H), interpolation=cv2.INTER_AREA)
    cov = R(cv2.GaussianBlur(A.astype('float32'), (0, 0), .6)); rgb = R(a)
    m = cv2.resize(ids, (W, H), interpolation=cv2.INTER_NEAREST); z = (cov > .02) & (m == 0)
    # 가장자리(반투명)도 옷 칸으로 칠한다
    hard = cv2.resize(A.astype('uint8'), (W, H), interpolation=cv2.INTER_NEAREST) > 0; rim = z & ~hard
    _, (iy, ix) = nd.distance_transform_edt(~hard, return_indices=True); m = np.where(rim, m[iy, ix], m); rgb = np.where(rim[..., None], rgb[iy, ix], rgb)
    L, D = R(ln), R(sh); L = np.where(rim, L[iy, ix], L); D = np.where(rim, D[iy, ix], D)
    edge = nd.distance_transform_edt(hard) <= 2.3
    lay = np.dstack([m, np.rint(np.clip(L, 0, 1) * 255), np.rint(np.clip(D, 0, 1) * 127) + edge * 128]).astype('uint8'); lay[m == 0] = 0
    s = cv2.GaussianBlur(cv2.warpAffine(cov, np.float32([[1, 0, 4], [0, 1, 6]]), (W, H)), (0, 0), 4.5) * .20
    al = cov + s * (1 - cov); col = (rgb * cov[..., None] + np.array([92, 80, 52.]) * (s * (1 - cov))[..., None]) / np.maximum(al, 1e-4)[..., None]
    return np.dstack([np.clip(np.rint(col), 0, 255), np.rint(al * 255)]).astype('uint8'), lay


def main(only=()):
    path = OUT / 'looks.json'; old = [e['id'] for e in json.loads(path.read_text(encoding='utf-8'))]; reg = []
    old += [k for k in LOOKS if k not in old]
    for k in old:
        if not (SRC / f'{SAME.get(k, k)}.webp').exists(): continue
        slots = LOOKS[k][0]; reg.append(dict(id=k, source=f'vertical/{SAME.get(k, k)}+shoe-{LOOKS[k][1]}', slots=slots))
        if only and k not in only: continue
        (im, lay), _ = build(k)
        Image.fromarray(im, 'RGBA').save(OUT / f'{k}.webp', quality=92, method=6); Image.fromarray(lay).save(OUT / f'{k}-layers.png'); print(k, flush=True)
    path.write_text(json.dumps(reg, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


if __name__ == '__main__': main(sys.argv[1:])
