#!/usr/bin/env python3
"""Comprehensive smoke-test suite for PyWord."""
import sys, json
from pathlib import Path

ROOT = Path(__file__).parent
sys.path.insert(0, str(ROOT))

passed = 0
failed = 0

def ok(label):
    global passed
    passed += 1
    print(f"  ✅  {label}")

def fail(label, detail=""):
    global failed
    failed += 1
    print(f"  ❌  {label}  –  {detail}")

def check(cond, label, detail=""):
    if cond:
        ok(label)
    else:
        fail(label, detail)


# ── 1. data_loader ─────────────────────────────────────────────────────────
print("\n── 1. data_loader ──")
from utils.data_loader import scan_lists, list_titles, load_items, total_count, _ALL_LABEL

wl = scan_lists("words")
check(len(wl) >= 1,  "scan_lists('words') found files", f"got {len(wl)}")
check(all(k in wl[0] for k in ("title", "path", "count")),
      "scan_lists metadata keys present")

sl = scan_lists("sentences")
check(len(sl) >= 1, "scan_lists('sentences') found files")

fl = scan_lists("fill_in_blank")
check(len(fl) >= 1, "scan_lists('fill_in_blank') found files")

titles = list_titles("words", include_all=True)
check(isinstance(titles, list), "list_titles returns list")
if len(wl) == 1:
    check(_ALL_LABEL not in titles, "ALL_LABEL omitted when only 1 file")
else:
    check(titles[0] == _ALL_LABEL, "ALL_LABEL first when >1 file")

items_w = load_items("words")
check(len(items_w) > 0, f"load_items('words') → {len(items_w)} items")
check("german" in items_w[0] and "dutch" in items_w[0],
      "word items have german+dutch keys")

items_s = load_items("sentences")
check(len(items_s) > 0, f"load_items('sentences') → {len(items_s)} items")
check("german" in items_s[0] and "dutch" in items_s[0],
      "sentence items have german+dutch keys")

items_f = load_items("fill_in_blank")
check(len(items_f) > 0, f"load_items('fill_in_blank') → {len(items_f)} items")
check("sentence" in items_f[0] and "answer" in items_f[0],
      "fill items have sentence+answer keys")

tc = total_count("words")
check(tc == sum(m["count"] for m in wl), f"total_count consistent: {tc}")

# Load by specific title
first_title = wl[0]["title"]
specific = load_items("words", first_title)
check(len(specific) == wl[0]["count"],
      f"load_items by title '{first_title}' → {len(specific)} items")

# Load with bogus title returns empty
bogus = load_items("words", "DOES_NOT_EXIST_999")
check(len(bogus) == 0, "load_items with unknown title → []")


# ── 2. fuzzy matching ──────────────────────────────────────────────────────
print("\n── 2. fuzzy matching ──")
from utils.fuzzy import match_word, match_sentence

check(match_word("huis", "huis"), "match_word exact")
check(match_word("Huis", "huis"), "match_word case-insensitive")
check(match_word("huis", "huis / woning"), "match_word slash alternative")
check(not match_word("auto", "huis"), "match_word mismatch")
check(match_word("woning", "huis / woning"), "match_word second alternative")
check(match_word("woning", "huis|woning"), "match_word pipe alternative")
check(not match_word("", "huis"), "match_word empty input")

r = match_sentence("Ik ben blij", "Ik ben blij")
check(r["result"] == "correct", "match_sentence exact")

r = match_sentence("Ik ben blij.", "Ik ben blij")
check(r["result"] in ("correct", "almost"), "match_sentence with trailing dot")

r = match_sentence("", "Ik ben blij")
check(r["result"] == "wrong", "match_sentence empty → wrong")

r = match_sentence("totaal verkeerd antwoord xyz", "Ik heb een appel gegeten")
check(r["result"] == "wrong", "match_sentence wildly different → wrong")

# Counter-based overlap: duplicate words should not inflate the score
from utils.fuzzy import _word_overlap
ov = _word_overlap("das ist", "das ist das Haus")
check(ov <= 0.55, f"_word_overlap handles dupes correctly: {ov:.2f} <= 0.55")


# ── 3. display imports ─────────────────────────────────────────────────────
print("\n── 3. display module ──")
from utils.display import (
    ask, show_correct, show_almost, show_partial, show_wrong, show_note,
    print_header, progress_bar, print_score_summary, print_exam_results, menu
)
check(callable(ask), "display.ask callable")
check(callable(print_score_summary), "display.print_score_summary callable")
check(callable(print_exam_results), "display.print_exam_results callable")
check(callable(progress_bar), "display.progress_bar callable")

bar = progress_bar(5, 10)
check("50%" in bar, f"progress_bar(5,10) contains '50%'")


# ── 4. CLI test modules importable ─────────────────────────────────────────
print("\n── 4. CLI test module imports ──")
from tests import word_test, sentence_test, fill_in_blank_test
check(callable(word_test.run), "word_test.run importable")
check(callable(sentence_test.run), "sentence_test.run importable")
check(callable(fill_in_blank_test.run), "fill_in_blank_test.run importable")


# ── 5. centralized fuzzy helpers ──────────────────────────────────────────
print("\n── 5. centralized helpers (fuzzy) ──")
from utils.fuzzy import strip_article, check_word, direction_label

check(strip_article("de hond") == "hond",   "strip 'de hond' → 'hond'")
check(strip_article("het huis") == "huis",  "strip 'het huis' → 'huis'")
check(strip_article("der Hund") == "Hund",  "strip 'der Hund' → 'Hund'")
check(strip_article("das Haus") == "Haus",  "strip 'das Haus' → 'Haus'")
check(strip_article("Katze") == "Katze",    "strip no article → unchanged")

check(check_word("huis", "huis") == "correct",         "check_word exact")
check(check_word("huis", "het huis") == "almost",      "check_word missing article → almost")
check(check_word("het huis", "huis") == "almost",      "check_word extra article → almost")
check(check_word("auto", "het huis") == "wrong",       "check_word mismatch → wrong")

check(direction_label("de_to_nl") == "Duits \u2192 Nederlands", "direction_label de_to_nl")
check(direction_label("nl_to_de") == "Nederlands \u2192 Duits", "direction_label nl_to_de")
check(direction_label("random") == "Willekeurig",               "direction_label random")

check(word_test._resolve_direction("de_to_nl") == "de_to_nl",     "resolve fixed direction")
check(word_test._resolve_direction("random") in ("de_to_nl", "nl_to_de"), "resolve random direction")


# ── 6. fill_in_blank helpers ──────────────────────────────────────────────
print("\n── 6. fill_in_blank helpers ──")
check(fill_in_blank_test._check("dem", "dem") == "correct",        "fill _check exact")
check(fill_in_blank_test._check("Dem", "dem") == "correct",        "fill _check case-insensitive")
check(fill_in_blank_test._check("dem.", "dem") == "correct",       "fill _check trailing dot → correct (normalize strips it)")
check(fill_in_blank_test._check("xyz", "dem") == "wrong",         "fill _check mismatch → wrong")



# ── 7. web_app build ──────────────────────────────────────────────────────
print("\n── 7. web_app build ──")
try:
    from web_app import build_app, _empty_state, _results_md
    from web_app import _check_word_answer
    from web_app import word_start, word_submit, word_next, word_restart
    from web_app import sentence_start, sentence_submit, sentence_next
    from web_app import fill_start, fill_submit, fill_next
    ok("web_app imports successful")
except Exception as e:
    fail("web_app imports", str(e))

try:
    app = build_app()
    ok("build_app() succeeded")
except Exception as e:
    fail("build_app()", str(e))


# ── 8. web state logic ───────────────────────────────────────────────────
print("\n── 8. web state logic ──")
st = _empty_state()
check(st["phase"] == "idle",      "empty state phase = idle")
check(st["partial"] == 0,         "empty state has partial key")
check(st["correct"] == 0,         "empty state correct = 0")
check(st["exam_results"] == [],   "empty state exam_results = []")

check(_check_word_answer("huis", "huis") == "correct",    "web _check_word_answer exact")
check(_check_word_answer("huis", "het huis") == "almost",  "web _check_word_answer article")
check(_check_word_answer("xyz", "het huis") == "wrong",    "web _check_word_answer wrong")


# ── 9. web results markdown ─────────────────────────────────────────────
print("\n── 9. web results markdown ──")
st9 = _empty_state()
st9["total"], st9["correct"], st9["almost"], st9["partial"] = 10, 5, 2, 1
md = _results_md(st9)
check("6.25" in md or "6.2" in md,  "results_md score = 5 + 1.0 + 0.25 = 6.25")
check("Gedeeltelijk" in md,         "results_md shows partial column when >0")

st9b = _empty_state()
st9b["total"], st9b["correct"], st9b["almost"] = 10, 8, 2
md2 = _results_md(st9b)
check("Gedeeltelijk" not in md2,    "results_md hides partial column when 0")
check("9.0" in md2,                 "results_md score = 8 + 1.0 = 9.0")


# ── 10. web word flow simulation ────────────────────────────────────────
print("\n── 10. web word flow ──")
out = word_start(5, "Duits → Nederlands", False, "", wl[0]["title"])
st10 = out[0]
check(st10["phase"] == "running",  "word_start → phase=running")
check(st10["total"] == 5,          "word_start → total=5")
check(len(st10["queue"]) == 4,     "word_start → 4 in queue (1 popped for current)")
check(st10["current"] is not None, "word_start → current set")

# Submit correct answer
correct_answer = st10["current"]["expected"]
out2 = word_submit(correct_answer, st10)
st10b = out2[0]
check(st10b["phase"] == "feedback",  "word_submit correct → phase=feedback")
check(st10b["correct"] == 1,         "word_submit correct → correct=1")
check(st10b["done"] == 1,            "word_submit correct → done=1")

# Next
out3 = word_next(st10b)
st10c = out3[0]
check(st10c["phase"] == "running",  "word_next → phase=running")
check(st10c["current"] is not None, "word_next → new current set")

# Submit wrong answer
out4 = word_submit("TOTALLY_WRONG_XYZ", st10c)
st10d = out4[0]
check(st10d["phase"] == "feedback",      "word_submit wrong → feedback")
check(st10d["done"] == 1,                "wrong answer → done still 1")
check(len(st10d["queue"]) == 4,          "wrong answer → re-queued (was 3, now 4)")


# ── 11. web sentence flow ──────────────────────────────────────────────
print("\n── 11. web sentence flow ──")
out_s = sentence_start(3, "Duits → Nederlands", False, sl[0]["title"])
st11 = out_s[0]
check(st11["phase"] == "running",  "sentence_start → running")
check(st11["total"] == min(3, sl[0]["count"]),
      f"sentence_start → total={st11['total']}")

# Submit exact correct
ans_s = st11["current"]["expected"]
out_s2 = sentence_submit(ans_s, st11)
st11b = out_s2[0]
check(st11b["correct"] == 1,  "sentence_submit exact → correct=1")


# ── 12. web fill flow ─────────────────────────────────────────────────
print("\n── 12. web fill flow ──")
out_f = fill_start(3, True, False, fl[0]["title"])
st12 = out_f[0]
check(st12["phase"] == "running",  "fill_start → running")
check(st12["total"] == min(3, fl[0]["count"]),
      f"fill_start → total={st12['total']}")

ans_f = st12["current"]["expected"]
out_f2 = fill_submit(ans_f, st12)
st12b = out_f2[0]
check(st12b["correct"] == 1,  "fill_submit exact → correct=1")


# ── 13. exam mode skips feedback ──────────────────────────────────────
print("\n── 13. exam mode ──")
out_e = word_start(3, "Duits → Nederlands", True, "", wl[0]["title"])
ste = out_e[0]
check(ste["exam_mode"] == True,  "exam mode flag set")

ans_e = ste["current"]["expected"]
out_e2 = word_submit(ans_e, ste)
ste2 = out_e2[0]
check(ste2["phase"] == "running" or ste2["phase"] == "done",
      "exam submit → running or done (no feedback phase)")
check(ste2["correct"] == 1, "exam submit correct → counted")

# Drain remaining exam questions
while ste2["phase"] != "done":
    a = ste2["current"]["expected"]
    ste2 = word_submit(a, ste2)[0]
check(ste2["phase"] == "done",  "exam session eventually done")
check(ste2["done"] == 3,        "exam all done=3")
check(len(ste2["exam_results"]) == 3, "exam_results has 3 entries")

md_e = _results_md(ste2)
check("Gedetailleerd overzicht" in md_e, "exam results has detailed overview")


# ── 14. data file structure ──────────────────────────────────────────────
print("\n── 14. data file structure ──")
for test_type, folder_name in [("words", "words"), ("sentences", "sentences"),
                                ("fill_in_blank", "fill_in_blank")]:
    folder = ROOT / "data" / folder_name
    check(folder.is_dir(), f"data/{folder_name}/ exists")
    json_files = list(folder.glob("*.json"))
    check(len(json_files) >= 1, f"data/{folder_name}/ has ≥1 JSON file")
    for fp in json_files:
        with open(fp, encoding="utf-8") as f:
            data = json.load(f)
        check("title" in data, f"{fp.name} has 'title' key")
        check("items" in data and isinstance(data["items"], list),
              f"{fp.name} has 'items' list")
        check(len(data["items"]) > 0, f"{fp.name} has >0 items")


# ── Summary ──────────────────────────────────────────────────────────────
print(f"\n{'='*56}")
print(f"  Results:  {passed} passed,  {failed} failed")
print(f"{'='*56}")
sys.exit(1 if failed else 0)
