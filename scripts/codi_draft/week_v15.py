"""코디 시안 v1.5 생성기 (2026-12-14).
공식집 v1.5 FW 칸 + 2절 행운 색 놓는 법 + 10/15 겨울 겉옷 온도 경계를 그대로 코드로 옮겼다.
출력: week.json (사람 2 × 스타일 6 × 7일 × 온도대 3)
"""
import json, os, datetime, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
L = json.load(open(os.path.join(HERE, 'lucky.json')))

PAL = {"white": ("화이트", "#F5F4EF"), "ivory": ("아이보리", "#EAE3D2"), "gray": ("그레이", "#A3A6AA"), "charcoal": ("차콜", "#444951"),
 "black": ("블랙", "#22252B"), "navy": ("네이비", "#243B59"), "sky": ("하늘색", "#A7CEDF"), "denim": ("데님 블루", "#527C9B"),
 "cobalt": ("선명한 파랑", "#265AC6"), "teal": ("청록", "#367F7A"), "sage": ("세이지", "#A1B6A3"), "forest": ("딥 그린", "#355B48"),
 "olive": ("올리브", "#747B54"), "burgundy": ("버건디", "#7C3E4B"), "pink": ("연핑크", "#DDB6BC"), "coral": ("코랄", "#D98275"),
 "red": ("레드", "#BC3F43"), "beige": ("베이지", "#CBBCA0"), "camel": ("카멜", "#B38D5D"), "brown": ("브라운", "#705343"),
 "butter": ("연노랑", "#E5D594"), "yellow": ("옐로", "#EAC744"), "lavender": ("연보라", "#B6A5C7"), "purple": ("보라", "#70468A"),
 "light_gray": ("라이트 그레이", "#CDD0D3"), "pale_pink": ("연한 분홍", "#E8DADB"), "mid_gray": ("미디엄 그레이", "#6E7277"),
 "plum": ("딥 플럼", "#5B3D58"), "rust": ("러스트 브라운", "#8A4F35"), "terracotta": ("테라코타", "#A9593F"), "mustard": ("머스타드", "#B8902F"),
 "khaki": ("카키", "#B5AC7A"), "taupe": ("토프", "#8B7E71"), "cream": ("크림", "#EFE8DA"), "indigo": ("인디고", "#2F3E5C"),
 "mid_denim": ("중청", "#6E8FAD"), "dark_brown": ("다크 브라운", "#4A3529")}

# 2절 색 종류
BRIGHT_N = {"white", "ivory", "light_gray", "cream"}
DARK_N = {"black", "charcoal", "mid_gray", "gray"}
SUNK = {"navy", "brown", "olive", "khaki", "beige", "camel", "denim", "taupe"}
SOFT = {"sky", "sage", "butter", "pale_pink", "pink", "lavender"}
DEEP = {"burgundy", "plum", "forest", "rust", "terracotta", "mustard", "teal"}
VIVID = {"red", "cobalt", "yellow", "coral", "purple", "orange"}
def kind(c):
    for k, s in (("밝은 무채", BRIGHT_N), ("짙은 무채", DARK_N), ("가라앉은", SUNK), ("부드러운", SOFT), ("깊은", DEEP), ("선명한", VIVID)):
        if c in s: return k
    return "가라앉은"
CHROMA_KINDS = {"부드러운", "깊은", "선명한"}
MALE_BAN = {"red", "pink", "coral", "yellow", "purple", "lavender", "pale_pink"}  # 1절 8: 남성 35세+ 아우터·하의·신발 금지

LIGHT_OUTER = ("블루종", "트러커", "재킷", "MA-1", "셔츠 재킷", "플리스", "퀼팅", "경량 다운", "카디건 겉옷", "워크 재킷", "밀리터리", "블레이저", "기능 아우터")

def R(slot, item, opts, fixed=False, small=False):
    return dict(slot=slot, item=item, opts=opts if isinstance(opts, list) else [opts], fixed=fixed, small=small)

# ---------- 템플릿 (공식집 v1.5 FW 문장 그대로) ----------
# sit: 출근 / 주말 / 둘다. src: 공식집 절과 문장
M = {
 "미니멀": dict(sec="4-1", cold="coat", tpl=[
   dict(name="기본", sit="둘다", src="4-1 기본 ★★★", rows=[R("아우터", "짧은 블랙 블루종", ["black", "charcoal"]), R("이너", "티(목·밑단에 보이게)", ["white", "light_gray"]), R("상의", "니트", ["charcoal", "navy", "black"]), R("하의", "와이드 슬랙스", ["black", "charcoal"]), R("신발", "블랙 더비", "black", True)]),
   dict(name="코트", sit="출근", src="4-1 기본(코트) ★★★", rows=[R("아우터", "울 코트", ["charcoal", "black", "navy"]), R("이너", "티(목에 보이게)", ["white"]), R("상의", "니트", ["black", "charcoal"]), R("하의", "와이드 슬랙스", ["black", "charcoal"]), R("신발", "블랙 첼시 부츠", "black", True)]),
   dict(name="짙은 위 + 갈색 바지", sit="주말", src="4-1 변형 ★★", rows=[R("아우터", "트러커", ["black", "charcoal"]), R("이너", "티(목에 보이게)", ["white"]), R("상의", "니트", ["black", "charcoal"]), R("하의", "갈색 와이드 바지", "brown", True), R("신발", "블랙 로퍼", "black", True)]),
   dict(name="데님", sit="주말", src="4-1 기본(데님 바지) ★★★", rows=[R("아우터", "레더 블루종", ["black"]), R("이너", "티(목에 보이게)", ["light_gray", "white"]), R("상의", "니트", ["charcoal", "black"]), R("하의", "중청 와이드 데님", "mid_denim", True), R("신발", "블랙 더비", "black", True)]),
 ], lucky="목 이너 → 아우터 안 니트 → 머플러. 가라앉은 색이면 아우터. 바지·가방에는 넣지 않는다."),
 "댄디": dict(sec="4-2", cold="coat", tpl=[
   dict(name="기본", sit="둘다", src="4-2 기본 ★★★", rows=[R("아우터", "재킷", ["black", "charcoal", "navy"]), R("상의", "크루넥 니트", ["black", "charcoal", "gray"]), R("하의", "와이드 슬랙스", ["black", "charcoal"]), R("신발", "블랙 첼시 부츠", "black", True)]),
   dict(name="셋업", sit="출근", src="4-2 변형 셋업 ★★★", rows=[R("아우터", "셋업 재킷", ["charcoal", "gray"]), R("상의", "모크넥 니트", ["black", "ivory"]), R("하의", "셋업 와이드 슬랙스(재킷과 같은 색)", "=아우터"), R("신발", "블랙 구두", "black", True)]),
   dict(name="울 코트", sit="둘다", src="4-2 변형 울 코트 ★★ (v1.5)", rows=[R("아우터", "울 코트(롱)", ["black", "charcoal", "gray", "taupe"]), R("상의", "터틀넥 니트", ["black", "ivory", "charcoal"]), R("하의", "와이드 슬랙스", ["black", "charcoal"]), R("신발", "블랙 로퍼", "black", True)]),
   dict(name="갈색 블루종", sit="주말", src="4-2 변형 갈색 스웨이드 블루종 ★★★", rows=[R("아우터", "갈색 스웨이드 블루종", "brown", True), R("상의", "니트", ["ivory", "black", "charcoal"]), R("하의", "와이드 슬랙스", ["black", "charcoal"]), R("신발", "블랙 더비", "black", True)]),
 ], lucky="재킷 안 니트(작은 면적), 둘째 색은 머플러, 가라앉은 색이면 블루종. 바지는 짙은 무채색."),
 "클래식": dict(sec="4-3", cold="coat", tpl=[
   dict(name="기본(정장 바지)", sit="출근", src="4-3 기본 ★★★", rows=[R("아우터", "종아리 롱코트", ["charcoal", "navy", "camel"]), R("상의", "니트", ["gray", "navy"]), R("이너", "셔츠 칼라", ["white"]), R("하의", "정장 바지", ["gray", "navy", "black"]), R("신발", "검정 가죽 구두", "black", True)]),
   dict(name="기본(짧은 재킷)", sit="출근", src="4-3 기본 ★★★", rows=[R("아우터", "짧은 트래드 재킷", ["navy", "charcoal"]), R("상의", "니트", ["gray", "navy"]), R("이너", "터틀넥", ["white", "light_gray"]), R("하의", "정장 바지", ["gray", "charcoal"]), R("신발", "검정 가죽 구두", "black", True)]),
   dict(name="기본(아이보리 와이드)", sit="주말", src="4-3 기본 ★★★", rows=[R("아우터", "클래식 코트", ["navy", "charcoal", "camel"]), R("상의", "니트", ["navy", "gray"]), R("이너", "셔츠 칼라", ["white"]), R("하의", "아이보리 와이드", "ivory", True), R("신발", "검정 가죽 구두", "black", True)]),
   dict(name="기본(짙은 데님)", sit="주말", src="4-3 기본 ★★★", rows=[R("아우터", "짧은 트래드 재킷", ["navy", "charcoal"]), R("상의", "니트", ["gray", "navy"]), R("이너", "셔츠 칼라", ["white"]), R("하의", "짙은 데님", "indigo", True), R("신발", "검정 가죽 구두", "black", True)]),
 ], lucky="니트 한 장 또는 머플러. 깊은 색은 작게."),
 "캐주얼": dict(sec="4-4", cold="pad", tpl=[
   dict(name="기본(데님)", sit="둘다", src="4-4 기본 ★★★", rows=[R("아우터", "블루종", ["black", "navy", "charcoal", "olive"]), R("상의", "니트", ["gray", "charcoal", "navy"]), R("이너", "티(목에 보이게)", ["white", "light_gray"]), R("하의", "와이드 데님", "mid_denim", True), R("신발", "검정 가죽 더비", "black", True)]),
   dict(name="기본(치노)", sit="출근", src="4-4 기본 ★★★", rows=[R("아우터", "셔츠 재킷", ["navy", "charcoal", "olive"]), R("상의", "니트", ["gray", "navy"]), R("이너", "티(목에 보이게)", ["white"]), R("하의", "치노", ["beige", "charcoal"]), R("신발", "검정 가죽 로퍼", "black", True)]),
   dict(name="기본(코듀로이·모자)", sit="주말", src="4-4 기본 + 모자 ★★★", rows=[R("아우터", "짧은 패딩", ["black", "charcoal", "olive"]), R("상의", "후드", ["gray", "charcoal"]), R("하의", "코듀로이", ["charcoal", "brown"]), R("신발", "갈색 부츠", "brown", True), R("모자", "비니", ["black", "navy", "gray"], small=True)]),
   dict(name="부츠컷", sit="주말", src="4-4 바지 변형 부츠컷 ★★", rows=[R("아우터", "MA-1", ["black", "olive"]), R("상의", "스웨트", ["gray", "charcoal"]), R("이너", "티(밑단에 보이게)", ["white"]), R("하의", "부츠컷 데님(바닥)", "indigo", True), R("신발", "블랙 단색 운동화", ["black"]), R("모자", "볼캡", ["black", "navy"], small=True)]),
 ], lucky="강한 색은 니트·목 티(운동화 날은 운동화), 갈색·베이지는 신발·바지, 무채 바탕이면 모자. 가방 없음.", sneaker=True),
 "아메카지": dict(sec="4-5", cold="pad", tpl=[
   dict(name="기본", sit="둘다", src="4-5 기본 ★★★", rows=[R("아우터", "밀리터리 재킷", ["olive", "khaki", "navy"]), R("상의", "샴브레이 셔츠", "denim", True), R("하의", "인디고 스트레이트 데님", "indigo", True), R("신발", "갈색 가죽 부츠", "brown", True)]),
   dict(name="겨울 다운", sit="둘다", src="4-5 겨울 ★★ (12월 실착 확인 필요)", rows=[R("아우터", "짧은 다운", ["olive", "brown", "charcoal", "black"]), R("상의", "체크 셔츠", ["navy", "olive"]), R("하의", "와이드 카고", ["olive", "beige", "black"]), R("신발", "갈색 더비", "brown", True), R("모자", "비니", ["charcoal", "navy"], small=True)]),
   dict(name="워크 재킷", sit="주말", src="4-5 기본 + 후드 겹치기 ★★★", rows=[R("아우터", "워크 재킷", ["brown", "black", "olive"]), R("상의", "후드", ["gray", "charcoal"]), R("하의", "베이지 치노", "beige", True), R("신발", "갈색 부츠", "brown", True), R("모자", "볼캡", ["navy", "black"], small=True)]),
 ], lucky="녹색·카키·갈색·네이비면 겉옷, 빨강·버건디면 셔츠·니트 한 자리, 선명하면 비니·볼캡, 흰·베이지면 바지.", sneaker=True),
 "고프코어": dict(sec="4-6", cold="pad", tpl=[
   dict(name="출근·시티형", sit="출근", src="4-6 기본 ★★★", rows=[R("아우터", "기능 아우터(다운)", ["black", "charcoal", "navy"]), R("상의", "크루넥 니트", ["gray", "navy", "charcoal"]), R("하의", "코듀로이", ["charcoal", "black", "beige"]), R("신발", "방한 부츠", "black", True)]),
   dict(name="일상·테크형", sit="주말", src="4-6 변형 ★★", rows=[R("아우터", "패딩", ["black", "charcoal"]), R("상의", "플리스", ["gray", "black"]), R("하의", "나일론 카고", ["black", "charcoal"]), R("신발", "운동화", ["black", "gray"]), R("모자", "비니", ["black", "charcoal"], small=True)]),
 ], lucky="다운 안 크루넥 니트 → 패딩 베스트 → 비니·볼캡. 연한 색이면 경량 다운 자체.", sneaker=True),
}

F = {
 "미니멀": dict(sec="3-1", cold="coat", tpl=[
   dict(name="기본(슬랙스)", sit="출근", src="3-1 기본 ★★★", rows=[R("아우터", "큰 울 코트(종아리)", ["charcoal", "black", "camel"]), R("상의", "니트", ["black", "charcoal", "gray"]), R("이너", "셔츠 칼라(목)", ["white", "ivory"]), R("하의", "바닥 길이 와이드 슬랙스", ["black", "charcoal"]), R("신발", "블랙 앵클부츠", "black", True), R("가방", "갈색 가방", "brown", True)]),
   dict(name="기본(데님)", sit="주말", src="3-1 기본(연청 와이드 데님) ★★★", rows=[R("아우터", "큰 울 코트", ["charcoal", "camel", "black"]), R("상의", "니트", ["ivory", "gray", "black"]), R("하의", "연청 와이드 데님(바닥)", "mid_denim", True), R("신발", "갈색 스웨이드 앵클부츠", "brown", True), R("가방", "가방", ["black", "brown"])]),
   dict(name="기본(긴 스커트)", sit="출근", src="3-1 기본(긴 스커트) ★★★", rows=[R("아우터", "큰 울 코트", ["black", "charcoal"]), R("상의", "니트", ["gray", "charcoal"]), R("이너", "티(목·소매에 보이게)", ["white"]), R("하의", "긴 스커트", ["black", "charcoal"]), R("신발", "블랙 앵클부츠", "black", True), R("가방", "갈색 가방", "brown", True)]),
 ], lucky="목 이너 또는 니트 → 가방 → 가라앉은 색이면 코트. 신발·데님 넣지 않음."),
 "캐주얼": dict(sec="3-2", cold="pad", tpl=[
   dict(name="겨울 기본", sit="둘다", src="3-2 기본(겨울) ★★★", rows=[R("아우터", "짧은 패딩", ["black", "charcoal", "beige"]), R("상의", "스웨트", ["gray", "charcoal", "ivory"]), R("이너", "이너(목에 보이게)", ["white"]), R("하의", "와이드 데님", ["mid_denim", "black"]), R("신발", "양털 부츠", ["brown", "beige"]), R("가방", "가방", ["burgundy", "dark_brown", "black"])]),
   dict(name="짧은 아우터", sit="출근", src="3-2 기본(겨울, 짧은 아우터) ★★★", rows=[R("아우터", "짧은 울 재킷", ["black", "charcoal", "navy"]), R("상의", "니트", ["gray", "ivory"]), R("하의", "와이드 데님", "mid_denim", True), R("신발", "블랙 첼시 부츠", "black", True), R("가방", "가방", ["dark_brown", "black"])]),
   dict(name="짧은 하의 + 타이츠", sit="주말", src="3-2 변형(20대 여성 공통, 주말만) ★★★", rows=[R("아우터", "짧은 패딩", ["black", "charcoal"]), R("상의", "니트", ["gray", "ivory"]), R("하의", "미니스커트", ["black", "charcoal"]), R("다리", "타이츠", "black", True), R("신발", "블랙 롱부츠", "black", True), R("가방", "가방", ["dark_brown", "black"])]),
 ], lucky="깊은 색이면 상의 한 장 → 가방, 밝은 색이면 비니·볼캡·목 이너."),
 "페미닌": dict(sec="3-3", cold="coat", tpl=[
   dict(name="출근·겨울 기본", sit="출근", src="3-3 기본 + 출근·한겨울 뉴트럴 ★★★", rows=[R("아우터", "울 코트", ["camel", "charcoal", "beige"]), R("상의", "니트", ["ivory", "gray", "beige"]), R("이너", "블라우스 칼라", ["white", "ivory"]), R("하의", "미디 스커트", ["charcoal", "black", "brown"]), R("신발", "블랙 롱부츠", "black", True), R("가방", "가방", ["black", "dark_brown"])]),
   dict(name="카디건 + 미디", sit="주말", src="3-3 기본 ★★★", rows=[R("아우터", "울 코트", ["beige", "camel"]), R("상의", "카디건", ["ivory", "gray"]), R("하의", "미디 스커트", ["charcoal", "beige", "brown"]), R("신발", "로퍼", ["black", "dark_brown"]), R("머플러", "긴 스카프", ["ivory", "beige"], small=True)]),
   dict(name="와이드 바지", sit="출근", src="3-3 하의 넓히기 ★★", rows=[R("아우터", "울 코트", ["charcoal", "camel"]), R("상의", "니트", ["ivory", "gray"]), R("하의", "와이드 바지", ["black", "charcoal", "beige"]), R("신발", "블랙 로퍼", "black", True), R("가방", "가방", ["black", "dark_brown"])]),
 ], lucky="부드러운 색이면 니트·카디건, 선명하면 어깨에 두른 니트 한 장, 깊은 색이면 머플러 → 가방. 타이츠 없음."),
 "스트릿": dict(sec="3-4", cold="pad", tpl=[
   dict(name="기본", sit="둘다", src="3-4 기본 ★★★", rows=[R("아우터", "짧은 패딩", ["black", "charcoal", "beige"]), R("상의", "오버 스웨트", ["gray", "black"]), R("하의", "와이드 데님", ["black", "mid_denim"]), R("신발", "털 부츠", ["brown", "beige"]), R("가방", "가방", ["black"])]),
   dict(name="플리스·트라우저", sit="출근", src="3-4 기본 ★★★", rows=[R("아우터", "플리스", ["ivory", "gray", "charcoal"]), R("상의", "티", ["black", "gray"]), R("하의", "와이드 트라우저", ["black", "charcoal"]), R("신발", "블랙 로퍼", "black", True), R("가방", "가방", ["black"])]),
   dict(name="짧은 겉옷 + 미디", sit="주말", src="3-4 변형 ★★", rows=[R("아우터", "짧은 패딩", ["black", "charcoal"]), R("상의", "니트", ["gray", "ivory"]), R("하의", "미디 스커트", ["black", "charcoal"]), R("신발", "털 부츠", ["brown", "black"]), R("모자", "캡", ["black"], small=True)]),
 ], lucky="파스텔·탁한 색이면 짧은 겉옷 한 벌, 강한 색이면 캡·가방, 갈색이면 양털 부츠."),
 "클래식": dict(sec="3-5", cold="coat", tpl=[
   dict(name="기본(슬랙스)", sit="출근", src="3-5 기본 ★★★", rows=[R("아우터", "짧은 재킷", ["black", "charcoal", "navy"]), R("상의", "니트", ["gray", "charcoal", "navy"]), R("이너", "터틀넥", ["white", "light_gray"]), R("하의", "바닥 길이 와이드 슬랙스", ["black", "charcoal"]), R("신발", "블랙 페니 로퍼", "black", True), R("가방", "가죽 가방", ["black", "brown"])]),
   dict(name="기본(롱 스커트)", sit="출근", src="3-5 기본 ★★★", rows=[R("아우터", "짧은 재킷", ["charcoal", "navy"]), R("상의", "니트", ["gray", "ivory"]), R("이너", "V넥 안 이너", ["white"]), R("하의", "롱 스커트", ["black", "gray"]), R("신발", "블랙 앵클부츠", "black", True), R("가방", "가죽 가방", ["black", "brown"])]),
   dict(name="겨울 롱코트", sit="주말", src="3-5 겨울 변형 ★★", rows=[R("아우터", "종아리 롱코트", ["camel", "brown"]), R("상의", "니트", ["ivory", "gray", "charcoal"]), R("이너", "터틀넥", ["white"]), R("하의", "부츠컷 바지", ["black", "charcoal"]), R("신발", "블랙 앵클부츠", "black", True), R("가방", "가죽 가방", ["black", "brown"])]),
 ], lucky="깊은 색이면 니트·머플러 → 가방, 흰·회색이면 터틀넥, 밝고 따뜻한 색은 니트 한 벌. 하의·구두 없음."),
 "애슬레저": dict(sec="3-6", cold="pad", tpl=[
   dict(name="기본(일상)", sit="주말", src="3-6 기본 · 일상 하의 ★★★", rows=[R("아우터", "짧은 경량 다운", ["charcoal", "black", "beige"]), R("상의", "스웨트", ["gray", "ivory"]), R("하의", "와이드 트랙 팬츠", ["navy", "black", "gray"]), R("신발", "러닝화", ["black", "gray", "white"]), R("다리", "양말 보이게", ["white", "gray"], small=True)]),
   dict(name="비운동복 하의", sit="출근", src="3-6 변형 ★★★", rows=[R("아우터", "스포츠 다운", ["black", "charcoal", "beige"]), R("상의", "니트", ["gray", "ivory"]), R("하의", "와이드 데님", ["mid_denim", "black"]), R("신발", "러닝화", ["black", "gray"])]),
   dict(name="운동복 셋업", sit="주말", src="3-6 변형 셋업 ★★★", rows=[R("아우터", "짧은 경량 다운", ["black", "charcoal"]), R("상의", "셋업 스웨트", ["black", "navy", "gray"]), R("하의", "셋업 스웨트 팬츠(같은 색)", "=상의"), R("신발", "러닝화", ["black", "white"])]),
 ], lucky="파스텔이면 다운 한 장, 뉴트럴이면 광택 다운, 선명한 색은 운동화 한 켤레 또는 양말·스카프.", sneaker=True),
}

BANDS = [("ge5", "5℃ 이상"), ("0to5", "0~5℃"), ("lt0", "영하")]
WARM_OUTER = ("코트", "패딩", "다운", "무스탕")

def is_light(item):
    if any(w in item for w in ("코트", "무스탕")): return False
    if "패딩" in item and "경량" not in item: return False
    if item in ("짧은 다운", "기능 아우터(다운)", "스포츠 다운"): return False
    return True

def weather_outer(style_cfg, outer_row, band, sit, group):
    """10/15 결정: 영하 = 롱패딩·짧은 패딩·무스탕·두꺼운 코트 / 0~5 = 짧은 패딩·무스탕·두꺼운 코트 / 5↑ = 가벼운 겉옷도."""
    item = outer_row["item"]
    if band == "ge5":
        return None
    if not is_light(item):
        if band == "lt0" and style_cfg["cold"] == "pad" and sit == "주말" and "짧은" in item:
            return dict(item="롱패딩", opts=["black", "charcoal", "beige"] if group == "f" else ["black", "charcoal", "navy"], why="영하·주말: 롱패딩(10/15 온도 경계)")
        return None
    if style_cfg["cold"] == "coat":
        return dict(item="울 코트" if "코트" not in item else item, opts=["charcoal", "black", "navy", "camel"] if group == "f" else ["charcoal", "black", "navy"], why=f"{'영하' if band=='lt0' else '0~5℃'}: '{item}'은 가벼운 겉옷이라 두꺼운 코트로(10/15 온도 경계)")
    return dict(item="짧은 패딩" if band == "0to5" or sit == "출근" else "롱패딩", opts=["black", "charcoal", "navy"] if group == "m" else ["black", "charcoal", "beige"], why=f"{'영하' if band=='lt0' else '0~5℃'}: '{item}'은 가벼운 겉옷이라 패딩으로(10/15 온도 경계)")

def pick(opts, seed):
    return opts[int(hashlib.md5(seed.encode()).hexdigest(), 16) % len(opts)]

def place(group, style, cfg, tpl, colors, sit, band, seed):
    rows = [dict(r) for r in tpl["rows"]]
    notes = []
    # 날씨
    for r in rows:
        if r["slot"] == "아우터":
            w = weather_outer(cfg, r, band, sit, group)
            if w:
                notes.append(w["why"]); r.update(item=w["item"], opts=w["opts"], fixed=False)
    if band != "ge5" and not any(r["slot"] == "머플러" for r in rows) and (band == "lt0"):
        rows.append(R("머플러", "머플러", ["charcoal", "gray", "black"] if group == "m" else ["ivory", "gray", "black"], small=True)); notes.append("영하: 머플러 더함(소품)")
    by = {r["slot"]: r for r in rows}
    linked = {r["opts"][0][1:] for r in rows if r["opts"] and str(r["opts"][0]).startswith("=")}
    lucky = {}
    dropped = []
    chroma_used = 0
    sneaker_ok = cfg.get("sneaker", False)
    for c in colors:
        k = kind(c)
        if k == "밝은 무채":
            order = ["이너", "상의", "머플러", "하의"]
        elif k == "짙은 무채":
            order = ["아우터", "하의", "상의"]
        elif c == "denim":
            order = ["상의", "이너", "아우터"]
        elif k == "가라앉은":
            order = ["아우터", "상의"]
        elif k == "부드러운":
            order = ["상의", "이너"] + (["하의"] if style == "페미닌" else [])
        elif k == "깊은":
            order = ["상의", "머플러"] + (["가방"] if group == "f" else [])
        else:  # 선명한
            order = ["이너", "머플러", "모자"] + (["다리"] if group == "f" else []) + ["상의"] + (["신발"] if sneaker_ok else [])
        if k in CHROMA_KINDS:
            if chroma_used >= 1:
                if sit == "출근":
                    dropped.append((c, "출근일은 색 있는 행운 색 한 자리(2절)")); continue
                order = [s for s in order if s in ("머플러", "모자", "가방", "다리")] or ["머플러"]
                if group == "m": order = [s for s in order if s != "가방"]
        placed = False
        for s in order:
            r = by.get(s)
            if r is None:
                if s in ("머플러",) and k in CHROMA_KINDS | {"밝은 무채"}:
                    r = R("머플러", "머플러", [c], small=True); rows.append(r); by[s] = r; notes.append("둘째 색 자리로 머플러 더함(2절)")
                elif s == "모자" and style in ("캐주얼", "아메카지", "고프코어", "스트릿"):
                    r = R("모자", "비니", [c], small=True); rows.append(r); by[s] = r; notes.append("색 자리로 비니 더함(2절)")
                else:
                    continue
            if r["slot"] in lucky.values() or r.get("lucky"):
                continue
            if r["fixed"]:
                continue
            if r["slot"] == "하의" and group == "m":
                continue
            if r["slot"] == "신발" and not ("운동화" in r["item"] or "러닝화" in r["item"]):
                continue
            if r["slot"] == "아우터" and k == "밝은 무채":
                continue
            if group == "m" and c in MALE_BAN and r["slot"] in ("아우터", "하의", "신발"):
                continue
            if r["slot"] == "가방" and group == "m":
                continue
            if r["slot"] in linked and k in CHROMA_KINDS:
                continue  # 셋업 짝이 있는 자리는 색 있는 색을 받지 않는다(하의까지 색이 번짐)
            r["color"] = c; r["lucky"] = True; lucky[c] = r["slot"]; placed = True
            if k in CHROMA_KINDS: chroma_used += 1
            break
        if not placed and c not in [d[0] for d in dropped]:
            dropped.append((c, "이 착장에 넣을 자리가 없음"))
    # 나머지 바탕색
    for r in rows:
        if "color" in r: continue
        if r["opts"] and isinstance(r["opts"][0], str) and r["opts"][0].startswith("="):
            continue
        r["color"] = r["opts"][0] if r["fixed"] else pick(r["opts"], seed + r["slot"])
    for r in rows:
        if "color" not in r:
            ref = r["opts"][0][1:]
            r["color"] = by[ref]["color"]
        r.setdefault("lucky", False)
    order = ["아우터", "상의", "이너", "하의", "다리", "신발", "가방", "머플러", "모자"]
    rows.sort(key=lambda r: order.index(r["slot"]) if r["slot"] in order else 99)
    return dict(rows=[dict(slot=r["slot"], item=r["item"], color=r["color"], lucky=r["lucky"]) for r in rows],
                dropped=[dict(color=c, why=w) for c, w in dropped], notes=notes)

def build(group, days, cells):
    out = {}
    for style, cfg in cells.items():
        used = {}
        seq = []
        for i, d in enumerate(days):
            dt = datetime.date.fromisoformat(d["date"])
            sit = "출근" if dt.weekday() < 5 else "주말"
            cands = [t for t in cfg["tpl"] if t["sit"] in (sit, "둘다")]
            cands.sort(key=lambda t: used.get(t["name"], 0))
            t = cands[(i if sit == "출근" else i + 1) % len(cands)] if len(set(used.get(x["name"], 0) for x in cands)) == 1 else cands[0]
            used[t["name"]] = used.get(t["name"], 0) + 1
            colors = [d["a"]["id"], d["b"]["id"]]
            per = {}
            for b, _ in BANDS:
                per[b] = place(group, style, cfg, t, colors, sit, b, f"{group}{style}{d['date']}")
            seq.append(dict(date=d["date"], sit=sit, template=t["name"], src=t["src"], bands=per))
        out[style] = dict(sec=cfg["sec"], lucky=cfg["lucky"], days=seq)
    return out

res = {}
for g, cells, who in (("m", M, "정오님 · 1978-03-13 10:30생 남성"), ("f", F, "20대 여성 표본 · 1999-11-01생(태어난 시각 모름)")):
    days = L[g]
    res[g] = dict(who=who, days=[dict(date=d["date"], ganji=d["ganji"], a=d["a"]["id"], b=d["b"]["id"]) for d in days], styles=build(g, days, cells))
res["palette"] = {k: dict(name=v[0], hex=v[1]) for k, v in PAL.items()}
res["bands"] = [dict(id=b, label=l) for b, l in BANDS]
json.dump(res, open(os.path.join(HERE, "week.json"), "w"), ensure_ascii=False)

# 요약 숫자
import collections
cnt = collections.Counter()
for g in ("m", "f"):
    for st, v in res[g]["styles"].items():
        for d in v["days"]:
            for b, x in d["bands"].items():
                ch = sum(1 for r in x["rows"] if r["lucky"] and kind(r["color"]) in CHROMA_KINDS)
                cnt[(g, b, "chroma", min(ch, 2))] += 1
                cnt[(g, b, "dropped")] += len(x["dropped"])
                cnt[(g, b, "weather")] += any("온도" in n for n in x["notes"])
for k in sorted(cnt): print(k, cnt[k])
