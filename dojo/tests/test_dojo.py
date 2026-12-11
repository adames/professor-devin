import copy
import importlib.util
import io
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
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


class TerminalCapture(io.StringIO):
    def __init__(self, encoding="utf-8", tty=False):
        super().__init__()
        self._encoding = encoding
        self._tty = tty

    @property
    def encoding(self):
        return self._encoding

    def isatty(self):
        return self._tty


def regex_example(pattern):
    sample = pattern[1:] if pattern.startswith("^") else pattern
    sample = sample[:-1] if sample.endswith("$") else sample
    sample = sample.replace("['\"]", "'")
    return re.sub(r"\\(.)", r"\1", sample)


class GradingTests(unittest.TestCase):
    def test_exact_normalization_and_keyword_grading(self):
        item = {
            "answers": ['devin -p "prompt"'],
            "keywords": ["devin -p"],
        }
        self.assertTrue(dojo.grade_answer(item, '  DEVIN   -P "PROMPT" '))
        self.assertTrue(dojo.grade_answer(item, "Use devin -p here"))
        self.assertFalse(dojo.grade_answer(item, "devin -c"))

    def test_slash_trailing_placeholders_accept_multiword_text(self):
        self.assertTrue(dojo.slash_answer_matches("/handoff fix the tests", "/handoff <task>"))
        self.assertTrue(dojo.slash_answer_matches("/btw what changed", "/btw <prompt>"))
        self.assertFalse(dojo.slash_answer_matches("/model a b", "/model"))
        self.assertFalse(dojo.slash_answer_matches("/mode smart now", "/mode <mode>"))
        self.assertFalse(dojo.slash_answer_matches("/revert 3 4", "/revert <step>"))

    def test_session_flashcard_accepts_command_and_slash_aliases(self):
        with tempfile.TemporaryDirectory() as directory:
            content = dojo.load_content(Path(directory))
        card = next(item for item in content["flash"] if item["id"] == "card-05")
        self.assertTrue(dojo.flash_command_matches(card, "devin ls"))
        self.assertTrue(dojo.flash_command_matches(card, "/resume"))

    def test_keyword_set_requires_all_keywords(self):
        item = {"answers": ["full answer"], "keywords": ["config.local.json", "gitignored"]}
        self.assertTrue(dojo.grade_answer(item, "config.local.json is gitignored"))
        self.assertFalse(dojo.grade_answer(item, "config.local.json"))

    def test_tool_approval_card_accepts_press_e_to_edit(self):
        cards = dojo.load_json_items(ROOT / "content" / "cards.json")
        item = next(card for card in cards if card["id"] == "card-78")
        choices = "Allow, Bypass mode, or Deny. Allow lasts Once, Session, Project, or Always."
        self.assertTrue(dojo.grade_answer(item, choices + " Press e to edit."))
        self.assertFalse(dojo.grade_answer(item, choices))

    def test_permission_modes_card_requires_normal_as_fallback(self):
        cards = dojo.load_json_items(ROOT / "content" / "cards.json")
        item = next(card for card in cards if card["id"] == "card-17")
        modes = "normal, accept-edits, smart, dangerous, autonomous"
        self.assertFalse(dojo.grade_answer(item, modes + "; uses config permission_mode"))
        self.assertFalse(dojo.grade_answer(item, modes + "; uses config permission_mode, then auto"))
        self.assertFalse(dojo.grade_answer(item, modes + "; permission_mode falls back to auto"))
        self.assertFalse(dojo.grade_answer(item, modes + "; permission_mode defaults to auto, not normal"))
        self.assertFalse(dojo.grade_answer(item, modes + "; if permission_mode is unset, it uses auto"))
        self.assertFalse(dojo.grade_answer(item, modes + "; permission_mode uses auto rather than normal by default"))
        self.assertFalse(dojo.grade_answer(item, modes + "; without permission_mode, auto is selected"))
        self.assertTrue(dojo.grade_answer(item, modes + "; uses config permission_mode, then normal"))
        self.assertTrue(dojo.grade_answer(item, modes + "; permission_mode falls back to `normal`"))
        self.assertTrue(dojo.grade_answer(item, modes + "; normal is the default without permission_mode"))
        self.assertTrue(dojo.grade_answer(
            item,
            "normal, accept-edits, smart, dangerous, autonomous. "
            "It uses permission_mode from config; if unset, it uses normal.",
        ))
        self.assertTrue(dojo.grade_answer(item, modes + "; without a permission_mode override, Devin runs in normal"))
        self.assertTrue(dojo.grade_answer(item, modes + "; uses permission_mode; otherwise, the CLI uses normal"))
        self.assertTrue(dojo.grade_answer(item, modes + "; Devin uses normal when permission_mode is unset"))

    def test_multiple_choice_letter_and_choice_text(self):
        item = {"answers": ["accept-edits"], "keywords": ["accept-edits"]}
        choices = ["auto", "accept-edits", "smart", "dangerous"]
        self.assertTrue(dojo.grade_answer(item, "b", choices))
        self.assertTrue(dojo.grade_answer(item, "accept-edits", choices))
        self.assertFalse(dojo.grade_answer(item, "a", choices))

    def test_flash_choice_number_uses_displayed_order(self):
        item = {"answers": ["accept-edits"], "keywords": ["accept-edits"]}
        choices = ["smart", "dangerous", "auto", "accept-edits"]
        self.assertTrue(dojo.grade_answer(item, "4", choices))
        self.assertFalse(dojo.grade_answer(item, "2", choices))
        self.assertFalse(dojo.grade_answer(item, "²", choices))

    def test_numeric_flash_answer_text_wins_over_its_position(self):
        item = {"answers": ["2"], "keywords": ["2"]}
        choices = ["3", "4", "2", "1"]
        self.assertTrue(dojo.grade_answer(item, "2", choices))
        self.assertTrue(dojo.grade_answer(item, "3", choices))
        self.assertFalse(dojo.grade_answer(item, "1", choices))

    def test_only_the_long_prose_flashcards_offer_self_grading(self):
        expected = {"card-17", "card-18", "card-22", "card-68", "card-69", "card-78"}
        with tempfile.TemporaryDirectory() as directory:
            content = dojo.load_content(Path(directory))
        prompting = {
            item["id"] for item in content["flash"]
            if dojo.flash_needs_self_grade(item, item.get("choices"))
        }
        self.assertEqual(prompting, expected)


class ProgressStateTests(unittest.TestCase):
    def test_review_tracks_seen_correct_missed_and_mastery(self):
        state = {"items": {}}
        progress = dojo.review_item(state, "one", True)
        self.assertEqual(progress, {"seen": 1, "correct": 1, "missed": False})
        self.assertEqual(dojo.item_status(progress), "seen")
        self.assertFalse(dojo.item_is_mastered(progress))

        dojo.review_item(state, "one", False)
        self.assertEqual(progress, {"seen": 2, "correct": 1, "missed": True})
        self.assertEqual(dojo.item_status(progress), "missed")
        self.assertFalse(dojo.item_is_mastered(progress))

        dojo.review_item(state, "one", True)
        self.assertEqual(progress, {"seen": 3, "correct": 2, "missed": False})
        self.assertEqual(dojo.item_status(progress), "done")
        self.assertTrue(dojo.item_is_mastered(progress))

    def test_legacy_box_state_remains_readable(self):
        self.assertTrue(dojo.item_is_missed({"box": 1, "seen": 2, "correct": 1}))
        self.assertFalse(dojo.item_is_missed({"box": 2, "seen": 2, "correct": 1}))
        self.assertTrue(dojo.item_is_mastered({"box": 4, "seen": 3, "correct": 2}))
        self.assertFalse(dojo.item_is_missed({"seen": 8, "correct": 7}))


class SelectionTests(unittest.TestCase):
    def test_blended_missed_unseen_review_and_seed_determinism(self):
        items = [
            {"id": "miss-a"},
            {"id": "miss-b"},
            {"id": "miss-c"},
            {"id": "new-a"},
            {"id": "weak"},
            {"id": "strong"},
        ]
        state = {
            "items": {
                "miss-a": {"seen": 1, "correct": 0, "missed": True},
                "miss-b": {"seen": 1, "correct": 0, "missed": True},
                "miss-c": {"seen": 1, "correct": 0, "missed": True},
                "weak": {"seen": 4, "correct": 2, "missed": False},
                "strong": {"seen": 4, "correct": 4, "missed": False},
            }
        }
        first_pick = dojo.select_item(items, state, random.Random(10), missed_seen=0)
        self.assertIn(first_pick["id"], {"miss-a", "miss-b", "miss-c"})

        blended_unseen = dojo.select_item(
            items,
            state,
            random.Random(10),
            played={"miss-a", "miss-b"},
            missed_seen=dojo.MISSED_PER_LESSON,
        )
        self.assertEqual(blended_unseen["id"], "new-a")

        remaining_missed = dojo.select_item(
            items,
            state,
            random.Random(10),
            played={"miss-a", "miss-b", "new-a"},
            missed_seen=dojo.MISSED_PER_LESSON,
        )
        self.assertEqual(remaining_missed["id"], "miss-c")

        weakest_review = dojo.select_item(
            items,
            state,
            random.Random(10),
            played={"miss-a", "miss-b", "miss-c", "new-a"},
            missed_seen=dojo.MISSED_PER_LESSON,
        )
        self.assertEqual(weakest_review["id"], "weak")

        first = dojo.select_item(items[:3], {}, random.Random(9))["id"]
        second = dojo.select_item(items[:3], {}, random.Random(9))["id"]
        self.assertEqual(first, second)


class FlashSessionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.home = Path(self.temp.name)
        self.items = [
            {
                "id": "flash-%d" % index,
                "topic": "start",
                "q": "Question %d" % index,
                "answers": ["correct"],
                "keywords": ["correct"],
                "hint": "hint",
                "explain": "Explanation.",
            }
            for index in range(7)
        ]
        state = {
            "items": {
                item["id"]: {"seen": 1, "correct": 1, "missed": False}
                for item in self.items
            }
        }
        self.game = dojo.Dojo(self.home, {
            "flash": self.items,
            "drill": [],
            "combo": [],
        })
        self.game.state = state
        self.game.begin_session(seed=4)

    def tearDown(self):
        self.temp.cleanup()

    def test_wrong_flash_item_is_marked_missed_without_same_session_repeat(self):
        served = []
        responses = iter(["wrong"] * 3)
        with patch("builtins.input", side_effect=responses), redirect_stdout(io.StringIO()):
            for _ in range(3):
                item = self.game.choose_item("flash", self.items)
                self.assertIsNotNone(item)
                served.append(item["id"])
                self.assertFalse(self.game.play_flash(item))
        self.assertEqual(len(served), len(set(served)))
        for item_id in served:
            self.assertTrue(dojo.item_is_missed(self.game.state["items"][item_id]))

    def test_missed_multiple_choice_flashcard_does_not_self_grade(self):
        content = dojo.load_content(self.home)
        item = next(item for item in content["flash"] if item["id"] == "mc-skill-path")
        output = io.StringIO()
        with patch("builtins.input", return_value="wrong") as read, redirect_stdout(output):
            self.assertFalse(self.game.play_flash(item))
        self.assertEqual(read.call_count, 1)
        self.assertNotIn("Does your answer mean the same thing?", output.getvalue())

    def test_missed_prose_flashcard_can_be_self_graded(self):
        content = dojo.load_content(self.home)
        item = next(item for item in content["flash"] if item["id"] == "card-18")
        output = io.StringIO()
        with patch("builtins.input", side_effect=["wrong", "y"]) as read, redirect_stdout(output):
            self.assertTrue(self.game.play_flash(item))
        self.assertEqual(read.call_count, 2)
        self.assertIn(
            "Does your answer mean the same thing? y/n",
            read.call_args_list[1].args[0],
        )
        self.assertEqual(self.game.round_attempts, 1)
        self.assertEqual(self.game.round_correct, 1)

    def test_command_flashcard_accepts_long_option_alias(self):
        content = dojo.load_content(self.home)
        item = next(item for item in content["flash"] if item["id"] == "card-04")
        with patch("builtins.input", return_value="devin --continue"), redirect_stdout(io.StringIO()):
            self.assertTrue(self.game.play_flash(item))

    def test_skip_reveals_answer_without_self_grade_prompt(self):
        item = {
            "id": "skip-card",
            "topic": "start",
            "q": "Question",
            "answers": ["the answer"],
            "keywords": ["answer"],
            "hint": "hint",
            "explain": "The explanation.",
        }
        output = io.StringIO()
        with patch("builtins.input", return_value="skip") as mocked_input:
            with redirect_stdout(output):
                self.assertFalse(self.game.play_flash(item))
        self.assertEqual(mocked_input.call_count, 1)
        self.assertIn("Answer  the answer", output.getvalue())
        self.assertIn("The explanation.", output.getvalue())
        self.assertNotIn("Does your answer mean the same thing?", output.getvalue())

    def test_blank_flash_answer_keeps_the_same_card(self):
        item = self.items[0]
        output = io.StringIO()
        with patch("builtins.input", side_effect=["", item["answers"][0]]) as read, redirect_stdout(output):
            self.assertTrue(self.game.play_flash(item))
        self.assertEqual(read.call_count, 2)
        self.assertIn("Enter an answer", output.getvalue())
        self.assertEqual(self.game.round_attempts, 1)

    def test_missed_reveal_suppresses_duplicate_explanation(self):
        item = {
            "id": "duplicate-reveal",
            "topic": "start",
            "q": "Question",
            "answers": ["same text"],
            "keywords": ["same"],
            "hint": "hint",
            "explain": "same text",
        }
        output = io.StringIO()
        with patch("builtins.input", return_value="skip"):
            with redirect_stdout(output):
                self.assertFalse(self.game.play_flash(item))
        self.assertEqual(output.getvalue().count("same text"), 1)


class SummaryTests(unittest.TestCase):
    def test_weakest_courses_only_lists_incomplete_courses(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            game = dojo.Dojo(home, dojo.load_content(home))
            game.topic_totals = {
                "perfect": [2, 2],
                "weak": [0, 1],
                "partial": [1, 2],
            }
            output = io.StringIO()
            with redirect_stdout(output):
                game.print_summary()
            summary = output.getvalue()
            self.assertIn("Weakest courses  weak, partial", summary)
            self.assertNotIn("perfect", summary.split("Weakest courses", 1)[1])

            game.topic_totals = {"perfect": [1, 1]}
            output = io.StringIO()
            with redirect_stdout(output):
                game.print_summary()
            self.assertIn("Weakest courses  None", output.getvalue())

    def test_missed_summary_deduplicates_and_suppresses_duplicate_explanation(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            game = dojo.Dojo(home, dojo.load_content(home))
            item = {
                "id": "duplicate-summary",
                "topic": "start",
                "q": "Question",
                "answers": ["same text"],
                "keywords": ["same"],
                "hint": "hint",
                "explain": "same text",
            }
            game.session_missed = [item, dict(item)]
            output = io.StringIO()
            with redirect_stdout(output):
                game.print_summary()
        summary = output.getvalue()
        self.assertEqual(summary.count("Question"), 1)
        self.assertEqual(summary.count("same text"), 1)


class ScenarioTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.home = Path(self.temp.name)
        self.content = dojo.load_content(self.home)
        self.game = dojo.Dojo(self.home, self.content)

    def tearDown(self):
        self.temp.cleanup()

    def test_problem_set_reminder_and_blank_command_do_not_spend_turns(self):
        scenario = self.content["combo"][0]
        engine = self.game.new_combo_state()
        output = io.StringIO()
        with patch("builtins.input", side_effect=[" ", "problem", "ticket", "solve"]), redirect_stdout(output):
            self.game.show_combo_intro(scenario)
            self.assertTrue(self.game.run_combo_turns(scenario, engine))
        self.assertIn("%d investigation turns" % scenario["turns"], output.getvalue())
        self.assertIn("Enter a shell command", output.getvalue())
        self.assertIn("problem shows the brief again", output.getvalue())
        self.assertIn("type problem, hint, solve, or quit", output.getvalue())
        self.assertNotIn("ticket", output.getvalue())
        self.assertEqual(output.getvalue().count("You're back in the capstone project folder."), 3)
        self.assertEqual(engine["turns_used"], 0)

    def test_matching_unknown_turn_cost_and_repeat_evidence(self):
        scenario = next(item for item in self.content["combo"] if item["id"] == "pset-release-skill")
        engine = {
            "turns_used": 0,
            "run_ids": set(),
            "evidence_ids": set(),
            "evidence_streak": 0,
            "best_combo": 1,
        }
        output, evidence = self.game.run_combo_command(
            scenario, "cat docs/release-checklist.md", engine
        )
        self.assertIn("release", output.casefold())
        self.assertTrue(evidence)
        output, evidence = self.game.run_combo_command(
            scenario, "cat docs/release-checklist.md", engine
        )
        self.assertFalse(evidence)
        self.assertIn("release", output.casefold())
        output, evidence = self.game.run_combo_command(scenario, "nonsense", engine)
        self.assertEqual(output, "bash: nonsense: command not found")
        self.assertFalse(evidence)
        self.assertEqual(engine["turns_used"], 3)
        self.assertEqual(len(engine["evidence_ids"]), 1)

    def test_combo_build_reset_and_cap(self):
        scenario = next(item for item in self.content["combo"] if item["id"] == "pset-repo-review-rule")
        engine = {
            "turns_used": 0,
            "run_ids": set(),
            "evidence_ids": set(),
            "evidence_streak": 0,
            "best_combo": 1,
        }
        for command in scenario["optimal"]:
            self.game.run_combo_command(scenario, command, engine)
        self.assertEqual(engine["evidence_streak"], 3)
        self.assertEqual(engine["best_combo"], 3)
        self.game.run_combo_command(scenario, "nonsense", engine)
        self.assertEqual(engine["evidence_streak"], 0)
        self.assertEqual(engine["best_combo"], 3)

    def test_powershell_commands_preserve_patterns_and_unknown_errors(self):
        scenario = {
            "prompt": "PS C:\\repo> ",
            "unknown_output": "(no useful output)",
            "commands": [
                {"id": "bash", "match": [r"where(?:\.exe)? bash"], "output": r"C:\MKS Toolkit\bash.exe"},
                {"id": "path", "match": [r"\$env:PATH", r"echo %path%"], "output": r"C:\MKS Toolkit"},
            ],
        }

        def engine():
            return {
                "turns_used": 0,
                "run_ids": set(),
                "evidence_ids": set(),
                "evidence_streak": 0,
                "best_combo": 1,
            }

        output, _ = self.game.run_combo_command(scenario, "WHERE.EXE BASH", engine())
        self.assertIn("MKS Toolkit", output)
        output, _ = self.game.run_combo_command(scenario, "$env:PATH", engine())
        self.assertIn("MKS Toolkit", output)
        output, _ = self.game.run_combo_command(scenario, "echo %path%", engine())
        self.assertIn("MKS Toolkit", output)
        output, _ = self.game.run_combo_command(scenario, "Get-ChildItem foo", engine())
        self.assertEqual(output, scenario["unknown_output"])
        output, _ = self.game.run_combo_command(scenario, "Bogus-Command", engine())
        self.assertEqual(
            output,
            "Bogus-Command : The term 'Bogus-Command' is not recognized as the name of a "
            "cmdlet, function, script file, or operable program.",
        )

    def test_combo_end_explain_displays_confidence(self):
        scenario = dict(self.content["combo"][0], confidence="hypothesis")
        output = io.StringIO()
        with patch.object(dojo, "use_color", return_value=False):
            with patch("builtins.input", side_effect=[
                "solve",
                str(scenario["root_cause"]["answer"] + 1),
                scenario["fix"]["answers"][0],
            ]):
                with redirect_stdout(output):
                    self.game.play_combo(scenario)
        self.assertIn("Confidence  hypothesis", output.getvalue())
        self.assertIn("What does the evidence tell you?", output.getvalue())
        self.assertIn("What would you do next?", output.getvalue())

    def test_typed_exam_fix_accepts_resume_long_option(self):
        scenario = next(item for item in self.content["combo"] if item["id"] == "pset-resume-review")
        output = io.StringIO()
        with patch("builtins.input", side_effect=[
            str(scenario["root_cause"]["answer"] + 1),
            "devin --resume 09c29269-2be4-45ab-9155-712ceddfc3b1",
        ]), redirect_stdout(output):
            root_correct, fix_correct = self.game.ask_combo_questions(scenario)
        self.assertTrue(root_correct)
        self.assertTrue(fix_correct)
        self.assertIn("Next step accepted", output.getvalue())

    def test_typed_exam_fix_rejects_continue_and_reveals_resume_command(self):
        scenario = next(item for item in self.content["combo"] if item["id"] == "pset-resume-review")
        output = io.StringIO()
        with patch("builtins.input", side_effect=[
            str(scenario["root_cause"]["answer"] + 1),
            "devin -c",
        ]), redirect_stdout(output):
            root_correct, fix_correct = self.game.ask_combo_questions(scenario)
            self.game.show_combo_reveal(scenario, self.game.new_combo_state())
        self.assertTrue(root_correct)
        self.assertFalse(fix_correct)
        self.assertIn("Not quite", output.getvalue())
        self.assertIn(
            "Recommended next step    devin -r 09c29269-2be4-45ab-9155-712ceddfc3b1",
            output.getvalue(),
        )

    def test_typed_exam_fix_reprompts_on_blank_without_grading(self):
        scenario = next(item for item in self.content["combo"] if item["id"] == "pset-resume-review")
        output = io.StringIO()
        with patch("builtins.input", side_effect=[
            str(scenario["root_cause"]["answer"] + 1),
            "",
            scenario["fix"]["answers"][0],
        ]), redirect_stdout(output):
            root_correct, fix_correct = self.game.ask_combo_questions(scenario)
        self.assertTrue(root_correct)
        self.assertTrue(fix_correct)
        self.assertIn("Type a command", output.getvalue())
        self.assertEqual(output.getvalue().count("Next step accepted"), 1)
        self.assertNotIn("Not quite", output.getvalue())

    def test_exam_best_persists_and_lower_score_does_not_replace_it(self):
        scenario = next(item for item in self.content["combo"] if item["id"] == "pset-resume-review")
        first_state = {
            "best_combo": 2,
            "evidence_ids": {"evidence-1", "evidence-2"},
            "turns_used": 2,
        }
        output = io.StringIO()
        with redirect_stdout(output):
            self.game.record_combo_result(scenario, first_state, True, True)
        best = 230
        self.assertEqual(self.game.state["exam_best"][scenario["id"]], best)
        self.assertIn("New best %d" % best, output.getvalue())
        dojo.save_state(self.home, self.game.state)
        self.assertEqual(dojo.load_state(self.home)["exam_best"][scenario["id"]], best)

        second_state = {
            "best_combo": 1,
            "evidence_ids": set(),
            "turns_used": scenario["turns"],
        }
        output = io.StringIO()
        with redirect_stdout(output):
            self.game.record_combo_result(scenario, second_state, False, False)
        self.assertIn("Best %d · fewer turns or more evidence beats it" % best, output.getvalue())
        self.assertEqual(self.game.state["exam_best"][scenario["id"]], best)

    def test_developer_problem_sets_have_solvable_evidence_paths(self):
        scenarios = [item for item in self.content["combo"] if item["id"].startswith("pset-")]
        self.assertEqual(len(scenarios), 3)
        for scenario in scenarios:
            with self.subTest(problem_set=scenario["id"]):
                self.assertIn(scenario["topic"], dojo.CATEGORIES)
                state = self.game.new_combo_state()
                for command in scenario["optimal"]:
                    output, evidence = self.game.run_combo_command(scenario, command, state)
                    self.assertTrue(output)
                    self.assertTrue(evidence, command)
                self.assertGreaterEqual(len(state["evidence_ids"]), 2)
                self.assertLess(state["turns_used"], scenario["turns"])

    def test_combo_scoring_math(self):
        self.assertEqual(dojo.combo_score(3, 5, 3, True, True), 390)
        self.assertEqual(dojo.combo_score(0, 0, 1, False, True), 55)


class ContentTests(unittest.TestCase):
    def test_content_schema_regexes_and_optimal_reachability(self):
        with tempfile.TemporaryDirectory() as directory:
            content = dojo.load_content(Path(directory))
        self.assertTrue(dojo.validate_content(content))
        self.assertEqual(len(content["flash"]), 20)
        self.assertEqual(sum("choices" in item for item in content["flash"]), 1)
        topics = set(dojo.CATEGORIES)
        self.assertTrue(
            all(
                item["topic"] in topics
                for key in ("flash", "drill", "combo", "commands")
                for item in content[key]
            )
        )
        self.assertTrue(all(
            item["category"] == item["topic"] for item in content["commands"]
        ))
        for scenario in content["combo"]:
            patterns = []
            for entry in scenario["commands"]:
                self.assertTrue(entry["match"])
                entry_patterns = [
                    re.compile(pattern, re.IGNORECASE) for pattern in entry["match"]
                ]
                patterns.extend(entry_patterns)
                if entry["evidence"]:
                    self.assertTrue(any(
                        pattern.fullmatch(regex_example(source))
                        for pattern, source in zip(entry_patterns, entry["match"])
                    ))
                for pattern, source in zip(entry_patterns, entry["match"]):
                    self.assertTrue(pattern.fullmatch(regex_example(source)))
            for command in scenario["optimal"]:
                self.assertTrue(any(
                    pattern.fullmatch(dojo.normalize_whitespace(command)) for pattern in patterns
                ))

    def test_scenario_fix_answers_must_be_devin_commands(self):
        with tempfile.TemporaryDirectory() as directory:
            content = dojo.load_content(Path(directory))
        scenario = next(item for item in content["combo"] if item["id"] == "pset-resume-review")
        scenario["fix"]["answers"] = ["cat README.md"]
        with self.assertRaisesRegex(ValueError, "invalid fix answer in pset-resume-review"):
            dojo.validate_content(content)

    def test_legacy_custom_topics_and_categories_map_to_courses(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            content = dojo.load_content(home)
            command = copy.deepcopy(content["commands"][0])
            command.update({"id": "custom-legacy-command", "category": "launch", "topic": "launch"})
            flash = copy.deepcopy(content["flash"][0])
            flash.update({"id": "custom-legacy-flash", "topic": "slash"})
            custom_dir = home / "content"
            custom_dir.mkdir()
            (custom_dir / "legacy.json").write_text(
                json.dumps([command, flash]),
                encoding="utf-8",
            )
            loaded = dojo.load_content(home)
        self.assertTrue(dojo.validate_content(loaded))
        custom_command = next(item for item in loaded["commands"] if item["id"] == "custom-legacy-command")
        custom_flash = next(item for item in loaded["flash"] if item["id"] == "custom-legacy-flash")
        self.assertEqual((custom_command["category"], custom_command["topic"]), ("start", "start"))
        self.assertEqual(custom_flash["topic"], "modes")

    def test_content_glob_loading(self):
        with tempfile.TemporaryDirectory() as directory:
            content = dojo.load_content(Path(directory))
        expected_flash = [
            item["id"]
            for path in sorted((ROOT / "content").glob("cards*.json"))
            for item in json.loads(path.read_text(encoding="utf-8"))
        ]
        expected_combos = [
            item["id"]
            for path in sorted((ROOT / "content").glob("scenarios*.json"))
            for item in json.loads(path.read_text(encoding="utf-8"))
        ]
        self.assertEqual([item["id"] for item in content["flash"]], expected_flash)
        self.assertEqual([item["id"] for item in content["combo"]], expected_combos)

        optional = copy.deepcopy(content)
        for category in ("flash", "combo", "commands"):
            for item in optional[category]:
                item.pop("tags", None)
                item.pop("source", None)
                item.pop("confidence", None)
        self.assertTrue(dojo.validate_content(optional))

    def test_help_source_citations_use_the_saved_help_lines(self):
        with tempfile.TemporaryDirectory() as directory:
            content = dojo.load_content(Path(directory))
        cards = {card["id"]: card for card in content["commands"]}
        for card_id, source, expected in (
            ("cmd-models-list", "models-list.txt:3", "Usage: devin models list"),
            ("cmd-maintenance-version", "devin.txt:121", "--version"),
        ):
            with self.subTest(card=card_id):
                card = cards[card_id]
                self.assertEqual(card["source"], source)
                filename, line = source.rsplit(":", 1)
                source_line = (ROOT / "content" / "help" / filename).read_text(
                    encoding="utf-8"
                ).splitlines()[int(line) - 1]
                self.assertIn(expected, source_line)

    def test_old_slash_history_still_loads(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            home.mkdir(exist_ok=True)
            (home / "state.json").write_text(
                json.dumps({"items": {"slash-old-card": {"box": 3}}}),
                encoding="utf-8",
            )
            state = dojo.load_state(home)
        self.assertNotIn("slash", dojo.CATEGORIES)
        self.assertEqual(state["items"]["slash-old-card"]["box"], 3)

    def test_removed_flash_hypothesis_confidence_is_shown_on_synthetic_card(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            content = dojo.load_content(home)
            item = {
                "id": "synthetic-hypothesis",
                "topic": "start",
                "q": "What confidence label should this support answer show?",
                "answers": ["hypothesis"],
                "keywords": ["hypothesis"],
                "hint": "A tentative finding.",
                "explain": "This is a synthetic confidence-display fixture.",
                "confidence": "hypothesis",
            }
            game = dojo.Dojo(home, content)
            output = io.StringIO()
            with patch.object(dojo, "use_color", return_value=False):
                with patch("builtins.input", return_value="skip"):
                    with redirect_stdout(output):
                        game.play_flash(item)
        self.assertIn("Confidence  hypothesis", output.getvalue())


class EndToEndTests(unittest.TestCase):
    def test_piped_session_saves_state(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            env = {
                **os.environ,
                "DOJO_HOME": str(root / "dojo-home"),
                "HOME": str(root / "home"),
                "NO_COLOR": "1",
            }
            Path(env["HOME"]).mkdir()
            command = [
                sys.executable,
                str(ROOT / "dojo.py"),
                "play",
                "--seed",
                "1",
                "--rounds",
                "3",
                "--no-live",
            ]
            result = subprocess.run(
                command,
                input="skip\nskip\nskip\n",
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                env=env,
                timeout=20,
            )
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertIn("Round 1/3", result.stdout)
            self.assertNotIn("Pebble Pup", result.stdout)
            state_path = Path(env["DOJO_HOME"]) / "state.json"
            self.assertTrue(state_path.exists())
            state = json.loads(state_path.read_text())
            self.assertEqual(state["sessions"], 1)
            self.assertEqual(sum(row["seen"] for row in state["items"].values()), 3)


class PresentationTests(unittest.TestCase):
    def test_fresh_stats_offer_a_first_lesson_instead_of_zero_accuracy(self):
        out = io.StringIO()
        with redirect_stdout(out):
            dojo.show_stats(dojo.default_state())
        self.assertIn("professor-devin train.", out.getvalue())
        self.assertNotIn("0/0", out.getvalue())

    def make_game(self, home, item):
        return dojo.Dojo(Path(home), {
            "flash": [item],
            "drill": [],
            "combo": [],
        })

    def test_scripted_train_session_has_reproducible_vertical_rhythm(self):
        screenshot_path = ROOT.parent / "tools" / "screenshots.py"
        spec = importlib.util.spec_from_file_location("professor_screenshots", screenshot_path)
        screenshots = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(screenshots)

        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            content = dojo.load_content(home)
            game = dojo.Dojo(home, content)
            game.state["profile"] = "beginner"
            recall = next(card for card in content["commands"] if card["id"] == "cmd-launch-print")
            recognize = next(
                card for card in content["commands"]
                if card["kind"] == "write" and card["id"] != recall["id"]
            )
            flash = next(item for item in content["flash"] if item["id"] == "card-01")
            exam = next(item for item in content["combo"] if item["id"] == "pset-resume-review")
            curriculum_ids = {
                item["id"]
                for kind in ("commands", "flash", "combo")
                for item in content[kind]
            }
            planned_ids = {recall["id"], recognize["id"], flash["id"], exam["id"]}
            threshold_count = (len(curriculum_ids) * 20 + 99) // 100
            seeded_ids = sorted(curriculum_ids - planned_ids)[:max(0, threshold_count - 2)]
            game.state["items"] = {
                item_id: {"box": 2, "correct": 1, "seen": 1}
                for item_id in seeded_ids
            }
            answers = [
                recall["answers"][0],
                "not a listed choice",
                "not the answer",
                *exam["optimal"],
                "solve",
                str(exam["root_cause"]["answer"] + 1),
                exam["fix"]["answers"][0],
            ]

            def scripted_train():
                game.begin_session(seed=1)
                game.print_session_header("Train %s scripted lesson" % dojo.glyph("separator"))
                game.training_header(recall, "recall", 1, 4)
                game.ask_command_card(recall, content["commands"], "recall")
                game.print_level_up()
                game.training_header(recognize, "recognize", 2, 4)
                game.ask_command_card(recognize, content["commands"], "recognize")
                game.print_level_up()
                game.header(flash, "flash", 3, 4)
                game.play_flash(flash)
                game.print_level_up()
                game.header(exam, "combo", 4, 4)
                game.play_combo(exam)
                game.print_level_up()
                game.print_summary(training=True)

            text, marks = screenshots.capture_session(scripted_train, answers, tty=True)

        self.assertIsNone(marks["eof"])
        plain = dojo.SGR_PATTERN.sub("", text)
        lines = plain.splitlines()
        budget_index = next(
            index for index, line in enumerate(lines)
            if line.startswith("You have 6 investigation turns")
        )
        self.assertEqual(lines[budget_index - 1], "")
        self.assertTrue(lines[budget_index - 2])
        blank_run = 0
        for line in lines:
            blank_run = blank_run + 1 if not line else 0
            self.assertLess(blank_run, 3)

        headers = [
            index for index, line in enumerate(lines)
            if re.match(r"^Round \d+/\d+", line)
        ]
        self.assertEqual(len(headers), 4)
        self.assertEqual(lines[headers[0] - 2:headers[0]], ["", ""])
        for index in headers[1:]:
            self.assertEqual(lines[index - 3], "")
            self.assertRegex(lines[index - 2], r"^[━=]{20,}$")
            self.assertEqual(lines[index - 1], "")

        hairline = re.compile(r"^(?:─|-){20,}$")
        closing_rules = [
            index + 1 for index, line in enumerate(lines[:-1])
            if line.startswith("❭ ") and hairline.match(lines[index + 1])
        ]
        self.assertTrue(closing_rules)
        for index in closing_rules:
            self.assertEqual(lines[index + 1], "")

        evidence_index = next(
            index for index, line in enumerate(lines)
            if line.startswith("Evidence ") and " · Turns " not in line
        )
        self.assertEqual(lines[evidence_index + 1], "● New best 230")
        self.assertTrue(lines[evidence_index + 2].startswith("● Level up:"))

        self.assertFalse(any(
            first and first == second
            for first, second in zip(lines, lines[1:])
        ))

    @staticmethod
    def answer_with_prompt(responses):
        def answer(prompt=""):
            print(prompt, end="")
            return next(responses)
        return answer

    def test_no_color_full_session_has_plain_danger_labels(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home = root / "home"
            home.mkdir()
            env = {
                **os.environ,
                "DOJO_HOME": str(root / "dojo-home"),
                "HOME": str(home),
                "NO_COLOR": "1",
                "FORCE_COLOR": "1",
            }
            env.pop("DEVIN_DESKTOP_AUTH_TOKEN", None)
            result = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "dojo.py"),
                    "play",
                    "--seed",
                    "1",
                    "--no-live",
                ],
                input="skip\n" * 40,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                env=env,
                timeout=20,
            )
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertNotIn("\x1b", result.stdout)
        self.assertIn("[✕ Not quite]", result.stdout)
        self.assertIn("Professor Devin %s Play" % dojo.glyph("separator"), result.stdout)
        self.assertRegex(result.stdout, r"Round \d+/\d+")
        self.assertRegex(result.stdout, r"\n\n━+\n\nRound 2/")

    def test_color_flash_distinguishes_question_hint_and_feedback(self):
        item = {
            "id": "path-card",
            "topic": "start",
            "q": "Where is the PATH?",
            "answers": ["the answer"],
            "keywords": ["answer"],
            "hint": "Think of the environment.",
            "explain": "The explanation.",
        }
        output = TerminalCapture(tty=True)
        with tempfile.TemporaryDirectory() as directory:
            game = self.make_game(directory, item)
            responses = iter(["?", "wrong", "the answer"])
            with patch.object(dojo, "use_color", return_value=True), redirect_stdout(output):
                with patch("builtins.input", side_effect=self.answer_with_prompt(responses)):
                    game.play_flash(item)
                    game.play_flash(item)
        text = output.getvalue()
        self.assertIn("\x1b[1m✱ Where is the PATH?\x1b[0m", text)
        self.assertIn("\x1b[1;33mHint\x1b[0m  Think of the environment.", text)
        self.assertIn("\x1b[1;31m✕ Not quite\x1b[0m", text)
        self.assertIn("Answer  \x1b[1mthe answer\x1b[0m", text)
        self.assertIn("\x1b[1;32m● Well recalled\x1b[0m", text)
        self.assertIn("\nThe explanation.\n", text)
        accent_sequence = "\x1b[33m"
        accent_positions = [
            match.end() for match in re.finditer(re.escape(accent_sequence), text)
        ]
        self.assertTrue(accent_positions)
        self.assertTrue(all(text[position:].startswith("❭") for position in accent_positions))
        self.assertEqual(dojo.chrome("Session summary"), "Session summary")

    def test_ascii_fallback_omits_all_unicode_glyphs(self):
        output = TerminalCapture(encoding="ascii")
        names = (
            "prompt", "question", "found", "empty", "separator", "quit",
            "strong_rule", "hairline", "enter",
        )
        with patch.object(dojo, "use_color", return_value=False):
            with redirect_stdout(output):
                print("".join(dojo.glyph(name) for name in names))
                print(dojo.dots(1, 2))
                print(dojo.score_bar(0.5))
                print(dojo.rule(), dojo.rule(is_strong=True))
        text = output.getvalue()
        for character in "❭✱●○·✕━─↵":
            self.assertNotIn(character, text)

    def test_chrome_preserves_proper_capitalization(self):
        self.assertEqual(
            dojo.chrome("Professor Devin: Practice for Devin CLI with professor-devin"),
            "Professor Devin: Practice for Devin CLI with professor-devin",
        )

    def test_plain_banner_fits_narrow_terminals(self):
        for encoding in ("utf-8", "ascii"):
            for width in (20, 30, 32, 46, 90):
                with self.subTest(encoding=encoding, width=width):
                    output = TerminalCapture(encoding=encoding)
                    with patch.object(dojo, "terminal_width", return_value=width):
                        with patch.object(dojo, "use_color", return_value=False), redirect_stdout(output):
                            dojo.print_banner("Setup")
                    text = output.getvalue()
                    text.encode(encoding)
                    lines = text.splitlines()
                    self.assertTrue(all(dojo.visible_length(line) <= width for line in lines))
                    self.assertEqual(lines[0], "PROFESSOR DEVIN")

    def test_launch_splash_falls_back_to_plain_title(self):
        self.assertFalse(hasattr(dojo, "OTTER_LARGE_UNICODE"))
        self.assertEqual(len(dojo.PROF_DEVIN_UNICODE), 9)
        self.assertEqual(max(map(dojo.visible_length, dojo.PROF_DEVIN_UNICODE)), 28)
        for size, encoding, tty, env_override, splash, alternate in (
            ((80, 40), "utf-8", True, {}, True, True),
            ((80, 24), "utf-8", True, {}, True, True),
            ((48, 33), "utf-8", True, {}, True, True),
            ((48, 60), "utf-8", True, {}, True, True),
            ((27, 60), "utf-8", True, {}, False, False),
            ((80, 17), "utf-8", True, {}, False, True),
            ((52, 38), "utf-8", True, {}, True, True),
            ((80, 40), "ascii", True, {}, False, True),
            ((80, 40), "utf-8", False, {}, False, False),
            ((80, 40), "utf-8", True, {"TERM": "dumb"}, False, False),
            ((80, 40), "utf-8", True, {"NO_COLOR": ""}, False, False),
        ):
            with self.subTest(size=size, encoding=encoding, tty=tty, env=env_override):
                output = TerminalCapture(encoding=encoding, tty=tty)
                env = {"TERM": "xterm-256color", "WT_SESSION": "test", **env_override}
                with patch.dict(os.environ, env, clear=True), redirect_stdout(output):
                    with patch.object(sys, "stdin", TerminalCapture(tty=True)), patch.object(
                        dojo, "use_color", return_value=False
                    ):
                        with patch.object(dojo.shutil, "get_terminal_size", return_value=os.terminal_size(size)):
                            with patch("builtins.input", side_effect=self.answer_with_prompt(iter(["q"]))):
                                dojo.menu_lesson(None, dict(dojo.default_state(), profile="beginner"), splash=True)
                enter, leave = "\x1b[?1049h\x1b[2J\x1b[H", "\x1b[?1049l"
                text = output.getvalue()
                text.encode(encoding)
                title = "PROFESSOR DEVIN"
                if splash:
                    title = "\n".join(dojo.PROF_DEVIN_UNICODE) + "\n\n" + " " * 2 + "Teaches Devin using CLI"
                    self.assertNotIn("\nPROFESSOR DEVIN\n", text)
                self.assertTrue(text.startswith((enter if alternate else "") + title), text)
                self.assertEqual(text.count(enter), int(alternate))
                self.assertEqual(text.count(leave), int(alternate))
                if alternate:
                    self.assertTrue(text.endswith(leave))
                self.assertIn("0-4 to choose", text)

    def test_splash_centers_both_caption_lines_and_reports_version(self):
        for installed, browser, suffix in (
            ("3000.17.2", False, " · Your version 3000.17.2"),
            (None, False, " · No local Devin CLI"),
            (None, True, ""),
        ):
            with self.subTest(installed=installed, browser=browser):
                output = TerminalCapture()
                with redirect_stdout(output), patch.object(dojo, "terminal_width", return_value=80), patch.object(
                    dojo, "installed_cli_version", return_value=installed
                ) as detect, patch.object(dojo, "in_browser", return_value=browser), patch.object(
                    dojo, "use_color", return_value=False
                ):
                    dojo.print_banner(None, splash=True)
                lines = output.getvalue().splitlines()
                self.assertEqual(lines[:9], list(dojo.PROF_DEVIN_UNICODE))
                self.assertEqual(lines[9], "")
                version = "Lessons from %s%s" % (dojo.content_cli_version(), suffix)
                self.assertEqual(lines[10:], [" " * max(0, (28 - len(line)) // 2) + line for line in (
                    "Teaches Devin using CLI", version
                )])
                detect.assert_called_once_with()

    def test_browser_banner_skips_cli_probe_and_omits_cli_status(self):
        with patch.object(dojo.sys, "platform", "emscripten"), patch.object(
            dojo.subprocess, "run"
        ) as run, patch.object(dojo, "use_color", return_value=False):
            self.assertTrue(dojo.in_browser())
            self.assertIsNone(_cli_version_patch.temp_original())
            run.assert_not_called()
            self.assertEqual(
                dojo.banner_caption(None, None)[2],
                "Practice for Devin CLI %s" % dojo.content_cli_version(),
            )
            self.assertEqual(
                dojo.splash_caption(None)[1],
                "Lessons from %s" % dojo.content_cli_version(),
            )

    def test_first_menu_shows_splash_and_setup_stays_plain(self):
        for command, answers in (
            ("menu", ["q"]),
            ("setup", ["2"]),
        ):
            with self.subTest(command=command), tempfile.TemporaryDirectory() as directory:
                output = TerminalCapture(tty=True)
                env = {"TERM": "xterm", "WT_SESSION": "test", "PROFESSOR_HOME": directory}
                with patch.dict(os.environ, env, clear=True), redirect_stdout(output):
                    with patch.object(sys, "stdin", TerminalCapture(tty=True)), patch.object(
                        dojo.shutil, "get_terminal_size", return_value=os.terminal_size((80, 40))
                    ):
                        with patch("builtins.input", side_effect=self.answer_with_prompt(iter(answers))):
                            self.assertEqual(dojo.main([command]), 0)
                text = output.getvalue()
                if command == "menu":
                    self.assertEqual(text.count("\n".join(dojo.PROF_DEVIN_UNICODE)), 1)
                    self.assertEqual(text.count(dojo.PROF_DEVIN_UNICODE[0]), 1)
                else:
                    self.assertIn("Orientation", text)
                    self.assertNotIn(dojo.PROF_DEVIN_UNICODE[0], text)

    def test_menu_pages_restore_the_study_buffer_on_navigation_and_quit(self):
        output = TerminalCapture(tty=True)
        env = {"TERM": "xterm-256color", "WT_SESSION": "test"}
        responses = iter(["2", "", "4", "", "0", "", "3", "1", "", "q"])
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            dojo.save_state(home, dict(dojo.default_state(), profile="beginner"))
            with patch.dict(os.environ, env, clear=True), redirect_stdout(output):
                with patch.object(sys, "stdin", TerminalCapture(tty=True)):
                    with patch.object(dojo.shutil, "get_terminal_size", return_value=os.terminal_size((90, 55))):
                        with patch("builtins.input", side_effect=self.answer_with_prompt(responses)):
                            with patch.object(dojo.Dojo, "play", side_effect=lambda **_: print("study log")):
                                dojo.home_menu(home, dojo.load_content(home))
        enter, leave = "\x1b[?1049h\x1b[2J\x1b[H", "\x1b[?1049l"
        text = output.getvalue()
        self.assertEqual(text.count("\n".join(dojo.PROF_DEVIN_UNICODE)), 5)
        for label in ("Professor Devin: What shall we practice today?",
                      "Courses", "Report Card", "Orientation", "Study Hall"):
            self.assertTrue(any(label in page.split(leave)[0] for page in text.split(enter)[1:]), label)
        self.assertEqual(text.count(enter), text.count(leave))
        self.assertIn(leave + "study log", text)
        self.assertIn("\x1b[1A\r\x1b[2K", text.split("study log", 1)[1].split(enter, 1)[0])

    def test_screen_controls_are_optional_and_restore_the_terminal_on_interrupt(self):
        for tty, env, size, effects in (
            (True, {"TERM": "xterm", "WT_SESSION": "test"}, (90, 35), True),
            (False, {"TERM": "xterm", "WT_SESSION": "test"}, (90, 35), False),
            (True, {"TERM": "dumb", "WT_SESSION": "test"}, (90, 35), False),
            (True, {"TERM": "xterm", "WT_SESSION": "test", "NO_COLOR": "1"}, (90, 35), False),
            (True, {"TERM": "xterm", "WT_SESSION": "test"}, (40, 35), False),
            (True, {"TERM": "xterm", "WT_SESSION": "test"}, (90, 2), False),
        ):
            with self.subTest(tty=tty, env=env, size=size):
                output = TerminalCapture(tty=tty)
                with patch.dict(os.environ, env, clear=True), redirect_stdout(output):
                    with patch.object(sys, "stdin", TerminalCapture(tty=True)):
                        with patch.object(dojo.shutil, "get_terminal_size", return_value=os.terminal_size(size)):
                            with self.assertRaises(KeyboardInterrupt):
                                with dojo.menu_screen(print, "menu"):
                                    raise KeyboardInterrupt
                expected = "\x1b[?1049h\x1b[2J\x1b[Hmenu\n\x1b[?1049l" if effects else "menu\n"
                self.assertEqual(output.getvalue(), expected)

    def test_flash_keeps_questions_answers_and_feedback_without_self_grade(self):
        item = {
            "id": "path-card", "topic": "start", "q": "Where is the PATH?",
            "answers": ["the answer"], "keywords": ["answer"], "hint": "hint", "explain": "The explanation.",
        }
        output = TerminalCapture(tty=True)
        responses = iter(["wrong input", "the answer"])

        def answer(prompt=""):
            response = next(responses)
            print(prompt + response)
            return response

        with tempfile.TemporaryDirectory() as directory:
            game = self.make_game(directory, item)
            env = {"TERM": "xterm-256color", "WT_SESSION": "test"}
            with patch.dict(os.environ, env, clear=True), redirect_stdout(output):
                with patch.object(sys, "stdin", TerminalCapture(tty=True)), patch("builtins.input", side_effect=answer):
                    game.play_flash(item)
                    game.play_flash(item)
        text = output.getvalue()
        self.assertEqual(text.count("Where is the PATH?"), 2)
        self.assertIn("wrong input\n", text)
        self.assertIn("The explanation.", text)
        self.assertIn("the answer\n", text)
        self.assertNotIn("\x1b[2J", text)
        self.assertNotIn("does your answer mean the same thing? y/n", text)
        self.assertEqual(text.count("\x1b[1A\r\x1b[2K"), 0)

    def test_say_wraps_to_width_with_hanging_indent(self):
        output = TerminalCapture()
        text = "%s %s" % (
            dojo.glyph("question"),
            " ".join("word%d" % i for i in range(12)),
        )
        with patch.object(dojo, "use_color", return_value=False):
            with patch("dojo.terminal_width", return_value=30):
                with redirect_stdout(output):
                    dojo.say(text, hang=2)
        lines = output.getvalue().splitlines()
        self.assertGreater(len(lines), 1)
        for line in lines:
            self.assertLessEqual(dojo.visible_length(line), 30)
        for line in lines[1:]:
            self.assertTrue(line.startswith("  word"), line)
            self.assertNotEqual(line[2], " ")
        self.assertEqual(" ".join(line.strip() for line in lines), text)

        output = TerminalCapture()
        with patch.object(dojo, "use_color", return_value=False):
            with patch("dojo.terminal_width", return_value=30):
                with redirect_stdout(output):
                    dojo.say("alpha  beta")
        self.assertEqual(output.getvalue(), "alpha  beta\n")

    def test_say_keeps_styles_across_wrapped_lines(self):
        output = TerminalCapture()
        with patch.object(dojo, "use_color", return_value=True):
            with patch("dojo.terminal_width", return_value=12):
                with redirect_stdout(output):
                    dojo.say(dojo.muted("alpha beta gamma delta"))
        lines = output.getvalue().splitlines()
        self.assertGreaterEqual(len(lines), 2)
        for line in lines:
            self.assertTrue(line.startswith("\033[2m"), line)
            self.assertTrue(line.endswith("\033[0m"), line)
            self.assertLessEqual(dojo.visible_length(line), 12)

    def test_footer_wraps_between_hints_only(self):
        output = TerminalCapture()
        with patch.object(dojo, "use_color", return_value=False):
            with patch("dojo.terminal_width", return_value=30):
                with redirect_stdout(output):
                    dojo.footer(
                        "0-4 to choose",
                        "%s today's class" % dojo.glyph("enter"),
                        "q quit",
                    )
        lines = output.getvalue().splitlines()
        self.assertGreaterEqual(len(lines), 2)
        for line in lines:
            self.assertLessEqual(dojo.visible_length(line), 30)
        for hint in ("0-4 to choose", "↵ today's class", "q quit"):
            self.assertEqual(
                sum(1 for line in lines if hint in line), 1, hint
            )
        self.assertFalse(any(line.rstrip().endswith("q") for line in lines))

    def test_ascii_output_has_no_non_ascii(self):
        item = {
            "id": "ascii-card",
            "topic": "start",
            "q": "Question",
            "answers": ["the answer"],
            "keywords": ["answer"],
            "hint": "hint",
            "explain": "The explanation.",
        }
        output = TerminalCapture(encoding="ascii")
        with tempfile.TemporaryDirectory() as directory:
            game = self.make_game(directory, item)
            game.state["profile"] = "beginner"
            with patch.object(dojo, "use_color", return_value=False):
                with patch.object(dojo, "installed_cli_version", return_value="3000.15.14"):
                    with redirect_stdout(output):
                        dojo.print_banner(None)
                        dojo.footer("%s continue" % dojo.glyph("enter"))
                        dojo.print_orientation(dojo.default_state())
                        game.coach_tip("flash")
        text = output.getvalue()
        text.encode("ascii")
        self.assertIn("Professor Devin", text)
        self.assertIn("enter continue", text)

    def test_configure_output_replaces_undecodable_characters(self):
        capture = TerminalCapture(encoding="ascii")
        capture.reconfigure = unittest.mock.Mock()
        with patch("sys.stdout", capture):
            dojo.configure_output()
        capture.reconfigure.assert_called_once_with(errors="replace")

        capture = TerminalCapture(encoding="utf-8")
        capture.reconfigure = unittest.mock.Mock()
        with patch("sys.stdout", capture):
            dojo.configure_output()
        capture.reconfigure.assert_not_called()

    def test_visible_length_counts_cells(self):
        self.assertEqual(dojo.visible_length("ab"), 2)
        self.assertEqual(dojo.visible_length("日本"), 4)
        self.assertEqual(dojo.visible_length("e\u0301"), 1)
        with patch.object(dojo, "use_color", return_value=True):
            self.assertEqual(dojo.visible_length(dojo.muted("x")), 1)

    def test_say_never_splits_long_words(self):
        output = TerminalCapture()
        with patch.object(dojo, "use_color", return_value=False):
            with patch("dojo.terminal_width", return_value=30):
                with redirect_stdout(output):
                    dojo.say("x %s y" % ("a" * 50), hang=0)
        lines = output.getvalue().splitlines()
        self.assertEqual(lines, ["x", "a" * 50, "y"])

        output = TerminalCapture()
        with patch.object(dojo, "use_color", return_value=False):
            with redirect_stdout(output):
                dojo.say("")
        self.assertEqual(output.getvalue(), "\n")

    def test_source_has_no_non_accent_foreground_sgr_literals(self):
        source = Path(dojo.__file__).read_text(encoding="utf-8")
        self.assertNotRegex(source, r"\\(?:033|x1b)\[3[0-9]")


if __name__ == "__main__":
    unittest.main()
