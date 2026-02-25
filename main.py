#!/usr/bin/env python3
"""
PyWord – Duits/Nederlands oefenprogramma
Entry point & hoofdmenu.

Usage:
  python3 main.py           # CLI mode
  python3 main.py --web     # Gradio web UI (http://localhost:7860)
  python3 main.py --web --share  # public Gradio link
"""
import json
import sys
from pathlib import Path

# Make sure project root is on the path when run directly
sys.path.insert(0, str(Path(__file__).parent))

from utils.display import ask, menu, print_header, BOLD, RESET, CYAN, DIM, BLUE, YELLOW, GREEN
from utils.data_loader import total_count, scan_lists
from utils.fuzzy import direction_label as _dir_label

SETTINGS_FILE = Path(__file__).parent / "settings.json"

DEFAULT_SETTINGS: dict = {
    "word_direction":     "de_to_nl",   # de_to_nl | nl_to_de | random
    "sentence_direction": "de_to_nl",   # de_to_nl | nl_to_de | random
    "questions":          10,           # questions per session
    "fill_show_hints":    True,         # show hints in fill-in-blank exercises
    "exam_mode":          False,        # True = silent during, full review at end
}


# ── Settings ──────────────────────────────────────────────────────────────────
def load_settings() -> dict:
    if SETTINGS_FILE.exists():
        try:
            with open(SETTINGS_FILE, encoding="utf-8") as f:
                stored = json.load(f)
            return {**DEFAULT_SETTINGS, **stored}
        except (json.JSONDecodeError, OSError):
            pass
    return DEFAULT_SETTINGS.copy()


def save_settings(settings: dict) -> None:
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(settings, f, ensure_ascii=False, indent=2)


def settings_menu(settings: dict) -> dict:
    while True:
        print(f"\n{BOLD}{CYAN}Instellingen{RESET}")
        print(f"  {BOLD}1{RESET}. Richting woordvertaling:   {YELLOW}{_dir_label(settings['word_direction'])}{RESET}")
        print(f"  {BOLD}2{RESET}. Richting zinvertaling:     {YELLOW}{_dir_label(settings['sentence_direction'])}{RESET}")
        print(f"  {BOLD}3{RESET}. Aantal vragen per sessie:  {YELLOW}{settings['questions']}{RESET}")
        hints_label = "Aan" if settings["fill_show_hints"] else "Uit"
        print(f"  {BOLD}4{RESET}. Hints bij invuloefening:   {YELLOW}{hints_label}{RESET}")
        exam_label = f"\033[31mAan\033[0m" if settings.get("exam_mode") else "Uit"
        print(f"  {BOLD}5{RESET}. Examenmode:                {YELLOW}{exam_label}{RESET}")
        print(f"  {BOLD}0{RESET}. Terug naar hoofdmenu")

        choice = ask("\nJouw keuze: ")

        if choice == "0":
            break

        elif choice == "1":
            direction = menu("Richting woordvertaling:", [
                ("1", "Duits → Nederlands"),
                ("2", "Nederlands → Duits"),
                ("3", "Willekeurig"),
            ])
            settings["word_direction"] = ["de_to_nl", "nl_to_de", "random"][int(direction) - 1]

        elif choice == "2":
            direction = menu("Richting zinvertaling:", [
                ("1", "Duits → Nederlands"),
                ("2", "Nederlands → Duits"),
                ("3", "Willekeurig"),
            ])
            settings["sentence_direction"] = ["de_to_nl", "nl_to_de", "random"][int(direction) - 1]

        elif choice == "3":
            raw = ask("Aantal vragen (5 / 10 / 20 / 0 = alle): ")
            try:
                n = int(raw)
                if n < 0:
                    raise ValueError
                settings["questions"] = n if n != 0 else 9999
            except ValueError:
                print("  Ongeldige invoer.")

        elif choice == "4":
            settings["fill_show_hints"] = not settings["fill_show_hints"]

        elif choice == "5":
            settings["exam_mode"] = not settings.get("exam_mode", False)
            state = "ingeschakeld" if settings["exam_mode"] else "uitgeschakeld"
            print(f"  Examenmode {state}.")

    save_settings(settings)
    return settings



# ── Main menu ────────────────────────────────────────────────────────────────
def splash() -> None:
    print(f"""
{BLUE}╔══════════════════════════════════════════════════════╗
║{RESET}   {BOLD}PyWord{RESET}{BLUE} – Duits / Nederlands oefenprogramma      ║
║{RESET}   {DIM}A2-niveau Duits | Vloeiend Nederlands{RESET}{BLUE}             ║
╚══════════════════════════════════════════════════════╝{RESET}
""")


def main() -> None:
    splash()
    settings = load_settings()

    while True:
        mode_indicator = f" \033[31m[EXAMENMODE]\033[0m" if settings.get("exam_mode") else f" {DIM}[normaal]{RESET}"
        w_count = total_count("words")
        s_count = total_count("sentences")
        f_count = total_count("fill_in_blank")
        w_lists = len(scan_lists("words"))
        s_lists = len(scan_lists("sentences"))
        f_lists = len(scan_lists("fill_in_blank"))
        print(f"\n{BOLD}Hoofdmenu{RESET}{mode_indicator}")
        print(f"  {BOLD}1{RESET}. Woordvertaling          {DIM}({w_count} woorden in {w_lists} lijst(en)){RESET}")
        print(f"  {BOLD}2{RESET}. Zinvertaling            {DIM}({s_count} zinnen in {s_lists} lijst(en)){RESET}")
        print(f"  {BOLD}3{RESET}. Invuloefening           {DIM}({f_count} oefeningen in {f_lists} lijst(en)){RESET}")
        print(f"  {BOLD}s{RESET}. Instellingen")
        print(f"  {BOLD}q{RESET}. Afsluiten")

        choice = ask("\nJouw keuze: ")

        if choice == "1":
            from tests.word_test import run
            run(settings)
        elif choice == "2":
            from tests.sentence_test import run
            run(settings)
        elif choice == "3":
            from tests.fill_in_blank_test import run
            run(settings)
        elif choice == "s":
            settings = settings_menu(settings)
        elif choice in ("q", "quit", "exit"):
            print(f"\n{GREEN}Tot de volgende keer! Veel succes met Duits leren.{RESET}\n")
            sys.exit(0)
        else:
            print(f"  Ongeldige keuze, probeer opnieuw.")


if __name__ == "__main__":
    if "--web" in sys.argv:
        try:
            from web_app import launch
        except ImportError as e:
            print(f"Gradio is niet geïnstalleerd: {e}")
            print("Installeer het met: pip install gradio")
            sys.exit(1)
        share = "--share" in sys.argv
        print("Starting PyWord web interface…")
        launch(share=share)
    else:
        main()
