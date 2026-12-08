# Contributing to Professor Devin

Professor Devin uses real CLI help, docs, and examples from support.
This guide shows which sources to use and how to add practice cards.

## Where the facts come from

Use saved help in `content/help/` for Devin commands and flags. It comes
from Devin CLI 3000.16.16. When updating the CLI, save its help again and
write the new version output to `content/help/VERSION`.

Slash-command facts come from the documentation snapshots under `../docs/`,
or from `content/help/slash-help.txt` (the REPL's own `/help` listing) when
the docs don't list the command yet. `content/help/slash.txt` lists the
allowed slash commands and their source lines. I don't add a slash command
that isn't in that file.

For shell-answer cards, I use `../GUIDE.md`. I keep the line number in each
card's source so the test can check the quoted line.

`content/support/SOURCES.md` lists support facts from real repro sessions.
Those facts can support flashcards and tickets when their `source` field names
one or more keys from that table. Command cards stay limited to
`content/help/`, `../GUIDE.md`, and `../docs/` for slash commands.

Don't make up command behavior or output. Use the saved help and approved
sources.

## Install and files

Run `install.sh` to make `dojo.py` executable and link it as
`~/.local/bin/professor-devin`. It's safe to run again. If that folder is
missing from `PATH`, it tells you how to add it. The link works from other
folders because the game finds its cards next to `dojo.py`.

Follow `DESIGN.md` for every screen.

## Where cards live

- Devin command cards are in `content/commands.json`.
- Flashcards load from the sorted `content/cards*.json` files and
  `../cards.tsv`.
- Exams load from the sorted `content/scenarios*.json` files.
- Live drills load from `content/drills.json`.

Support-derived content lives in `content/commands.json`, `content/cards.json`,
and `content/scenarios.json`. The loader reads all matching flashcard and
exam files. The optional `tags`, `source`, and `confidence` fields
are accepted on every card type.
The captured CLI version is in `content/help/VERSION`.

## Devin command cards

A command card has these fields:

- `id`: unique name for the card.
- `category` and `topic`: the same course ID: `start`, `sessions`, `modes`,
  `models`, or `account`. Use the approved card-to-course mapping.
- `tier`: 1, 2, or 3.
- `task`: a concrete goal in plain English. Don't put the answer flag,
  subcommand, or command path in the task. Tasks must be unique. If two cards
  use the same flag on different subcommands, say what each subcommand is for.
- `answers`: one or more correct commands. Use placeholders such as
  `<session>`, `<prompt>`, `<name>`, `<url>`, `<file>`, `<path>`, `<ports>`,
  and `<id>` for values the player supplies. A placeholder matches one token.
- `blank`: the part hidden in a fill-in question. If omitted, the game chooses
  the first flag or the final subcommand word.
- `source_file`: the captured help file used for a Devin command card, such as
  `devin.txt`. Shell cards cite their GUIDE line in `source`.
- `kind`: `write` or `fix`.
- `hint`: a useful nudge that doesn't give away the full answer.
- `explain`: the matching help line, copied exactly, followed by one short
  line that says when to use the command.

`tags`, `source`, and `confidence` are optional. A `fix` card also needs
`broken` and `error`. I record parse errors against the installed CLI in a
throwaway directory. Help and parse-error checks are okay; I don't log in or
run commands that spend credits to record card errors. When the game reveals
an answer, it also shows the card's confidence if one is set.

Here is a command-card example. Change its ID and task before adding a copy:

```json
{
  "id": "example-version-card",
  "category": "account",
  "topic": "account",
  "tier": 1,
  "task": "You need to confirm which Devin release is installed.",
  "answers": ["devin --version"],
  "blank": "--version",
  "kind": "write",
  "hint": "Look at root help and find the option that starts with v.",
  "explain": "-V, --version\nUse it when checking whether your CLI is on the expected release.",
  "source_file": "devin.txt",
  "confidence": "confirmed"
}
```

### Difficulty and which commands to teach

The command deck is a curated core for Devin CLI 3000.16.16: 33 cards across
five courses: `start` (5), `sessions` (7), `modes` (8), `models` (7), and
`account` (6). Their display titles are `start`, `sessions`, `modes & plans`,
`models & context`, and `repo & account`, in that order. It covers what a
regular user runs most days. Leave out admin
work, integrations (MCP, plugins), one-time setup, and debugging, and don't
add a card just because a flag exists.

Tier 1 covers starting and resuming sessions, printing a response, login,
rules and skills, models, updates, and the slash commands people reach for
first. Tier 2 adds the rest of the everyday slash commands and cloud.

Tests check every answer against captured help, the selected core workflows,
card-source citations, and curated course coverage. They do not require a
card for every help-listed flag or path. Keep fix cards for common mistakes such as
a misspelled flag. Every corrected answer must parse, and its broken
command must not match the answer.

### How command answers are checked

For Devin commands, the game builds a parser from the captured help. It reads
subcommands from `Commands:` sections and options from the option lines.

I split an answer into shell-like tokens and require it to start with `devin`.
The parser resolves the subcommand path, maps short options to long ones, and
accepts `--flag=value` as the same as `--flag value`. It recognizes required
and optional option values. An optional value is taken from the next token
only when that token doesn't start with a dash. Boolean options take no value.
Everything after `--` is one prompt positional.

Option order doesn't matter. The subcommand path and option/value pairs must
match, and positional arguments must stay in order. Placeholders match one
token. For example, `-p --respect-workspace-trust false "x"` is not the same
as `--respect-workspace-trust=false -p <prompt>`.

When a command-card answer is wrong, the game points out unknown subcommands
or flags, suggests close matches, and reports missing options, extra options,
or the wrong number of positional arguments. It then shows the canonical
answer, matching help line, and explanation; the miss remains wrong. Only
flashcards with long free-text answers offer the self-grade prompt, which can
count an equivalent answer as correct and halves XP. Slash commands are
checked against the command word in `slash.txt`, with arguments compared as
tokens. Shell answers use normalized exact matching.

## Training flow

In a terminal, a bare `professor-devin` opens the home menu. Today's class
is 10 command rounds and one exam (piped runs skip the menu and
start that session directly). I can also run `professor-devin train [COURSE ...] --rounds N --tier 1|2|3
--seed N`. A tier limit includes every lower tier. A fixed seed makes a run
repeatable. An unknown course prints the valid course IDs.

`professor-devin categories` shows each course's card count, seen count,
mastered count, due count, and mastery bar. `professor-devin stats` shows my
overall progress, `professor-devin list` shows cards and Leitner boxes, and
`professor-devin reset --yes` clears saved progress.

New cards are introduced from the lowest tier first, then by course in
round-robin order. A session introduces at most five new cards. The existing
overflow rule stays in place.

The command question changes as I learn each card. The game uses a Leitner
box, a numbered level for how well I know an item:

- Box 1: recognize the shown command from four task choices.
- Box 2: fill in a missing part of the command.
- Box 3 and up: recall the whole command from its task.
- Fix cards always show the broken command and error.

Choices are shuffled. Recognition choices come from other write-card tasks,
prefer the same course, and never use fix cards, help subcommands, duplicates,
or the correct task.

The game gives 5 XP for recognition, 10 for fill-in, and 15 for recall or fix.
Using a hint halves that round's command XP. XP also uses the same global
streak multiplier as the mixed game. The training summary includes
course accuracy and the number of new cards coming up next.

## Pop quizzes and exams

Here is a flashcard example. Support flashcards can include a source key from
`content/support/SOURCES.md`:

```json
{
  "id": "example-flash-card",
  "topic": "start",
  "q": "Which command prints the installed CLI version?",
  "answers": ["devin --version"],
  "keywords": ["--version"],
  "hint": "Check the root help options.",
  "explain": "The root help lists a version option.",
  "source": "S-MASTER",
  "confidence": "confirmed"
}
```

Flashcards need `id`, `topic`, `q`, `answers`, `keywords`, `hint`, and
`explain`. They can also have four `choices`; the correct answer must be one
of them. I keep facts from the TSV cards as they are and add new cards only
from approved sources.

Here is an exam example. Replace the sample ID before saving it:

```json
{
  "id": "example-ticket",
  "topic": "account",
  "title": "A version check",
  "ticket": "You need to check which CLI release is installed.",
  "prompt": "dev@laptop ~/app$ ",
  "turns": 2,
  "commands": [
    {
      "id": "show-version",
      "match": ["devin --version"],
      "output": "devin 3000.15.14 (cfa79668e1a5)",
      "evidence": true,
      "source": "recorded"
    }
  ],
  "unknown_output": "(no useful output)",
  "root_cause": {
    "q": "What should you check?",
    "choices": ["The CLI version", "The wallpaper", "The mouse", "The monitor"],
    "answer": 0
  },
  "fix": {
    "q": "What command checks the installed version?",
    "answers": ["devin --version"]
  },
  "optimal": ["devin --version"],
  "explain": "The version output identifies the installed CLI release.",
  "source": "S-MASTER",
  "confidence": "confirmed"
}
```

Exams need a topic, problem report, prompt, turn limit, command matches,
unknown-command output, four choices and an answer index for `root_cause`,
typed Devin command answers for `fix`, an optimal command chain, and an
explanation. Each command has its own ID, match patterns, output,
evidence flag, and `recorded` or `simulated` label. The item's `source` names
one or more support-source keys, separated by comma and space. Every key must
exist in `SOURCES.md`.

The exam uses a small shell simulator. It matches commands without
case sensitivity, tags recorded or simulated output, and tracks new evidence.
An unmatched known command gets the scenario's unknown output. An unknown
command gets a shell-style error; a `PS ` prompt uses PowerShell's error form.
Repeated commands still use a turn but don't add evidence. `problem` reprints
the brief, `hint` shows the next optimal command and costs XP, `solve` ends
the shell part, and `quit` ends the session.

Flash, drill, and ticket items use the same spaced-repetition system. Correct
answers move an item up one box, up to box 5. Missed flashcards can be
requeued once later in that session.

## Mixed game, state, and checks

`professor-devin play` starts with six pop-quiz rounds, two labs, four more
pop-quiz rounds, then one exam. If no item is eligible for a planned
round, the game falls back to a pop quiz.

`play --mode flash`, `play --mode drill`, and `play --mode combo` choose one
kind. `--topic REGEX` filters topics, `--rounds N` limits rounds, `--seed N`
makes order repeatable, and `--no-live` disables live drills.
`--allow-credits` enables drills that may use credits. The game saves its
state under `$PROFESSOR_HOME`, then `$DOJO_HOME`, then
`~/.professor-devin/`.

I run the tests with `python3 -m unittest discover -s tests -v` and lint with
`flake8 --max-line-length 120 dojo.py tests/`. The tests cover parser aliases
and option ordering, curated core coverage, every retained command answer and
fix, answer forms, spaced repetition, combo behavior, categories, saved state,
the install symlink, and terminal output.

I keep review captures in `transcripts/`:

- `prof-train.txt`: a seeded run with right, wrong, skipped, and hinted
  answers, plus a misspelled flag and option-order trap.
- `prof-forms.txt`: recognize, fill-in, recall, and fix forms.
- `prof-categories.txt`: the course table.
- `prof-color.ansi`: a four-round terminal color capture.
- `prof-deck.txt`: the command cards in a format that's easy to review.
- `render/prof-light.html` and `render/prof-dark.html`: HTML renders of
  `prof-color.ansi` in light and dark themes.

`transcripts/README.md` indexes the rest of the captures (drill results,
mystery-ticket runs, and test/lint output).
