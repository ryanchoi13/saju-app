"""올해운세 '부동산·큰 계약' 칸과 월별 재물 한 줄 (2026-12-29 정오님).

자료에서 겹치는 기준: 인성 = 계약·문서, 재성 = 매도·현금화, 월지 충 = 처분·이사, 비겁 = 경쟁.
근거가 센 규칙은 아니므로 "팔린다·산다"를 예측하지 않고, 무엇이 움직이고 무엇을 정해 둘지만 말한다.

- 해: 재물운(wealth.py) '집·문서와 큰돈'과 같은 셈으로 정해 두 풀이가 어긋나지 않게 한다.
- 달: 한 해에 많아야 셋(거래·서류·이동). 그달 '재물' 한 줄을 바꾼다(분야 다섯 줄은 그대로).
"""
from __future__ import annotations

from datetime import date

from app.engine.constants import GAN_WUXING
from app.engine.services import theme_core as tc
from app.engine.services.theme_voice import strip_notes

LABEL = "부동산·큰 계약"
INTRO = "매매, 전월세, 이사, 사업 계약처럼 큰돈과 도장이 걸린 일을 봐요."
ADULT_AGE = 19       # 그해에 만 19세가 안 되는 사람에게는 칸을 내지 않는다

_WEALTH = ("direct_wealth", "indirect_wealth")
_OUTPUT = ("eating_god", "hurting_officer")
_RESOURCE = ("direct_resource", "indirect_resource")
_PEER = ("peer", "rob_wealth")

# 해의 종류: (제목, 풀이, 처방)
YEAR = {
    "deal": ("큰돈이 오가는 해예요.",
             "미뤄 둔 계약이 움직이는 만큼 나가는 돈도 커져요⟦올해 재물의 기운(재성)이 들어와요⟧.",
             "들어올 돈은 쓸 곳과 묶어 둘 곳부터 나눠 두세요."),
    "doc": ("서류와 조건을 갖추는 해예요.",
            "값을 다투기보다 계약서와 자격을 단단히 챙길 때 이득이 남아요⟦올해 문서의 기운(인성)이 들어와요⟧.",
            "도장을 찍기 전에 바꾸고 싶은 조건을 글로 적어 상대에게 먼저 보여 주세요."),
    "rival": ("경쟁이 붙는 해예요.",
              "같은 것을 두고 여럿이 겨루느라 값과 조건이 흔들려요⟦올해 나와 같은 기운(비겁)이 들어와요⟧.",
              "남의 속도에 맞추지 말고, 내가 물러설 선을 숫자로 정해 두세요."),
    "show": ("내놓고 알리는 힘은 좋은데, 매듭은 더딘 해예요.",
             "값을 정하고 도장을 찍기까지 시간이 걸려요⟦올해 표현하는 기운(식상)이 들어오고 재물의 기운(재성)은 들지 않아요⟧.",
             "시작하기 전에 바라는 값, 값을 바꿀 날짜, 마지막 선을 적어 두세요."),
    "terms": ("조건을 꼼꼼히 따지는 해예요.",
              "대출, 세금, 약속한 기한처럼 지켜야 할 것이 계약의 속도를 정해요⟦올해 규칙과 책임의 기운(관성)이 들어와요⟧.",
              "비용과 기한을 한 장에 적어 감당할 만큼인지부터 확인하세요."),
}
LAND = "집과 땅이 곧 재물인 사주라 큰 계약 하나가 살림을 크게 움직여요⟦재물의 별이 흙(토)의 기운이에요⟧."
ROB = "욕심과 주변 말에 기준이 흔들리면 결정이 더 어려워져요⟦원국에 겁재가 강해요⟧."
MOVE = "일과 재물의 자리가 크게 움직이는 해라, 큰 계약은 서두르지 말고 조건을 한 번 더 보세요⟦올해의 땅 글자가 원국의 일·재물 자리와 부딪혀요(충)⟧."
MONTH_WORD = {"deal": "거래 이야기는 {m}월", "doc": "서류 준비는 {m}월", "move": "자리 이동은 {m}월"}

MONTH = {
    "deal": {"good": "매매나 큰 계약에 힘이 실리는 달이라, 미뤄 둔 이야기를 꺼내 보기 좋아요.",
             "normal": "매매나 큰 계약 이야기가 움직이는 달이라, 바라는 값과 마지막 선부터 정해 두면 덜 흔들려요.",
             "caution": "큰돈이 걸린 이야기는 서두르면 아쉬움이 남아요. 값과 날짜를 하루 더 따져 보세요."},
    "doc": {"good": "계약서와 서류를 갖추기 좋은 달이라, 큰 계약의 조건을 글로 정리해 두면 든든해요.",
            "normal": "큰 계약을 앞두었다면 서류와 조건부터 하나씩 챙기기 좋은 달이에요.",
            "caution": "계약서의 작은 글씨에서 탈이 나는 달이에요. 도장은 조건을 다시 읽은 뒤에 찍으세요."},
    "move": {"good": "이사나 자리 이동에 힘이 붙는 달이라, 옮기는 비용과 날짜부터 맞춰 두면 덜 바빠요.",
             "normal": "이사나 자리 이동 이야기가 나오는 달이라, 비용과 날짜를 먼저 맞춰 두면 덜 바빠요.",
             "caution": "이사나 자리 이동으로 어수선한 달이에요. 큰 계약은 날짜와 비용을 두 번 확인하고 정하세요."},
}


def _gods(dm: str, ganji: str) -> tuple[str, str]:
    return tc.god(dm, ganji[0]), tc.god(dm, tc.main_qi(ganji[1]))


def year_kind(core, year: int) -> str:
    sg, bg = _gods(core.natal_facts.pillars["day"].stem, tc.year_gz(year))
    if sg in _WEALTH or (sg in _OUTPUT and bg in _WEALTH):
        return "deal"
    if sg in _RESOURCE:
        return "doc"
    return "rival" if sg in _PEER else "show" if sg in _OUTPUT else "terms"


def year_moves(core, year: int) -> bool:
    """월지 또는 일지 밖 재성 지지와 충하는 해 — 재물운의 '판이 바뀌는 해'와 같은 기준."""
    p = core.natal_facts.pillars
    dm = p["day"].stem
    seats = {p["month"].branch} | {p[k].branch for k in ("year", "month", "hour")
                                   if p.get(k) is not None and tc.god(dm, tc.main_qi(p[k].branch)) in _WEALTH}
    return tc.year_gz(year)[1] in {tc.CLASH[b] for b in seats}


def contract_months(core, year: int, grades: dict[int, dict | None], ganji: dict[int, str]) -> dict[int, str]:
    """{달: 종류}. 월지 충 달 = 이동, 재성 천간 달·인성 천간 달 중 점수가 가장 높은 달 = 거래·서류."""
    p = core.natal_facts.pillars
    dm, clash = p["day"].stem, tc.CLASH[p["month"].branch]
    score = lambda m: ((grades.get(m) or {}).get("score") or 0, -m)
    out: dict[int, str] = {}
    for m, gz in ganji.items():
        if gz[1] == clash:
            out.setdefault(m, "move")
            break
    for kind, gods in (("deal", _WEALTH), ("doc", _RESOURCE)):
        ms = [m for m, gz in ganji.items() if m not in out and tc.god(dm, gz[0]) in gods]
        if ms:
            out[max(ms, key=score)] = kind
    return out


def is_adult(birth: date, year: int) -> bool:
    return year - birth.year >= ADULT_AGE


def month_line(kind: str, grade: dict | None) -> str:
    key = (grade or {}).get("key")
    return MONTH[kind][key if key in ("good", "caution") else "normal"]


def apply_month(reading: dict, kind: str) -> None:
    """그달 '재물' 한 줄을 큰 계약 문장으로 바꾼다."""
    for line in reading["lines"]:
        if line["area"] == "wealth":
            old, line["text"] = line["text"], month_line(kind, reading.get("grade"))
            reading["sentences"] = [line["text"] if s == old else s for s in reading["sentences"]]
            return


def year_extra(core, year: int, months: dict[int, str]) -> dict:
    title, body, tip = YEAR[year_kind(core, year)]
    lines = []
    if GAN_WUXING[core.natal_facts.pillars["day"].stem] == "木":
        lines.append(LAND)
    lines.append(body)
    if tc.rob_heavy(tc.natal_counts(core)):
        lines.append(ROB)
    if year_moves(core, year):
        lines.append(MOVE)
    paras = [(None, [INTRO]), (title, lines), ("이렇게 해 보세요", [tip])]
    if months:
        words = [MONTH_WORD[k].format(m=m) for m, k in sorted(months.items())]
        paras.append(("눈여겨볼 달", [", ".join(words) + "에 움직여요."]))
    return dict(key="contract", label=LABEL, note=None, paragraphs=paras,
                sentences=[strip_notes(s) for s in (INTRO, title, *(x for _, ss in paras[1:] for x in ss))])
