"""Explicit particle selection for generated Korean templates, before HTML escaping.

This does not rewrite prose or infer pronunciations of arbitrary foreign names.
Hangul syllables and Korean readings of terminal digits are supported.
"""
import re
import unicodedata


def josa(word: str, pair: str) -> str:
    pairs = {"은/는", "이/가", "을/를", "과/와", "으로/로", "이며/며", "이/"}
    if pair not in pairs:
        raise ValueError(f"Unsupported particle pair: {pair}")
    if not word:
        return word
    spoken = re.sub(r'[\s\]\)\}〉》」』”’"\']+$', '', unicodedata.normalize('NFC', word))
    if not spoken:
        return word
    last = spoken[-1]
    if last.isascii() and last.isdigit():
        last = "영일이삼사오육칠팔구"[int(last)]
    final = (ord(last) - ord('가')) % 28 if '가' <= last <= '힣' else 0
    consonant, vowel = pair.split('/')
    return word + (vowel if not final or (pair == '으로/로' and final == 8) else consonant)


def ida(word: str) -> str:
    """'~입니다' 대신 해요체 서술격: 받침이 있으면 '이에요', 없으면 '예요'를 붙인다(2026-12-22).
    끝의 괄호 풀이(목(木), 식신제살(食神制殺))는 읽지 않고 그 앞 글자로 판단한다."""
    return word + ida_end(word)


def ida_end(word: str) -> str:
    spoken = re.sub(r'(\([^()]*\))+\s*$', '', unicodedata.normalize('NFC', word or '').strip())
    spoken = re.sub(r'<[^>]+>', '', spoken)
    spoken = re.sub(r'[\s\]\)\}〉》」』”’"\'.]+$', '', spoken)
    if not spoken:
        return '예요'
    last = spoken[-1]
    if last.isascii() and last.isdigit():
        if spoken.endswith('10') or spoken.endswith('00'):
            last = '십'
        else:
            last = "영일이삼사오육칠팔구"[int(last)]
    final = (ord(last) - ord('가')) % 28 if '가' <= last <= '힣' else 0
    return '이에요' if final else '예요'
