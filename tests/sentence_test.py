"""
Sentence translation test (German ↔ Dutch).
Uses fuzzy matching with partial error detection and word-order leniency.
Supports normal mode (re-queue on 'wrong') and exam mode (silent, results at end).
"""
import random

from utils.fuzzy import match_sentence, direction_label
from utils.data_loader import load_items, list_titles
from utils.display import (
    ask, show_correct, show_almost, show_partial, show_wrong, show_note,
    print_header, print_score_summary, print_exam_results,
    BOLD, RESET, DIM, YELLOW
)


def run(settings: dict) -> None:
    # ── Dataset selection ──
    titles = list_titles("sentences")
    if len(titles) > 1:
        print(f"\n{BOLD}Beschikbare zinnenlijsten:{RESET}")
        for i, t in enumerate(titles, 1):
            print(f"  {BOLD}{i}{RESET}. {t}")
        raw = ask("Kies een lijst (nummer): ")
        try:
            choice = titles[int(raw) - 1]
        except (ValueError, IndexError):
            choice = titles[0]
    else:
        choice = titles[0] if titles else None

    sentences = load_items("sentences", choice)
    if not sentences:
        print("Geen zinnen beschikbaar.")
        return

    direction = settings.get("sentence_direction", "de_to_nl")
    n = settings.get("questions", 10)
    exam_mode = settings.get("exam_mode", False)

    sample = random.sample(sentences, min(n, len(sentences)))
    mode_label = "EXAMEN" if exam_mode else "NORMAAL"
    print_header(
        f"Zinvertaling – {direction_label(direction)}  [{mode_label}]",
        len(sample),
    )
    print("  (Fuzzy beoordeling: kleine fouten en woordvolgorde worden soepel beoordeeld)\n")

    if exam_mode:
        _run_exam(sample, direction)
    else:
        _run_normal(sample, direction)


# ── Normal mode ───────────────────────────────────────────────────────────────

def _run_normal(sample: list[dict], direction: str) -> None:
    """Instant feedback; 'wrong' answers are re-queued until correctly answered."""
    total_unique = len(sample)
    queue: list[tuple[dict, str]] = [
        (item, _resolve_direction(direction)) for item in sample
    ]
    done    = 0
    correct = 0
    almost  = 0
    partial = 0

    print(f"  {DIM}Foute zinnen komen terug totdat je ze allemaal (bijna) goed hebt.{RESET}\n")

    attempt = 0
    while queue:
        item, d = queue.pop(0)
        attempt += 1

        question, expected, lang_q, lang_a = _build_question(item, d)

        print(f"\n[{done}/{total_unique} klaar | nog {len(queue) + 1} in wachtrij]")
        print(f"  {lang_q}:")
        print(f"  {BOLD}{question}{RESET}")
        answer = ask(f"  {lang_a}: ")

        result = match_sentence(answer, expected)
        outcome = result["result"]

        if outcome == "correct":
            show_correct()
            correct += 1
            done += 1
        elif outcome == "almost":
            show_almost(result["feedback"])
            print(f"  Verwacht: {expected}")
            almost += 1
            done += 1
        elif outcome == "partial":
            show_partial(result["feedback"])
            print(f"  Verwacht: {expected}")
            partial += 1
            done += 1
        else:
            show_wrong(result["feedback"])
            print(f"  Verwacht: {expected}")
            if queue:
                insert_at = random.randint(0, len(queue))
                queue.insert(insert_at, (item, _resolve_direction(direction)))
            else:
                queue.append((item, _resolve_direction(direction)))

        if item.get("notes"):
            show_note(item["notes"])

    print(f"\n  {DIM}Totaal beurten: {attempt}  (unieke zinnen: {total_unique}){RESET}")
    print_score_summary(correct, almost, total_unique, partial=partial)


# ── Exam mode ─────────────────────────────────────────────────────────────────

def _run_exam(sample: list[dict], direction: str) -> None:
    """Silent mode; collect all answers and show detailed review at the end."""
    total = len(sample)
    print(f"  {YELLOW}Examenmode: geen feedback tijdens de toets.{RESET}\n")

    results: list[dict] = []

    for i, item in enumerate(sample, 1):
        d = _resolve_direction(direction)
        question, expected, lang_q, lang_a = _build_question(item, d)

        print(f"[{i}/{total}]  {lang_q}:")
        print(f"  {BOLD}{question}{RESET}")
        answer = ask(f"  {lang_a}: ")

        result = match_sentence(answer, expected)
        results.append({
            "question":  question,
            "lang_q":    lang_q,
            "lang_a":    lang_a,
            "expected":  expected,
            "given":     answer,
            "outcome":   result["result"],
            "feedback":  result["feedback"],
            "notes":     item.get("notes", ""),
        })
        print(f"  {DIM}({i}/{total}){RESET}")

    print_exam_results(results)


# ── Shared helpers ────────────────────────────────────────────────────────────

def _resolve_direction(direction: str) -> str:
    if direction == "random":
        return random.choice(["de_to_nl", "nl_to_de"])
    return direction


def _build_question(item: dict, d: str) -> tuple[str, str, str, str]:
    if d == "de_to_nl":
        return item["german"], item["dutch"], "Duits", "Nederlands"
    return item["dutch"], item["german"], "Nederlands", "Duits"
