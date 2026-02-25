"""
PyWord – Gradio web interface
Launch:   python3 main.py --web
Direct:   python3 web_app.py
"""
import sys
import random
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import gradio as gr
from utils.fuzzy import match_word, match_sentence, strip_article, check_word as _check_word_answer
from utils.data_loader import list_titles, load_items, _ALL_LABEL

# ─────────────────────────────────────────────────────────────────────────────
# Shared state helpers
# ─────────────────────────────────────────────────────────────────────────────


def _resolve_dir(direction: str) -> str:
    if direction == "Willekeurig":
        return random.choice(["Duits → Nederlands", "Nederlands → Duits"])
    return direction


def _empty_state() -> dict:
    return {
        "phase":        "idle",   # idle | running | feedback | done
        "queue":        [],
        "total":        0,
        "done":         0,
        "correct":      0,
        "almost":       0,
        "partial":      0,
        "exam_mode":    False,
        "exam_results": [],
        "current":      None,
    }


def _progress_md(state: dict) -> str:
    if state["phase"] not in ("running", "feedback"):
        return ""
    total    = state["total"]
    done     = state["done"]
    in_queue = len(state["queue"])
    pct      = int(100 * done / total) if total else 0
    filled   = int(20 * done / total) if total else 0
    bar      = "\u2588" * filled + "\u2591" * (20 - filled)
    badge    = " \u2014 \U0001f4cb **EXAMENMODE**" if state["exam_mode"] else ""
    return (
        f"`{bar}` **{done}/{total}** klaar \u00b7 {in_queue} in wachtrij{badge}"
    )


def _results_md(state: dict) -> str:
    total   = state["total"]
    correct = state["correct"]
    almost  = state["almost"]
    partial = state.get("partial", 0)
    wrong   = total - correct - almost - partial
    score   = correct + 0.5 * almost + 0.25 * partial
    pct     = int(100 * score / total) if total else 0

    grade = ("\U0001f389 Uitstekend!" if pct >= 80
             else "\U0001f44d Goed gedaan!" if pct >= 60
             else "\U0001f4aa Blijf oefenen!")

    lines = [
        f"## {grade}",
        f"**Score: {score:.1f} / {total} ({pct}%)**",
        "",
    ]

    if partial:
        lines += [
            f"| \u2705 Correct | \U0001f7e1 Bijna goed | \U0001f7e0 Gedeeltelijk | \u274c Fout |",
            f"|-----------|--------------|----------------|--------|",
            f"| {correct} | {almost} | {partial} | {wrong} |",
        ]
    else:
        lines += [
            f"| \u2705 Correct | \U0001f7e1 Bijna goed | \u274c Fout |",
            f"|-----------|--------------|--------|",
            f"| {correct} | {almost} | {wrong} |",
        ]

    results = state.get("exam_results", [])
    if results and state.get("exam_mode"):
        lines += ["", "---", "### Gedetailleerd overzicht", ""]
        for r in results:
            icon = {"correct": "\u2705", "almost": "\U0001f7e1", "wrong": "\u274c",
                    "partial": "\U0001f7e0"}.get(r.get("outcome", "wrong"), "\u2753")
            lines.append(f"**{icon} {r.get('lang_q', '')}:** {r['question']}")
            if r.get("outcome") in ("correct", "almost"):
                lines.append(f"&nbsp;&nbsp;Jouw antwoord: `{r['given']}`")
                if r.get("outcome") == "almost":
                    lines.append(f"&nbsp;&nbsp;Volledig antwoord: `{r['expected']}`")
            elif r.get("outcome") == "partial":
                lines.append(f"&nbsp;&nbsp;Jouw antwoord: `{r['given']}`")
                lines.append(f"&nbsp;&nbsp;Volledig antwoord: `{r['expected']}`")
            else:
                lines.append(f"&nbsp;&nbsp;Jouw antwoord: ~~{r['given'] or '(leeg)'}~~")
                lines.append(f"&nbsp;&nbsp;Juist antwoord: **`{r['expected']}`**")
            if r.get("feedback"):
                lines.append(f"&nbsp;&nbsp;*{r['feedback']}*")
            if r.get("notes"):
                lines.append(f"&nbsp;&nbsp;\U0001f4a1 {r['notes']}")
            lines.append("")

    return "\n".join(lines)


# ─────────────────────────────────────────────────────────────────────────────
# Output tuple helpers  (one per tab, same 11-slot contract)
# ─────────────────────────────────────────────────────────────────────────────

def _out(state: dict, *,
         feedback: str = "",
         feedback_visible: bool = False,
         next_visible: bool = False,
         submit_interactive: bool = True,
         answer_value: str = "",
         answer_interactive: bool = True) -> tuple:
    phase = state.get("phase", "idle")
    current = state.get("current") or {}
    lang_a  = current.get("lang_a", "Antwoord")

    return (
        state,
        gr.update(visible=phase == "idle"),
        gr.update(visible=phase in ("running", "feedback")),
        gr.update(visible=phase == "done"),
        _progress_md(state),
        _question_md_for(state),
        gr.update(value=answer_value,
                  label=lang_a,
                  interactive=answer_interactive),
        gr.update(value=feedback, visible=feedback_visible),
        gr.update(interactive=submit_interactive,
                  visible=not next_visible),
        gr.update(visible=next_visible),
        _results_md(state),
    )


def _question_md_for(state: dict) -> str:
    cur = state.get("current")
    if not cur:
        return ""
    lang_q   = cur.get("lang_q", "Vraag")
    question = cur.get("question", "")
    extra    = cur.get("extra", "")
    return f"**{lang_q}**\n\n## {question}" + (f"\n\n{extra}" if extra else "")


# ─────────────────────────────────────────────────────────────────────────────
# WORD TEST
# ─────────────────────────────────────────────────────────────────────────────

def _word_current(state: dict) -> None:
    entry = state["queue"].pop(0)
    item, d = entry["item"], entry["dir"]
    if d == "Duits \u2192 Nederlands":
        q, exp, lq, la = item["german"], item["dutch"], "\U0001f1e9\U0001f1ea Duits", "\U0001f1f3\U0001f1f1 Nederlands"
    else:
        q, exp, lq, la = item["dutch"], item["german"], "\U0001f1f3\U0001f1f1 Nederlands", "\U0001f1e9\U0001f1ea Duits"
    state["current"] = dict(question=q, expected=exp, lang_q=lq, lang_a=la,
                            item=item, dir=d)


def word_start(n, direction, exam_mode, category, dataset) -> tuple:
    data = load_items("words", dataset if dataset else None)
    if category:
        data = [w for w in data if w.get("category") == category]
    if not data:
        data = load_items("words")
    sample = random.sample(data, min(int(n), len(data)))
    state = _empty_state()
    state["exam_mode"]  = exam_mode
    state["total"]      = len(sample)
    if not sample:
        state["phase"] = "done"
        return _out(state)
    state["queue"]      = [{"item": it, "dir": _resolve_dir(direction)}
                           for it in sample]
    state["phase"]      = "running"
    _word_current(state)
    return _out(state)


def word_submit(answer: str, state: dict) -> tuple:
    if state.get("phase") not in ("running",) or not state.get("current"):
        return _out(state)

    cur      = state["current"]
    expected = cur["expected"]
    outcome  = _check_word_answer(answer, expected)
    exam     = state["exam_mode"]

    state["exam_results"].append(dict(
        question=cur["question"], lang_q=cur["lang_q"], lang_a=cur["lang_a"],
        expected=expected, given=answer, outcome=outcome,
        notes=cur["item"].get("category", ""),
    ))

    if outcome in ("correct", "almost"):
        state["correct" if outcome == "correct" else "almost"] += 1

    if exam:
        state["done"] += 1
        if state["queue"]:
            _word_current(state)
        else:
            state["phase"] = "done"
        return _out(state)

    # Normal mode
    if outcome in ("correct", "almost"):
        state["done"] += 1
    else:
        q = state["queue"]
        q.insert(random.randint(0, len(q)), {"item": cur["item"], "dir": cur["dir"]})

    # Always show feedback first, even for the last item
    state["phase"] = "feedback"
    if outcome == "correct":
        fb = "\u2705 **Correct!**"
    elif outcome == "almost":
        fb = f"\U0001f7e1 **Bijna goed!** Volledig antwoord: `{expected}`"
    else:
        fb = f"\u274c **Fout.** Juist antwoord: **`{expected}`** \u2014 komt terug in de wachtrij"
    return _out(state, feedback=fb, feedback_visible=True,
                next_visible=True, submit_interactive=False,
                answer_value=answer)


def word_next(state: dict) -> tuple:
    if state.get("phase") != "feedback":
        return _out(state)
    if not state["queue"]:
        state["phase"] = "done"
        return _out(state)
    state["phase"] = "running"
    _word_current(state)
    return _out(state)


def word_enter(answer: str, state: dict) -> tuple:
    """Enter key: submit if running, advance if feedback."""
    if state.get("phase") == "feedback":
        return word_next(state)
    return word_submit(answer, state)


def word_next_smart(answer: str, state: dict) -> tuple:
    """Next button: auto-check first if still in running phase."""
    if state.get("phase") == "running":
        return word_submit(answer, state)
    return word_next(state)


def word_stop(state: dict) -> tuple:
    """Stop button: in exam mode show results so far, otherwise reset."""
    if state.get("exam_mode") and state.get("exam_results"):
        state["phase"] = "done"
        state["total"] = state["done"] + len(state.get("queue", []))
        return _out(state)
    return _out(_empty_state())


def word_restart(state: dict) -> tuple:
    return _out(_empty_state())


# ─────────────────────────────────────────────────────────────────────────────
# SENTENCE TEST
# ─────────────────────────────────────────────────────────────────────────────

def _sentence_current(state: dict) -> None:
    entry = state["queue"].pop(0)
    item, d = entry["item"], entry["dir"]
    if d == "Duits \u2192 Nederlands":
        q, exp, lq, la = item["german"], item["dutch"], "\U0001f1e9\U0001f1ea Duits", "\U0001f1f3\U0001f1f1 Nederlands"
    else:
        q, exp, lq, la = item["dutch"], item["german"], "\U0001f1f3\U0001f1f1 Nederlands", "\U0001f1e9\U0001f1ea Duits"
    state["current"] = dict(question=q, expected=exp, lang_q=lq, lang_a=la,
                            item=item, dir=d)


def sentence_start(n, direction, exam_mode, dataset) -> tuple:
    data = load_items("sentences", dataset if dataset else None)
    if not data:
        data = load_items("sentences")
    sample = random.sample(data, min(int(n), len(data)))
    state  = _empty_state()
    state["exam_mode"] = exam_mode
    state["total"]     = len(sample)
    if not sample:
        state["phase"] = "done"
        return _out(state)
    state["queue"]     = [{"item": it, "dir": _resolve_dir(direction)}
                          for it in sample]
    state["phase"]     = "running"
    _sentence_current(state)
    return _out(state)


def sentence_submit(answer: str, state: dict) -> tuple:
    if state.get("phase") not in ("running",) or not state.get("current"):
        return _out(state)

    cur      = state["current"]
    expected = cur["expected"]
    result   = match_sentence(answer, expected)
    outcome  = result["result"]
    exam     = state["exam_mode"]

    state["exam_results"].append(dict(
        question=cur["question"], lang_q=cur["lang_q"], lang_a=cur["lang_a"],
        expected=expected, given=answer, outcome=outcome,
        feedback=result["feedback"],
        notes=cur["item"].get("notes", ""),
    ))

    if outcome == "correct":
        state["correct"] += 1
    elif outcome == "almost":
        state["almost"] += 1
    elif outcome == "partial":
        state["partial"] += 1

    if exam:
        state["done"] += 1
        if state["queue"]:
            _sentence_current(state)
        else:
            state["phase"] = "done"
        return _out(state)

    # Normal mode
    if outcome in ("correct", "almost", "partial"):
        state["done"] += 1
    else:
        q = state["queue"]
        q.insert(random.randint(0, len(q)), {"item": cur["item"], "dir": cur["dir"]})

    # Always show feedback first, even for the last item
    state["phase"] = "feedback"
    if outcome == "correct":
        fb = "\u2705 **Correct!**"
    elif outcome == "almost":
        fb = (f"\U0001f7e1 **Bijna goed!** {result['feedback']}\n\n"
              f"Verwacht: *{expected}*")
    elif outcome == "partial":
        fb = (f"\U0001f7e0 **Gedeeltelijk.** {result['feedback']}\n\n"
              f"Verwacht: *{expected}*")
    else:
        fb = (f"\u274c **Fout.** {result['feedback']}\n\n"
              f"Verwacht: *{expected}* \u2014 komt terug in de wachtrij")
    notes = cur["item"].get("notes")
    if notes:
        fb += f"\n\n\U0001f4a1 *{notes}*"
    return _out(state, feedback=fb, feedback_visible=True,
                next_visible=True, submit_interactive=False,
                answer_value=answer)


def sentence_next(state: dict) -> tuple:
    if state.get("phase") != "feedback":
        return _out(state)
    if not state["queue"]:
        state["phase"] = "done"
        return _out(state)
    state["phase"] = "running"
    _sentence_current(state)
    return _out(state)


def sentence_enter(answer: str, state: dict) -> tuple:
    """Enter key: submit if running, advance if feedback."""
    if state.get("phase") == "feedback":
        return sentence_next(state)
    return sentence_submit(answer, state)


def sentence_next_smart(answer: str, state: dict) -> tuple:
    """Next button: auto-check first if still in running phase."""
    if state.get("phase") == "running":
        return sentence_submit(answer, state)
    return sentence_next(state)


def sentence_stop(state: dict) -> tuple:
    """Stop button: in exam mode show results so far, otherwise reset."""
    if state.get("exam_mode") and state.get("exam_results"):
        state["phase"] = "done"
        state["total"] = state["done"] + len(state.get("queue", []))
        return _out(state)
    return _out(_empty_state())


def sentence_restart(state: dict) -> tuple:
    return _out(_empty_state())


# ─────────────────────────────────────────────────────────────────────────────
# FILL-IN-BLANK TEST
# ─────────────────────────────────────────────────────────────────────────────

def _fill_current(state: dict, show_hints: bool) -> None:
    item = state["queue"].pop(0)
    parts = []
    if item.get("dutch_translation"):
        parts.append(f"\U0001f1f3\U0001f1f1 *{item['dutch_translation']}*")
    if show_hints and item.get("hint"):
        parts.append(f"\U0001f4a1 Hint: *{item['hint']}*")
    state["current"] = dict(
        question=item["sentence"],
        expected=item["answer"],
        lang_q="\U0001f1e9\U0001f1ea Zin",
        lang_a="Ontbrekend woord/woorden",
        item=item,
        extra="\n".join(parts),
    )


def fill_start(n, show_hints, exam_mode, dataset) -> tuple:
    data = load_items("fill_in_blank", dataset if dataset else None)
    if not data:
        data = load_items("fill_in_blank")
    sample = random.sample(data, min(int(n), len(data)))
    state  = _empty_state()
    state["exam_mode"]  = exam_mode
    state["total"]      = len(sample)
    if not sample:
        state["phase"] = "done"
        return _out(state)
    state["queue"]      = list(sample)
    state["phase"]      = "running"
    state["show_hints"] = show_hints
    _fill_current(state, show_hints)
    return _out(state)


def fill_submit(answer: str, state: dict) -> tuple:
    if state.get("phase") not in ("running",) or not state.get("current"):
        return _out(state)

    cur        = state["current"]
    expected   = cur["expected"]
    show_hints = state.get("show_hints", True)
    exam       = state["exam_mode"]

    outcome = "correct" if match_word(answer, expected) else "wrong"

    state["exam_results"].append(dict(
        question=cur["question"], lang_q=cur["lang_q"], lang_a=cur["lang_a"],
        expected=expected, given=answer, outcome=outcome,
        notes=cur["item"].get("hint", ""),
    ))

    if outcome == "correct":
        state["correct"] += 1

    if exam:
        state["done"] += 1
        if state["queue"]:
            _fill_current(state, show_hints)
        else:
            state["phase"] = "done"
        return _out(state)

    # Normal mode
    if outcome == "correct":
        state["done"] += 1
    else:
        q = state["queue"]
        q.insert(random.randint(0, len(q)), cur["item"])

    # Always show feedback first, even for the last item
    state["phase"] = "feedback"
    if outcome == "correct":
        fb = "\u2705 **Correct!**"
    else:
        fb = f"\u274c **Fout.** Juist antwoord: **`{expected}`** \u2014 komt terug"
        if not show_hints and cur["item"].get("hint"):
            fb += f"\n\n\U0001f4a1 Hint: *{cur['item']['hint']}*"
    return _out(state, feedback=fb, feedback_visible=True,
                next_visible=True, submit_interactive=False,
                answer_value=answer)


def fill_next(state: dict) -> tuple:
    if state.get("phase") != "feedback":
        return _out(state)
    show_hints = state.get("show_hints", True)
    if not state["queue"]:
        state["phase"] = "done"
        return _out(state)
    state["phase"] = "running"
    _fill_current(state, show_hints)
    return _out(state)


def fill_enter(answer: str, state: dict) -> tuple:
    """Enter key: submit if running, advance if feedback."""
    if state.get("phase") == "feedback":
        return fill_next(state)
    return fill_submit(answer, state)


def fill_next_smart(answer: str, state: dict) -> tuple:
    """Next button: auto-check first if still in running phase."""
    if state.get("phase") == "running":
        return fill_submit(answer, state)
    return fill_next(state)


def fill_stop(state: dict) -> tuple:
    """Stop button: in exam mode show results so far, otherwise reset."""
    if state.get("exam_mode") and state.get("exam_results"):
        state["phase"] = "done"
        state["total"] = state["done"] + len(state.get("queue", []))
        return _out(state)
    return _out(_empty_state())


def fill_restart(state: dict) -> tuple:
    return _out(_empty_state())



# ─────────────────────────────────────────────────────────────────────────────
# BUILD APP
# ─────────────────────────────────────────────────────────────────────────────

CUSTOM_CSS = """
.feedback-box { border-left: 4px solid #888; padding: 8px 12px;
                border-radius: 4px; margin-top: 8px; }
.progress-bar { font-family: monospace; color: #555; }
.question-card { font-size: 1.2em; }
footer { display: none !important; }
"""


def _get_categories(dataset_title: str | None = None) -> list[str]:
    """Get unique categories from the selected word dataset."""
    data = load_items("words", dataset_title)
    return sorted({w.get("category", "") for w in data if w.get("category")})


def build_app() -> gr.Blocks:
    word_titles = list_titles("words")
    sent_titles = list_titles("sentences")
    fill_titles = list_titles("fill_in_blank")

    all_word_categories = _get_categories()

    with gr.Blocks(title="PyWord \u2013 Duits / Nederlands") as demo:

        gr.Markdown("""
# \U0001f1e9\U0001f1ea PyWord \u2014 Duits / Nederlands oefenprogramma
Kies een tab en start een sessie. Elke fout keert terug in de wachtrij totdat je hem correct beantwoordt.
> \U0001f4cb **Examenmode**: schakel in om pas na afloop feedback te zien met een volledig overzicht.
""")

        # ── Tab 1: Woordvertaling ──────────────────────────────────────────
        with gr.Tab("\U0001f4d6 Woordvertaling"):
            word_state = gr.State(_empty_state())

            with gr.Column() as word_start_col:
                gr.Markdown("### Instellingen")
                word_dataset = gr.Dropdown(
                    choices=word_titles,
                    value=word_titles[0] if word_titles else None,
                    label="\U0001f4c2 Woordenlijst")
                with gr.Row():
                    word_dir = gr.Radio(
                        ["Duits \u2192 Nederlands", "Nederlands \u2192 Duits", "Willekeurig"],
                        value="Duits \u2192 Nederlands", label="Richting")
                    word_n = gr.Slider(5, 500, step=5, value=10,
                                      label="Aantal woorden")
                with gr.Row():
                    word_cat = gr.Dropdown(
                        ["(alle categorie\u00ebn)"] + all_word_categories,
                        value="(alle categorie\u00ebn)", label="Categorie filter")
                    word_exam = gr.Checkbox(label="\U0001f4cb Examenmode", value=False)
                word_start_btn = gr.Button("\u25b6 Start", variant="primary", size="lg")

            with gr.Column(visible=False) as word_game_col:
                word_progress = gr.Markdown(elem_classes=["progress-bar"])
                word_question = gr.Markdown(elem_classes=["question-card"])
                word_answer   = gr.Textbox(label="Nederlands", lines=1,
                                           placeholder="Typ je vertaling\u2026")
                word_feedback = gr.Markdown(visible=False,
                                            elem_classes=["feedback-box"])
                with gr.Row():
                    word_submit_btn = gr.Button("Controleer \u2192", variant="primary")
                    word_next_btn   = gr.Button("Volgende \u2192", variant="secondary",
                                           visible=False)
                    word_stop_btn   = gr.Button("\u23f9 Stop", variant="stop")

            with gr.Column(visible=False) as word_results_col:
                word_results = gr.Markdown()
                word_restart_btn = gr.Button("\u21ba Opnieuw", variant="secondary")

            WORD_O = [word_state, word_start_col, word_game_col, word_results_col,
                      word_progress, word_question, word_answer,
                      word_feedback, word_submit_btn, word_next_btn, word_results]

            def _word_cat_fix(cat):
                return "" if cat == "(alle categorie\u00ebn)" else cat

            def _update_word_cats(dataset):
                cats = _get_categories(dataset if dataset else None)
                return gr.update(choices=["(alle categorie\u00ebn)"] + cats,
                                 value="(alle categorie\u00ebn)")

            word_dataset.change(_update_word_cats,
                                inputs=[word_dataset],
                                outputs=[word_cat])

            word_start_btn.click(
                lambda n, d, ex, cat, ds: word_start(n, d, ex, _word_cat_fix(cat), ds),
                inputs=[word_n, word_dir, word_exam, word_cat, word_dataset],
                outputs=WORD_O)
            word_submit_btn.click(word_submit,
                              inputs=[word_answer, word_state], outputs=WORD_O)
            word_answer.submit(word_enter,
                               inputs=[word_answer, word_state], outputs=WORD_O)
            word_next_btn.click(word_next_smart,
                            inputs=[word_answer, word_state], outputs=WORD_O)
            word_stop_btn.click(word_stop,
                               inputs=[word_state], outputs=WORD_O)
            word_restart_btn.click(word_restart,
                               inputs=[word_state], outputs=WORD_O)

        # ── Tab 2: Zinvertaling ───────────────────────────────────────────
        with gr.Tab("\u270d\ufe0f Zinvertaling"):
            sent_state = gr.State(_empty_state())

            with gr.Column() as sent_start_col:
                gr.Markdown("### Instellingen\n*Fuzzy beoordeling: kleine fouten en woordvolgorde worden soepel beoordeeld.*")
                sent_dataset = gr.Dropdown(
                    choices=sent_titles,
                    value=sent_titles[0] if sent_titles else None,
                    label="\U0001f4c2 Zinnenlijst")
                with gr.Row():
                    sent_dir  = gr.Radio(
                        ["Duits \u2192 Nederlands", "Nederlands \u2192 Duits", "Willekeurig"],
                        value="Duits \u2192 Nederlands", label="Richting")
                    sent_n    = gr.Slider(5, 500, step=5, value=10,
                                         label="Aantal zinnen")
                sent_exam     = gr.Checkbox(label="\U0001f4cb Examenmode", value=False)
                sent_start_btn = gr.Button("\u25b6 Start", variant="primary", size="lg")

            with gr.Column(visible=False) as sent_game_col:
                sent_progress = gr.Markdown(elem_classes=["progress-bar"])
                sent_question = gr.Markdown(elem_classes=["question-card"])
                sent_answer   = gr.Textbox(label="Nederlands", lines=2,
                                           placeholder="Typ de vertaling\u2026")
                sent_feedback = gr.Markdown(visible=False,
                                            elem_classes=["feedback-box"])
                with gr.Row():
                    sent_submit_btn = gr.Button("Controleer \u2192", variant="primary")
                    sent_next_btn   = gr.Button("Volgende \u2192", variant="secondary",
                                           visible=False)
                    sent_stop_btn   = gr.Button("\u23f9 Stop", variant="stop")

            with gr.Column(visible=False) as sent_results_col:
                sent_results = gr.Markdown()
                sent_restart_btn = gr.Button("\u21ba Opnieuw", variant="secondary")

            SENT_O = [sent_state, sent_start_col, sent_game_col, sent_results_col,
                      sent_progress, sent_question, sent_answer,
                      sent_feedback, sent_submit_btn, sent_next_btn, sent_results]

            sent_start_btn.click(
                lambda n, d, ex, ds: sentence_start(n, d, ex, ds),
                inputs=[sent_n, sent_dir, sent_exam, sent_dataset],
                outputs=SENT_O)
            sent_submit_btn.click(sentence_submit,
                              inputs=[sent_answer, sent_state], outputs=SENT_O)
            sent_answer.submit(sentence_enter,
                               inputs=[sent_answer, sent_state], outputs=SENT_O)
            sent_next_btn.click(sentence_next_smart,
                            inputs=[sent_answer, sent_state], outputs=SENT_O)
            sent_stop_btn.click(sentence_stop,
                               inputs=[sent_state], outputs=SENT_O)
            sent_restart_btn.click(sentence_restart,
                               inputs=[sent_state], outputs=SENT_O)

        # ── Tab 3: Invuloefening ──────────────────────────────────────────
        with gr.Tab("\U0001f521 Invuloefening"):
            fill_state = gr.State(_empty_state())

            with gr.Column() as fill_start_col:
                gr.Markdown("### Instellingen\n*Vul het ontbrekende woord/de ontbrekende woorden in op de `___` plek.*")
                fill_dataset = gr.Dropdown(
                    choices=fill_titles,
                    value=fill_titles[0] if fill_titles else None,
                    label="\U0001f4c2 Oefeningenlijst")
                with gr.Row():
                    fill_n     = gr.Slider(5, 500, step=5, value=10,
                                          label="Aantal oefeningen")
                    fill_hints = gr.Checkbox(label="\U0001f4a1 Hints tonen", value=True)
                fill_exam      = gr.Checkbox(label="\U0001f4cb Examenmode", value=False)
                fill_start_btn = gr.Button("\u25b6 Start", variant="primary", size="lg")

            with gr.Column(visible=False) as fill_game_col:
                fill_progress = gr.Markdown(elem_classes=["progress-bar"])
                fill_question = gr.Markdown(elem_classes=["question-card"])
                fill_answer   = gr.Textbox(label="Ontbrekend woord/woorden", lines=1,
                                           placeholder="Typ het ontbrekende woord\u2026")
                fill_feedback = gr.Markdown(visible=False,
                                            elem_classes=["feedback-box"])
                with gr.Row():
                    fill_submit_btn = gr.Button("Controleer \u2192", variant="primary")
                    fill_next_btn   = gr.Button("Volgende \u2192", variant="secondary",
                                           visible=False)
                    fill_stop_btn   = gr.Button("\u23f9 Stop", variant="stop")

            with gr.Column(visible=False) as fill_results_col:
                fill_results = gr.Markdown()
                fill_restart_btn = gr.Button("\u21ba Opnieuw", variant="secondary")

            FILL_O = [fill_state, fill_start_col, fill_game_col, fill_results_col,
                      fill_progress, fill_question, fill_answer,
                      fill_feedback, fill_submit_btn, fill_next_btn, fill_results]

            fill_start_btn.click(
                lambda n, h, ex, ds: fill_start(n, h, ex, ds),
                inputs=[fill_n, fill_hints, fill_exam, fill_dataset],
                outputs=FILL_O)
            fill_submit_btn.click(fill_submit,
                              inputs=[fill_answer, fill_state], outputs=FILL_O)
            fill_answer.submit(fill_enter,
                               inputs=[fill_answer, fill_state], outputs=FILL_O)
            fill_next_btn.click(fill_next_smart,
                            inputs=[fill_answer, fill_state], outputs=FILL_O)
            fill_stop_btn.click(fill_stop,
                               inputs=[fill_state], outputs=FILL_O)
            fill_restart_btn.click(fill_restart,
                               inputs=[fill_state], outputs=FILL_O)

    return demo


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────

def launch(share: bool = False, port: int = 7860) -> None:
    app = build_app()
    app.launch(server_port=port, share=share, inbrowser=True,
               css=CUSTOM_CSS, theme=gr.themes.Soft())


if __name__ == "__main__":
    launch()
