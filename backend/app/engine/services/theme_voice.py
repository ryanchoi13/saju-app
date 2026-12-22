"""테마운 문장 규칙 v2 (2026-11-22) — 풀이 맨 위 해시태그 셋.

프로젝트 문서 decisions-2026-11-22-reading-voice-scope: 해시태그는 궁합·평생운세·신년운세·테마운 맨 위에 3개.
새 문장을 짓지 않고 풀이가 이미 말한 것에서 뽑는다: 일간 그림 · 기질 제목(첫 소제목) · 첫 습관/함정 이름.
"""
from __future__ import annotations

import re
from html import escape, unescape

from app.engine.services.now_me_copy import DAY_MASTER_ROWS

# 본문 옆에 적어 두는 명리 근거(12/22). 문장 은행에서 "본문이에요⟦근거예요⟧." 처럼 마침표 앞에 붙여 쓰면
# lift_notes 가 본문에서 빼서 그 칸 끝의 작은 '풀이 근거'로 모은다. 근거 안에는 마침표를 넣지 않는다.
NOTE_OPEN, NOTE_CLOSE = "⟦", "⟧"
_NOTE = re.compile(r"\s*⟦([^⟦⟧]*)⟧")
_SECTION = re.compile(r"(<section\b[^>]*>)(.*?)(</section>)", re.S)
NOTE_LABEL = "풀이 근거"      # 평생운세(lifetime_v3_copy.WHY_LABEL)와 같은 이름·같은 모양

_H3 = re.compile(r"<h3>([^<]+)</h3>")
_STRONG = re.compile(r"<strong>([^<]{2,24})</strong>")


def hashtags(content: str, core) -> list[str]:
    day = (getattr(core.natal_facts, "pillars", None) or {}).get("day")
    label = (DAY_MASTER_ROWS.get(getattr(day, "stem", None)) or {}).get("label")
    head = next((m for m in _H3.findall(content) if not re.search(r"\d", m)), None)   # 나이·연도가 든 소제목은 건너뛴다
    trap = next((m for m in _STRONG.findall(content) if not re.search(r"\d", m)), None)
    out = []
    for t in (label, head, trap):
        tag = "#" + re.sub(r"[^0-9A-Za-z가-힣]", "", unescape(t)) if t else None
        if tag and len(tag) > 1 and tag not in out:
            out.append(tag)
    return out


def with_hashtags(content: str, core) -> str:
    """풀이 맨 위(감싸는 div 바로 안)에 해시태그 줄을 넣는다. 뽑을 것이 없으면 그대로 돌려준다."""
    content = lift_notes(content, show='data-unlocked="false"' not in content[:400])
    tags = hashtags(content, core)
    cut = content.find(">") + 1
    if not tags or cut <= 0:
        return content
    return content[:cut] + f'<p class="theme-tags">{escape(" ".join(tags))}</p>' + content[cut:]


def month_text(reason: str, advice: str, month: int, grade: str) -> str:
    """'눈여겨볼 달' 한 칸: 이달의 모습 + 이어 주는 말 + 할 일. 조심할 달은 '이럴 땐', 좋은 달은 '그러니'."""
    reason = reason.replace("{m}", str(month))
    if not reason or not advice:
        return reason or advice
    return f'{reason} {"이럴 땐" if grade == "caution" else "그러니"} {advice}'


def strip_notes(text: str) -> str:
    return _NOTE.sub("", text)


def lift_notes(content: str, show: bool = True) -> str:
    """⟦근거⟧를 본문에서 빼 칸(section) 끝에 모은다. show=False(결제 전 미리보기)면 근거를 싣지 않는다(12/10 결정)."""
    def section(m: re.Match) -> str:
        notes = list(dict.fromkeys(n.strip() for n in _NOTE.findall(m[2]) if n.strip()))
        body = _NOTE.sub("", m[2])
        if notes and show:
            body += (f'<div class="lifetime-why"><p><span class="lifetime-why-label">{NOTE_LABEL}</span> '
                     f'{" ".join(n + "." for n in notes)}</p></div>')
        return m[1] + body + m[3]
    return _NOTE.sub("", _SECTION.sub(section, content))
