#!/usr/bin/env python3
"""Render 90-column sessions as SVGs and, with rsvg-convert or magick, PNGs."""

import argparse
import datetime as dt
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "dojo"))

import dojo  # noqa: E402

COLUMNS = 90
FONT = "JetBrainsMono Nerd Font Mono, JetBrains Mono, Menlo, DejaVu Sans Mono, monospace"
FONT_SIZE = 14
LINE_HEIGHT = 20
CHAR_WIDTH = 8.43
PAD = 16
TITLE_HEIGHT = 36
BG = "#1b1b1f"
FG = "#d6d6d6"
DIM = "#8b8b8b"
BORDER = "#333"

PALETTE16 = [
    "#000000", "#ff7b72", "#7ee787", "#ffbd73", "#0000ee", "#cd00cd",
    "#79d9ef", "#e5e5e5", "#7f7f7f", "#ff0000", "#00ff00", "#ffff00",
    "#5c5cff", "#ff00ff", "#00ffff", "#ffffff",
]
CUBE_LEVELS = (0, 95, 135, 175, 215, 255)

SGR_RE = re.compile(r"\x1b\[([0-9;]*)m")


def color_256(index):
    if index < 16:
        return PALETTE16[index]
    if index < 232:
        index -= 16
        red = CUBE_LEVELS[index // 36]
        green = CUBE_LEVELS[(index % 36) // 6]
        blue = CUBE_LEVELS[index % 6]
        return "#%02x%02x%02x" % (red, green, blue)
    level = 8 + 10 * (index - 232)
    return "#%02x%02x%02x" % (level, level, level)


def parse_line(line):
    """Split a line into (text, style) runs. Style keys: bold, dim, inverse, fg."""
    style = {"bold": False, "dim": False, "inverse": False, "fg": FG}
    runs = []
    cursor = 0
    for match in SGR_RE.finditer(line):
        if match.start() > cursor:
            runs.append((line[cursor:match.start()], dict(style)))
        codes = [int(code) for code in match.group(1).split(";") if code] or [0]
        index = 0
        while index < len(codes):
            code = codes[index]
            if code == 0:
                style = {"bold": False, "dim": False, "inverse": False, "fg": FG}
            elif code == 1:
                style["bold"] = True
            elif code == 2:
                style["dim"] = True
            elif code == 7:
                style["inverse"] = True
            elif code == 22:
                style["bold"] = style["dim"] = False
            elif code == 27:
                style["inverse"] = False
            elif 30 <= code <= 37:
                style["fg"] = PALETTE16[code - 30]
            elif 90 <= code <= 97:
                style["fg"] = PALETTE16[code - 90 + 8]
            elif code == 38 and index + 2 < len(codes) and codes[index + 1] == 5:
                style["fg"] = color_256(codes[index + 2])
                index += 2
            elif code == 38 and index + 4 < len(codes) and codes[index + 1] == 2:
                style["fg"] = "#%02x%02x%02x" % tuple(codes[index + 2:index + 5])
                index += 4
            elif code == 39:
                style["fg"] = FG
            index += 1
        cursor = match.end()
    if cursor < len(line):
        runs.append((line[cursor:], dict(style)))
    return runs


def wrap_cells(runs):
    """Break a parsed line into (start_column, [(char, style), ...]) rows.

    Plain terminal-style hard wrap at COLUMNS cells: dojo wraps prose itself,
    so this only emulates the terminal for verbatim output (shell transcripts,
    help text) that is never re-wrapped.
    """
    cells = [(ch, style) for segment, style in runs for ch in segment]
    rows = [cells[i:i + COLUMNS] for i in range(0, len(cells), COLUMNS)] or [[]]
    return [(0, piece) for piece in rows]


def group_cells(cells):
    """Merge adjacent (char, style) cells with identical styles into runs."""
    groups = []
    for ch, style in cells:
        if groups and groups[-1][1] == style:
            groups[-1][0].append(ch)
        else:
            groups.append(([ch], style))
    return [("".join(chars), style) for chars, style in groups]


def escape(text):
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def render_svg(text, title):
    lines = text.split("\n")
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not SGR_RE.sub("", lines[-1]).strip():
        lines.pop()
    parsed = [parse_line(line) for line in lines]

    wrapped = [wrap_cells(runs) for runs in parsed]
    rows = sum(len(line_rows) for line_rows in wrapped)
    width = int(PAD + COLUMNS * CHAR_WIDTH + PAD)
    height = TITLE_HEIGHT + PAD + rows * LINE_HEIGHT + PAD
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'width="%d" height="%d" viewBox="0 0 %d %d">' % (width, height, width, height),
        '<rect x="0.5" y="0.5" width="%d" height="%d" rx="10" fill="%s" stroke="%s"/>'
        % (width - 1, height - 1, BG, BORDER),
        '<path d="M0.5 10.5 a10 10 0 0 1 10 -10 h%d a10 10 0 0 1 10 10 v25.5 h-%d z" '
        'fill="#2a2a2e"/>' % (width - 21, width - 1),
        '<circle cx="20" cy="18.5" r="6" fill="#ff5f57"/>',
        '<circle cx="40" cy="18.5" r="6" fill="#febc2e"/>',
        '<circle cx="60" cy="18.5" r="6" fill="#28c840"/>',
        '<text x="%d" y="23" fill="%s" font-family="%s" font-size="13" '
        'text-anchor="middle">%s</text>'
        % (width // 2, DIM, FONT, escape(title)),
        '<g font-family="%s" font-size="%d" xml:space="preserve">'
        % (FONT, FONT_SIZE),
    ]
    top = TITLE_HEIGHT + PAD
    row = 0
    for line_rows in wrapped:
        for start, piece in line_rows:
            column = start
            for segment, style in group_cells(piece):
                fill = DIM if style["dim"] else style["fg"]
                x = PAD + column * CHAR_WIDTH
                y = top + row * LINE_HEIGHT + 14
                if style["inverse"]:
                    span = len(segment) * CHAR_WIDTH
                    parts.append(
                        '<rect x="%.2f" y="%d" width="%.2f" height="18" fill="%s"/>'
                        % (x, top + row * LINE_HEIGHT + 1, span, fill)
                    )
                    fill = BG
                weight = ' font-weight="700"' if style["bold"] else ""
                parts.append(
                    '<text x="%.2f" y="%d" fill="%s"%s>%s</text>'
                    % (x, y, fill, weight, escape(segment))
                )
                column += len(segment)
            row += 1
    parts.append("</g>")
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


class TerminalCapture(io.StringIO):
    def __init__(self, tty=False):
        super().__init__()
        self.tty = tty

    @property
    def encoding(self):
        return "utf-8"

    def isatty(self):
        return self.tty


def capture_session(run, answers, *, rows=24, tty=False):
    """Capture output and the character offset of the last, unanswered prompt."""
    capture = TerminalCapture(tty=tty)
    scripted = iter(answers)
    marks = {"eof": None}

    def fake_input(prompt=""):
        try:
            answer = next(scripted)
        except StopIteration:
            print(prompt, end="")
            marks["eof"] = len(capture.getvalue())
            raise EOFError
        print(prompt + answer)
        return answer

    class TtyStdin(io.StringIO):
        def isatty(self):
            return True

    try:
        with patch.object(sys, "stdin", TtyStdin()), redirect_stdout(capture), patch("builtins.input", fake_input):
            with patch.object(shutil, "get_terminal_size", return_value=os.terminal_size((COLUMNS, rows))):
                with patch.object(dojo, "installed_cli_version", return_value=dojo.content_cli_version()):
                    run()
    except EOFError:
        pass
    return capture.getvalue(), marks


def slice_at(text, pos):
    return text if pos is None else text[:pos]


def drop_at_line(text, pattern):
    lines = text.split("\n")
    for index, line in enumerate(lines):
        if re.search(pattern, SGR_RE.sub("", line)):
            text = "\n".join(lines[:index])
            break
    return text.rstrip("\n") + "\n"


CURSOR = "\x1b[2m▍\x1b[0m"


def fresh_home():
    home = Path(tempfile.mkdtemp(prefix="professor-shot-"))
    return home, dojo.load_content(home)


def shot_launch(home, launch):
    env = dict(os.environ)
    env["FORCE_COLOR"] = "1"
    env["TERM"] = "xterm-256color"
    env.pop("NO_COLOR", None)
    env["PROFESSOR_HOME"] = str(home)
    with patch.dict(os.environ, env, clear=True):
        text, marks = capture_session(launch, [], rows=40, tty=True)
    page = slice_at(text, marks["eof"]).replace("\x1b[?1049h\x1b[2J\x1b[H", "", 1)
    return page + CURSOR, "professor-devin"


def shot_home():
    home, _ = fresh_home()
    dojo.save_state(
        home, dict(dojo.default_state(), profile="beginner")
    )
    return shot_launch(home, lambda: dojo.main(["menu"]))


def shot_orientation():
    home, _ = fresh_home()
    state = dict(dojo.default_state(), profile="beginner")
    dojo.save_state(home, state)
    return shot_launch(home, lambda: dojo.orientation(home, state))


def seed_train_state(home, content):
    sessions = [
        card for card in content["commands"]
        if card["category"] == "sessions" and card["tier"] == 1 and card["kind"] == "write"
    ]
    now = dt.datetime.now().astimezone()
    state = dojo.default_state()
    recall_card = sessions[0]
    fill_card = sessions[1]
    for card, days_ago in ((recall_card, 3), (fill_card, 2)):
        progress = dojo.review_item(state, card["id"], True, now)
        progress["due"] = (now - dt.timedelta(days=days_ago)).isoformat()
    progress = dojo.review_item(state, recall_card["id"], True, now)
    progress["due"] = (now - dt.timedelta(days=3)).isoformat()
    dojo.save_state(home, state)
    return recall_card, fill_card


def scripted_course_train_answers(home, content, recall_card, fill_card):
    game = dojo.Dojo(home, content)
    game.begin_session(seed=1)
    game.category_totals.clear()
    game.last_new_category = None
    game.last_new_tier = None
    commands = [
        card for card in content["commands"]
        if card["category"] == "sessions" and card["tier"] <= 3
    ]
    answers = [recall_card["answers"][0], "", dojo.command_blank(fill_card)]
    with redirect_stdout(io.StringIO()):
        for index in range(3):
            card = game.choose_command_item(commands)
            form = game.command_form(card)
            choices = game.show_command_prompt(card, commands, form)
            if index == 0:
                response = answers[0]
            elif index == 1:
                response = answers[2]
            elif form == "recognize":
                response = "2"
            elif form == "fill in":
                response = dojo.command_blank(card)
            else:
                response = card["answers"][0]
            if index == 2:
                answers.extend(["?", response])
            correct = game.command_response_is_correct(card, form, response, choices)
            game.record_command_result(card, form, correct, False)
            game.print_level_up()
        flash = [item for item in content["flash"] if item["topic"] == "sessions"]
        for _ in range(2):
            item = game.choose_item("flash", flash, new_seen=set())
            answers.append(item["answers"][0])
            with patch("builtins.input", return_value=item["answers"][0]):
                game.play_flash(item)
            game.print_level_up()
    exams = [item for item in content["combo"] if item["topic"] == "sessions"]
    scenario = game.rng.choice(exams)
    answers.extend(scenario["optimal"])
    answers.extend([
        "solve",
        str(scenario["root_cause"]["answer"] + 1),
        scenario["fix"]["answers"][0],
    ])
    return answers


def shot_train():
    home, content = fresh_home()
    recall_card, fill_card = seed_train_state(home, content)
    answers = scripted_course_train_answers(home, content, recall_card, fill_card)
    env = dict(os.environ)
    env["FORCE_COLOR"] = "1"
    env.pop("NO_COLOR", None)
    env["PROFESSOR_HOME"] = str(home)
    with patch.dict(os.environ, env, clear=True):
        game = dojo.Dojo(home, content)
        text, marks = capture_session(
            lambda: game.train(["sessions"], 3, 3, 1), answers
        )
    return slice_at(text, marks["eof"]) + CURSOR, "professor-devin train sessions"


def shot_ticket():
    home, content = fresh_home()
    scenario = next(item for item in content["combo"] if item["id"] == "pset-resume-review")
    content["combo"] = [scenario]
    answers = scenario["optimal"] + [
        "solve",
        str(scenario["root_cause"]["answer"] + 1),
        scenario["fix"]["answers"][0],
    ]
    env = dict(os.environ)
    env["FORCE_COLOR"] = "1"
    env.pop("NO_COLOR", None)
    env["PROFESSOR_HOME"] = str(home)
    with patch.dict(os.environ, env, clear=True):
        game = dojo.Dojo(home, content)
        text, _ = capture_session(
            lambda: game.play(mode="combo", rounds=1, seed=3, no_live=True),
            answers,
        )
    return drop_at_line(text, r"^lesson notes$"), "professor-devin play --mode combo"


def shot_stats():
    home, content = fresh_home()
    now = dt.datetime.now().astimezone()
    state = dojo.default_state()
    state["xp"] = 230
    state["streak"] = 4
    state["daily_streak"] = 3
    state["profile"] = "beginner"
    pool = []
    for category, count in zip(dojo.COURSE_ORDER, (5, 7, 8, 7, 6)):
        pool.extend(
            [
                card for card in content["commands"]
                if card["category"] == category
            ][:count]
        )
    boxes = (3, 4, 2, 5, 3, 4, 3, 2, 4, 5, 3, 1, 4, 3, 5, 2, 4, 3, 4, 2)
    for index, card in enumerate(pool):
        box = boxes[index % len(boxes)]
        seen = box + 2 if box >= 2 else 3
        correct = max(0, seen - 1 if box >= 4 else seen - 2)
        if box <= 2:
            due = now - dt.timedelta(days=1)
        elif index % 5 == 4:
            due = now
        else:
            due = now + dt.timedelta(days=box)
        state["items"][card["id"]] = {
            "box": box,
            "seen": seen,
            "correct": correct,
            "due": due.isoformat(),
            "last_seen": (now - dt.timedelta(days=1)).isoformat(),
            "topic": card["category"],
        }
    env = dict(os.environ)
    env["FORCE_COLOR"] = "1"
    env.pop("NO_COLOR", None)
    with patch.dict(os.environ, env, clear=True):
        text, _ = capture_session(lambda: (
            dojo.show_stats(state, content),
        ), [])
    return text, "professor-devin stats"


def shot_categories():
    home, content = fresh_home()
    text, _ = capture_session(
        lambda: dojo.show_categories(content, dojo.default_state()),
        [],
    )
    return text, "professor-devin categories"


SHOTS = {
    "home": shot_home,
    "orientation": shot_orientation,
    "train": shot_train,
    "ticket": shot_ticket,
    "stats": shot_stats,
    "categories": shot_categories,
}


def convert(svg_path, png_path):
    rsvg = shutil.which("rsvg-convert")
    if rsvg:
        subprocess.run(
            [rsvg, "-z", "2", str(svg_path), "-o", str(png_path)],
            check=True,
        )
        if png_path.stat().st_size > 400 * 1024:
            subprocess.run(
                [rsvg, "-z", "1.5", str(svg_path), "-o", str(png_path)],
                check=True,
            )
        return True
    magick = shutil.which("magick")
    if magick:
        subprocess.run(
            [magick, "-density", "192", str(svg_path), str(png_path)],
            check=True,
        )
        return True
    return False


def main():
    parser = argparse.ArgumentParser(prog="screenshots")
    parser.add_argument("--only", choices=sorted(SHOTS))
    parser.add_argument("--svg-dir", help="keep the intermediate SVGs here")
    parser.add_argument("--text-dir", type=Path, help="write plain-text captures here")
    args = parser.parse_args()

    assets = REPO / "assets"
    assets.mkdir(exist_ok=True)
    svg_dir = Path(args.svg_dir) if args.svg_dir else Path(
        tempfile.mkdtemp(prefix="shots-svg-")
    )
    svg_dir.mkdir(parents=True, exist_ok=True)
    if args.text_dir:
        args.text_dir.mkdir(parents=True, exist_ok=True)

    names = [args.only] if args.only else list(SHOTS)
    wrote_png = False
    for name in names:
        text, title = SHOTS[name]()
        if args.text_dir:
            plain = SGR_RE.sub("", text)
            if plain.endswith("▍"):
                plain = plain[:-1]
            lines = "\n".join(line.rstrip() for line in plain.splitlines())
            (args.text_dir / ("prof-%s.txt" % name)).write_text(lines + "\n", encoding="utf-8")
        svg_path = svg_dir / ("%s.svg" % name)
        svg_path.write_text(render_svg(text, title), encoding="utf-8")
        if name == "home":
            png_path = assets / "home.png"
            if convert(svg_path, png_path):
                wrote_png = True
                print(png_path)
            else:
                print("no rsvg-convert/magick found; wrote SVG only: %s" % svg_path)
    if args.svg_dir:
        print("SVGs kept in %s" % svg_dir)
    return 0 if wrote_png or args.svg_dir or args.text_dir else 1


if __name__ == "__main__":
    sys.exit(main())
