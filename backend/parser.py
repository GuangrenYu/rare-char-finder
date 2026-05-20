"""Parse natural-language Chinese character descriptions into IDS patterns."""

import re

from .radical_map import resolve_radical


def extract_chinese(text: str) -> list[str]:
    """Extract all CJK characters from text."""
    result = []
    for ch in text:
        if "一" <= ch <= "鿿" or "㐀" <= ch <= "䶿":
            result.append(ch)
    return result


def _normalize(text: str) -> str:
    """Remove filler words to simplify pattern matching."""
    text = re.sub(r"加一个|加个|加上|一个|添个|带个|有个|跟个|和个|个|的|是", "", text)
    return text


def _build_all_ids(op: str, a: str, b: str, idx1: int, idx2: int) -> list[str]:
    """Build IDS patterns from two component strings, trying all combinations
    when components resolve to multiple CJK characters."""
    a = resolve_radical(a)
    b = resolve_radical(b)
    a_chars = extract_chinese(a)
    b_chars = extract_chinese(b)
    results = []
    if not a_chars or not b_chars:
        return results
    for ac in a_chars:
        for bc in b_chars:
            if ac == bc:
                continue
            parts = [ac, bc]
            results.append(op + parts[idx1 - 1] + parts[idx2 - 1])
    return results


# Multi-direction patterns: "左边X右边Y", "上面X下面Y"
MULTI_PATTERNS = [
    (r"左边\s*(\S{1,6})\s*右边\s*(\S{1,6})", "⿰", (1, 2)),
    (r"左面\s*(\S{1,6})\s*右面\s*(\S{1,6})", "⿰", (1, 2)),
    (r"上面\s*(\S{1,6})\s*下面\s*(\S{1,6})", "⿱", (1, 2)),
    (r"上边\s*(\S{1,6})\s*下边\s*(\S{1,6})", "⿱", (1, 2)),
]

# Single-direction patterns: "A位置B"
SINGLE_PATTERNS = [
    # top-bottom
    (r"(\S{1,6})上面\s*(\S{1,6})", "⿱", (1, 2)),
    (r"(\S{1,6})下面\s*(\S{1,6})", "⿱", (1, 2)),
    (r"(\S{1,6})上边\s*(\S{1,6})", "⿱", (1, 2)),
    (r"(\S{1,6})下边\s*(\S{1,6})", "⿱", (1, 2)),
    (r"(\S{1,6})上方\s*(\S{1,6})", "⿱", (1, 2)),
    (r"(\S{1,6})下方\s*(\S{1,6})", "⿱", (1, 2)),
    # left-right: both describe same structure, A is first component, B is second
    (r"(\S{1,6})左边\s*(\S{1,6})", "⿰", (1, 2)),
    (r"(\S{1,6})右边\s*(\S{1,6})", "⿰", (1, 2)),
    (r"(\S{1,6})左面\s*(\S{1,6})", "⿰", (1, 2)),
    (r"(\S{1,6})右面\s*(\S{1,6})", "⿰", (1, 2)),
    (r"(\S{1,6})左侧\s*(\S{1,6})", "⿰", (1, 2)),
    (r"(\S{1,6})右侧\s*(\S{1,6})", "⿰", (1, 2)),
    # surround — try multiple surround operators
    (r"(\S{1,6})里面\s*(\S{1,6})", "⿴", (1, 2)),
    (r"(\S{1,6})中间\s*(\S{1,6})", "⿴", (1, 2)),
    (r"(\S{1,6})里头\s*(\S{1,6})", "⿴", (1, 2)),
    # ambiguous
    (r"(\S{1,6})一个\s*(\S{1,6})", None, (1, 2)),
]

# Passive: "X在Y位置"
PASSIVE_PATTERNS = [
    (r"(\S{1,6})在\s*(\S{1,6})上面", "⿱", (1, 2)),
    (r"(\S{1,6})在\s*(\S{1,6})上边", "⿱", (1, 2)),
    (r"(\S{1,6})在\s*(\S{1,6})下面", "⿱", (2, 1)),
    (r"(\S{1,6})在\s*(\S{1,6})下边", "⿱", (2, 1)),
    (r"(\S{1,6})在\s*(\S{1,6})左边", "⿰", (1, 2)),
    (r"(\S{1,6})在\s*(\S{1,6})右边", "⿰", (2, 1)),
]

DIRECT_IDS_RE = re.compile(
    r"[⿰⿱⿲⿳⿴⿵⿶⿷⿸⿹⿺⿻][一-鿿㐀-䶿]{2,3}"
)


# Surround operators to try when "inside/里面" patterns are used
SURROUND_OPS = ("⿴", "⿵", "⿶", "⿷", "⿸", "⿹", "⿺", "⿻")


def parse_description(text: str) -> list[str]:
    """Parse a natural language description into IDS patterns to search."""
    text = text.strip()
    results: list[str] = []

    # Direct IDS input
    if ids_match := DIRECT_IDS_RE.search(text):
        results.append(ids_match.group())

    # Normalize: remove fillers
    normalized = _normalize(text)

    def _add_ids(op: str, group1: str, group2: str, idx1: int, idx2: int):
        if op is None:
            for candidate_op in ("⿱", "⿰"):
                for ids in _build_all_ids(candidate_op, group1, group2, idx1, idx2):
                    if ids not in results:
                        results.append(ids)
        else:
            for ids in _build_all_ids(op, group1, group2, idx1, idx2):
                if ids not in results:
                    results.append(ids)
                # For surround operators, also try alternatives
                if op == "⿴":
                    for alt_op in SURROUND_OPS[1:]:
                        alt = alt_op + ids[1] + ids[2]
                        if alt not in results:
                            results.append(alt)

    # Try multi-direction patterns
    for pattern, op, (a_idx, b_idx) in MULTI_PATTERNS:
        m = re.search(pattern, normalized)
        if m:
            _add_ids(op, m.group(1), m.group(2), a_idx, b_idx)

    # Try passive patterns
    for pattern, op, (a_idx, b_idx) in PASSIVE_PATTERNS:
        m = re.search(pattern, normalized)
        if m:
            _add_ids(op, m.group(1), m.group(2), a_idx, b_idx)

    # Try single-direction patterns
    for pattern, op, (a_idx, b_idx) in SINGLE_PATTERNS:
        m = re.search(pattern, normalized)
        if m:
            _add_ids(op, m.group(1), m.group(2), a_idx, b_idx)

    # Fallback: component search
    if not results:
        chars = extract_chinese(normalized)
        if len(chars) >= 2:
            for op in ("⿱", "⿰"):
                results.append(op + chars[0] + chars[1])

    return results
