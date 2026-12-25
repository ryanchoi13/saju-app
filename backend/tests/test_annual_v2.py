"""연간 리포트 v2: 문구 은행, 중심 분야 배치, 월별 한 단어, 화면 조립.

엔진 계산이 필요 없는 부분은 문구 은행을 직접 검사하고, 조립(annual.py)은
계산 함수를 가짜로 바꿔 구조만 확인한다. 실제 엔진으로 만든 리포트는
test_annual_reader.py 가 확인한다.
"""
import re
from datetime import date
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from app.engine.services import annual, annual_v2 as v2
from app.engine.services.annual_editorial import NARRATIVE_VERSION
from app.engine.services.annual_copy import CopyLedger, find_banned, seed_from, split_sentences

ENGINE_DOMAINS = ("self", "enjoyment", "love", "relationships", "work", "money",
                  "wellbeing", "change", "learning")
MODES = ("base", "join", "change", "mixed", "recovery")


def selection(god, domains=(), mode="base"):
    picked = [dict(domain=d, mode=mode, source_ids=[f"src:{d}"]) for d in domains]
    return dict(focal_god=god, primary_domains=list(domains), selected=picked, candidates=picked)


class BankTests(TestCase):
    def test_all_ten_gods_have_complete_cells(self):
        self.assertEqual(len(v2.GODS), 10)
        for god, bank in v2.GODS.items():
            self.assertTrue(4 <= len(bank["overview"]) <= 6, god)
            self.assertEqual(set(bank["areas"]), set(v2.AREA_KEYS), god)
            for key in ("best", "caution", "advice"):
                self.assertEqual(len(split_sentences(bank[key])), 2, (god, key))
            for area, (short, deep) in bank["areas"].items():
                self.assertEqual(len(split_sentences(short)), 2, (god, area))
                self.assertEqual(len(split_sentences(deep)), 2, (god, area))

    def test_every_god_domain_and_mode_passes_the_writing_rules(self):
        for god in [*v2.GODS, None]:
            for domain in ENGINE_DOMAINS:
                for mode in MODES:
                    reading = v2.compose_year(selection(god, [domain], mode))
                    self.assertEqual(v2.validate_year(reading), [], (god, domain, mode))

    def test_mode_notes_cover_only_known_areas_and_pass_rules(self):
        for area, notes in v2.MODE_NOTE.items():
            self.assertIn(area, v2.AREA_KEYS)
            for mode, text in notes.items():
                self.assertIn(mode, MODES)
                self.assertEqual(len(split_sentences(text)), 2, (area, mode))
                self.assertEqual(find_banned(text), [])

    def test_no_calendar_words_or_event_predictions_in_year_text(self):
        pattern = re.compile(r"(지금|이번 달|이달|오늘|내년|올해 안에|될 것입니다|생길 것|찾아옵니다)")
        for god in v2.GODS:
            reading = v2.compose_year(selection(god, ["work"], "change"))
            for sentence in v2._year_sentences(reading):
                self.assertIsNone(pattern.search(sentence), sentence)


class CentralAreaTests(TestCase):
    def test_central_area_follows_engine_not_a_fixed_work_money_slot(self):
        for domain in v2.ENGINE_TO_AREA:
            reading = v2.compose_year(selection("eating_god", [domain]))
            self.assertEqual(reading["areas"][0]["area"], v2.ENGINE_TO_AREA[domain])
            self.assertTrue(reading["areas"][0]["central"])
        self.assertEqual(set(v2.ENGINE_TO_AREA.values()), set(v2.AREA_KEYS))

    def test_engine_domains_outside_the_five_fall_back_to_the_ten_god_but_keep_the_flow(self):
        for domain in set(ENGINE_DOMAINS) - set(v2.ENGINE_TO_AREA):
            reading = v2.compose_year(selection("direct_officer", [domain], "change"))
            self.assertEqual(reading["centers"], [dict(area="work", mode="change", basis="ten_god")])
            # 12/13: 흐름 노트의 조언 문장은 '이렇게 해 보세요'로 옮겨 가므로 문장마다 칸 안에 있는지 본다
            self.assertTrue(all(s in reading["areas"][0]["sentences"] for s in split_sentences(v2.MODE_NOTE["work"]["change"])))

    def test_five_areas_are_wealth_love_work_health_study(self):
        self.assertEqual([label for _, label in v2.AREAS], ["재물", "애정", "일", "건강", "학업"])
        self.assertNotIn("love", set(v2.GOD_AREA.values()))  # 성별로 배우자 별을 나누지 않는다

    def test_central_block_is_longer_than_the_others(self):
        reading = v2.compose_year(selection("peer", ["love"]))
        central, *others = reading["areas"]
        self.assertGreater(len(central["sentences"]), max(len(o["sentences"]) for o in others))
        self.assertEqual(sorted(a["area"] for a in reading["areas"]), sorted(v2.AREA_KEYS))

    def test_at_most_two_centers_and_ties_keep_engine_order(self):
        reading = v2.compose_year(selection("peer", ["work", "money", "love", "learning"]))
        self.assertEqual([c["area"] for c in reading["centers"]], ["work", "wealth"])
        self.assertEqual([a["area"] for a in reading["areas"][:2]], ["work", "wealth"])

    def test_without_engine_domains_fall_back_to_the_ten_god_area_and_say_so(self):
        reading = v2.compose_year(selection("direct_resource"))
        self.assertEqual(reading["centers"], [dict(area="study", mode="base", basis="ten_god")])

    def test_unknown_god_uses_the_general_bank_without_a_center(self):
        reading = v2.compose_year(selection(None))
        self.assertIsNone(reading["god"])
        self.assertEqual(reading["centers"], [])
        self.assertFalse(any(a["central"] for a in reading["areas"]))

    def test_mode_note_only_on_the_central_block(self):
        reading = v2.compose_year(selection("peer", ["work"], "change"))
        # 12/13: 흐름 노트의 조언 문장은 '이렇게 해 보세요'로 옮겨 가므로 문장마다 칸 안에 있는지 본다
        self.assertTrue(all(s in reading["areas"][0]["sentences"] for s in split_sentences(v2.MODE_NOTE["work"]["change"])))
        self.assertTrue(all("달라지는 대목" not in a["text"] for a in reading["areas"][1:]))

    def test_deterministic(self):
        self.assertEqual(v2.compose_year(selection("peer", ["love"], "join")),
                         v2.compose_year(selection("peer", ["love"], "join")))


GODS = list(v2.GODS)
# 2026년 甲 일간 기준 월간 십성(1~12월): 같은 십성이 두 번 오는 달이 있다.
SAMPLE_YEAR = ["direct_wealth", "seven_killings", "direct_officer", "indirect_resource", "direct_resource",
               "peer", "rob_wealth", "eating_god", "hurting_officer", "indirect_wealth",
               "direct_wealth", "seven_killings"]


def month(ledger, m, god, year_god="eating_god", area=None, flow="base", period=None):
    return v2.compose_month(ledger, m, month_god=god, year_god=year_god,
                            focus_area=area or v2.GOD_AREA[god], flow=flow, period=period)


class MonthTests(TestCase):
    def test_every_combination_passes_the_writing_rules(self):
        for year_god in GODS:
            for god in GODS:
                for area in v2.AREA_KEYS:
                    for flow in MODES:
                        r = month(CopyLedger(7), 10, god, year_god, area, flow)
                        self.assertEqual(v2.validate_month(r), [], (year_god, god, area, flow))
                        self.assertEqual(r["verdict"], v2.VERDICTS[flow])

    def test_month_has_all_blocks_and_lines_cover_all_five(self):   # 12/08: 초점 분야도 분야별 한 줄에 넣는다
        r = month(CopyLedger(1), 10, "indirect_wealth", area="wealth", flow="join")
        self.assertEqual(len(split_sentences(r["flow_text"])), 3)
        self.assertEqual(len(split_sentences(r["link"])), 2)
        self.assertEqual(r["focus"]["area"], "wealth")
        self.assertEqual(r["focus"]["label"], "재물")
        self.assertEqual([l["area"] for l in r["lines"]], ["wealth", "work", "love", "health", "study"])
        self.assertEqual([l["label"] for l in r["lines"]], ["재물", "일", "애정", "건강", "학업"])
        self.assertTrue(r["do"] and r["avoid"])
        self.assertGreaterEqual(len(r["sentences"]), 10)

    def test_family_relations_cover_the_five_cycle(self):
        self.assertEqual(v2.family_relation("eating_god", "indirect_wealth"), "feeds")   # 식상생재
        self.assertEqual(v2.family_relation("eating_god", "direct_resource"), "controlled")  # 인성극식상
        self.assertEqual(v2.family_relation("eating_god", "seven_killings"), "controls")  # 식상극관
        self.assertEqual(v2.family_relation("eating_god", "peer"), "fed")  # 비겁생식상
        self.assertEqual(v2.family_relation("eating_god", "hurting_officer"), "same")
        rel = {v2.family_relation(y, m) for y in GODS for m in GODS}
        self.assertEqual(rel, set(v2.LINK))

    def test_link_templates_fill_cleanly_for_all_pairs(self):
        for y in GODS:
            for g in GODS:
                for template in v2.LINK[v2.family_relation(y, g)]:
                    text = template.format(m=10, Y=v2.YEAR_PHRASE[y], M=v2.MONTH_PHRASE[g])
                    self.assertNotIn("{", text)
                    self.assertEqual(len(split_sentences(text)), 2)

    def test_a_real_shaped_year_never_repeats_a_sentence(self):
        for seed in ("1984-03-02", "1990-01-01", "2001-12-31"):
            for flow in MODES:
                ledger = CopyLedger(seed_from(seed, 2026))
                sentences = []
                for m, god in enumerate(SAMPLE_YEAR, start=1):
                    sentences += month(ledger, m, god, flow=flow)["sentences"]
                dups = {s for s in sentences if sentences.count(s) > 1}
                self.assertEqual(dups, set(), (seed, flow))

    def test_worst_case_same_focus_every_month_still_no_repeats(self):
        for area in v2.AREA_KEYS:
            ledger = CopyLedger(3)
            sentences = []
            for m, god in enumerate(SAMPLE_YEAR, start=1):
                sentences += month(ledger, m, god, area=area, flow="join")["sentences"]
            focus_pool = set(v2.FOCUS[area])
            used_focus = [s for s in sentences if any(s in f for f in focus_pool)]
            self.assertGreaterEqual(len(v2.FOCUS[area]), 12, area)
            self.assertEqual(len(used_focus), len(set(used_focus)), area)

    def test_period_line(self):
        period = dict(name="한로", start=date(2026, 10, 8), end=date(2026, 11, 6))
        r = month(CopyLedger(1), 10, "indirect_wealth", period=period)
        self.assertEqual(r["period"], "10월 8일 ~ 11월 6일")
        self.assertEqual(r["term"], "한로")
        self.assertIsNone(month(CopyLedger(1), 10, "indirect_wealth")["period"])

    def test_unknown_month_god_still_gives_a_month(self):
        r = v2.compose_month(CopyLedger(1), 3, month_god=None, year_god="peer", focus_area="health")
        self.assertIsNone(r["link"])
        self.assertEqual(r["lines"], [])
        self.assertTrue(r["flow_text"] and r["do"])

    def test_every_month_pool_sentence_passes_rules(self):
        pools = [*v2.MONTH_FLOW.values(), v2.GENERAL_FLOW, *v2.FOCUS.values(), *v2.MODE_LINES.values(),
                 *[lines for fam in v2.AREA_LINES.values() for lines in fam.values()],
                 [x for pairs in [*v2.DO_AVOID.values(), v2.GENERAL_DO_AVOID] for pair in pairs for x in pair]]
        for pool in pools:
            for text in pool:
                for sentence in split_sentences(text):
                    self.assertLessEqual(len(sentence), v2.SENTENCE_MAX_MONTH, sentence)
                    self.assertFalse(any(h in sentence for h in v2.HEDGES), sentence)
        for fam in v2.AREA_LINES.values():
            self.assertEqual(set(fam), set(v2.AREA_KEYS))

    def test_graded_month_flow_follows_the_same_rules(self):
        # 11/23: 등급(좋음·주의)에 맞춘 흐름 문단 — 십성 열 개 모두, 결론 → 장면 → 팁 세 문장.
        from app.engine.services import annual_voice
        pattern = re.compile(r"(생깁니다|일어납니다|찾아옵니다|생겨요|일어나요|찾아와요|사고가|사고를|질병|수술|반드시|기 쉽|기 쉬)")
        for grade_key, bank in annual_voice.MONTH_FLOW_BY_GRADE.items():
            self.assertEqual(set(bank), set(v2.MONTH_FLOW), grade_key)
            for god, text in bank.items():
                sentences = split_sentences(text)
                self.assertEqual(len(sentences), 3, text)
                self.assertTrue(sentences[0].endswith(("달입니다.", "달이에요.")), text)   # 12/22 결론 자리 ~입니다 허용
                self.assertRegex(sentences[2], r"요\.$", text)   # 12/22 해요체: 팁은 제안형(~세요·~면 ~해요)도 허용
                self.assertIsNone(pattern.search(text), text)
                self.assertEqual(find_banned(text), [], text)
                for sentence in sentences:
                    self.assertLessEqual(len(sentence), v2.SENTENCE_MAX_MONTH, sentence)
                    self.assertFalse(any(h in sentence for h in v2.HEDGES), sentence)
        every = [t for bank in annual_voice.MONTH_FLOW_BY_GRADE.values() for t in bank.values()]
        every += [t for pool in annual_voice.MONTH_FLOW.values() for t in pool]
        self.assertEqual(len(set(split_sentences(" ".join(every)))), len(split_sentences(" ".join(every))))

    def test_month_flow_matches_the_grade_and_never_repeats(self):
        from app.engine.services import annual_voice
        ledger = CopyLedger(1)
        month = lambda m, key: v2.compose_month(ledger, m, month_god="seven_killings", year_god="peer",
                                                focus_area="work", grade=dict(key=key, label=v2.GRADE_LABEL[key],
                                                reason="그달의 이유예요.", advice="이렇게 하세요."))["flow_text"]
        first, second = month(3, "caution"), month(9, "caution")
        self.assertEqual(first, annual_voice.MONTH_FLOW_CAUTION["seven_killings"])
        self.assertIn(second, annual_voice.MONTH_FLOW["seven_killings"])       # 같은 문단을 한 해에 두 번 쓰지 않는다
        self.assertEqual(month(11, "good"), annual_voice.MONTH_FLOW_GOOD["seven_killings"])
        normal = v2.compose_month(CopyLedger(1), 3, month_god="peer", year_god="peer", focus_area="work",
                                  grade=dict(key="normal", label="보통", reason="이유예요.", advice="하세요."))["flow_text"]
        self.assertIn(normal, annual_voice.MONTH_FLOW["peer"])

    def test_month_text_is_attitude_not_event(self):
        pattern = re.compile(r"(생깁니다|일어납니다|찾아옵니다|생겨요|일어나요|찾아와요|사고가|사고를|질병|수술|반드시)")
        pools = [*v2.MONTH_FLOW.values(), v2.GENERAL_FLOW, *v2.FOCUS.values(), *v2.MODE_LINES.values(),
                 *[lines for fam in v2.AREA_LINES.values() for lines in fam.values()]]
        for pool in pools:
            for text in pool:
                self.assertIsNone(pattern.search(text), text)
                self.assertEqual(find_banned(text), [], text)


def fake_core(birth=date(1984, 3, 2)):
    return SimpleNamespace(
        input=SimpleNamespace(birth_date=birth, calendar_type="solar", is_leap_month=False),
        natal_facts=SimpleNamespace(pillars={}))


def run_builder(core, year=2026, god="eating_god", domains=("enjoyment",), mode="base", name="정오"):
    """계산 함수를 가짜로 바꿔 조립만 확인한다. 월별 십성은 실제 한 해처럼 달마다 바뀐다."""
    timing = SimpleNamespace(annual={"pillar": {"ganji": "丙午"}})
    year_sel = selection(god, domains, mode)
    months = iter(SAMPLE_YEAR * 2)

    def fake_select(core, scope, timing=None):
        if scope == "annual":
            return year_sel
        if scope == "monthly":
            return selection(next(months))
        return selection(None)

    with patch.object(annual, "to_solar", side_effect=lambda d, *_: d), \
         patch.object(annual, "calculate_timing", return_value=(timing, None, None)), \
         patch.object(annual, "select_overall_domains", side_effect=fake_select):
        return annual.build_annual_overall_report(core, name, year)


class BuilderStructureTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = run_builder(fake_core())

    def test_everything_is_open_no_collapsible_elements(self):
        content = self.report["content"]
        for token in ("<details", "<summary", "annual-evidence"):
            self.assertNotIn(token, content)

    def test_sections_in_order(self):
        content = self.report["content"]
        order = [content.index(t) for t in ("올해 총운", "올해 꼭 기억할 세 가지", 'data-report-domain=', "12개월 흐름")]
        self.assertEqual(order, sorted(order))
        for area in v2.AREA_KEYS:
            self.assertEqual(content.count(f'data-report-domain="{area}"'), 1)
        for key in ("best", "caution", "advice"):
            self.assertEqual(content.count(f'data-annual-three="{key}"'), 1)

    def test_central_marker_and_heading_match_the_reading(self):
        content = self.report["content"]
        self.assertEqual(content.count('data-central="true"'), 1)
        self.assertIn("올해의 중심 · 건강", content)
        self.assertEqual(self.report["reading"]["areas"][0]["area"], "health")

    def test_twelve_months_with_a_verdict_each(self):
        content = self.report["content"]
        for m in range(1, 13):
            self.assertEqual(content.count(f'data-report-month="{m}"'), 1)
        verdicts = tuple(v2.VERDICTS.values())
        heads = re.findall(r"<h4>(\d+)월 · ([^<]+)</h4>", content)
        self.assertEqual([int(m) for m, _ in heads], list(range(1, 13)))
        self.assertTrue(all(word in verdicts for _, word in heads))

    def test_no_sentence_repeats_across_twelve_months(self):
        sentences = [s for m in self.report["evidence_summary"]["months"] for s in m["reading"]["sentences"]]
        self.assertEqual(len(sentences), len(set(sentences)))
        for m in self.report["evidence_summary"]["months"]:
            self.assertEqual(v2.validate_month(m["reading"]), [])

    def test_version_fields_and_basis_note(self):
        r = self.report
        self.assertEqual(r["narrative_version"], NARRATIVE_VERSION)
        self.assertEqual(r["month_schema"], "dalha.month.v3")
        self.assertIn(f'data-narrative-version="{NARRATIVE_VERSION}"', r["content"])
        # 11/8 정오님: 대표일·맺음 안내 문장은 화면에서 뺐다. 대표일은 데이터 속성으로만 남긴다
        self.assertIn('data-representative-date="2026-07-01"', r["content"])
        self.assertNotIn("대표일로 삼은 연간 해석", r["content"])
        self.assertNotIn("토정비결", r["content"])
        self.assertEqual(v2.validate_year(r["reading"]), [])

    def test_month_card_shows_every_block(self):
        period = dict(name="한로", start=date(2026, 10, 8), end=date(2026, 11, 6))
        with patch.object(annual, "_term_period", return_value=period):
            r = run_builder(fake_core())
        card = r["content"][r["content"].index('data-report-month="10"'):]
        card = card[:card.index("</article>")]
        for token in ('data-term="한로"', "10월 8일 ~ 11월 6일", "annual-month-flow", "이달의 초점 · ",
                      "분야별 한 줄", "<strong>할 일</strong>", "<strong>피할 일</strong>"):
            self.assertIn(token, card)

    def test_name_is_escaped(self):
        r = run_builder(fake_core(), name="<img src=x onerror=alert(1)>")
        self.assertNotIn("<img", r["content"])
        self.assertNotIn("<img", r["title"])
        self.assertIn("&lt;img", r["title"])

    def test_same_input_same_text_and_other_birth_other_month_text(self):
        again = run_builder(fake_core())
        self.assertEqual(again["content"], self.report["content"])
        other = run_builder(fake_core(date(1991, 11, 5)))
        self.assertNotEqual(other["content"], self.report["content"])

    def test_prebirth_months_skipped_and_prebirth_year_rejected(self):
        core = fake_core(date(2026, 9, 23))
        r = run_builder(core)
        self.assertEqual(r["content"].count("출생 전 기간"), 8)
        self.assertEqual(r["evidence_summary"]["months"][0]["representative_date"], "2026-09-23")
        self.assertIn('data-representative-date="2026-09-23"', r["content"])
        with self.assertRaises(ValueError):
            run_builder(core, year=2025)

    def test_changing_flow_changes_the_central_block_text(self):
        base = run_builder(fake_core(), domains=("work",), god="peer", mode="base")
        changed = run_builder(fake_core(), domains=("work",), god="peer", mode="change")
        self.assertNotEqual(base["reading"]["areas"][0]["text"], changed["reading"]["areas"][0]["text"])
        self.assertEqual(base["reading"]["areas"][0]["area"], "work")


class MonthGradeTests(TestCase):
    def test_five_daily_grades_fold_into_three(self):
        items = [("day지 육합", 15), ("day지 충", -20)]
        self.assertEqual(v2.month_grade("아주 좋음", items)["label"], "좋음")
        self.assertEqual(v2.month_grade("좋음", items)["label"], "좋음")
        self.assertEqual(v2.month_grade("보통", items)["label"], "보통")
        self.assertEqual(v2.month_grade("주의", items)["label"], "주의")
        self.assertEqual(v2.month_grade("나쁨", items)["label"], "주의")
        self.assertIsNone(v2.month_grade(None, items))

    def test_reason_follows_the_grade_direction(self):
        items = [("day지 육합", 15), ("hour지 충", -8)]
        good = v2.month_grade("좋음", items)
        self.assertIn("나 자신과 가까운 관계에 힘을 보태", good["reason"])   # 12/08: 일지 같은 자리 이름 대신 생활 영역
        caution = v2.month_grade("주의", items)
        self.assertIn("앞으로의 계획이", caution["reason"])
        self.assertIn("크게 흔들리는", caution["reason"])   # 11/23: '기운(충)' 같은 풀이말 대신 무슨 달인지를 말한다
        self.assertIn(caution["advice"], v2.ADVICE["caution"]["clash"])
        self.assertIn("함께", v2.month_grade("보통", items)["reason"])

    def test_every_reason_and_advice_passes_the_writing_rules(self):
        labels = ["day지 충", "month지 형", "day지 해파", "삼합", "일간 천간충", "억부 희신", "억부 기신",
                  "결핍 채움", "과다 강화", "12운성 birth", "12운성 death", "천을귀인", "문창", "양인 일진", ""]
        texts = [v2._reason_text(l) for l in labels]
        texts += [x for pool in v2.ADVICE.values() for opts in pool.values() for t in opts for x in split_sentences(t)]
        pattern = re.compile(r"(생깁니다|일어납니다|찾아옵니다|생겨요|일어나요|찾아와요|사고가|질병|수술|반드시)")
        for t in texts:
            self.assertLessEqual(len(t), v2.SENTENCE_MAX_MONTH, t)
            self.assertIsNone(pattern.search(t), t)
            self.assertFalse(any(h in t for h in v2.HEDGES), t)
            self.assertEqual(find_banned(t), [], t)

    def test_grade_is_shown_on_the_card_instead_of_the_flow_word(self):
        grade = v2.month_grade("주의", [("day지 충", -20)])
        r = v2.compose_month(CopyLedger(1), 11, month_god="direct_wealth", year_god="eating_god",
                             focus_area="wealth", flow="change", grade=grade)
        self.assertEqual(r["verdict"], "주의")
        self.assertEqual(v2.validate_month(r), [])
        html = annual._render_month_card(11, r)
        self.assertIn("<h4>11월 · 주의</h4>", html)
        self.assertIn('data-grade="caution"', html)
        self.assertIn(grade["advice"], html)   # 12/25: 처방은 라벨 칸 대신 흐름 문단에 이어 쓴다
        self.assertNotIn("이달은 이렇게", html)

import unittest  # noqa: E402


class AnnualVoiceV2Tests(unittest.TestCase):
    """2026-11-22 문장 규칙 v2: 올해의 그림 한 줄, 해시태그 셋, 분야 칸은 장면으로 시작."""

    def test_scene_and_image_banks_are_complete_and_within_the_year_rules(self):
        from app.engine.services import annual_v2, annual_voice
        from app.engine.services.annual_copy import find_banned
        self.assertEqual(set(annual_voice.SCENE), set(annual_v2.GODS))
        for god, areas in annual_voice.SCENE.items():
            self.assertEqual(set(areas), set(annual_v2.AREA_KEYS), god)
        self.assertEqual(len(annual_voice.YEAR_IMAGE), 10)
        sentences = [s for g in annual_voice.SCENE.values() for pair in g.values() for s in pair]
        sentences += [s for d in annual_voice.YEAR_IMAGE.values() for s in d.values()]
        self.assertEqual(len(sentences), len(set(sentences)))
        for s in sentences:
            self.assertLessEqual(len(s), annual_v2.SENTENCE_MAX, s)
            self.assertEqual(find_banned(s), [], s)
            self.assertFalse(any(w in s for w in annual_v2.HEDGES + annual_v2.TIME_WORDS + ("기 쉬",)), s)

    def test_year_tab_shows_image_tags_and_scene_first(self):
        import datetime, re
        from app.engine.core.models import BirthInput
        from app.engine.orchestrator import calculate_myeongri_core
        from app.engine.services import annual_v2, annual_voice, build_annual_overall_report
        core = calculate_myeongri_core(
            BirthInput(name="x", gender="male", birth_date=datetime.date(1988, 4, 12), birth_time=datetime.time(10, 30)),
            target_date=datetime.date(2026, 11, 22))
        report = build_annual_overall_report(core, "가", 2027)
        reading, html = report["reading"], report["content"]
        self.assertEqual(reading["image"], "촛불 곁에 불이 하나 더 켜지는 해예요.")   # 丁 일간 × 2027 丁未(비견)
        self.assertLess(html.index("annual-lead"), html.index("annual-image"))
        tags = re.search(r'<p class="annual-tags">([^<]+)</p>', html).group(1).split()
        self.assertEqual(len(tags), 3)
        self.assertTrue(all(t.startswith("#") for t in tags))
        for area in reading["areas"]:
            scene = annual_voice.area_scene(reading["god"], area["area"])
            start = 1 if area["central"] else 0
            self.assertEqual(area["paragraphs"]["lead"][start:start + 2], scene, area["area"])
            # 12/13: 풀이 문단에 섞여 있던 조언이 '이렇게 해 보세요'로 옮겨 와 둘보다 많을 수 있다. 풀이 문단엔 조언이 없다
            self.assertGreaterEqual(len(area["paragraphs"]["do"]), 2)
            self.assertLessEqual(len(area["paragraphs"]["watch"]), 2)
            self.assertFalse([x for x in area["paragraphs"]["lead"] if x.endswith("세요.")], area["area"])
        self.assertEqual(annual_v2.validate_year(reading), [])

    def test_overview_three_and_month_flow_are_rewritten_with_a_scene(self):
        from app.engine.services import annual_v2, annual_voice
        from app.engine.services.annual_copy import find_banned, split_sentences
        self.assertEqual(set(annual_voice.OVERVIEW), set(annual_v2.GODS))
        self.assertEqual(set(annual_voice.THREE), set(annual_v2.GODS))
        self.assertEqual(set(annual_voice.MONTH_FLOW), set(annual_v2.GODS))
        year = [s for g in annual_voice.OVERVIEW.values() for x in g for s in split_sentences(x)]
        year += [s for g in annual_voice.THREE.values() for x in g for s in split_sentences(x)]
        month = [s for g in annual_voice.MONTH_FLOW.values() for x in g for s in split_sentences(x)]
        self.assertEqual(len(year + month), len(set(year + month)))
        for s in year + month:
            self.assertLessEqual(len(s), annual_v2.SENTENCE_MAX_LONG, s)
            self.assertEqual(find_banned(s), [], s)
            self.assertFalse(any(w in s for w in annual_v2.HEDGES + ("기 쉬",)), s)
        # 조언("~세요")으로 끝나는 문장이 절반을 넘지 않는다
        self.assertLess(sum(s.endswith("세요.") for s in year) / len(year), 0.3)
        for flows in annual_voice.MONTH_FLOW.values():
            for flow in flows:
                self.assertEqual(len(split_sentences(flow)), 3, flow)




class MonthDepthTests(unittest.TestCase):
    """12/25 정오님: 칸을 합치고, 특별한 게 없는 달은 짧게 · 있는 달은 길게."""

    def test_long_months_are_two_best_and_two_worst(self):
        from app.engine.services.annual import pick_long_months
        g = lambda key, score: dict(key=key, score=score)
        grades = {1: g("good", 80), 2: g("good", 90), 3: g("good", 85), 4: g("normal", 70),
                  5: g("caution", 50), 6: g("caution", 40), 7: g("caution", 45), 8: None}
        self.assertEqual(pick_long_months(grades), {2, 3, 6, 7})
        self.assertEqual(pick_long_months({1: g("normal", 70)}), set())

    def test_short_month_keeps_flow_focus_and_todo_only(self):
        r = v2.compose_month(CopyLedger(1), 4, month_god="direct_resource", year_god="peer", focus_area="study",
                             grade=dict(key="normal", label="보통", reason="이유예요.", advice="처방이에요."), long=False)
        self.assertEqual((r["depth"], r["link"]), ("short", None))
        self.assertEqual(len(r["lines"]), v2.SHORT_MONTH_LINES)                 # 12/25: 짧은 달도 분야별 한 줄 둘
        self.assertNotIn("study", [l["area"] for l in r["lines"]])              # 초점 분야는 '이달의 초점'에 이미 있음
        self.assertEqual(v2.validate_month(r), [])
        html = annual._render_month_card(4, r)
        self.assertIn('data-depth="short"', html)
        for gone in ("올해 흐름 속", "이달의 기운", "처방이에요."):
            self.assertNotIn(gone, html)
        for kept in ("이달의 초점", "분야별 한 줄", "할 일", "피할 일"):
            self.assertIn(kept, html)

    def test_whole_year_has_four_long_months_and_no_repeated_advice(self):
        from datetime import date as d, time as tm
        from app.engine.core.models import BirthInput
        from app.engine.orchestrator import calculate_myeongri_core
        core = calculate_myeongri_core(BirthInput(name="테스트", gender="male", birth_date=d(1974, 3, 15), birth_time=tm(9, 0)),
                                       target_date=d(2027, 1, 1))
        content = annual.build_annual_overall_report(core, "테스트", 2027)["content"]
        self.assertLessEqual(content.count('data-depth="long"'), 4)
        self.assertGreaterEqual(content.count('data-depth="short"'), 8)
        advices = [a for pool in v2.ADVICE.values() for p in pool.values() for a in p]
        for a in advices:
            self.assertLessEqual(content.count(a), 1, a)
