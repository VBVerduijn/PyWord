"""
Fill-in-the-blank test (German sentences, mostly grammar-focused).
Supports normal mode (re-queue on wrong) and exam mode (silent, results at end).
"""
import random

from utils.fuzzy import match_word
from utils.data_loader import load_items, list_titles
from utils.display import (
    ask, show_correct, show_wrong, show_almost, show_note,
    print_header, print_score_summary, print_exam_results,
    BOLD, RESET, DIM, YELLOW
)


def _check(given: str, expected: str) -> str:
    """Return 'correct' or 'wrong'. match_word already normalises punctuation/case."""
    if match_word(given, expected):
        return "correct"
    return "wrong"


def run(settings: dict) -> None:
    # ── Dataset selection ──
    titles = list_titles("fill_in_blank")
    if len(titles) > 1:
        print(f"\n{BOLD}Beschikbare invuloefeningen:{RESET}")
        for i, t in enumerate(titles, 1):
            print(f"  {BOLD}{i}{RESET}. {t}")
        raw = ask("Kies een lijst (nummer): ")
        try:
            choice = titles[int(raw) - 1]
        except (ValueError, IndexError):
            choice = titles[0]
    else:
        choice = titles[0] if titles else None

    items = load_items("fill_in_blank", choice)
    if not items:
        print("Geen oefeningen beschikbaar.")
        return

    n = settings.get("questions", 10)
    show_hints = settings.get("fill_show_hints", True)
    exam_mode  = settings.get("exam_mode", False)

    sample = random.sample(items, min(n, len(items)))
    mode_label = "EXAMEN" if exam_mode else "NORMAAL"
    print_header(f"Invuloefening (Duits)  [{mode_label}]", len(sample))
    print("  Vul het ontbrekende woord of de ontbrekende woorden in.\n")

    if exam_mode:
        _run_exam(sample, show_hints)
    else:
        _run_normal(sample, show_hints)


# ── Normal mode ───────────────────────────────────────────────────────────────

def _run_normal(sample: list[dict], show_hints: bool) -> None:
    """Instant feedback; wrong answers are re-queued until answered correctly."""
    total_unique = len(sample)
    queue = list(sample)
    done    = 0
    correct = 0

    print(f"  {DIM}Foute antwoorden komen terug totdat je ze allemaal juist hebt.{RESET}\n")

    attempt = 0
    while queue:
        item = queue.pop(0)

        attempt += 1

        print(f"\n[{done}/{total_unique} klaar | nog {len(queue) + 1} in wachtrij]")
        print(f"  {BOLD}{item['sentence']}{RESET}")

        if item.get("dutch_translation"):
            print(f"  NL: {item['dutch_translation']}")
        if show_hints and item.get("hint"):
            print(f"  Hint: {item['hint']}")

        answer = ask("  Antwoord: ")
        outcome = _check(answer, item["answer"])

        if outcome == "correct":
            show_correct()
            correct += 1
            done += 1
        else:
            show_wrong(f"Juist antwoord: {BOLD}{item['answer']}{RESET}")
            if not show_hints and item.get("hint"):
                show_note(f"Hint: {item['hint']}")
            if queue:
                insert_at = random.randint(0, len(queue))
                queue.insert(insert_at, item)
            else:
                queue.append(item)

    print(f"\n  {DIM}Totaal beurten: {attempt}  (unieke oefeningen: {total_unique}){RESET}")
    print_score_summary(correct, 0, total_unique)


# ── Exam mode ─────────────────────────────────────────────────────────────────

def _run_exam(sample: list[dict], show_hints: bool) -> None:
    """Silent mode; show detailed review at the end."""
    total = len(sample)
    print(f"  {YELLOW}Examenmode: geen feedback tijdens de toets.{RESET}\n")

    results: list[dict] = []

    for i, item in enumerate(sample, 1):
        print(f"[{i}/{total}]  {BOLD}{item['sentence']}{RESET}")
        if item.get("dutch_translation"):
            print(f"  NL: {item['dutch_translation']}")
        if show_hints and item.get("hint"):
            print(f"  Hint: {item['hint']}")

        answer = ask("  Antwoord: ")
        outcome = _check(answer, item["answer"])
        fb = "" if outcome == "correct" else "Niet correct."

        results.append({
            "question":  item["sentence"],
            "lang_q":    "Zin",
            "lang_a":    "Antwoord",
            "expected":  item["answer"],
            "given":     answer,
            "outcome":   outcome,
            "feedback":  fb,
            "notes":     item.get("hint", ""),
        })
        print(f"  {DIM}({i}/{total}){RESET}")

    print_exam_results(results)



