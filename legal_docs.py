"""개인정보처리방침·이용약관 (2026-12-29 정오님).

글은 docs/legal/*.md, 비워 둔 값(상호·대표자 등)은 docs/legal/blanks.json 에 있다.
빈칸이 하나라도 남아 있으면 공개하지 않는다(화면은 '준비 중' 그대로). 다 채우면 /privacy·/terms 와
첫 화면·나의 달하 링크가 함께 열린다. 가입 동의(만 14세·약관)는 사업자 등록 뒤 카카오싱크에서 받는다.
"""
import json
import re
from functools import lru_cache
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent / 'docs' / 'legal'
TITLES = {'privacy': '개인정보처리방침', 'terms': '이용약관'}
_BLANK = re.compile(r'【([^】]+)】')


@lru_cache(maxsize=1)
def _values():
    return {k: str(v).strip() for k, v in json.loads((ROOT / 'blanks.json').read_text('utf-8')).items()}


def missing():
    used = {b for name in TITLES for b in _BLANK.findall((ROOT / f'{name}.md').read_text('utf-8'))}
    return sorted(b for b in used if not _values().get(b))


def ready():
    return not missing()


def _inline(text):
    return re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', escape(text))


def body_html(name):
    text = _BLANK.sub(lambda m: _values().get(m.group(1)) or m.group(0), (ROOT / f'{name}.md').read_text('utf-8'))
    out = []
    for block in re.split(r'\n\s*\n', text.strip()):
        lines = block.split('\n')
        first = lines[0]
        if first.startswith('## '):
            out.append(f'<h2>{_inline(first[3:])}</h2>')
        elif first.startswith('# '):
            out.append(f'<h1>{_inline(first[2:])}</h1>')
        elif first.startswith('|'):
            rows = [[c.strip() for c in l.strip().strip('|').split('|')] for l in lines]
            head = ''.join(f'<th scope="col">{_inline(c)}</th>' for c in rows[0])
            cells = ''.join('<tr>' + ''.join(f'<td>{_inline(c)}</td>' for c in r) + '</tr>' for r in rows[2:])
            out.append(f'<div class="tw"><table><thead><tr>{head}</tr></thead><tbody>{cells}</tbody></table></div>')
        elif first.startswith('- '):
            out.append('<ul>' + ''.join(f'<li>{_inline(l[2:])}</li>' for l in lines) + '</ul>')
        elif re.match(r'\d+\. ', first):
            out.append('<ol>' + ''.join(f'<li>{_inline(l.split(". ", 1)[1])}</li>' for l in lines) + '</ol>')
        else:
            out.append(f'<p>{_inline(" ".join(lines))}</p>')
    return '\n'.join(out)


_PAGE = '''<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · 달하</title><link rel="icon" type="image/svg+xml" href="/assets/brand-2026/app-icon.svg">
<style>
body {{ margin:0; background:#FFFEFA; color:#1D2129; font-family:'Pretendard',-apple-system,'Apple SD Gothic Neo','Noto Sans KR',sans-serif; line-height:1.75; word-break:keep-all; overflow-wrap:anywhere; }}
main {{ max-width:720px; margin:0 auto; padding:24px 16px 64px; }}
nav a {{ display:inline-block; min-height:44px; line-height:44px; margin-right:16px; color:#1D2129; }}
h1 {{ font-size:24px; margin:16px 0; }} h2 {{ font-size:18px; margin:36px 0 8px; }}
p, li, td, th {{ font-size:15px; }} ul, ol {{ padding-left:22px; }} li {{ margin:4px 0; }}
.tw {{ overflow-x:auto; }} table {{ width:100%; border-collapse:collapse; }}
th, td {{ border-bottom:1px solid #DEDCD4; padding:10px 8px; text-align:left; vertical-align:top; min-width:84px; }}
</style></head><body><main><nav><a href="/">달하로 가기</a><a href="/{other}">{other_title}</a></nav>
{body}
</main></body></html>'''


def page(name):
    other = 'terms' if name == 'privacy' else 'privacy'
    return _PAGE.format(title=TITLES[name], other=other, other_title=TITLES[other], body=body_html(name))
