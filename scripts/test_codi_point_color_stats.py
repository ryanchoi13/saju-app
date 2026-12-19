"""혼합 연령 태그(f20-30·m20-30) 회귀 검사. 실행: python3 scripts/test_codi_point_color_stats.py

PR #494 리뷰: 혼합 연령 표본을 넣어도 기존 누적(20대 여성 등)이 안 바뀌고, 칸별 줄에만 나와야 한다.
실제 카드 대신 임시 카드로 검사해 조사 파일이 늘어도 깨지지 않는다.
"""
import contextlib
import io
import sys
import tempfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import codi_point_color_stats as stats

HEAD = "| # | 아우터 | 상의·이너 | 하의 | 신발 | 가방·소품 |\n|---|---|---|---|---|---|\n"
CARD = "| {n} | 코트(블랙) | 니트(레드) | 슬랙스(블랙) | 로퍼(블랙) | 없음 |\n"


def run(files):
    """임시 카드 폴더로 통계를 돌려 {줄 이름: 착장 수} 두 묶음(누적, 칸별)과 전체 착장 수를 돌려준다."""
    with tempfile.TemporaryDirectory() as d:
        for name, (tag, count) in files.items():
            first = f"<!-- stats: kr {tag} fw -->\n\n" if tag else ""
            Path(d, name).write_text(first + HEAD + "".join(CARD.format(n=i + 1) for i in range(count)), encoding="utf-8")
        saved = {}
        with mock.patch.object(stats, "CASES", Path(d)), mock.patch.object(sys, "argv", ["x"]), \
                mock.patch.object(Path, "write_text", lambda self, text, *a, **k: saved.update(text=text)), \
                contextlib.redirect_stdout(io.StringIO()):
            stats.main()
        out = stats.json.loads(saved["text"])
    return {g["label"]: g for g in out["groups"]}, out["styles"], out["rows"]


BASE = {"kr-f20-minimal-fw.md": (None, 3), "kr-m40-minimal-fw.md": (None, 2)}
base_groups, base_styles, base_rows = run(BASE)
assert base_groups["한국 20대 여성 · FW · 룩북"]["n"] == 3, base_groups
assert base_rows == 5

for tag in ("f20-30", "m20-30"):
    groups, styles, rows = run({**BASE, "r4-01-mixed.md": (tag, 4)})
    assert rows == base_rows + 4, f"{tag}: 혼합 연령 카드를 읽지 못함"
    assert groups == base_groups, f"{tag}: 누적 줄이 바뀜"
    added = set(styles) - set(base_styles)
    assert added == {f"{tag}-r4-01-fw"}, f"{tag}: 칸별 줄 {added}"
    assert styles[f"{tag}-r4-01-fw"]["n"] == 4
    assert {k: styles[k] for k in base_styles} == base_styles, f"{tag}: 기존 칸별 줄이 바뀜"

# 이 검사가 실제로 차이를 잡는지: 같은 카드를 f20으로 적으면 20대 여성 누적이 늘어야 한다.
groups, _, _ = run({**BASE, "r4-01-mixed.md": ("f20", 4)})
assert groups["한국 20대 여성 · FW · 룩북"]["n"] == 7, groups

print("PASS: 혼합 연령 태그는 누적에 안 들어가고 칸별 줄에만 나옴")
