"""
Terminal display helpers using ANSI colour codes.
No external dependencies required.
"""

# ── ANSI codes ────────────────────────────────────────────────────────────────
RESET  = "\033[0m"
BOLD   = "\033[1m"
DIM    = "\033[2m"

GREEN  = "\033[32m"
YELLOW = "\033[33m"
RED    = "\033[31m"
CYAN   = "\033[36m"
BLUE   = "\033[34m"
MAGENTA = "\033[35m"
WHITE  = "\033[37m"


# ── Primitives ────────────────────────────────────────────────────────────────
def _c(colour: str, text: str) -> str:
    return f"{colour}{text}{RESET}"


def ask(prompt: str) -> str:
    try:
        return input(f"{CYAN}{prompt}{RESET}").strip()
    except (KeyboardInterrupt, EOFError):
        print()
        return ""


# ── Feedback ──────────────────────────────────────────────────────────────────
def show_correct(msg: str = "Correct! ✓") -> None:
    print(_c(GREEN + BOLD, f"  ✅  {msg}"))


def show_almost(msg: str = "Bijna goed!") -> None:
    print(_c(YELLOW + BOLD, f"  🟡  {msg}"))


def show_partial(msg: str = "Gedeeltelijk correct.") -> None:
    print(_c(YELLOW, f"  🟠  {msg}"))


def show_wrong(msg: str = "Niet correct.") -> None:
    print(_c(RED, f"  ❌  {msg}"))


def show_note(msg: str) -> None:
    print(_c(DIM, f"  💡 {msg}"))


# ── Layout ────────────────────────────────────────────────────────────────────
def print_header(title: str, total: int) -> None:
    width = 56
    border = "─" * width
    print(f"\n{BLUE}┌{border}┐{RESET}")
    print(f"{BLUE}│{RESET}  {BOLD}{title:<{width - 2}}{RESET}{BLUE}│{RESET}")
    print(f"{BLUE}│{RESET}  {DIM}{total} vragen{' ' * (width - 10 - len(str(total)))}{RESET}{BLUE}│{RESET}")
    print(f"{BLUE}└{border}┘{RESET}")


def progress_bar(current: int, total: int, width: int = 30) -> str:
    if total == 0:
        return _c(DIM, f"  [{'░' * width}] 0%")
    filled = int(width * current / total)
    bar = "█" * filled + "░" * (width - filled)
    pct = int(100 * current / total)
    return _c(DIM, f"  [{bar}] {pct}%")


def print_score_summary(correct: int, almost: int, total: int, partial: int = 0) -> None:
    width = 56
    border = "─" * width
    score_points = correct + 0.5 * almost + 0.25 * partial
    pct = int(100 * score_points / total) if total else 0

    if pct >= 80:
        colour = GREEN + BOLD
        grade  = "Uitstekend! 🎉"
    elif pct >= 60:
        colour = YELLOW + BOLD
        grade  = "Goed gedaan! 👍"
    else:
        colour = RED + BOLD
        grade  = "Blijf oefenen! 💪"

    print(f"\n{BLUE}┌{border}┐{RESET}")
    print(f"{BLUE}│{RESET}  {BOLD}{'Resultaten':<{width - 2}}{RESET}{BLUE}│{RESET}")
    print(f"{BLUE}├{border}┤{RESET}")
    print(f"{BLUE}│{RESET}  {_fmt_line('Correct',  correct,  GREEN,  width)}{BLUE}│{RESET}")
    if almost > 0:
        print(f"{BLUE}│{RESET}  {_fmt_line('Bijna goed',  almost,  YELLOW, width)}{BLUE}│{RESET}")
    if partial > 0:
        print(f"{BLUE}│{RESET}  {_fmt_line('Gedeeltelijk', partial, YELLOW, width)}{BLUE}│{RESET}")
    wrong = total - correct - almost - partial
    print(f"{BLUE}│{RESET}  {_fmt_line('Fout', wrong, RED, width)}{BLUE}│{RESET}")
    print(f"{BLUE}├{border}┤{RESET}")
    score_str = f"Score: {score_points:.1f}/{total}  ({pct}%)"
    print(f"{BLUE}│{RESET}  {colour}{score_str:<{width - 2}}{RESET}{BLUE}│{RESET}")
    print(f"{BLUE}│{RESET}  {colour}{grade:<{width - 2}}{RESET}{BLUE}│{RESET}")
    print(f"{BLUE}└{border}┘{RESET}\n")


def _fmt_line(label: str, count: int, colour: str, width: int) -> str:
    text = f"{label}: {count}"
    padding = width - 2 - len(text)
    return f"{colour}{text}{RESET}{' ' * padding}"


def print_exam_results(results: list[dict]) -> None:
    """
    Print a full per-question breakdown after an exam session.

    Each entry in `results` must contain:
      question  – the question shown to the user
      lang_q    – language label for the question (e.g. 'Duits')
      lang_a    – language label for the answer   (e.g. 'Nederlands')
      expected  – the correct answer
      given     – what the user typed
      outcome   – 'correct' | 'almost' | 'partial' | 'wrong'
    Optional keys: feedback (str), notes (str)
    """
    total   = len(results)
    correct = sum(1 for r in results if r["outcome"] == "correct")
    almost  = sum(1 for r in results if r["outcome"] == "almost")
    partial = sum(1 for r in results if r["outcome"] == "partial")

    width  = 56
    border = "─" * width

    print(f"\n{BLUE}┌{border}┐{RESET}")
    print(f"{BLUE}│{RESET}  {BOLD}{'Examen – Uitgebreid overzicht':<{width - 2}}{RESET}{BLUE}│{RESET}")
    print(f"{BLUE}└{border}┘{RESET}")

    for i, r in enumerate(results, 1):
        outcome = r["outcome"]
        if outcome == "correct":
            marker     = f"{GREEN}✅{RESET}"
            ans_colour = GREEN
        elif outcome == "almost":
            marker     = f"{YELLOW}🟡{RESET}"
            ans_colour = YELLOW
        elif outcome == "partial":
            marker     = f"{YELLOW}🟠{RESET}"
            ans_colour = YELLOW
        else:
            marker     = f"{RED}❌{RESET}"
            ans_colour = RED

        lang_q   = r.get("lang_q",   "Vraag")
        lang_a   = r.get("lang_a",   "Antwoord")
        question = r.get("question", "")
        given    = r.get("given",    "") or f"{DIM}(leeg){RESET}"
        expected = r.get("expected", "")

        print(f"\n  {marker}  {DIM}[{i}/{total}]{RESET}  {lang_q}: {BOLD}{question}{RESET}")

        if outcome in ("correct", "almost"):
            # Just confirm the answer they gave
            print(f"       {lang_a}: {ans_colour}{given}{RESET}")
            if outcome == "almost":
                print(f"       {DIM}Volledig antwoord: {expected}{RESET}")
        else:
            print(f"       Jouw antwoord:  {RED}{given}{RESET}")
            print(f"       Juist antwoord: {GREEN}{expected}{RESET}")

        if r.get("feedback"):
            print(f"       {DIM}{r['feedback']}{RESET}")
        if r.get("notes"):
            print(f"       💡 {DIM}{r['notes']}{RESET}")

    print()
    print_score_summary(correct, almost, total, partial=partial)


def menu(title: str, options: list[tuple[str, str]]) -> str:
    """
    Show a numbered menu and return the chosen key.
    options: list of (key, label) tuples.
    """
    print(f"\n{BOLD}{CYAN}{title}{RESET}")
    for key, label in options:
        print(f"  {BOLD}{key}{RESET}. {label}")
    while True:
        choice = ask("\nJouw keuze: ")
        if not choice:
            # User pressed Ctrl-C / Ctrl-D — return first key as safe default
            return options[0][0] if options else ""
        for key, _ in options:
            if choice == key:
                return key
        print(_c(RED, "  Ongeldige keuze, probeer opnieuw."))
