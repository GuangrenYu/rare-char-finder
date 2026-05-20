"""Character lookup engine using IDS decomposition data and Chinese dictionary."""

import json
import os
import re

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
IDS_PATH = os.path.join(DATA_DIR, "ids.txt")
DICT_DIR = os.path.join(DATA_DIR, "chinese-dictionary", "character")


class LookupEngine:
    def __init__(self):
        self._ids: dict[str, str] = {}
        self._char_to_ids: dict[str, str] = {}
        self._ids_reverse: dict[str, list[str]] = {}
        self._component_index: dict[str, set[str]] = {}
        self._char_base: dict[str, dict] = {}    # char → pinyin, strokes, etc.
        self._char_detail: dict[str, dict] = {}  # char → explanations
        self._loaded = False

    def load(self):
        if self._loaded:
            return
        self._load_ids()
        self._load_chinese_dict()
        self._loaded = True

    def _load_ids(self):
        if not os.path.exists(IDS_PATH):
            raise FileNotFoundError(
                f"IDS data not found at {IDS_PATH}. Run download_data.py first."
            )
        with open(IDS_PATH, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or line.startswith(";;"):
                    continue
                parts = line.split("\t")
                if len(parts) >= 3:
                    codepoint = parts[0]
                    char = parts[1]
                    ids_raw = parts[2]
                    # Strip source tags like [GJK], [G], [J], [K], [V]
                    ids = re.sub(r"\[[GJKV]+\]", "", ids_raw)
                    self._ids[codepoint] = ids
                    self._char_to_ids[char] = ids
                    if ids not in self._ids_reverse:
                        self._ids_reverse[ids] = []
                    self._ids_reverse[ids].append(char)
                    for ch in ids:
                        if "一" <= ch <= "鿿" or "㐀" <= ch <= "䶿":
                            if ch not in self._component_index:
                                self._component_index[ch] = set()
                            self._component_index[ch].add(char)

    @staticmethod
    def _load_ndjson(path: str) -> dict[str, dict]:
        """Load newline-delimited JSON, keyed by 'char' field."""
        result: dict[str, dict] = {}
        if not os.path.exists(path):
            return result
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip().rstrip(",")
                if not line:
                    continue
                try:
                    item = json.loads(line)
                    result[item["char"]] = item
                except (json.JSONDecodeError, KeyError):
                    pass
        return result

    def _load_chinese_dict(self):
        base_path = os.path.join(DICT_DIR, "char_base.json")
        detail_path = os.path.join(DICT_DIR, "char_detail.json")
        if os.path.exists(base_path):
            self._char_base = self._load_ndjson(base_path)
        if os.path.exists(detail_path):
            self._char_detail = self._load_ndjson(detail_path)

    def search_by_ids(self, ids_pattern: str) -> list[str]:
        """Search for characters matching the given IDS pattern."""
        results = []
        for ids, chars in self._ids_reverse.items():
            if ids == ids_pattern:
                results.extend(chars)
        return results

    def search_by_components(
        self, components: list[str], max_results: int = 30
    ) -> list[str]:
        """Search for characters containing ALL specified components."""
        if not components:
            return []
        # Start with the set for the first component
        candidates = self._component_index.get(components[0], set()).copy()
        for comp in components[1:]:
            candidates &= self._component_index.get(comp, set())
        # Sort by stroke count (approximate: prefer fewer components in IDS)
        results = sorted(candidates, key=lambda c: len(self._char_to_ids.get(c, "")))
        return results[:max_results]

    def get_info(self, char: str) -> dict:
        """Get detailed info about a character from the Chinese dictionary."""
        info = {
            "character": char,
            "ids": self._char_to_ids.get(char, ""),
            "unicode": f"U+{ord(char):04X}",
        }

        # Pinyin from char_base
        base = self._char_base.get(char, {})
        if base.get("pinyin"):
            info["pinyin"] = " ".join(base["pinyin"])
        if base.get("strokes"):
            info["strokes"] = base["strokes"]
        if base.get("radicals"):
            info["radical"] = base["radicals"]

        # Definitions from char_detail
        detail = self._char_detail.get(char, {})
        if "pronunciations" in detail:
            all_readings = []
            for pron in detail["pronunciations"]:
                pinyin = pron.get("pinyin", "")
                for exp in pron.get("explanations", []):
                    all_readings.append({
                        "pinyin": pinyin,
                        "definition": exp.get("content", ""),
                    })
            if all_readings:
                info["pinyin"] = all_readings[0]["pinyin"]
                info["definition"] = all_readings[0]["definition"]
                if len(all_readings) > 1:
                    info["alt_readings"] = all_readings[1:6]

        return info
