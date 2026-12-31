"""새 코디 엔진(겨울): 2026-12-20 정오님 그림 검토 기준이 지켜지는지."""
import json
from datetime import date, timedelta
from pathlib import Path

import pytest

from fashion_v2 import look_engine as engine
from fashion_v2.daily_colors import ELEMENT_WEAR_TONES, all_daily_pairs
from fashion_v2.illustration_assets import png_size, webp_size
from fashion_v2.look_catalog import COAT, OUTFITS, TPOS
from fashion_v2.season_catalog import SEASON_OUTFITS
from fashion_v2.svg_recommendation import PALETTE

ASSETS = Path(__file__).resolve().parents[2] / "assets" / "dalha-looks"
REGISTRY = {e["id"]: e for e in json.loads((ASSETS / "looks.json").read_text(encoding="utf-8"))}
PAINTED_JEANS = {"m-shearling-denim", "m-puffer-cardigan-denim", "m-quilted-denim", "m-quilted-denim-snk", "m-sweatshirt-denim", "f-shearling-denim", "f-shortpuffer-denim",
                 "f-blouson-denim", "f-fleece-denim", "f-windbreaker-denim", "f-cardigan-denim", "f-shirt-denim"}
MONDAY = date(2026, 12, 21)
PEOPLE = [(g, a) for g in ("female", "male") for a in (25, 35, 45, 55)]


def _all(temps=(-3, 3, 7)):
    pairs = all_daily_pairs()
    for gender, age in PEOPLE:
        for tpo in TPOS:
            for n, (a, b) in enumerate(pairs):
                temp = temps[n % len(temps)]
                yield gender, age, tpo, a["id"], b["id"], temp, engine.build_look(
                    gender, age, tpo, a["id"], b["id"], MONDAY + timedelta(n % 45), "u", temp)


LOOKS = list(_all())


def test_every_daily_colour_has_a_wear_table():
    for tones in ELEMENT_WEAR_TONES.values():
        for key in tones:
            assert engine.WEAR[key]["group"] in {"base", "muted", "color"}


def test_every_outfit_has_a_drawing_with_the_same_slots():
    drawings = {o["drawing"] for o in OUTFITS + SEASON_OUTFITS}
    assert drawings | {o["drawing"] + engine.GLEN for o in OUTFITS + SEASON_OUTFITS if o.get("check")} == set(REGISTRY)
    for outfit in OUTFITS + SEASON_OUTFITS:
        assert set(REGISTRY[outfit["drawing"]]["slots"]) - {"cap_crown", "scarf_stripe", "check_line", "belt", "pocket", "print_a", "print_b", "print_c"} == {p["slot"] for p in outfit["parts"]}, outfit["id"]
        art, mask = ASSETS / f"{outfit['drawing']}.webp", ASSETS / f"{outfit['drawing']}-layers.png"
        assert webp_size(art) == png_size(mask) == ((1000, 1536) if REGISTRY[outfit["drawing"]].get("tone") else (500, 768))


def test_masks_only_use_known_codes():
    image = pytest.importorskip("PIL.Image")
    for entry in REGISTRY.values():
        codes = {c for _, c in image.open(ASSETS / f"{entry['id']}-layers.png").getchannel("R").getcolors()}
        slots = range(1, len(entry["slots"]) + 1)
        assert codes <= {0, 98, 97, 99} | {base + n for base in (0, 100, 200, 230) for n in slots}, entry["id"]
        # 캐주얼 청바지는 물빠짐과 박음질까지 그린 완성 그림이라 바지 칸을 칠하지 않는다(12/30 정오님)
        painted = {entry["slots"].index("bottom") + 1} if entry["id"] in PAINTED_JEANS else set()
        assert set(slots) - painted <= codes, entry["id"]


def test_casual_jeans_are_painted_in_one_colour():
    """물 빠진 청바지 그림은 색이 정해져 있으니, 화면에 적는 바지 색도 늘 한 가지(미디엄 블루)여야 한다."""
    outfits = [o for o in OUTFITS + SEASON_OUTFITS if o["drawing"] in PAINTED_JEANS]
    assert {o["drawing"] for o in outfits} == PAINTED_JEANS
    assert {p["kind"] for o in outfits for p in o["parts"] if p["slot"] == "bottom"} == {"denim_mid"}
    assert engine.BASES["denim_mid"] == ("denim",)


def test_always_returns_a_look_and_places_a_colour_for_casual_and_office():
    for gender, age, tpo, a, b, temp, look in LOOKS:
        assert look, (gender, age, tpo, a, b, temp)
        if tpo != "business_formal":
            assert len(look["omitted"]) < 2, (gender, age, tpo, a, b, temp)


def test_only_one_large_seat_has_a_chromatic_colour():
    for *_, a, b, _, look in LOOKS:
        keys = {"A": a, "B": b}
        big = {i["lucky"] for i in look["items"] if i["lucky"] and i["slot"] in {"over", "outer", "top", "bottom"}}
        assert sum(engine.WEAR[keys[r]]["group"] == "color" for r in big) <= 1


def test_outer_bottom_and_suit_never_take_a_chromatic_colour():
    for *_, a, b, _, look in LOOKS:
        keys = {"A": a, "B": b}
        for item in look["items"]:
            if item["lucky"] and (item["slot"] in {"over", "bottom"} or item["label"] in {"코트", "숏패딩", "롱패딩", "미들 패딩", "무스탕", "정장 재킷"}):
                assert engine.WEAR[keys[item["lucky"]]]["group"] != "color", item


def test_leather_shoes_are_black_or_a_brown_that_fits_and_male_ties_are_never_green():
    for gender, *_, a, b, _, look in LOOKS:
        keys = {"A": a, "B": b}
        for item in look["items"]:
            if item["slot"] == "shoes" and item["label"] not in {"운동화", "가죽 스니커즈"}:
                assert item["hex"] in {"#22252B", "#6B4630", "#5E3F2D"} and not item["lucky"]
            if item["slot"] == "tie" and item["lucky"]:
                assert keys[item["lucky"]] not in {"olive", "sage", "forest", "teal", "khaki"}


def test_brown_shoes_fit_the_clothes_and_follow_red_lucky_colours():
    """12/29 정오님: 갈색 구두는 서너 번에 한 번, 붉은 계열이 행운 색이면 웬만하면 갈색. 검정 바지에는 검정."""
    brown, red, plain = {"브라운", "다크 브라운"}, [], []
    for *_, a, b, _, look in LOOKS:
        item = {i["slot"]: i for i in look["items"]}
        if item["shoes"]["label"] in {"운동화", "가죽 스니커즈"}:
            continue
        is_brown = item["shoes"]["color"] in brown
        lower = item.get("bottom", {}).get("color")
        if lower == "블랙":
            assert not is_brown, look["items"]
        elif engine.RED_FAMILY & {a, b}:
            red.append(is_brown)
        plain.append(is_brown)
        if "bag" in item and not item["bag"]["lucky"]:   # 가방은 구두와 같은 색
            assert item["bag"]["hex"] == item["shoes"]["hex"], look["items"]
    assert sum(red) / len(red) > .8
    assert .2 < sum(plain) / len(plain) < .45, sum(plain) / len(plain)


def test_sneakers_are_not_all_white():
    colors = [i["color"] for *_, look in LOOKS for i in look["items"] if i["label"] == "운동화"]
    share = {c: colors.count(c) / len(colors) for c in ("화이트", "블랙", "그레이")}
    assert share["화이트"] < .5 and share["블랙"] > .2 and share["그레이"] > .1


def test_suits_are_not_all_one_colour():
    suits = [i["color"] for *_, look in LOOKS for i in look["items"] if i["label"] == "정장 바지"]
    assert all(suits.count(c) / len(suits) > .15 for c in ("네이비", "차콜", "그레이"))


def test_fifties_men_casual_follows_the_review():
    looks = [look for g, age, tpo, *_, look in LOOKS if (g, age, tpo) == ("male", 55, "casual")]
    labels = {i["label"] for look in looks for i in look["items"]}
    assert {"청바지", "면바지", "운동화"} <= labels
    assert not any("코트" in {i["label"] for i in l["items"]} and "면바지" in {i["label"] for i in l["items"]} for l in looks)


def test_ages_get_different_clothes():
    def ids(gender, age, tpo):
        return {look["id"] for g, a, t, *_, look in LOOKS if (g, a, t) == (gender, age, tpo)}
    for gender in ("female", "male"):
        assert not ids(gender, 25, "casual") <= ids(gender, 55, "casual")
        assert ids(gender, 55, "casual") - ids(gender, 25, "casual")


def test_temperature_policy():
    temps = {o["id"]: o["temp"] for o in OUTFITS}
    for *_, temp, look in LOOKS:
        low, high = temps[look["id"]]
        assert (low is None or temp >= low) and temp < high


def test_formal_always_has_a_coat_below_15():
    """12/30 정오님: 더 추운 날에 외투가 빠지고 더 따뜻한 날에 외투가 나오면 이상하다."""
    for outfit in OUTFITS + SEASON_OUTFITS:
        slots = {part["slot"] for part in outfit["parts"]}
        if "business_formal" not in outfit["uses"]:
            continue
        low = outfit["temp"][0]
        assert "over" in slots or (low is not None and low >= 15), outfit["id"]
    for outfit in OUTFITS + SEASON_OUTFITS:   # 트렌치·코트는 어느 차림이든 15도부터 나오지 않는다
        if any(part["label"] in ("트렌치코트", "싱글 코트", "코트") for part in outfit["parts"]):
            assert outfit["temp"][1] <= 15, outfit["id"]


def test_single_coat_suit_by_age():
    """12/30 정오님: 싱글 코트 정장은 50세 미만이 단추 3개(슬림), 50세부터 단추 4개(박시)."""
    for degree in (10, 13):
        for age in (25, 35, 49, 50, 55, 63):
            ids = {o["id"] for o in engine.outfits_for("male", "business_formal", age, degree)}
            assert ("m-suit-maccoat" in ids, "m-suit-maccoat-box" in ids) == (age < 50, age >= 50), age


def test_same_day_is_stable_and_next_day_changes():
    for gender, age in PEOPLE:
        for tpo in TPOS:
            args = (gender, age, tpo, "olive", "navy")
            today = engine.build_look(*args, MONDAY, "u", 3)
            assert today == engine.build_look(*args, MONDAY, "u", 3)
            assert today["id"] != engine.build_look(*args, MONDAY + timedelta(1), "u", 3)["id"]


def _build(day, weather=None, a="olive", b="navy"):
    return engine.build_codi_looks("female", 30, PALETTE[a], PALETTE[b], day, "u", weather)


def test_weekday_offers_three_and_days_off_only_casual():
    weekday = _build(MONDAY, {"daytime_apparent_high": 3})
    assert weekday["options"] == list(TPOS) and weekday["default"] == "business_casual"
    for day in (date(2026, 12, 25), date(2026, 12, 26), date(2027, 2, 9), date(2027, 3, 1)):
        off = _build(day, {"daytime_apparent_high": 3})
        assert off["options"] == ["casual"] == list(off["looks"]) and off["day_kind"] == "day_off"


def test_spring_looks_from_12_to_23():
    """12/30 정오님: 봄·가을 새 그림을 켰다. 모든 성별·나이·온도·행운 색에서 그 온도에 맞는 옷이 나온다."""
    temps = {o["id"]: o["temp"] for o in SEASON_OUTFITS}
    pairs = all_daily_pairs()
    n = 0
    for gender, age in PEOPLE:
        for degree in range(12, 23):
            for a, b in pairs[n % 5::5]:
                n += 1
                got = engine.build_codi_looks(gender, age, a, b, MONDAY, "u", {"daytime_apparent_high": degree, "rainy": bool(n % 2)})
                assert set(got["looks"]) == set(TPOS)
                for look in got["looks"].values():
                    low, high = temps[look["id"]]
                    assert low <= degree and (high is None or degree < high), (look["id"], degree)
                    assert REGISTRY[look["drawing"]].get("tone") == "ratio", look["drawing"]


def test_not_used_in_summer_weather():
    assert _build(MONDAY, {"daytime_apparent_high": 14}) is not None
    assert _build(MONDAY, {"daytime_apparent_high": 23}) is None
    assert _build(date(2027, 5, 10)) is None
    assert _build(MONDAY) is not None


def test_open_to_everyone_signed_in(monkeypatch):
    """12/29 정오님: 전체 공개. off 만 끄는 스위치로 남긴다."""
    monkeypatch.delenv("DALHA_CODI_LOOKS", raising=False)
    assert engine.enabled("me") and not engine.enabled(None)
    monkeypatch.setenv("DALHA_CODI_LOOKS", "allowlist")
    monkeypatch.setenv("DALHA_CODI_LOOKS_ACCOUNTS", "me")
    assert engine.enabled("other")
    monkeypatch.setenv("DALHA_CODI_LOOKS", "off")
    assert not engine.enabled("me")


def test_api_payload_only_changes_when_enabled(monkeypatch):
    import main
    args = ("표본", "female", 1991, 9, 3, "양력", 5)
    monkeypatch.setenv("DALHA_CODI_LOOKS", "off")
    plain = main.get_saju_pillars_and_analysis(*args, menu_account_id="me")["daily_fortune"]
    assert "codi_looks" not in plain
    called = {}
    monkeypatch.setenv("DALHA_CODI_LOOKS", "all")
    monkeypatch.setattr(engine, "build_codi_looks", lambda *a, **k: called.setdefault("looks", {"version": "x"}))
    on = main.get_saju_pillars_and_analysis(*args, menu_account_id="me")["daily_fortune"]
    assert on["codi_looks"] == {"version": "x"} and on["fashion_v2"] == plain["fashion_v2"]


def test_scarf_and_cap_seats_follow_color_loudness():
    """12/21: 무난한 색은 큰 옷 먼저, 머플러·캡은 둘째 자리. 튀는 색(레드·코랄·핑크)은 머플러·캡 먼저(10/11 결정)."""
    from fashion_v2.look_catalog import _look, COAT
    from fashion_v2.look_engine import compose
    muffler = _look("t-muffler", COAT, "male", {"casual": (40, 50)},
                    [("outer", "코트", "coat"), ("top", "니트", "knit"), ("scarf", "머플러", "scarf"),
                     ("bottom", "슬랙스", "slacks"), ("shoes", "더비 구두", "leather")])
    for age in (30, 55):
        _, _, _, roles = compose(muffler, "burgundy", "navy", "male", age, 7)
        assert roles.get("top") == "A" and roles.get("scarf") is None, age
        _, _, _, roles = compose(muffler, "red", "navy", "male", age, 7)
        assert roles.get("scarf") == "A", age
    cap = _look("t-cap", COAT, "male", {"casual": (20,)},
                [("outer", "숏패딩", "puffer"), ("top", "후드티", "hood"), ("cap", "캡", "cap"),
                 ("bottom", "면바지", "cotton"), ("shoes", "운동화", "sneaker")])
    _, _, _, roles = compose(cap, "sage", "navy", "male", 25, 7)
    assert roles.get("top") == "A" and roles.get("cap") != "A"
    _, _, _, roles = compose(cap, "coral", "navy", "male", 25, 7)
    assert roles.get("cap") == "A"


def test_no_boots_for_men_50_casual():
    """12/20 정오님 기준 8: 50대 남성 캐주얼에는 부츠를 쓰지 않는다."""
    from fashion_v2.look_catalog import outfits_for
    for outfit in outfits_for("male", "casual", 55):
        assert not any("부츠" in p["label"] for p in outfit["parts"]), outfit["id"]


def test_two_tone_cap_crown():
    """색 있는 캡은 앞판 크림 + 챙 색, 무채색 캡은 한 색(12/22)."""
    plain = {engine.wear_color(k, "cap", "male", 24)[1] for k in engine.BASES["cap"]}
    seen = set()
    for key in ("coral", "red", "sage", "navy", "black"):
        for seed in range(60):
            look = engine.build_look("male", 24, "casual", key, "charcoal", date(2026, 12, 22), f"u{seed}", apparent_c=3)
            if not look or look["drawing"] != "m-shortpuffer-cap":
                continue
            cap, crown = look["colors"]["cap"], look["colors"]["cap_crown"]
            if cap in plain:
                assert crown == cap
            else:
                assert crown == engine.CAP_CROWN
            seen.add(crown == cap)
    assert seen == {True, False}


def _office_men(age, temps=(3, 7, 10)):
    for n, (a, b) in enumerate(all_daily_pairs()):
        for temp in temps:
            yield engine.build_look("male", age, "business_casual", a["id"], b["id"], MONDAY + timedelta(n % 45), f"u{n % 5}", temp)


def test_office_jacket_never_looks_like_a_suit():
    """12/24 정오님: 오피스 캐주얼이 정장과 비슷하지 않게. 재킷과 바지는 늘 다른 색, 넥타이와 정장은 정장에만."""
    for gender, age, tpo, *_, look in LOOKS:
        items = {i["slot"]: i for i in look["items"]}
        if tpo != "business_formal":
            assert "tie" not in items and not any(i["label"].startswith("정장") for i in look["items"]), look["id"]
        if items.get("outer", {}).get("label") in {"블레이저", "체크 재킷"} and "bottom" in items:
            limit = 25 if items["bottom"]["label"] == "청바지" else 45
            assert engine._far(items["outer"]["hex"], items["bottom"]["hex"]) >= limit, (look["id"], items)


def test_office_casual_for_men_by_age():
    """12/24 정오님: 청바지·블루종은 30대까지, 40대부터는 재킷. 로퍼 위주에 가죽 스니커즈는 가끔."""
    for age in (25, 35, 45, 55):
        looks = list(_office_men(age))
        labels = {i["label"] for l in looks for i in l["items"]}
        assert ({"청바지", "블루종"} <= labels) if age < 40 else not ({"청바지", "블루종"} & labels), age
        assert "로퍼" in labels and (age < 30 or "체크 재킷" in labels)
        share = sum(any(i["label"] == "가죽 스니커즈" for i in l["items"]) for l in looks) / len(looks)
        assert .08 < share < .35, (age, share)


def _men(age, tpo, a, b, temps=(3, 6, 10), days=28):
    for u in range(4):
        for n in range(days):
            for temp in temps:
                yield engine.build_look("male", age, tpo, a, b, date(2027, 1, 4) + timedelta(n), f"u{u}", temp)


def test_beige_goes_to_chinos_before_the_coat_for_men():
    """12/29 정오님: 베이지가 행운 색이면 면바지에 먼저, 겉옷은 짙은 색. 베이지 코트도 가끔은 나온다."""
    for age in (25, 48):
        looks = list(_men(age, "business_casual", "burgundy", "beige"))
        def beige(slots):
            return sum(any(i["lucky"] == "B" and i["slot"] in slots for i in l["items"]) for l in looks) / len(looks)
        assert .55 < beige({"bottom"}) < .9 and 0 < beige({"outer", "over"}) < .3, age
        for look in looks:
            items = {i["slot"]: i for i in look["items"]}
            assert not (items["bottom"]["color"] == "베이지" and "베이지" in (items.get("over") or items["outer"])["color"]), look
            if items["bottom"]["lucky"] == "B":
                assert items["bottom"]["label"] == "면바지"
                assert engine._lum((items.get("over") or items["outer"])["hex"]) < 110, look


def test_men_trousers_differ_by_tpo():
    """12/29 정오님: 캐주얼은 청바지·면바지, 오피스 캐주얼은 면바지·슬랙스, 정장은 정장 바지."""
    for age in (25, 35, 48, 55):
        def pants(tpo):
            return {i["label"] for l in _men(age, tpo, "burgundy", "beige", days=10) for i in l["items"] if i["slot"] == "bottom"}
        assert not any("슬랙스" in p for p in pants("casual"))
        assert {"면바지", "슬랙스"} <= pants("business_casual")
        assert pants("business_formal") == {"정장 바지"}


def test_casual_chinos_for_every_male_age():
    """12/29 정오님: 캐주얼 면바지는 나이와 추위에 상관없이 나온다. 코트+면바지는 40대까지."""
    for age in (25, 35, 48, 55):
        pairs = set()
        for temp in (-3, 3, 6, 8, 10):
            looks = [{i["slot"]: i for i in l["items"]} for l in _men(age, "casual", "burgundy", "beige", temps=(temp,), days=14)]
            assert any(i["bottom"]["label"] == "면바지" and i["bottom"]["color"] == "베이지" for i in looks), (age, temp)
            pairs |= {((i.get("over") or i["outer"])["label"], i["bottom"]["label"]) for i in looks}
        assert (("코트", "면바지") in pairs) == (age < 50), age


def _suits(a, b, temp, age=48, days=28, users=4):
    return [engine.build_look("male", age, "business_formal", a, b, date(2027, 1, 4) + timedelta(n), f"u{u}", temp)
            for u in range(users) for n in range(days)]


SCARVES = set(engine.SCARF_OF.values())


def test_suit_coat_always_has_a_muffler_when_cold():
    """12/29 정오님: 추우면 늘 머플러. 체감 5도 미만, 롱패딩은 깃이 목을 덮어 뺀다."""
    for a, b in (("burgundy", "beige"), ("navy", "gray"), ("teal", "sage"), ("pink", "sky")):
        assert all(l["id"] in SCARVES for l in _suits(a, b, 4))
        assert all(l["id"] in SCARVES | {"m-suit-longpuffer"} for l in _suits(a, b, -3))
        assert not any(l["id"] in SCARVES for l in _suits(a, b, 10))
    assert not any(l["id"] in SCARVES for l in _suits("navy", "burgundy", 7))


def test_muffler_colour_is_lucky_when_it_suits_else_plain():
    plain = {engine.wear_color(k, "scarf", "male", 48)[0] for k in engine.SCARF_NEUTRAL}
    for look in _suits("navy", "burgundy", 3):
        items = {i["slot"]: i for i in look["items"]}
        assert not items["scarf"]["lucky"] and items["scarf"]["color"] in plain - {"와인"}
    for look in _suits("teal", "sage", 3) + _suits("teal", "sage", 7):
        items = {i["slot"]: i for i in look["items"]}
        assert items["scarf"]["lucky"] == "A" and items["scarf_stripe"]["lucky"] == "B" and not look["omitted"]
        assert items["tie"]["color"] in {"네이비", "차콜"}
    for look in _suits("burgundy", "lavender", 3):   # 튀는 색은 비슷한 차분한 색으로: 연보라 → 딥 플럼
        items = {i["slot"]: i for i in look["items"]}
        assert items["scarf"]["lucky"] == "B" and items["scarf"]["color"] == "딥 플럼" and not look["omitted"]
    element = {tone: e for e, tones in ELEMENT_WEAR_TONES.items() for tone in tones}
    assert all(v not in engine.SCARF_CALM and element[k] == element[v] for k, v in engine.SCARF_CALM.items())   # 오행은 그대로
    for look in _suits("burgundy", "beige", 3):   # 베이지 코트에 카멜 머플러는 묻힌다
        items = {i["slot"]: i for i in look["items"]}
        assert not (items["over"]["color"] == "샌드 베이지" and items["scarf"]["color"] == "카멜")
    for look in _suits("navy", "gray", 3):
        assert set(REGISTRY[look["drawing"]]["slots"]) <= set(look["colors"])
        assert engine._far(look["colors"]["scarf"], look["colors"]["over"]) >= 30


def _day(gender, age, temp, n, u):
    pairs = all_daily_pairs()
    a, b = pairs[(n * 37 + u * 13) % len(pairs)]
    looks = engine.build_codi_looks(gender, age, a, b, date(2027, 1, 11) + timedelta(n), f"u{u}", {"daytime_apparent_high": temp})["looks"]
    by_id = {o["id"]: o for o in OUTFITS}
    return {t: by_id[l["id"]] for t, l in looks.items()}


def test_casual_and_office_casual_never_look_the_same():
    """12/29 정오님: 같은 날 캐주얼과 오피스 캐주얼이 똑같이 나오지 않게."""
    for gender, age in PEOPLE + [("male", 48)]:
        for temp in (-3, 3, 6, 10):
            for n in (0, 1, 2, 3, 4, 7, 8, 9, 10, 11):
                for u in range(2):
                    day = _day(gender, age, temp, n, u)
                    a, b = day["casual"], day["business_casual"]
                    assert a["drawing"] != b["drawing"]
                    assert (engine._outermost(a), engine._bottom(a)) != (engine._outermost(b), engine._bottom(b)), (gender, age, temp, a["id"], b["id"])


def test_men_wear_padding_in_casual_when_cold():
    """12/29 정오님: 추운 날 캐주얼은 패딩."""
    for age in (25, 35, 48):
        kinds = [engine._outermost(_day("male", age, 3, n, u)["casual"]) for n in range(5) for u in range(4)]
        assert set(kinds) <= {"puffer", "shearling"} and kinds.count("puffer") > len(kinds) / 2
        mild = [engine._outermost(_day("male", age, 6, n, u)["casual"]) for n in range(5) for u in range(4)]
        assert mild.count("coat") <= len(mild) / 2 and "puffer" in mild


def test_fleece_is_never_dark():
    """12/30 정오님: 플리스는 털 느낌이 보이게 밝은 색으로"""
    assert not {"black", "charcoal", "navy"} & {k for k, v in engine.WEAR.items() if v.get("fleece")}
    for outfit in OUTFITS:
        assert all(p["kind"] == "fleece" for p in outfit["parts"] if p["label"] == "플리스")


def test_fleece_pocket_is_darker_than_the_fleece_and_belt_follows_the_trousers():
    """12/30 정오님: 플리스 주머니는 몸판보다 진한 천, 면바지 벨트는 바지 밝기에 맞춘다"""
    lum = engine._lum
    for key, wear in engine.WEAR.items():
        if wear.get("fleece"):
            assert lum(engine.FLEECE_POCKET.get(key, engine.POCKET_GRAY)) < lum(wear["fleece"][1])
    seen = 0
    for n in range(80):
        look = engine.build_look("male", 45, "casual", *(("camel", "white"), ("ivory", "sky"))[n % 2], date(2027, 1, 4) + timedelta(n % 14), f"u{n}", 9)
        trims = {"belt", "pocket"} & set(look["colors"])
        assert trims == ({"belt", "pocket"} if look["drawing"] == "m-fleece-cotton" else set())
        if trims:
            seen += 1
            assert look["colors"]["belt"] == engine.cotton_belt(look["colors"]["bottom"])
    assert seen


def test_blazer_scarf_is_colourful_and_carries_the_lucky_colours():
    """12/30 정오님: 스카프는 칙칙하지 않게 화려한 무늬로. 바탕은 재킷과 달라 보이고, 옷에 못 넣은 행운 색은 무늬에 들어간다"""
    assert set(engine.SCARF_BRIGHT) == set(engine.WEAR)
    seen = 0
    keys = sorted(engine.WEAR)
    for n in range(240):
        a, b = keys[n % len(keys)], keys[(n * 7 + 3) % len(keys)]
        if a == b:
            continue
        look = engine.build_look("female", 52, "business_casual", a, b, date(2027, 1, 4) + timedelta(n % 14), f"u{n}", 10)
        if look["drawing"] != "f-blazer-scarf":
            assert "print_a" not in look["colors"]
            continue
        seen += 1
        c = look["colors"]
        assert not look["omitted"] and len({c[s] for s in ("scarf", "print_a", "print_b", "print_c")}) == 4
        assert engine._far(c["scarf"], c["outer"]) >= 30, (a, b, c)
        for item in look["items"]:
            if item["slot"] in {"scarf", "scarf_stripe"} and item["lucky"]:
                assert item["hex"] in c.values()
    assert seen > 10


def test_check_jacket_only_in_winter_in_two_patterns():
    """12/30 정오님: 체크 재킷은 겨울에만. 12/31: 작은 체크와 글렌 체크를 둘 다 쓰고, 작은 체크 네이비만 뺀다."""
    lum, small, glen = engine._lum, "m-checkblazer-slacks", "m-checkblazer-slacks-glen"
    keys = {k for k, v in engine.WEAR.items() if v.get("check")}
    assert keys == set(engine.CHECK_LINE) == set(engine.SMALL_CHECK) | {"navy"}
    for key in keys:   # 글렌 체크: 줄은 보이되 바탕과 세게 부딪히지 않는다
        assert 25 < abs(lum(engine.CHECK_LINE[key]) - lum(engine.WEAR[key]["check"][1])) < 65, key
    for key, value in engine.SMALL_CHECK.items():   # 작은 체크: 밝은 옷은 진한 줄, 짙은 옷은 밝은 줄
        line = lum(engine.small_check_line(value))
        assert line > lum(value) * 1.4 if key in {"olive", "charcoal"} else line < lum(value) * .6, key
    seen = {}
    for month, day in ((1, 4), (3, 8), (11, 8)):
        for n in range(400 if month == 1 else 60):
            for a, b in (("olive", "navy"), ("brown", "sky"), ("navy", "lavender"), ("navy", "beige"), ("sky", "burgundy")):
                look = engine.build_look("male", 45, "business_casual", a, b, date(2027, month, day) + timedelta(n % 14), f"u{n}", 10)
                assert ("check_line" in look["colors"]) == (look["drawing"] in {small, glen})
                if "check_line" in look["colors"]:
                    items = {i["slot"]: i for i in look["items"]}
                    seen.setdefault((month, look["drawing"]), set()).add(items["outer"]["color"])
                    assert engine._far(items["outer"]["hex"], items["bottom"]["hex"]) >= engine.JACKET_APART
    assert {m for m, _ in seen} == {1}
    assert "네이비" in seen[1, glen] and "네이비" not in seen[1, small] and len(seen[1, small]) >= 2


def test_outerwear_and_trousers_are_never_the_same_colour():
    """12/30 정오님: 코트와 바지 색이 똑같으면 이상하다. 모든 겉옷에 적용(정장 한 벌은 제외)."""
    seen = 0
    for n, (a, b) in enumerate(all_daily_pairs()):
        for gender, age in PEOPLE:
            for tpo in ("casual", "business_casual"):
                for temp in (3, 7, 10, 14, 18):
                    look = engine.build_look(gender, age, tpo, a["id"], b["id"], MONDAY + timedelta(n % 9), "s", temp)
                    items = {i["slot"]: i["hex"] for i in look["items"]}
                    outer = items.get("over") or items.get("outer")
                    if outer and "bottom" in items and "suit" not in items:
                        seen += 1
                        assert engine._far(outer, items["bottom"]) >= engine.SAME_TONE, (look["drawing"], outer, items["bottom"])
    assert seen > 500


def test_coat_over_a_suit_is_clearly_another_colour():
    """12/31 정오님: 코트와 수트 색이 겹쳐 보인다. 정장 위 코트는 정장과 눈에 띄게 다른 색."""
    seen = 0
    for n, (a, b) in enumerate(all_daily_pairs()):
        for gender, age in PEOPLE:
            for temp in (-4, 3, 7, 14, 18):
                look = engine.build_look(gender, age, "business_formal", a["id"], b["id"], MONDAY + timedelta(n % 9), "s", temp)
                items = {i["slot"]: i for i in look["items"]}
                if "over" in items:
                    seen += 1
                    near = engine.PUFFER_SUIT if "패딩" in items["over"]["label"] else engine.COAT_SUIT
                    assert engine._far(items["over"]["hex"], items["bottom"]["hex"]) >= near, (look["drawing"], items["over"], items["bottom"])
    assert seen > 500


def test_black_coat_and_navy_suit_partners():
    """12/31 정오님: 네이비 정장에 블랙 코트는 안 어울린다. 네이비에는 그레이(기본)·카멜, 블랙 코트에는 그레이 정장과 차콜 조금."""
    black, navy = {}, {}
    for n in range(2000):
        a, b = [("sky", "burgundy"), ("black", "red"), ("white", "mustard"), ("black", "navy"), ("navy", "red")][n % 5]
        look = engine.build_look("male", 45, "business_formal", a, b, MONDAY + timedelta(n % 5), f"b{n}", 7)
        items = {i["slot"]: i for i in look["items"]}
        if items.get("over", {}).get("label") != "코트":
            continue
        coat, suit = items["over"]["color"], items["bottom"]
        assert items["outer"]["hex"] == suit["hex"]
        assert (coat, suit["color"]) != ("블랙", "네이비")
        if coat == "블랙":
            black[suit["color"]] = black.get(suit["color"], 0) + 1
            assert suit["color"] != "차콜" or suit["hex"] == engine.UNDER_BLACK["charcoal"]
        if suit["color"] == "네이비":
            navy[coat] = navy.get(coat, 0) + 1
    assert black["그레이"] > black["차콜"] * 2 > 0, black
    assert navy["그레이"] > navy["카멜"] > sum(navy.values()) * .1, navy


def test_plain_coat_follows_the_survey_share():
    """12/31 정오님: 코트 색은 자료를 모아 비율대로. 행운 색이 코트에 없는 날만 해당하고, 행운 색은 여전히 큰 옷에 먼저 간다."""
    names = {key: engine.WEAR[key]["coat"][0] for share in engine.COAT_FOR.values() for key in share}
    suits = {engine.WEAR[key]["suit"][0]: key for key in engine.COAT_FOR}
    plain, lucky = {key: {} for key in engine.COAT_FOR}, [0, 0]
    for n in range(6000):
        a, b = [("sky", "burgundy"), ("navy", "red"), ("charcoal", "teal"), ("gray", "forest"), ("camel", "sky"), ("brown", "pink")][n % 6]
        look = engine.build_look("male", 45, "business_formal", a, b, MONDAY + timedelta(n % 5), f"c{n}", 7)
        items = {i["slot"]: i for i in look["items"]}
        if items.get("over", {}).get("label") != "코트":
            continue
        if n % 6 > 3:
            lucky[0] += 1
            lucky[1] += items["over"]["lucky"] is not None
        if items["over"]["lucky"] is None:
            count = plain[suits[items["bottom"]["color"]]]
            count[items["over"]["color"]] = count.get(items["over"]["color"], 0) + 1
    for suit, share in engine.COAT_FOR.items():
        assert sum(share.values()) == 100
        total = sum(plain[suit].values())
        assert total > 200 and set(plain[suit]) <= {names[key] for key in share}
        for key, part in share.items():
            assert abs(100 * plain[suit].get(names[key], 0) / total - part) < 8, (suit, key, plain[suit])
    assert lucky[1] > lucky[0] * .75, lucky


def test_coat_names_are_three_only():
    """12/31 정오님: 겨울용은 모두 코트, 봄·가을용은 트렌치코트와 싱글 코트."""
    for outfit in OUTFITS + SEASON_OUTFITS:
        for part in outfit["parts"]:
            if "코트" in part["label"]:
                cold = outfit["temp"] == COAT
                assert part["label"] in (("코트",) if cold else ("트렌치코트", "싱글 코트")), outfit["id"]
