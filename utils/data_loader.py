"""
Discovers and loads titled JSON data sets from the data/ sub-folders.

Directory layout:
  data/
    words/
      a2_basis.json
      extra_food.json
      …
    sentences/
      a2_basis.json
      …
    fill_in_blank/
      a2_basis.json
      …

Each JSON file has the structure:
  {
    "title": "A2 – Basiswoordenschat",
    "items": [ {…}, {…}, … ]
  }

Users can add new files at any time — they are discovered on each scan.
"""

import json
from pathlib import Path

ROOT = Path(__file__).parent.parent
DATA_DIR = ROOT / "data"

# The three test types and their sub-folder name
TEST_TYPES = {
    "words":         DATA_DIR / "words",
    "sentences":     DATA_DIR / "sentences",
    "fill_in_blank": DATA_DIR / "fill_in_blank",
}

_ALL_LABEL = "📚 Alles (alle lijsten)"


def _ensure_dirs() -> None:
    for d in TEST_TYPES.values():
        d.mkdir(parents=True, exist_ok=True)


def scan_lists(test_type: str) -> list[dict]:
    """
    Return metadata for every JSON file in the given sub-folder.
    Each dict: {"title": str, "path": Path, "count": int}
    Sorted alphabetically by title.
    """
    _ensure_dirs()
    folder = TEST_TYPES[test_type]
    lists: list[dict] = []
    for fp in sorted(folder.glob("*.json")):
        try:
            with open(fp, encoding="utf-8") as f:
                data = json.load(f)
            title = data.get("title", fp.stem)
            count = len(data.get("items", []))
            lists.append({"title": title, "path": fp, "count": count})
        except (json.JSONDecodeError, OSError):
            continue
    return lists


def list_titles(test_type: str, include_all: bool = True) -> list[str]:
    """Return a list of display titles, optionally starting with 'All'."""
    titles = [m["title"] for m in scan_lists(test_type)]
    if include_all and len(titles) > 1:
        return [_ALL_LABEL] + titles
    return titles


def load_items(test_type: str, title: str | None = None) -> list[dict]:
    """
    Load items from a specific titled list, or all lists if title is None / _ALL_LABEL.
    """
    meta = scan_lists(test_type)
    if not meta:
        return []

    if title and title != _ALL_LABEL:
        # Load just the matching file
        for m in meta:
            if m["title"] == title:
                try:
                    with open(m["path"], encoding="utf-8") as f:
                        return json.load(f).get("items", [])
                except (json.JSONDecodeError, OSError):
                    return []
        return []

    # Load ALL files combined
    combined: list[dict] = []
    for m in meta:
        try:
            with open(m["path"], encoding="utf-8") as f:
                combined.extend(json.load(f).get("items", []))
        except (json.JSONDecodeError, OSError):
            continue
    return combined


def total_count(test_type: str) -> int:
    return sum(m["count"] for m in scan_lists(test_type))
