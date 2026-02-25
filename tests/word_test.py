"""
Word translation test (German ↔ Dutch).
Supports two modes:
  - Normal: instant feedback; wrong answers are re-queued until answered correctly.
  - Exam:   silent during the test; full scored review shown at the end.
"""
import random

from utils.fuzzy import check_word, direction_label
from utils.data_loader import load_items, list_titles
from utils.display import (
    ask, show_correct, show_almost, show_wrong, show_note,
    print_header, print_score_summary, print_exam_results,
    BOLD, RESET, DIM, YELLOW, CYAN, GREEN, RED
)


def run(settings: dict) -> None:
    # ── Dataset selection ──
    titles = list_titles("words")
    if len(titles) > 1:
        print(f"\n{BOLD}Beschikbare woordenlijsten:{RESET}")
        for i, t in enumerate(titles, 1):
            print(f"  {BOLD}{i}{RESET}. {t}")
        raw = ask("Kies een lijst (nummer): ")
        try:
            choice = titles[int(raw) - 1]
        except (ValueError, IndexError):
            choice = titles[0]
    else:
        choice = titles[0] if titles else None

    words = load_items("words", choice)
    direction = settings.get("word_direction", "de_to_nl")
    n = settings.get("questions", 10)
    exam_mode = settings.get("exam_mode", False)

    category_filter = settings.get("category_filter")
    if category_filter:
        words = [w for w in words if w.get("category") == category_filter]

    if not words:
        print("Geen woorden beschikbaar met het huidige filter.")
        return

    sample = random.sample(words, min(n, len(words)))
    mode_label = "EXAMEN" if exam_mode else "NORMAAL"
    print_header(
        f"Woordvertaling – {direction_label(direction)}  [{mode_label}]",
        len(sample),
    )

    if exam_mode:
        _run_exam(sample, direction)
    else:
        _run_normal(sample, direction)


# ── Normal mode ───────────────────────────────────────────────────────────────

def _run_normal(sample: list[dict], direction: str) -> None:
    """
    Interactive mode with instant feedback.
    Wrong answers are shuffled back into the remaining queue until
    every word has been answered correctly at least once.
    """
    total_unique = len(sample)
    # Queue: list of (item, resolved_direction) pairs
    queue: list[tuple[dict, str]] = [
        (item, _resolve_direction(direction)) for item in sample
    ]
    done = 0        # unique words answered correctly (or 'almost')
    correct = 0
    almost  = 0

    print(f"  {DIM}Fout beantwoorde woorden komen terug totdat je ze allemaal juist hebt.{RESET}\n")

    attempt = 0
    while queue:
        item, d = queue.pop(0)
        attempt += 1

        question, expected, lang_q, lang_a = _build_question(item, d)

        print(f"\n[{done}/{total_unique} klaar | nog {len(queue) + 1} in wachtrij]")
        print(f"  {lang_q}: {BOLD}{question}{RESET}")
        answer = ask(f"  {lang_a}: ")

        outcome = check_word(answer, expected)

        if outcome == "correct":
            show_correct()
            correct += 1
            done += 1
        elif outcome == "almost":
            show_almost(f"Acceptabel! Volledig antwoord: {expected}")
            almost += 1
            done += 1
        else:
            show_wrong(f"Juist antwoord: {BOLD}{expected}{RESET}")
            # Re-insert at a random position among the remaining items
            if queue:
                insert_at = random.randint(0, len(queue))
                queue.insert(insert_at, (item, _resolve_direction(direction)))
            else:
                queue.append((item, _resolve_direction(direction)))

    print(f"\n  {DIM}Totaal beurten: {attempt}  (unieke woorden: {total_unique}){RESET}")
    print_score_summary(correct, almost, total_unique)


# ── Exam mode ─────────────────────────────────────────────────────────────────

def _run_exam(sample: list[dict], direction: str) -> None:
    """
    Exam mode: no feedback given during the test.
    A detailed results overview is printed at the end.
    """
    total = len(sample)
    print(f"  {YELLOW}Examenmode: geen feedback tijdens de toets.{RESET}")
    print(f"  {DIM}Beantwoord alle {total} vragen en zie je score aan het einde.{RESET}\n")

    results: list[dict] = []

    for i, item in enumerate(sample, 1):
        d = _resolve_direction(direction)
        question, expected, lang_q, lang_a = _build_question(item, d)

        print(f"[{i}/{total}]  {lang_q}: {BOLD}{question}{RESET}")
        answer = ask(f"  {lang_a}: ")

        outcome = check_word(answer, expected)
        fb = ""
        if outcome == "almost":
            fb = f"Acceptabel, maar artikelfout."
        elif outcome == "wrong":
            fb = f"Niet correct."
        results.append({
            "question":  question,
            "lang_q":    lang_q,
            "lang_a":    lang_a,
            "expected":  expected,
            "given":     answer,
            "outcome":   outcome,
            "feedback":  fb,
        })

        # Silent: just advance (show subtle position marker)
        print(f"  {DIM}({i}/{total}){RESET}")

    print_exam_results(results)


# ── Shared helpers ────────────────────────────────────────────────────────────

def _resolve_direction(direction: str) -> str:
    if direction == "random":
        return random.choice(["de_to_nl", "nl_to_de"])
    return direction


def _build_question(item: dict, d: str) -> tuple[str, str, str, str]:
    """Return (question_text, expected_answer, question_lang_label, answer_lang_label)."""
    if d == "de_to_nl":
        return item["german"], item["dutch"], "Duits", "Nederlands"
    return item["dutch"], item["german"], "Nederlands", "Duits"
