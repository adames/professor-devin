import io
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import dojo


ROOT = Path(__file__).resolve().parents[1]
_columns_patch = None
_margin_patch = None
_cli_version_patch = None


def setUpModule():
    global _columns_patch, _margin_patch, _cli_version_patch
    _columns_patch = patch.dict(os.environ, {"COLUMNS": "100"})
    _columns_patch.start()
    _margin_patch = patch.object(dojo, "LEGACY_CONSOLE_MARGIN", 0)
    _margin_patch.start()
    _cli_version_patch = patch.object(
        dojo, "installed_cli_version", return_value="3000.15.14"
    )
    _cli_version_patch.start()


def tearDownModule():
    _columns_patch.stop()
    _margin_patch.stop()
    _cli_version_patch.stop()


class DevinCommandParserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.content = dojo.load_content(Path(cls.temp.name))
        cls.cards = cls.content["commands"]

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def card(self, identifier):
        return next(card for card in self.cards if card["id"] == identifier)

    @staticmethod
    def answer_card(answer, category="start"):
        return {"category": category, "answers": [answer]}

    def test_aliases_equals_option_order_and_placeholders(self):
        list_card = self.card("cmd-sessions-list")
        self.assertTrue(dojo.command_answer_matches("devin ls", list_card))

        mode_card = self.card("cmd-launch-permission-mode")
        self.assertTrue(dojo.command_answer_matches("devin --permission-mode=normal", mode_card))
        self.assertFalse(dojo.command_answer_matches("devin --permission-mode=auto", mode_card))

        prompt_file_card = self.answer_card("devin --prompt-file <file>")
        self.assertTrue(dojo.command_answer_matches("devin --prompt-file task.md", prompt_file_card))

        fix_card = self.answer_card("devin --respect-workspace-trust=false -p <prompt>")
        self.assertTrue(dojo.command_answer_matches(
            'devin -p "summarize x" --respect-workspace-trust=false',
            fix_card,
        ))
        self.assertFalse(dojo.command_answer_matches('devin -p --respect-workspace-trust false "x"', fix_card))
        self.assertTrue(dojo.command_answer_matches(
            "devin mcp add server-a https://example.test/mcp",
            self.answer_card("devin mcp add <name> <url>"),
        ))

    def test_optional_value_order_trap_and_prompt_separator(self):
        fix_card = self.answer_card("devin --respect-workspace-trust=false -p <prompt>")
        broken = 'devin -p --respect-workspace-trust false "x"'
        self.assertFalse(dojo.command_answer_matches(broken, fix_card))

        prompt_card = self.card("cmd-launch-prompt")
        self.assertTrue(dojo.command_answer_matches(
            "devin -- summarize PATH handling",
            prompt_card,
        ))

    def test_print_card_accepts_a_quoted_multiword_prompt(self):
        card = self.card("cmd-launch-print")
        self.assertTrue(dojo.command_answer_matches('devin -p "fix the bug"', card))
        self.assertFalse(dojo.command_answer_matches("devin -p fix the bug", card))

    def test_cloud_without_subcommand_parses(self):
        parsed = dojo.parse_devin_command("devin cloud")
        self.assertEqual(parsed["path"], ("cloud",))
        card = self.answer_card("devin cloud")
        self.assertTrue(dojo.command_answer_matches("devin cloud", card))

    def test_unknown_flag_suggestion(self):
        card = self.card("cmd-launch-permission-mode")
        feedback = dojo.command_answer_feedback(
            "devin --permisson-mode auto",
            card,
        )
        self.assertIn("--permission-mode", feedback)
        feedback = dojo.command_answer_feedback(
            "devin mcp addd server",
            self.answer_card("devin mcp add <name> <url>"),
        )
        self.assertIn("did you mean add", feedback)

    def test_default_fill_in_blank_uses_first_flag_then_last_subcommand(self):
        self.assertEqual(
            dojo.command_blank({"category": "start", "answers": ["devin --model opus"]}),
            "--model",
        )
        self.assertEqual(
            dojo.command_blank({"category": "account", "answers": ["devin rules list"]}),
            "list",
        )
        self.assertEqual(
            dojo.command_blank({"category": "start", "answers": ["devin"]}),
            "devin",
        )

    def test_slash_grading_uses_slash_help(self):
        slash_card = self.card("cmd-slash-ask")
        self.assertTrue(dojo.command_answer_matches("/ask what", slash_card))
        self.assertTrue(dojo.command_answer_matches("/ask what changed", slash_card))
        self.assertFalse(dojo.command_answer_matches("/not-a-command x", slash_card))


class ProfessorContentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.content = dojo.load_content(Path(cls.temp.name))
        cls.cards = cls.content["commands"]
        cls.index = dojo.help_index()

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_every_answer_and_fix_is_valid(self):
        for card in self.cards:
            for answer in card["answers"]:
                if dojo.is_slash_card(card):
                    self.assertTrue(dojo.command_answer_matches(answer, card), card["id"])
                else:
                    dojo.parse_devin_command(answer, self.index)
            if card["kind"] == "fix":
                self.assertFalse(dojo.command_answer_matches(card["broken"], card), card["id"])

    def test_command_prompts_address_the_user_not_a_support_role(self):
        framed = re.compile(r"\b(customer|support (engineer|case|investigation|script|tool|team))\b", re.IGNORECASE)
        third_person = re.compile(
            r"\byou(?: explicitly)? (wants|needs|has|asks|prefers|expects|requests|knows|authorizes|approves)\b",
            re.IGNORECASE,
        )
        for card in self.cards:
            with self.subTest(card=card["id"]):
                self.assertIsNone(framed.search(card["task"]))
                self.assertIsNone(framed.search(card["explain"]))
                self.assertIsNone(third_person.search(card["task"]))

    def test_course_coverage_tiers_and_slash_manifest(self):
        self.assertTrue(dojo.validate_content(self.content))
        self.assertEqual(
            {card["category"] for card in self.cards},
            set(dojo.CATEGORIES),
        )
        self.assertEqual(dojo.COURSE_ORDER, ("start", "sessions", "modes", "models", "account"))
        sizes = Counter(card["category"] for card in self.cards)
        self.assertEqual([sizes[course] for course in dojo.COURSE_ORDER], [5, 7, 8, 7, 6])
        for card in self.cards:
            self.assertEqual(card["topic"], card["category"], card["id"])
            self.assertIn(card["topic"], dojo.CONTENT_TOPICS, card["id"])
        for kind in ("flash", "drill", "combo"):
            for item in self.content[kind]:
                self.assertIn(item["topic"], dojo.CONTENT_TOPICS, item["id"])

        tier_one = {
            card["answers"][0]
            for card in self.cards
            if card["tier"] == 1 and not dojo.is_slash_card(card)
        }
        self.assertEqual(tier_one, {
            "devin",
            "devin -- <prompt>",
            "devin -p <prompt>",
            "devin -c",
            "devin -r <session>",
            "devin --model opus",
            "devin --permission-mode normal",
            "devin list",
            "devin auth status",
            "devin auth login",
            "devin --version",
            "devin update",
            "devin rules list",
            "devin skills list",
            "devin models list",
        })
        tier_one_slash = {
            card["answers"][0]
            for card in self.cards
            if dojo.is_slash_card(card) and card["tier"] == 1
        }
        self.assertEqual(tier_one_slash, {"/shortcuts", "/handoff", "/ask <question>", "/plan", "/model"})
        core_answers = {
            "devin", "devin -- <prompt>", "devin -p <prompt>", "devin -c",
            "devin -r <session>", "devin list", "devin auth login", "devin auth status",
            "devin rules list", "devin skills list", "devin models list",
            "devin update", "devin --version", "devin --cloud", "/mode <mode>", "/model",
            "/resume <session>", "/handoff", "/context", "/compact", "/help", "/goal <objective>",
        }
        answers = {answer for card in self.cards for answer in card["answers"]}
        self.assertTrue(core_answers <= answers)
        slash_names = {
            line.split("\t", 1)[0]
            for line in (ROOT / "content" / "help" / "slash.txt").read_text(
                encoding="utf-8"
            ).splitlines()
        }
        for card in self.cards:
            if dojo.is_slash_card(card):
                for answer in card["answers"]:
                    self.assertIn(answer.split()[0], slash_names, card["id"])
            for answer in card["answers"]:
                self.assertNotIn("/loop", answer)
        for item in self.content["flash"]:
            for answer in item["answers"]:
                self.assertNotIn("/loop", answer)
        self.assertGreaterEqual(len(self.cards), 25)
        self.assertLessEqual(len(self.cards), 45)

    def test_slash_card_grading_uses_its_answer_not_course_category(self):
        card = next(card for card in self.cards if card["id"] == "cmd-slash-usage")
        self.assertEqual(card["category"], "models")
        self.assertTrue(dojo.is_slash_card(card))
        self.assertTrue(dojo.command_answer_matches("/usage", card))

    def test_stats_reassign_old_topics_from_current_content(self):
        items = {
            "cmd-slash-usage": {
                "topic": "slash",
                "correct": 1,
                "seen": 2,
            }
        }
        self.assertEqual(
            dojo.stats_topic_totals(items, self.content),
            {"models": [1, 2]},
        )
        output = io.StringIO()
        with redirect_stdout(output):
            dojo.show_stats({"xp": 0, "items": items}, self.content)
        self.assertIn("accuracy by course", output.getvalue())
        self.assertIn("models & context", output.getvalue())
        self.assertNotIn("slash", output.getvalue())

    def test_deck_tasks_hints_explanations_and_removed_help_subcommands(self):
        tasks = [card["task"] for card in self.cards]
        self.assertEqual(len(tasks), len(set(tasks)))

        hint_counts = Counter(card["hint"] for card in self.cards)
        self.assertLessEqual(max(hint_counts.values()), 3)

        all_flags = {
            alias
            for options in self.index["options"].values()
            for flag, specification in options.items()
            for alias in {flag, *specification["aliases"]}
        }
        cards_by_id = {card["id"]: card for card in self.cards}
        help_lines = (ROOT / "content" / "help" / "devin.txt").read_text(
            encoding="utf-8"
        ).splitlines()
        permission_mode_line = next(
            index for index, line in enumerate(help_lines)
            if "--permission-mode" in line
        )
        modes_line = next(
            line for line in help_lines[permission_mode_line:permission_mode_line + 6]
            if "Modes:" in line
        )
        permission_mode_values = set(re.findall(r'"([^"]+)"', modes_line))

        for card in self.cards:
            task = card["task"]
            explanation_lines = card["explain"].splitlines()
            self.assertNotIn(task, card["answers"], card["id"])
            self.assertNotEqual(card["explain"], task, card["id"])
            self.assertNotIn(card["explain"], card["answers"], card["id"])
            self.assertNotIn("…", card["hint"], card["id"])
            self.assertEqual(len(explanation_lines), 1, card["id"])
            self.assertTrue(explanation_lines[0].strip(), card["id"])
            for answer in card["answers"]:
                for placeholder in re.findall(r"<[^>]+>", answer):
                    self.assertIn(placeholder, card["explain"], card["id"])
                self.assertNotIn(answer.casefold(), card["hint"].casefold(), card["id"])
                for token in answer.split():
                    if token.startswith(("-", "/")):
                        self.assertNotIn(token.casefold(), task.casefold(), card["id"])

            for flag in all_flags:
                if flag.startswith("--"):
                    self.assertNotIn(flag.casefold(), task.casefold(), card["id"])
                else:
                    self.assertNotIn(flag, task.split(), card["id"])

            if not dojo.is_slash_card(card):
                parsed = dojo.parse_devin_command(card["answers"][0], self.index)
                self.assertNotIn("help", parsed["path"], card["id"])
                values = [value for _, value in parsed["flags"] if value is not None]
                values.extend(parsed["positionals"])
                values = [
                    value for value in values
                    if not re.fullmatch(r"<[^>]+>", value)
                    and value not in parsed["path"]
                    and value not in permission_mode_values
                ]
            else:
                tokens = shlex.split(card["answers"][0])
                self.assertNotIn(tokens[0].casefold(), task.casefold(), card["id"])
                values = [
                    value for value in tokens[1:]
                    if not value.startswith("-") and not re.fullmatch(r"<[^>]+>", value)
                ]
            for value in values:
                self.assertIn(value.casefold(), task.casefold(), card["id"])

        self.assertIn("/help", {
            answer.split()[0]
            for card in self.cards
            if dojo.is_slash_card(card)
            for answer in card["answers"]
        })
        self.assertEqual(
            permission_mode_values,
            {"normal", "accept-edits", "smart", "dangerous", "autonomous"},
        )
        mode_card = dict(
            answers=["devin --permission-mode dangerous -p <prompt>"],
            task="You want the CLI equivalent of Desktop's Bypass Permissions, run headless with a prompt.",
        )
        mode_values = [
            value
            for flag, value in dojo.parse_devin_command(mode_card["answers"][0], self.index)["flags"]
            if flag == "--permission-mode"
        ]
        self.assertEqual(mode_values, ["dangerous"])
        self.assertTrue(set(mode_values) <= permission_mode_values)
        self.assertNotIn("dangerous", mode_card["task"].casefold())
        model_card = cards_by_id["cmd-launch-model"]
        model_values = [
            value
            for _, value in dojo.parse_devin_command(model_card["answers"][0], self.index)["flags"]
            if value is not None
        ]
        self.assertIn("opus", model_values)
        self.assertIn("opus", model_card["task"].casefold())
        missing_model_task = model_card["task"].replace("opus", "the requested model")
        self.assertFalse(all(
            value.casefold() in missing_model_task.casefold()
            for value in model_values
        ))


class ProfessorEngineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.home = Path(self.temp.name)
        self.content = dojo.load_content(self.home)
        self.game = dojo.Dojo(self.home, self.content)

    def tearDown(self):
        self.temp.cleanup()

    def test_form_escalation_and_fix_override(self):
        card = next(card for card in self.content["commands"] if card["kind"] == "write")
        self.assertEqual(self.game.command_form(card), "recognize")
        self.game.state["items"][card["id"]] = {"seen": 1, "correct": 1, "missed": False}
        self.assertEqual(self.game.command_form(card), "fill in")
        self.game.state["items"][card["id"]]["correct"] = 2
        self.assertEqual(self.game.command_form(card), "recall")

        fix = next(card for card in self.content["commands"] if card["kind"] == "fix")
        self.game.state["items"][fix["id"]] = {"seen": 3, "correct": 3, "missed": False}
        self.assertEqual(self.game.command_form(fix), "fix")

    def test_command_skip_reveals_without_invalid_command_feedback(self):
        card = next(card for card in self.content["commands"] if card["kind"] == "write")
        output = io.StringIO()
        with patch("builtins.input", return_value="skip"), redirect_stdout(output):
            self.assertFalse(self.game.ask_command_card(card, [card], "recall"))
        self.assertIn(card["answers"][0], output.getvalue())
        self.assertIn(
            "-> Use it when you want to pick up where you last left off in this folder.",
            output.getvalue(),
        )
        self.assertNotIn("command must start with devin", output.getvalue())
        self.assertNotIn("Does your answer mean the same thing?", output.getvalue())

    def test_missed_recall_command_card_is_wrong_without_self_grade(self):
        card = next(card for card in self.content["commands"] if card["kind"] == "write")
        output = io.StringIO()
        with patch("builtins.input", return_value="not a command") as read, redirect_stdout(output):
            self.assertFalse(self.game.ask_command_card(card, [card], "recall"))
        self.assertEqual(read.call_count, 1)
        self.assertIn(card["answers"][0], output.getvalue())
        self.assertNotIn("Does your answer mean the same thing?", output.getvalue())
        self.assertEqual(self.game.round_attempts, 1)
        self.assertEqual(self.game.round_correct, 0)

    def test_slash_resume_command_card_accepts_bare_resume(self):
        card = next(card for card in self.content["commands"] if card["id"] == "cmd-slash-resume")
        self.assertTrue(dojo.command_answer_matches("/resume", card))

    def test_blank_command_reprompts_without_grading(self):
        card = next(card for card in self.content["commands"] if card["kind"] == "write")
        output = io.StringIO()
        with patch("builtins.input", side_effect=["  ", card["answers"][0]]) as read, redirect_stdout(output):
            self.assertTrue(self.game.ask_command_card(card, [card], "recall"))
        self.assertEqual(self.game.round_attempts, 1)
        self.assertEqual(self.game.round_correct, 1)
        self.assertEqual(read.call_count, 2)
        self.assertTrue(all(dojo.SGR_PATTERN.sub("", call.args[0]) in ("❭ ", "> ") for call in read.call_args_list))
        self.assertIn("enter an answer, or type skip", output.getvalue())

    def test_live_drill_reports_progress_only_in_a_terminal(self):
        command = "devin --version"
        completed = subprocess.CompletedProcess(command, 0, "3000.15.14\n", "")
        for tty in (True, False):
            with self.subTest(tty=tty):
                output, status = io.StringIO(), io.StringIO()
                with patch.object(dojo, "interactive_terminal", return_value=tty):
                    with patch.object(dojo, "run_shell", return_value=completed) as shell:
                        with redirect_stdout(output), redirect_stderr(status):
                            action = self.game.handle_drill_answer({}, self.home, "!" + command, None)
                self.assertEqual(action, ("continue", False))
                shell.assert_called_once_with(command, self.home)
                self.assertEqual(output.getvalue(), "3000.15.14\n")
                self.assertEqual(status.getvalue(), "running in the drill arena...\n" if tty else "")

    def test_drills_do_not_advance_curriculum_level(self):
        self.game.state["xp"] = 5000
        self.game.begin_session(seed=1)
        drill = {
            "id": "d-level-up",
            "prompt": "Show the answer.",
            "setup": [],
            "cleanup": [],
            "kind": "answer",
            "truth": "printf answer",
            "explain": "The output matches.",
        }
        completed = subprocess.CompletedProcess("printf answer", 0, "answer\n", "")
        output = io.StringIO()
        with patch("builtins.input", return_value="answer"):
            with patch.object(dojo, "run_shell", return_value=completed):
                with patch.object(dojo.time, "monotonic", side_effect=[0, 0]):
                    with redirect_stdout(output):
                        self.assertEqual(self.game.run_drill(drill), (True, False))
        self.assertIn("drill passed: full marks", output.getvalue())
        self.assertNotIn("level up:", output.getvalue())

    def test_command_reveal_displays_confidence(self):
        card = next(
            card for card in self.content["commands"] if card["id"] == "cmd-models-list"
        )
        output = io.StringIO()
        with patch.object(dojo, "use_color", return_value=False):
            with patch("builtins.input", return_value="skip"), redirect_stdout(output):
                self.game.ask_command_card(card, [card], "recall")
        self.assertIn("confidence  confirmed", output.getvalue())

    def test_fill_in_shows_task_before_command_template(self):
        card = next(
            card for card in self.content["commands"]
            if card["kind"] == "write" and card["category"] == "start"
        )
        output = io.StringIO()
        with patch("builtins.input", return_value="skip"), redirect_stdout(output), patch.object(
            dojo, "terminal_width", return_value=90
        ):
            self.game.ask_command_card(card, self.content["commands"], "fill in")
            marker = dojo.glyph("question")
        self.assertEqual(
            output.getvalue().splitlines()[:2],
            [
                "%s %s" % (marker, card["task"]),
                "command  " + card["answers"][0].replace(dojo.command_blank(card), "___", 1),
            ],
        )

    def test_recognition_distractors_are_unique_write_cards_with_same_category_priority(self):
        def card(identifier, category, kind, task, answer):
            return {
                "id": identifier,
                "category": category,
                "kind": kind,
                "task": task,
                "answers": [answer],
            }

        target = card("target", "account", "write", "Find the account status.", "devin auth status")
        same_category = [
            card("auth-1", "account", "write", "Sign in to the account.", "devin auth login"),
            card("auth-2", "account", "write", "Clear stored credentials.", "devin auth logout"),
            card("auth-3", "account", "write", "Inspect authentication settings.", "devin auth status"),
        ]
        other_category = card(
            "launch-1",
            "start",
            "write",
            "Start a new session.",
            "devin",
        )
        fix_card = card("auth-fix", "account", "fix", "Fix an auth error.", "devin auth login")
        help_card = card(
            "auth-help",
            "account",
            "write",
            "Find authentication help.",
            "devin auth help",
        )
        choices = self.game.recognition_choices(
            target,
            [target] + same_category + [other_category, fix_card, help_card],
        )
        self.assertEqual(len(choices), len(set(choices)))
        self.assertEqual(set(choices), {target["task"]} | {item["task"] for item in same_category})
        self.assertIsNone(self.game.recognized_task("4", [target["task"]]))

    def test_slash_recognition_choices_exclude_cli_resume_tasks(self):
        target = next(
            card for card in self.content["commands"] if card["id"] == "cmd-slash-resume"
        )
        forbidden = {
            card["task"]
            for card in self.content["commands"]
            if card["id"] in ("cmd-launch-resume", "cmd-launch-continue")
        }
        for seed in range(100):
            with self.subTest(seed=seed):
                self.game.rng.seed(seed)
                choices = self.game.recognition_choices(target, self.content["commands"])
                self.assertTrue(forbidden.isdisjoint(choices), choices)

    def test_command_missed_summary_uses_task_and_answer_only(self):
        card = next(card for card in self.content["commands"] if card["kind"] == "write")
        self.game.session_missed = [card]
        output = io.StringIO()
        with redirect_stdout(output):
            empty_glyph = dojo.glyph("empty")
            self.game.print_summary(training=True)
        summary = output.getvalue()
        expected = "%s %s\n\nanswer  %s" % (
            empty_glyph,
            card["task"],
            card["answers"][0],
        )
        self.assertIn(expected, summary)
        self.assertEqual(summary.count(card["task"]), 1)
        self.assertNotIn(card["explain"], summary)

    def test_summary_shows_zero_xp_and_missed_count(self):
        output = io.StringIO()
        with redirect_stdout(output):
            self.game.print_summary()
        self.assertRegex(output.getvalue(), r"xp gained\s+0")
        self.assertRegex(output.getvalue(), r"missed to review\s+0")

    def test_terminal_width_tracks_terminal_within_bounds(self):
        for columns, expected in (
            (39, 39),
            (90, 90),
            (200, dojo.LAYOUT_MAX_WIDTH),
            (10, dojo.LAYOUT_MIN_WIDTH),
        ):
            with patch(
                "dojo.shutil.get_terminal_size",
                return_value=os.terminal_size((columns, 24)),
            ):
                self.assertEqual(dojo.terminal_width(), expected)

    def test_round_header_right_aligns_to_layout_width(self):
        card = next(card for card in self.content["commands"] if card["kind"] == "write")
        for columns in (100, 60):
            output = io.StringIO()
            with patch(
                "dojo.shutil.get_terminal_size",
                return_value=os.terminal_size((columns, 24)),
            ):
                with redirect_stdout(output):
                    self.game.training_header(card, "recall", 1, 10)
                    right = "pebble pup %s 0%% %s 0 xp %s x1.00" % (
                        dojo.glyph("separator"),
                        dojo.glyph("separator"),
                        dojo.glyph("separator"),
                    )
            lines = [line for line in output.getvalue().splitlines() if line]
            self.assertTrue(lines)
            for line in lines:
                self.assertLessEqual(dojo.visible_length(line), columns)
            self.assertEqual(dojo.visible_length(lines[-1]), columns)
            self.assertTrue(
                dojo.SGR_PATTERN.sub("", lines[-1]).endswith(right), lines[-1]
            )

    def test_round_header_falls_back_to_two_lines_when_narrow(self):
        card = next(card for card in self.content["commands"] if card["kind"] == "write")
        output = io.StringIO()
        with patch(
            "dojo.shutil.get_terminal_size",
            return_value=os.terminal_size((36, 24)),
        ):
            with redirect_stdout(output):
                self.game.training_header(card, "recall", 1, 10)
                right = "pebble pup %s 0%% %s 0 xp %s x1.00" % (
                    dojo.glyph("separator"),
                    dojo.glyph("separator"),
                    dojo.glyph("separator"),
                )
        lines = [line for line in output.getvalue().splitlines() if line]
        self.assertEqual(len(lines), 2)
        self.assertLess(dojo.visible_length(lines[0]), 36)
        self.assertEqual(dojo.visible_length(lines[1]), 36)
        self.assertEqual(dojo.SGR_PATTERN.sub("", lines[1]).strip(), right)

    def test_screens_fit_narrow_terminal(self):
        longest_scenario = max(self.content["combo"], key=lambda item: len(item["ticket"]))
        longest_flash = max(self.content["flash"], key=lambda item: len(item["q"]))
        self.game.rng.seed(1)
        for label, render in (
            ("home menu", lambda: dojo.print_home_menu(dojo.default_state(), self.content)),
            ("orientation", lambda: dojo.print_orientation(dojo.default_state())),
            ("courses", lambda: dojo.print_courses(self.content, self.game.state)),
            ("study hall", dojo.print_study_hall),
            ("report card", lambda: dojo.print_report_card(self.content, self.game.state)),
            ("combo intro", lambda: self.game.show_combo_intro(longest_scenario)),
            ("flash prompt", lambda: self.game.show_flash_prompt(longest_flash)),
        ):
            output = io.StringIO()
            with patch(
                "dojo.shutil.get_terminal_size",
                return_value=os.terminal_size((50, 24)),
            ):
                with patch.object(dojo, "installed_cli_version", return_value="3000.15.14"):
                    with redirect_stdout(output):
                        render()
            for line in output.getvalue().splitlines():
                self.assertLessEqual(dojo.visible_length(line), 50, "%s: %r" % (label, line))

    def test_orientation_is_short_and_asks_for_a_level(self):
        output = io.StringIO()
        with patch("dojo.shutil.get_terminal_size", return_value=os.terminal_size((60, 24))):
            with redirect_stdout(output):
                dojo.print_orientation(dict(dojo.default_state(), profile="no tips"), books=True)
        lines = output.getvalue().splitlines()
        self.assertEqual(lines[:len(dojo.BOOKS_UNICODE)], list(dojo.BOOKS_UNICODE))
        self.assertEqual(lines[len(dojo.BOOKS_UNICODE)], "")
        heading = dojo.SGR_PATTERN.sub("", lines[len(dojo.BOOKS_UNICODE) + 1])
        self.assertIn("orientation", heading)
        self.assertTrue(heading.endswith("Professor Devin"))
        self.assertLessEqual(max(map(len, dojo.ORIENTATION)), 32)
        prompt = "Professor Devin: Want tips toggled on?"
        self.assertTrue(any(line.endswith(prompt) for line in lines))
        self.assertTrue(any(line[:1] in "❭>" and line.endswith(" 2 no tips    type full commands, no tips")
                            for line in lines))

    def test_recognize_choices_wrap_inside_rules(self):
        card = max(
            (c for c in self.content["commands"] if c["kind"] == "write"),
            key=lambda c: len(c["task"]),
        )
        self.assertGreater(len(card["task"]), 60)
        output = io.StringIO()
        with patch(
            "dojo.shutil.get_terminal_size",
            return_value=os.terminal_size((60, 24)),
        ):
            with redirect_stdout(output):
                self.game.show_command_prompt(card, self.content["commands"], "recognize")
        lines = output.getvalue().splitlines()
        for line in lines:
            self.assertLessEqual(dojo.visible_length(line), 60, line)
        self.assertTrue(any(
            line.startswith("    ") and not line[4:5].isspace()
            for line in lines
        ), lines)

    def test_recognition_feedback_is_separated_from_the_next_training_round(self):
        card = next(card for card in self.content["commands"] if card["id"] == "cmd-launch-print")
        output = io.StringIO()
        with patch.object(dojo, "use_color", return_value=True), redirect_stdout(output):
            with patch("builtins.input", side_effect=["?", "skip"]):
                self.game.training_header(card, "recognize", 1, 2)
                self.game.ask_command_card(card, self.content["commands"], "recognize")
                self.game.training_header(card, "recall", 2, 2)
        text = output.getvalue()
        self.assertIn("\x1b[36m%s\x1b[0m" % card["answers"][0], text)
        self.assertIn("  \x1b[1m1\x1b[0m ", text)
        plain = dojo.SGR_PATTERN.sub("", text)
        self.assertIn("\n\n-> Use it when you want one answer and no follow-up prompts.", plain)
        self.assertNotIn("Usage:", plain)
        self.assertLess(plain.index("hint  "), plain.index("not quite"))
        self.assertRegex(plain, r"\n\n[━=]+\n\nround 2/2")

    def test_training_session_output_fits_width(self):
        for profile in ("beginner", "veteran"):
            with tempfile.TemporaryDirectory() as directory:
                content = dict(
                    self.content,
                    commands=[
                        c for c in self.content["commands"] if c["kind"] == "write"
                    ],
                    combo=[],
                )
                game = dojo.Dojo(Path(directory), content)
                game.state["profile"] = profile
                output = io.StringIO()
                with patch(
                    "dojo.shutil.get_terminal_size",
                    return_value=os.terminal_size((60, 24)),
                ):
                    with patch("builtins.input", return_value="skip"):
                        with redirect_stdout(output):
                            game.train([], rounds=8, tier=3, seed=1)
                lines = [
                    dojo.SGR_PATTERN.sub("", line)
                    for line in output.getvalue().splitlines()
                ]
                rounds = [line for line in lines if line.startswith("round ")]
                self.assertGreaterEqual(len(rounds), 8, profile)
                for line in output.getvalue().splitlines():
                    self.assertLessEqual(
                        dojo.visible_length(line), 60, "%s: %r" % (profile, line)
                    )
                tips = [line for line in lines if line.startswith("tip  ")]
                if profile == "beginner":
                    self.assertTrue(tips, profile)
                else:
                    self.assertFalse(tips, profile)
                    self.assertTrue(any(
                        line.startswith("round ") and " recall" in line
                        for line in lines
                    ))

    def test_terminal_width_applies_legacy_console_margin(self):
        with patch.object(dojo, "LEGACY_CONSOLE_MARGIN", 1):
            with patch(
                "dojo.shutil.get_terminal_size",
                return_value=os.terminal_size((100, 24)),
            ):
                self.assertEqual(dojo.terminal_width(), 99)

    def test_tables_shed_the_score_bar_on_narrow_terminals(self):
        def capture(width, render):
            output = io.StringIO()
            with patch(
                "dojo.shutil.get_terminal_size",
                return_value=os.terminal_size((width, 24)),
            ):
                with redirect_stdout(output):
                    render()
            return output.getvalue().splitlines()

        categories = {"start": (1, 2), "sessions": (0, 1)}
        bar = "━─=-"

        def bar_len(row):
            return len(re.search(r"[%s]+$" % bar, row).group(0))

        lines = capture(100, lambda: dojo.print_category_table("x", categories))
        rows = [line for line in lines if re.search(r"\d\s", line)]
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertEqual(bar_len(row), 10)

        lines = capture(49, lambda: dojo.print_category_table("x", categories))
        for line in lines:
            self.assertLessEqual(dojo.visible_length(line), 49)
        self.assertTrue(any("accuracy" in line for line in lines))
        rows = [line for line in lines if re.search(r"\d\s", line)]
        for row in rows:
            self.assertEqual(bar_len(row), 8)

        lines = capture(48, lambda: dojo.print_category_table("x", categories))
        rows = [line for line in lines if re.search(r"\d\s", line)]
        for row in rows:
            self.assertEqual(bar_len(row), 7)
        self.assertFalse(any("accuracy" in line for line in lines))

        lines = capture(44, lambda: dojo.print_category_table("x", categories))
        rows = [line for line in lines if re.search(r"\d\s", line)]
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertEqual(dojo.visible_length(row), 39)
        self.assertFalse(any("accuracy" in line for line in lines))

        lines = capture(
            50, lambda: dojo.show_categories(self.content, dojo.default_state())
        )
        for line in lines:
            self.assertLessEqual(dojo.visible_length(line), 50, line)
        rows = [line for line in lines if re.search(r"\d\s", line)]
        self.assertFalse(any(re.search(r"[%s]+$" % bar, row) for row in rows))

        lines = capture(
            54, lambda: dojo.show_categories(self.content, dojo.default_state())
        )
        rows = [line for line in lines if re.search(r"\d\s", line)]
        self.assertTrue(rows)
        for row in rows:
            self.assertEqual(bar_len(row), 5)

        lines = capture(
            47, lambda: dojo.show_categories(self.content, dojo.default_state())
        )
        rows = [line for line in lines if re.search(r"\d\s", line)]
        self.assertTrue(rows)
        for row in rows:
            self.assertLessEqual(dojo.visible_length(row), 47)
        self.assertFalse(any(re.search(r"[%s]+$" % bar, row) for row in rows))

        lines = capture(40, lambda: dojo.print_topic_table("x", {"models": (1, 2)}))
        rows = [line for line in lines if re.search(r"\d\s", line)]
        self.assertEqual(len(rows), 1)
        self.assertEqual(bar_len(rows[0]), 4)
        self.assertLessEqual(dojo.visible_length(rows[0]), 40)

        lines = capture(39, lambda: dojo.print_topic_table("x", {"models": (1, 2)}))
        rows = [line for line in lines if re.search(r"\d\s", line)]
        self.assertEqual(len(rows), 1)
        self.assertEqual(dojo.visible_length(rows[0]), 35)

        lines = capture(40, lambda: dojo.show_stats(dojo.default_state()))
        status_rows = [line for line in lines if "missed" in line or "card status" in line]
        self.assertEqual(len(status_rows), 2)
        for row in status_rows:
            self.assertLessEqual(dojo.visible_length(row), 40)

    def test_command_reveal_explains_the_answer_without_raw_help_or_color(self):
        cards = {card["id"]: card for card in self.content["commands"]}
        for card_id, command, explanation in (
            ("cmd-launch-resume", "devin -r <session>",
             "Use it when you want to reopen a saved session. "
             "Replace <session> with its session ID, or leave it out to choose from a list."),
            ("cmd-sessions-list", "devin list",
             "Use it when you want to see recent sessions in this folder and pick one to reopen."),
            ("cmd-slash-plan", "/plan", "Use it when you want to check the plan before Devin edits files."),
            ("cmd-launch-model", "devin --model opus",
             "Use it when you want to choose the model before a session starts."),
        ):
            for width in (40, 72):
                with self.subTest(card=card_id, width=width):
                    output = io.StringIO()
                    with patch.dict(os.environ, {"NO_COLOR": "1"}), patch(
                        "dojo.shutil.get_terminal_size",
                        return_value=os.terminal_size((width, 24)),
                    ), redirect_stdout(output):
                        self.game.show_command_reveal(cards[card_id], "skip", "recognize")
                    rendered = output.getvalue()
                    lines = rendered.splitlines()
                    self.assertIn("command  " + command, lines)
                    self.assertEqual(rendered.count("-> "), 1)
                    self.assertIn("-> " + explanation, " ".join(rendered.split()))
                    for raw_help in ("Usage:", "content/help/", "[<SESSION_ID>]", "\t", "\033"):
                        self.assertNotIn(raw_help, rendered)
                    self.assertTrue(all(dojo.visible_length(line) <= width for line in lines))

    def test_new_cards_follow_tier_order_and_category_round_robin(self):
        cards = [
            {"id": "start-2", "category": "start", "tier": 2},
            {"id": "start-1", "category": "start", "tier": 1},
            {"id": "sessions-1", "category": "sessions", "tier": 1},
            {"id": "account-1", "category": "account", "tier": 1},
        ]
        self.game.begin_session(seed=2)
        chosen = []
        for _ in range(4):
            item = self.game.choose_command_item(cards)
            chosen.append((item["category"], item["tier"]))
            self.game.state["items"][item["id"]] = {
                "box": 2,
                "due": "2999-01-01T00:00:00+00:00",
            }
        self.assertEqual(chosen, [
            ("start", 1),
            ("sessions", 1),
            ("account", 1),
            ("start", 2),
        ])

    def test_train_course_filter_and_categories_table(self):
        self.game.content["commands"] = [
            card for card in self.content["commands"]
            if card["category"] == "account" and card["tier"] == 1
        ]
        self.game.content["flash"] = []
        self.game.content["combo"] = []
        with patch("builtins.input", return_value="skip"), redirect_stdout(io.StringIO()):
            self.game.train(["account"], rounds=1, tier=1, seed=1)
        self.assertEqual(set(self.game.category_totals), {"account"})
        auth_ids = {
            card["id"] for card in self.game.content["commands"]
            if card["category"] == "account"
        }
        self.assertTrue(set(self.game.state["items"]) <= auth_ids)

        output = io.StringIO()
        with redirect_stdout(output):
            dojo.show_categories(self.content, dojo.default_state())
        for category in dojo.CATEGORIES:
            self.assertIn(category, output.getvalue())
        self.assertIn("models & context", output.getvalue())
        self.assertIn("repo & account", output.getvalue())

    def test_course_lesson_defaults_to_three_commands_and_one_pop_quiz(self):
        output = io.StringIO()
        with patch.object(self.game, "ask_command_card", return_value=True) as command, \
                patch.object(self.game, "play_flash", return_value=True) as flash, \
                patch.object(self.game, "play_combo", return_value=True) as exam, \
                redirect_stdout(output):
            self.game.train(["account"], seed=1)
        self.assertEqual(command.call_count, 3)
        self.assertEqual(flash.call_count, 1)
        self.assertTrue(all(call.args[0]["topic"] == "account" for call in flash.call_args_list))
        exam.assert_not_called()
        text = output.getvalue()
        self.assertIn("3 command rounds", text.splitlines()[0])
        self.assertIn("1 pop quiz", text.splitlines()[0])
        self.assertNotIn("exam", text.splitlines()[0])
        self.assertEqual(len(re.findall(r"round \d/4", text)), 4)
        self.assertIn("repo & account", text)

    def test_todays_class_defaults_to_four_command_rounds_without_exam(self):
        output = io.StringIO()
        with patch.object(self.game, "ask_command_card", return_value=True) as command, \
                patch.object(self.game, "play_flash", return_value=True) as flash, \
                patch.object(self.game, "play_combo", return_value=True) as exam, \
                redirect_stdout(output):
            self.game.train([], seed=1)
        self.assertEqual(command.call_count, 4)
        flash.assert_not_called()
        exam.assert_not_called()
        text = output.getvalue()
        self.assertIn("4 command rounds", text.splitlines()[0])
        self.assertNotIn("exam", text.splitlines()[0])
        self.assertEqual(len(re.findall(r"round \d/4", text)), 4)

    def test_play_plan_sizes_are_bite_size_and_proportional(self):
        self.assertEqual(self.game.play_plan("flash", None), ["flash", "flash", "flash"])
        self.assertEqual(self.game.play_plan("flash", 5), ["flash"] * 5)
        self.assertEqual(self.game.play_plan("drill", None), ["drill"])
        self.assertEqual(self.game.play_plan("combo", None), ["combo"])
        self.assertEqual(self.game.play_plan(None, None), ["flash", "flash", "flash", "combo"])
        self.assertEqual(self.game.play_plan(None, 2), ["flash", "flash"])

    def test_command_selection_blends_missed_and_unseen_cards(self):
        cards = [
            card for card in self.content["commands"]
            if card["category"] == "start" and card["tier"] == 1
        ]
        for card in cards[:3]:
            self.game.state["items"][card["id"]] = {"seen": 1, "correct": 0, "missed": True}
        self.game.begin_session(seed=2)
        picks = [self.game.choose_command_item(cards)["id"] for _ in range(4)]
        missed_ids = {card["id"] for card in cards[:3]}
        unseen_ids = {card["id"] for card in cards[3:]}
        self.assertEqual(len(picks), 4)
        self.assertTrue(picks[0] in missed_ids and picks[1] in missed_ids)
        self.assertIn(picks[2], unseen_ids)

    def test_review_prefers_unmastered_cards_over_mastered_cards_with_past_misses(self):
        cards = [
            card for card in self.content["commands"]
            if card["category"] == "start"
        ][:4]
        for card in cards[:3]:
            self.game.state["items"][card["id"]] = {"seen": 3, "correct": 2, "missed": False}
        unmastered = cards[3]
        self.game.state["items"][unmastered["id"]] = {"seen": 1, "correct": 1, "missed": False}
        self.game.begin_session(seed=1)
        picked = self.game.choose_command_item(cards)
        self.assertEqual(picked["id"], unmastered["id"])

    def test_state_home_precedence_and_symlink_from_other_directory(self):
        with patch.dict(os.environ, {
            "PROFESSOR_HOME": "/tmp/professor-state",
            "DOJO_HOME": "/tmp/legacy-state",
        }):
            self.assertEqual(dojo.dojo_home(), Path("/tmp/professor-state"))

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bin_dir = root / "bin"
            other = root / "other"
            home = root / "home"
            bin_dir.mkdir()
            other.mkdir()
            home.mkdir()
            link = bin_dir / "professor-devin"
            link.symlink_to(ROOT / "dojo.py")
            env = {
                **os.environ,
                "HOME": str(home),
                "PROFESSOR_HOME": str(root / "state"),
                "NO_COLOR": "1",
            }
            env.pop("DOJO_HOME", None)
            result = subprocess.run(
                [sys.executable, str(link), "categories"],
                cwd=str(other),
                env=env,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=20,
            )
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertNotIn("\x1b", result.stdout)
        self.assertIn("courses", result.stdout)
        self.assertNotIn("integration", result.stdout)

    def test_no_subcommand_defaults_to_short_train(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {
                "PROFESSOR_HOME": str(Path(directory) / "state"),
            }):
                with patch.object(dojo, "interactive_terminal", return_value=False):
                    with patch.object(dojo.Dojo, "train") as train:
                        self.assertEqual(dojo.main([]), 0)
        train.assert_called_once_with([], None, 3, None)
        self.assertEqual(dojo.build_parser().prog, "professor-devin")

    def test_unknown_course_lists_valid_courses(self):
        with tempfile.TemporaryDirectory() as directory:
            env = {
                **os.environ,
                "PROFESSOR_HOME": str(Path(directory) / "state"),
                "NO_COLOR": "1",
            }
            result = subprocess.run(
                [sys.executable, str(ROOT / "dojo.py"), "train", "not-a-course"],
                cwd=str(ROOT),
                env=env,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=20,
            )
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("unknown course", result.stdout)
        for category in dojo.CATEGORIES:
            self.assertIn(category, result.stdout)

    def test_cli_accepts_course_id(self):
        with patch.dict(os.environ, {"PROFESSOR_HOME": str(self.home)}), \
                patch.object(dojo.Dojo, "train") as train:
            result = dojo.main(["train", "models"])
        self.assertEqual(result, 0)
        train.assert_called_once_with(["models"], None, 3, None)

    def test_installer_creates_an_idempotent_symlink(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            env = {**os.environ, "HOME": str(home)}
            for _ in range(2):
                result = subprocess.run(
                    ["bash", str(ROOT.parent / "install.sh")],
                    cwd=str(ROOT.parent),
                    env=env,
                    text=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    timeout=20,
                )
                self.assertEqual(result.returncode, 0, result.stdout)
            link = home / ".local" / "bin" / "professor-devin"
            self.assertTrue(link.is_symlink())
            self.assertEqual(link.resolve(), ROOT / "dojo.py")

    def test_plus_minus_grade_boundaries(self):
        for percent, grade in (
            (97, "A+"),
            (96, "A"),
            (93, "A"),
            (90, "A-"),
            (89, "B+"),
            (60, "D-"),
            (59, "F"),
        ):
            with self.subTest(percent=percent):
                self.assertEqual(dojo.course_grade(1, percent), grade)

    def test_overall_grade_weights_started_courses_equally(self):
        content = {
            "commands": [
                {"id": "one", "category": "start", "topic": "start"},
                {"id": "two", "category": "sessions", "topic": "sessions"},
            ],
            "flash": [],
            "drill": [],
            "combo": [],
        }
        state = {"items": {
            "one": {"correct": 1, "seen": 1},
            "two": {"correct": 10, "seen": 20},
        }}
        self.assertEqual(dojo.overall_grade(content, state), "C")
        self.assertEqual(dojo.overall_grade_details(content, state), ("C", 2, 75.0))

    def test_course_accuracy_includes_commands_flashcards_drills_and_exams(self):
        content = {
            "commands": [{"id": "command", "category": "start", "topic": "start"}],
            "flash": [{"id": "flash", "topic": "start"}],
            "drill": [{"id": "drill", "topic": "start"}],
            "combo": [{"id": "exam", "topic": "start"}],
        }
        state = {"items": {
            "command": {"correct": 1, "seen": 1},
            "flash": {"correct": 0, "seen": 2},
            "drill": {"correct": 2, "seen": 3},
            "exam": {"correct": 3, "seen": 4},
        }}
        _, _, correct, seen, percent = dojo.course_progress(content, state)["start"]
        self.assertEqual((correct, seen, percent), (6, 10, 60))

    def test_curriculum_level_bands_and_cto_casing(self):
        for percent, title in (
            (0, "Pebble pup"),
            (19, "Pebble pup"),
            (20, "Shallows intern"),
            (94, "Bedrock architect"),
            (95, "Deep-sea CTO"),
        ):
            with self.subTest(percent=percent):
                self.assertEqual(dojo.title_for_progress(percent), title)
        self.assertEqual(dojo.chrome(dojo.title_for_progress(95)), "deep-sea CTO")
        content = {
            "commands": [{"id": "command"}],
            "flash": [{"id": "flash"}],
            "combo": [{"id": "exam"}],
            "drill": [{"id": "drill"}],
        }
        state = {"items": {
            "command": {"correct": 1},
            "flash": {"correct": 0},
            "exam": {"correct": 1},
            "drill": {"correct": 1},
        }}
        self.assertAlmostEqual(dojo.curriculum_progress(state, content), 200 / 3)

    def test_old_save_with_xp_and_no_correct_items_is_pebble_pup(self):
        state = {"xp": 5000, "items": {}}
        self.assertEqual(dojo.curriculum_progress(state, self.content), 0)
        self.assertEqual(dojo.title_for_progress(dojo.curriculum_progress(state, self.content)), "Pebble pup")
        self.assertIsNone(dojo.overall_grade(self.content, state))
        line = dojo.menu_progress_line(state, self.content)
        self.assertTrue(line.endswith("  0%"))
        self.assertNotIn("pebble pup", line)
        self.assertNotIn("5000", line)
        self.assertNotIn("B+", line)

    def test_home_stats_and_report_card_show_progress_and_course_grades(self):
        topics = ("start", "sessions", "modes")
        content = {"commands": [], "flash": [], "drill": [], "combo": []}
        items = {}
        for topic in topics:
            command_id = "command-%s" % topic
            content["commands"].append({
                "id": command_id,
                "category": topic,
                "topic": topic,
            })
            items[command_id] = {"correct": 7, "seen": 8}
            for index in range(7):
                content["flash"].append({
                    "id": "flash-%s-%d" % (topic, index),
                    "topic": topic,
                })
        state = {"xp": 420, "items": items, "profile": "no tips"}
        output = io.StringIO()
        with redirect_stdout(output):
            separator = dojo.glyph("separator")
            line = dojo.menu_progress_line(state, content)
            dojo.print_home_menu(
                state,
                content,
                caption=("Professor Devin", "Learn the Devin CLI"),
            )
            dojo.show_stats(state, content)
            dojo.print_report_card(content, state)
        self.assertTrue(line.endswith("  12%"))
        self.assertNotIn("pebble pup", line)
        self.assertNotIn("no tips", line)
        self.assertNotIn("B+", line)
        self.assertNotIn("21 new", line)
        text = output.getvalue()
        self.assertIn(line, text)
        self.assertRegex(text, r"overall grade\s+B\+")
        self.assertIn("pebble pup", text)
        self.assertIn("12%% %s next: shallows intern at 20%%" % separator, text)
        self.assertIn("no tips %s 21 new" % separator, text)
        self.assertRegex(text, r"overall\s+B\+\s+.*87%.*3 started courses")
        self.assertRegex(text, r"start\s+B\+\s+.*7/8 correct")
        self.assertRegex(text, r"sessions\s+B\+\s+.*7/8 correct")

        otter_out = io.StringIO()
        with redirect_stdout(otter_out):
            dojo.print_report_card(content, state, otter=True)
        otter_lines = otter_out.getvalue().splitlines()
        self.assertEqual(otter_lines[:len(dojo.OTTER_ONLY_UNICODE)], list(dojo.OTTER_ONLY_UNICODE))
        self.assertEqual(otter_lines[len(dojo.OTTER_ONLY_UNICODE)], "")

    def test_level_up_prints_only_when_a_round_crosses_a_band(self):
        target = next(item for item in self.content["flash"] if item["id"] == "card-01")
        curriculum_ids = {
            item["id"]
            for kind in ("commands", "flash", "combo")
            for item in self.content[kind]
        }
        threshold_count = (len(curriculum_ids) * 20 + 99) // 100
        seeded_ids = sorted(curriculum_ids - {target["id"]})[:threshold_count - 1]
        self.game.state["items"] = {
            item_id: {"correct": 1, "seen": 1}
            for item_id in seeded_ids
        }
        self.game.begin_session(seed=1)
        out = io.StringIO()
        with redirect_stdout(out):
            self.game.print_level_up()
        self.assertEqual(out.getvalue(), "")
        options = {"flash": [target], "drill": [], "combo": []}
        with patch("builtins.input", return_value=target["answers"][0]), redirect_stdout(out):
            self.assertTrue(self.game.play_requested_round(1, 1, "flash", options))
        self.assertIn("level up: shallows intern", out.getvalue())
        self.assertIn(
            "%d%%" % round(dojo.curriculum_progress(self.game.state, self.content)),
            out.getvalue(),
        )
        out = io.StringIO()
        with redirect_stdout(out):
            self.game.print_level_up()
        self.assertEqual(out.getvalue(), "")

    def test_stats_show_curriculum_level_and_overall_grade(self):
        out = io.StringIO()
        with redirect_stdout(out):
            dojo.show_stats({"xp": 5000, "items": {}}, self.content)
        self.assertIn("pebble pup", out.getvalue())
        self.assertIn("overall grade", out.getvalue())
        self.assertIn("not graded", out.getvalue())
        out = io.StringIO()
        with redirect_stdout(out):
            dojo.show_stats({"xp": 4100, "items": {}}, self.content)
        self.assertIn("pebble pup", out.getvalue())
        self.assertIn("4100", out.getvalue())

    def test_menu_heading_mark_aligns_and_hides_on_narrow_screens(self):
        def heading(width):
            output = io.StringIO()
            with patch(
                "dojo.shutil.get_terminal_size",
                return_value=os.terminal_size((width, 24)),
            ), redirect_stdout(output):
                dojo.show_stats({"xp": 0, "items": {}}, self.content)
            return dojo.SGR_PATTERN.sub("", output.getvalue().splitlines()[0])

        wide = heading(90)
        self.assertTrue(wide.endswith("Professor Devin"))
        self.assertEqual(dojo.visible_length(wide), 90)
        self.assertEqual(heading(30), "stats")

    def test_summary_ends_with_one_muted_brand_line(self):
        output = io.StringIO()
        with redirect_stdout(output):
            self.game.print_summary()
        plain = dojo.SGR_PATTERN.sub("", output.getvalue())
        self.assertEqual(plain.splitlines()[-1], "Professor Devin")
        self.assertEqual(plain.count("Professor Devin"), 1)


class MenuAndCliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.home = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def run_main(self, inputs, profile="veteran"):
        if profile is not None:
            dojo.save_state(
                self.home, dict(dojo.default_state(), profile=profile)
            )
        output = io.StringIO()
        with patch.dict(os.environ, {"PROFESSOR_HOME": str(self.home)}):
            with patch.object(dojo, "interactive_terminal", return_value=True):
                with patch("builtins.input", side_effect=inputs):
                    with redirect_stdout(output):
                        result = dojo.main([])
        return result, output.getvalue()

    def test_bare_run_in_terminal_opens_home_menu(self):
        with patch.object(dojo.Dojo, "train") as train:
            result, text = self.run_main(["q"])
        self.assertEqual(result, 0)
        self.assertIn("Professor Devin: What shall we practice today?", text)
        self.assertIn("learn the Devin CLI", text)
        self.assertIn("today's class", text)
        self.assertLess(text.index("0 orientation"), text.index("1 today's class"))
        train.assert_not_called()

    def test_menu_quick_start_runs_default_train(self):
        with patch.object(dojo.Dojo, "train") as train:
            result, _ = self.run_main(["1", "", "q"])
        self.assertEqual(result, 0)
        train.assert_called_once_with([], None, 3, None)

    def test_menu_enter_starts_quick_start(self):
        with patch.object(dojo.Dojo, "train") as train:
            result, _ = self.run_main(["", "", "q"])
        self.assertEqual(result, 0)
        train.assert_called_once_with([], None, 3, None)

    def test_menu_accepts_course_title(self):
        with patch.object(dojo.Dojo, "train") as train:
            result, _ = self.run_main(["2", "repo & account", "", "q"])
        self.assertEqual(result, 0)
        train.assert_called_once_with(["account"], None, 3, None)

    def test_menu_retries_in_place_and_suggests_course(self):
        with patch.object(dojo.Dojo, "train") as train:
            result, text = self.run_main(["invalid", "2", "sessons", "sessions", "q"])
        self.assertEqual(result, 0)
        self.assertEqual(text.count("What shall we practice today?"), 1)
        self.assertEqual(text.count("number or course name to choose"), 1)
        self.assertIn("choose a lesson from 0 to 4", text)
        self.assertIn("did you mean sessions?", text)
        train.assert_called_once_with(["sessions"], None, 3, None)

    def test_study_hall_keeps_the_three_existing_practice_modes(self):
        for choice, mode in (("1", "flash"), ("2", "combo"), ("3", "drill")):
            with self.subTest(choice=choice), patch.object(dojo.Dojo, "play") as play:
                result, text = self.run_main(["3", choice, "q"])
                self.assertEqual(result, 0)
                self.assertIn("study hall", text)
                play.assert_called_once_with(mode=mode)

    def test_courses_and_report_card_use_saved_progress(self):
        content = {"commands": [
            {"id": "a", "category": "start"}, {"id": "b", "category": "account"},
            {"id": "c", "category": "sessions"},
        ]}
        state = dict(dojo.default_state(), items={
            "a": {"correct": 5, "seen": 5, "missed": False},
            "b": {"correct": 1, "seen": 2, "missed": False},
            "flash": {"topic": "sessions", "correct": 2, "seen": 2, "missed": False},
        })
        self.assertEqual(dojo.COURSE_ORDER, dojo.CATEGORIES)
        with redirect_stdout(io.StringIO()) as out:
            dojo.print_courses(content, state)
            dojo.print_report_card(content, state)
        text = out.getvalue()
        self.assertIn("models & context", text)
        self.assertIn("repo & account", text)
        self.assertIn("open Devin, ask once, find help", text)
        self.assertIn("done", text)
        self.assertIn("in progress", text)
        self.assertRegex(text, r"repo & account\s+F\s+.*1/2 correct")
        self.assertIn("sessions", text)
        self.assertIn("Next to study: sessions", text)

    def test_courses_screen_uses_two_lines_without_parentheses(self):
        content = dojo.load_content(self.home)
        output = io.StringIO()
        with patch("dojo.terminal_width", return_value=120), redirect_stdout(output):
            dojo.print_courses(content, dojo.default_state())
            separator = dojo.glyph("separator")
        lines = output.getvalue().splitlines()
        self.assertEqual(lines[1], "   1 start              open Devin, ask once, find help")
        self.assertEqual(
            lines[2],
            " " * 24 + "next %s not started %s 0/5 mastered" % (separator, separator),
        )
        self.assertEqual(lines[3], "   2 sessions           come back to earlier work")
        self.assertEqual(
            lines[4],
            " " * 24 + "not started %s 0/7 mastered" % separator,
        )
        course_lines = lines[1:11]
        self.assertFalse(any(not line for line in course_lines))
        self.assertNotIn("(", "\n".join(course_lines))
        self.assertNotIn(")", "\n".join(course_lines))

    def test_courses_screen_uses_append_mode_when_it_does_not_fit(self):
        content = dojo.load_content(self.home)
        for height, uses_alternate in ((24, True), (10, False)):
            output = io.StringIO()
            with self.subTest(height=height):
                with patch.object(dojo, "screen_effects", return_value=True):
                    with patch(
                        "dojo.shutil.get_terminal_size",
                        return_value=os.terminal_size((80, height)),
                    ):
                        with redirect_stdout(output):
                            with dojo.menu_screen(dojo.print_courses, content, dojo.default_state()):
                                pass
                self.assertEqual("\x1b[?1049h" in output.getvalue(), uses_alternate)

    def test_bad_cli_topic_suggests_without_running_training(self):
        output, errors = io.StringIO(), io.StringIO()
        with patch.dict(os.environ, {"PROFESSOR_HOME": str(self.home)}):
            with redirect_stdout(output), redirect_stderr(errors), self.assertRaises(SystemExit) as failure:
                dojo.main(["train", "sessons"])
        self.assertEqual(failure.exception.code, 2)
        self.assertEqual(output.getvalue(), "")
        self.assertIn("did you mean 'sessions'?", errors.getvalue())
        self.assertFalse((self.home / "state.json").exists())

    def test_help_examples_are_available_without_loading_the_deck(self):
        output = io.StringIO()
        with patch.object(dojo, "load_content", side_effect=AssertionError), redirect_stdout(output):
            self.assertEqual(dojo.main(["help", "train"]), 0)
        self.assertIn("Examples:", output.getvalue())
        self.assertIn("professor-devin train account", output.getvalue())

    def test_misspelled_subcommand_suggests_a_command(self):
        result = self.run_cli(["trian"])
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("unknown command 'trian'; did you mean 'train'?", result.stdout)

    def run_cli(self, argv, stdin=""):
        env = {
            **os.environ,
            "PROFESSOR_HOME": str(self.home / "state"),
            "NO_COLOR": "1",
            "PYTHONIOENCODING": "utf-8",
        }
        return subprocess.run(
            [sys.executable, str(ROOT / "dojo.py")] + argv,
            input=stdin,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            env=env,
            timeout=30,
        )

    def test_help_and_version_look_like_clap(self):
        result = self.run_cli(["--help"])
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("Usage: professor-devin", result.stdout)
        self.assertIn("Commands:", result.stdout)
        for name in ("menu", "train", "play", "stats", "categories", "list", "reset", "help"):
            self.assertIn(name, result.stdout)

        result = self.run_cli(["help", "play"])
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("--rounds", result.stdout)
        self.assertIn("--mode", result.stdout)
        self.assertIn("Only labs run real commands on this machine.", result.stdout)

        result = self.run_cli(["help", "train"])
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("--rounds", result.stdout)
        self.assertIn("short lessons", result.stdout)

        for flag in ("-V", "--version"):
            result = self.run_cli([flag])
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertIn("professor-devin 1.1.0", result.stdout)

    def test_train_round_layout_no_color(self):
        result = self.run_cli(["train"], stdin="quit\n")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("round 1/4", result.stdout)
        self.assertIn("✱ ", result.stdout)
        self.assertIn("? hint · skip · quit", result.stdout)
        self.assertIn("❭", result.stdout)
        self.assertIn("lesson ended", result.stdout)
        self.assertIn("lesson notes", result.stdout)
        self.assertIn("no rounds graded this lesson", result.stdout)
        self.assertNotIn("0/0", result.stdout)

    def test_first_run_opens_home_menu_with_tips(self):
        result, text = self.run_main(["q"], profile=None)
        self.assertEqual(result, 0)
        self.assertNotIn("Want tips toggled on?", text)
        self.assertIn("What shall we practice today?", text)
        state = json.loads((self.home / "state.json").read_text())
        self.assertEqual(state["profile"], "with tips")

    def test_second_run_with_profile_skips_wizard(self):
        (self.home).mkdir(parents=True, exist_ok=True)
        dojo.save_state(self.home, dict(dojo.default_state(), profile="veteran"))
        result, text = self.run_main(["q"])
        self.assertEqual(result, 0)
        self.assertNotIn("Want tips toggled on?", text)
        self.assertIn("What shall we practice today?", text)
        self.assertEqual(dojo.load_state(self.home)["profile"], "no tips")

    def test_train_subcommand_never_shows_wizard(self):
        output = io.StringIO()
        with patch.dict(os.environ, {"PROFESSOR_HOME": str(self.home)}):
            with patch.object(dojo, "interactive_terminal", return_value=True):
                with patch.object(dojo.Dojo, "train"):
                    with redirect_stdout(output):
                        self.assertEqual(dojo.main(["train", "--rounds", "2"]), 0)
        self.assertNotIn("Want tips toggled on?", output.getvalue())

    def test_setup_subcommand_and_help(self):
        output = io.StringIO()
        with patch.dict(os.environ, {"PROFESSOR_HOME": str(self.home)}):
            with patch("builtins.input", return_value="1") as read:
                with redirect_stdout(output):
                    self.assertEqual(dojo.main(["setup"]), 0)
        self.assertEqual(read.call_count, 1)
        self.assertIn("start a lesson with professor-devin train", output.getvalue())
        state = json.loads((self.home / "state.json").read_text())
        self.assertEqual(state["profile"], "with tips")

        result = self.run_cli(["--help"])
        self.assertIn("setup", result.stdout)
        result = self.run_cli(["help", "setup"])
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("professor-devin setup", result.stdout)

    def test_get_sh_clones_and_installs(self):
        repo = ROOT.parent
        with tempfile.TemporaryDirectory() as directory:
            # /var is a symlink on macOS; resolve so HOME matches the
            # installer's readlink -f spelling either way.
            root = Path(directory).resolve()
            env = {
                **os.environ,
                "HOME": str(root),
                "PROFESSOR_DEVIN_REPO": str(repo),
                "PROFESSOR_DEVIN_DIR": str(root / "app"),
            }
            for _ in range(2):
                result = subprocess.run(
                    ["bash", str(repo / "get.sh")],
                    input="",
                    env=env,
                    text=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    timeout=60,
                )
                self.assertEqual(result.returncode, 0, result.stdout)
            link = root / ".local" / "bin" / "professor-devin"
            self.assertTrue(link.is_symlink())
            self.assertEqual(
                link.resolve(), (root / "app" / "dojo" / "dojo.py").resolve()
            )

    def test_veteran_profile_forces_recall_but_fix_stays_fix(self):
        content = dojo.load_content(self.home)
        game = dojo.Dojo(self.home, content)
        write_card = next(
            card for card in content["commands"] if card["kind"] == "write"
        )
        fix_card = next(
            card for card in content["commands"] if card["kind"] == "fix"
        )
        game.state["profile"] = "veteran"
        self.assertEqual(game.command_form(write_card), "recall")
        self.assertEqual(game.command_form(fix_card), "fix")
        game.state["profile"] = "beginner"
        self.assertEqual(game.command_form(write_card), "recognize")

    def test_coach_tip_shows_twice_for_beginner_never_for_veteran(self):
        content = dojo.load_content(self.home)
        card = next(
            card for card in content["commands"] if card["kind"] == "write"
        )
        game = dojo.Dojo(self.home, content)
        game.state["profile"] = "beginner"
        for round_number in range(3):
            output = io.StringIO()
            with patch("builtins.input", return_value="skip"):
                with redirect_stdout(output):
                    game.ask_command_card(card, [card], "recognize")
            if round_number < 2:
                self.assertIn("tip  ", output.getvalue())
            else:
                self.assertNotIn("tip  ", output.getvalue())
        veteran = dojo.Dojo(self.home, content)
        veteran.state["profile"] = "veteran"
        output = io.StringIO()
        with patch("builtins.input", return_value="skip"):
            with redirect_stdout(output):
                veteran.ask_command_card(card, [card], "recognize")
        self.assertNotIn("tip  ", output.getvalue())

    def test_force_color_enables_and_zero_disables(self):
        class NonTty(io.StringIO):
            def isatty(self):
                return False

        with patch.dict(os.environ, {"FORCE_COLOR": "1"}):
            os.environ.pop("NO_COLOR", None)
            with redirect_stdout(NonTty()):
                self.assertTrue(dojo.use_color())
        with patch.dict(os.environ, {"FORCE_COLOR": "0"}):
            os.environ.pop("NO_COLOR", None)
            with redirect_stdout(NonTty()):
                self.assertFalse(dojo.use_color())

    def test_fill_in_accepts_the_whole_command(self):
        content = dojo.load_content(self.home)
        card = next(
            card for card in content["commands"]
            if card["kind"] == "write" and card["category"] == "start"
        )
        game = dojo.Dojo(self.home, content)
        self.assertTrue(game.command_response_is_correct(
            card, "fill in", card["answers"][0], None
        ))
        self.assertTrue(game.command_response_is_correct(
            card, "fill in", dojo.command_blank(card), None
        ))


if __name__ == "__main__":
    unittest.main()
