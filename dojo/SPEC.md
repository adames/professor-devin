# Professor Devin game spec

Professor Devin is a terminal game for learning the Devin CLI. Command
rounds, pop quizzes (flashcards), labs (live drills), and exams share points and progress.

Command practice uses Devin CLI 3000.16.16. It has 33 command cards in five
ordered courses:

| ID | Display title | Command cards | Focus |
| --- | --- | ---: | --- |
| `start` | start | 5 | open Devin, ask once, find help |
| `sessions` | sessions | 7 | come back to earlier work |
| `modes` | modes & plans | 8 | ask, plan, switch modes, undo |
| `models` | models & context | 7 | pick models, watch usage and context |
| `account` | repo & account | 6 | sign in, update, check rules and skills |

The flashcard pool has 20 cards; there are 3 exams and 4 live drills. Command
cards, flashcards, drills, and exams use one of those course IDs as their
topic. The deck covers what a regular user runs day to day. Admin work,
integrations, one-time setup, and debugging stay out.

The engine is one standard-library Python 3.8+ file: `dojo.py`. It runs on
macOS and Linux; Windows support is best-effort. For styling and the
Professor's voice, see [DESIGN.md](DESIGN.md).

## Project files and saved progress

```text
dojo/
  dojo.py
  content/commands.json
  content/cards*.json
  content/drills.json
  content/scenarios*.json
  content/help/
  content/support/
  tests/
```

The built-in flashcards also include the rows from `../cards.tsv`. Command
cards come from `content/commands.json`. The game loads flashcards and tickets
from matching JSON files in sorted filename order. Content paths are relative
to `dojo.py`, not the current working directory.

The game also loads user-added JSON files from
`$PROFESSOR_HOME/content/*.json` (or the selected legacy state home). An item
with `root_cause` is a ticket, one with `kind` is a drill, and other items are
flashcards.

Progress is stored in `$PROFESSOR_HOME`, then `$DOJO_HOME`, then
`~/.professor-devin/`. The state is in `state.json`; live-drill work areas are
under `arena/<drill-id>/`.

State loading preserves item IDs that are no longer in the active deck.
When an existing item remains in the content, stats use its current course
instead of an older saved topic such as `slash`.

### What the code does

- `load_content()` and `validate_content()` load and check the cards. Saved
  progress uses card IDs, not prompts or answers.
- `help_index()` reads saved CLI help. `parse_devin_command()` and
  `command_answer_matches()` grade input without executing it.
- `select_item()` and `review_item()` handle review selection and scheduling.
  `Dojo` owns session ordering, streaks, XP, and the per-session report.
- `run_shell()` runs real commands for live drills. Tickets use saved or
  simulated output. Command rounds just check the answer.

## Running the game

```text
professor-devin
professor-devin menu
professor-devin train [COURSE ...] [--rounds N] [--tier 1|2|3] [--seed N]
professor-devin categories
professor-devin play [--mode flash|drill|combo] [--topic REGEX] [--rounds N]
                     [--seed N] [--no-live] [--allow-credits]
professor-devin stats
professor-devin list [--type flash|drill|combo|command]
professor-devin reset [--yes]
professor-devin setup
professor-devin help [COMMAND]
professor-devin -V | --version
```

A one-line installer, `get.sh` at the repo root, clones the repo to
`~/.local/share/professor-devin` (or pulls if already cloned) and runs
`install.sh`, taking its answers from `/dev/tty` so it works under
`curl | bash`.

Running without a command opens the menu when input and output are both
terminals. Otherwise it starts 10 command rounds and one exam.
The menu offers 0 orientation, 1 today's class (the Enter default), 2 courses,
3 study hall, and 4 report card. Study hall offers a pop quiz, exam, or
lab. Courses shows the five titled courses in order. A course is done when all its
command cards are in box 4 or 5; the first unfinished course is marked next.
The report card shows the next course, cards due, an equally weighted overall
grade for started courses, and each course's plus/minus grade. Course accuracy
uses saved correct/seen counts across commands, flashcards, exams, and drills;
rows show correct/attempt counts or not started. Each practice mode shows how
to start it from the command line (`next time: professor-devin train`). `train` can
limit the courses, number of command rounds, highest tier, and random seed.
`play` keeps the mixed flashcard, drill, and ticket game. An unknown course
prints the valid course IDs and a likely correction when one exists.
The first home screen of a launch can show a 74×22 splash of
Cognition's Devin otter with its laptop and books. It appears only on UTF-8
terminals with screen effects and enough room for the whole page and prompt.
The splash replaces the plain title and has a centered tagline and version
line below it. Otherwise, and on all subsequent menus, use a text-only banner.
If the text-only page doesn't fit or screen effects aren't supported, print
the menu in the normal buffer.
Courses accepts numbers, course IDs, and displayed titles; invalid input stays
on the same screen and a suggestion is never selected automatically. An empty
course entry returns to the home menu. `--help` and `help [COMMAND]` print
clap-style help; `-V`/`--version` prints the game and content versions.

On supported terminals, menu views open a fresh alternate-screen page when
there is enough room to show the whole page. The normal terminal buffer is
restored when leaving a menu view. Lessons use that buffer from their intro
through their summary, retaining answers, feedback, hints and evidence for
scrollback. Continue, confirmation, and long-prose flashcard self-grade prompts
disappear on submission; the result stays. Piped output, `NO_COLOR`, `TERM=dumb`, narrow
terminals, and legacy Windows consoles stay append-only. Standalone stats
and help stay in the normal buffer for reading or piping.

## Profiles

`state.json` carries `profile` (`beginner`, `veteran`, or absent) and
`tips_seen` (how often each tip has appeared). The first home menu saves
`beginner` and opens straight to the splash; there is no setup step.
Orientation (menu 0) explains a round in a few short lines and asks how
familiar you are with the Devin CLI: *new to it* saves `beginner` and
*already using it* saves `veteran`; Enter goes back without changing it.
`professor-devin setup` shows the same page, saves, and shows the next command.

On the veteran profile every write card asks for the full command (`recall`)
regardless of its Leitner box; fix cards still ask for the fix. On the
beginner profile a one-line `tip` appears before the answer footer the first
two times each form is seen (`recognize`, `fill in`, `recall`, `fix`,
`flash`, `flash-choice`). XP, streaks, and spaced repetition are identical on
both profiles.

All answers use regular `input()`. This lets tests send answers through stdin;
the game doesn't read raw keys or open `/dev/tty`. End-of-file ends the run
gracefully and saves progress. Ctrl-C also saves and exits cleanly.

Colors use ANSI only when stdout is a terminal and `NO_COLOR` is unset, or
always when `FORCE_COLOR` is set to a value other than `0`. Each round opens
with a counter header (`round 03/10 · sessions · recall`), asks its question
with a `✱` marker, and takes the answer on a `❭ ` line between hairlines.
The layout follows the terminal width (20–120 columns, 72 when piped, one
column less on the legacy Windows console) and prose wraps inside it. Styling: see `DESIGN.md`.

## How the game picks cards

The mixed `play` plan has six flashcards, two drills, four more flashcards,
then one combo ticket. `--rounds N` caps the plan; a ticket counts as one
round. The `flash`, `drill`, and `combo` modes choose only that kind of item.
If a planned type has no eligible item, the game uses a flashcard instead.
Unavailable drill and ticket pools are announced before the first round. If
no flashcard can be selected either, the session ends with a next step.

The game picks the most overdue cards first, then up to five new cards per
session. If neither is available, it picks a card from a low box even if it
isn't due yet. Reuse a `--seed` to get the same shuffle.

Flashcards, drills, and tickets normally appear only once per session.
A missed flashcard goes back to box 1. It can come back once after three more
flashcards, or sooner if no other card is available. It never appears twice
in a row.

## When to review cards

Each card has a review box from 1 to 5. The box shows how well you know it.

| Box after a correct answer | Wait before it is due |
|---|---:|
| 2 | 1 day |
| 3 | 3 days |
| 4 | 7 days |
| 5 | 21 days |

New items start in box 1. A correct answer moves the box up by one, to a
maximum of 5, and sets the due date using the new box's interval. A wrong
answer resets the box to 1 and makes the item due now. The game tracks how
often you saw and got each item right, and when you last saw it.

## XP, streaks, levels, and summary

The streak counts correct rounds in a row. The multiplier is
`min(1 + 0.25 * streak, 3.0)`. A wrong round resets it to zero.
Success outcomes append muted `· N in a row` when the streak is at least two.

- Flashcards give 10 XP for an exact or automatic correct answer, 5 XP when a
  hint was used or the player self-grades a long prose answer.
- Live drills give 25 XP plus a speed bonus:
  `max(0, 15 - elapsed_seconds // 20)`.
- Exams start at 50 XP, add 10 for each evidence command and 5 for each
  unused turn, then use the best combo multiplier. A wrong evidence answer
  costs 20 XP, down to zero; a correct next step adds 25 XP.
- Command cards give 5 XP for recognize, 10 for fill-in, and 15 for recall or
  fix. A hint halves that command round's XP.

The global streak multiplier applies to round XP. XP does not set the level.
Curriculum progress is the share of command cards, flashcards, and exams
answered correctly at least once; platform-dependent drills do not count.
The level bands begin at 0% Pebble pup, 20% Shallows intern, 40% River
developer, 60% Boulder engineer, 80% Bedrock architect, and 95% Deep-sea CTO.
A level-up notice appears only when a round crosses into a new band, after its
outcome (after the reveal for exams). Stats shows progress within the current
band and the next threshold.

Course accuracy is saved correct/seen across command cards, flashcards, exams,
and drills. The overall grade averages the percentages of started courses with
equal weight, then applies these floors: A+ 97%, A 93%, A- 90%, B+ 87%, B 83%,
B- 80%, C+ 77%, C 73%, C- 70%, D+ 67%, D 63%, D- 60%, and F below 60%. With no
started courses, there is no overall grade.
A daily streak counts consecutive days with at least one session.

The `lesson notes` summary shows XP earned, overall and course scores, the weakest courses,
missed items, items due tomorrow, and the best combo. Training summaries also
show course performance and the next new cards, or note that only reviews
remain. When nothing was graded, lesson notes say so instead of reporting an
accuracy of zero. Fresh stats suggest a first lesson.

Today's class (`train` without a course) remains 10 command rounds followed by
one exam. A single-course lesson runs that course's command rounds, then up to
two of its pop quizzes (due or unseen cards are preferred), then one of its
exams if any are assigned. It never falls back to an exam from another course.
The round total and session header include only the activity types that run;
`--rounds` controls command rounds, capped by the course's card count.

## Command-card training

Each card has an ID, course-valued `category` and `topic`, difficulty, task,
answers, hint, explanation, and a `write` or `fix` type. The task gives a goal
but not the answer.
The game checks Devin commands against its saved help. For shell commands it
compares cleaned-up text. For slash commands it checks the name and arguments.

The card's review box sets the question type:

- Box 1: recognize the command from four task choices.
- Box 2: fill in the hidden part of a command template. Typing the whole
  command also counts as correct.
- Box 3 or higher: recall the whole command from its task.
- A fix card always shows a broken command and its error.

Recognition distractors come from other write cards, preferably in the same
course. They are unique and never include the correct task, a fix card, or a
help subcommand. New cards are introduced by tier, then course round-robin,
with a limit of five per session.

The Devin parser reads subcommands from captured `Commands:` help sections and
flags from option lines. It requires the command to start with `devin`, maps
short flags to long names, and treats `--flag=value` like `--flag value`.
Required values are consumed. Optional values use the next token only when it
doesn't start with a dash. Everything after `--` is one prompt positional.
Option order doesn't matter; subcommand paths and flag/value pairs must match,
and positionals stay in order. Placeholders match one token.

For a wrong answer, the game reports unknown subcommands or flags, suggestions,
missing or extra flags, and positional-count errors before showing the answer.
Matching help-source lines appear muted without their file/line prefixes; exact
duplicate lines are shown once. Wrong command-card answers remain wrong. A fix
card's broken command must not match its corrected answer.

## Flashcards

A flashcard needs `id`, `topic`, `q`, `answers`, `keywords`, `hint`, and
`explain`. It can include four `choices`; the first correct answer must be one
of those choices. Topics are the course IDs `start`, `sessions`, `modes`,
`models`, and `account`.

The game lowercases answers, removes quotes and backticks, and collapses
whitespace. An answer is correct if it matches a saved answer or contains all
required keywords and matches the optional `keyword_pattern` anywhere in the
cleaned-up answer. The game shuffles and numbers the choices. Enter the
number, letter, or full text. If the exact answer is also a choice number,
the exact answer wins.

Empty command and flashcard answers prompt again without grading. Type `?`
once to see a hint. A wrong answer reveals the answer and explanation.
Command-card answers, multiple-choice flashcards, and short command flashcards
are judged automatically and remain wrong. Only long free-text flashcards ask
whether to count a wrong answer as correct; accepting halves the XP. `skip`
reveals the same information without asking for self-grading. If the explanation
is identical to the answer, it appears only once. Confidence is shown when the
item has it. Command-card and ticket reveals also show confidence when the item has it.

Keep the original TSV facts. Use approved sources for new cards, including
questions about which settings win and how modes are ordered.

## Live drills

A drill has `id`, `topic`, `prompt`, `platforms`, `requires`,
`costs_credits`, `setup`, `kind`, `cleanup`, and `explain`. Answer drills also
have `truth`; check drills have `check`.

Each run recreates `$PROFESSOR_HOME/arena/<drill-id>/`, uses it as the working
directory, and sets `DOJO_ARENA`. An answer drill compares the response with
the truth command's normalized output. A check drill passes when its check
command exits successfully. In either kind, `!<command>` runs a shell command
in the arena and shows its output. In a terminal it also prints a short
status line to stderr before running. Run as many commands as needed before
submitting an answer or pressing Enter to check work.
`give up` counts as wrong and shows the explanation.

A drill is skipped when its platform doesn't match, a required program is
missing, required auth reports `Not logged in`, it may use credits and
`--allow-credits` is absent, or `--no-live` is set. Cleanup always runs,
including after Ctrl-C. Truth and check commands must not require `jq`; use
Python for JSON checks.

The current drill set covers CLI version, auth status, project skills, and
project rules. Each drill must be checked
against the installed CLI. If its
described behavior isn't true, fix or remove it and record why.

## Exams

An exam has an ID, topic, title, situation, shell prompt, turn limit,
command patterns, unknown-command output, two questions, an optimal command
chain, and an explanation. The evidence question still uses the
`root_cause` key and has four choices and a zero-based answer index. The
`fix` question has a non-empty `answers` list of Devin commands; the player
types a command instead of choosing from a list. Sets can teach a workflow
as well as diagnose an error.

The ticket shell matches the first command entry whose case-insensitive
regular expression fully matches the whitespace-normalized command. Each
command costs one turn. A new evidence command adds evidence. Running the
same command again costs a turn but adds no evidence. The game labels saved
output `[rec]` and simulated output `[sim]`.

If a command's first token isn't in the known-command set, the simulator
prints a bash command-not-found message. At a prompt starting with `PS `, it
prints the PowerShell form instead. A known but unmatched command prints the
ticket's unknown output. Command lookup ignores case. The known set includes
`devin`, `cat`, `ls`, `jq`, `rg`, `grep`, `env`, `echo`, `type`, `which`,
`command`, `bash`, `curl`, `ps`, `lsof`, `ss`, `strace`, `tail`, `head`,
`find`, `sqlite3`, `git`, `python3`, `printenv`, `diff`, `where`, `where.exe`,
`tasklist`, `findstr`, `select-string`, `get-childitem`, `get-command`, `dir`,
`pgrep`, `nohup`, `mvn`, `sudo`, `fs_usage`, and `tr`.

Consecutive new evidence commands build the in-ticket combo from x1 to x3.
A non-evidence command resets it to x1. The best combo reached is used for
scoring. The intro shows the turn budget before the first command. A blank
command doesn't cost a turn. `problem` reprints the brief. `hint` reveals the next
optimal command and costs 10 XP. `solve` ends shell work; `quit` ends the
session. Running out of turns forces the player to solve.

After solving, the game shows outcome lines, then facts for what the evidence
means, the recommended next step, and the optimal command chain. Explanation
and confidence follow, then evidence dots and the exam's best score. A blank
next-step answer prompts again; an incorrect command prints danger chrome
`✕ not quite` before the reveal. A correct evidence answer marks the set
correct for spaced repetition. A correct next step adds its XP bonus.

`exam_best` in saved state stores the highest `combo_score` for each exam ID,
before the global streak multiplier. A new record prints `● new best <N>` and,
on a replay, `· was <M>`; a lower or tied score prints
`best <N> · fewer turns or more evidence beats it`.

## Recorded output rules

When a ticket command is marked `RECORD`, reproduce the fault for real in a
throwaway home directory. Add the installed Devin binary to `PATH`. Paste the
actual output, trim it to 15 lines or fewer, and replace a temporary home path
with `/home/dev`.

If recording needs authentication, or the real behavior contradicts the
scenario, report that instead of making up output. Mark output `SIM` only when
the scenario says to. Simulated output must look like ordinary tool output
from commands such as Bash, `ls`, or `cat`. Do not invent Devin error text.

### Archived scenario notes

These notes describe an older deck, not the current problem sets.

#### S1: hooks file has an extra wrapper

The ticket is: “I added a PreToolUse hook in `.devin/hooks.v1.json` to block
`rm -rf` but it never fires.” The fault is a hooks file wrapped in
`{"hooks":{"PreToolUse":[...]}}`.

Commands: `cat .devin/hooks.v1.json` (evidence, simulated file), `devin
--version` (simulated `devin 3000.15.14 (cfa79668e1a5)`), `devin doctor`
(record in a project with the file), `ls -la .devin` (simulated),
`python3 -m json.tool .devin/hooks.v1.json` or `jq . .devin/hooks.v1.json`
(evidence, simulated pretty JSON), and `devin rules list` (record). If a
no-auth command can list hooks, record it as evidence.

Cause: the standalone file must contain the hooks object directly. The
`hooks` wrapper is for config or settings files. Fix: remove the wrapper or
move the hook under `hooks` in `.devin/config.json`, then verify with `/hooks`.
Distractors: org enablement, event-name casing, user-only hook loading,
`--sandbox`, dangerous permission mode, or renaming the file.

#### S2: an alias hides the executable from Devin

The ticket is: “Devin keeps saying `node: command not found`, but node works
in my terminal.” Simulated Bash output should show an interactive alias but
no exported PATH entry. `command -v node` and `which node` show the alias
target; `type node` explains the alias. `echo $PATH`, `bash -lic 'command -v
node'`, and `bash -lic "echo $PATH"` show the login-shell environment.
`cat ~/.bashrc` or `grep node ~/.bashrc` shows the alias and missing PATH
export. Include `devin --version`.

Cause: node exists only as an alias. Devin takes an environment snapshot from
the login shell at startup; aliases and functions aren't exported. Fix: export
the nvm bin directory in the shell profile and restart Devin. Distractors:
the sandbox blocks node, nvm is unsupported, PATH is too long, `/clear`,
`devin update`, or `--sandbox`.

#### S3: a dead proxy blocks network calls

The fault is `HTTPS_PROXY=http://127.0.0.1:9` with nothing listening there.
Use `env | grep -i proxy` or `printenv | grep -i proxy` as simulated evidence.
Record `curl -sv https://cli.devin.ai -o /dev/null`, `devin update`, and
`RUST_LOG=reqwest=trace,hyper=trace CHISEL_LOG_STDERR=1 devin update`. Keep
the proxy/connection error lines. Also record `devin auth status`. If update
doesn't use the network without auth, choose another no-auth network command
and report the change.

Cause: the CLI uses proxy environment variables in system mode, and the
configured proxy is dead. Fix or unset `HTTPS_PROXY`, or set proxy mode and
URL in config or use `NO_PROXY`. Distractors: expired token, Devin service
outage, missing TLS CA, reinstall, logging in again, or `--sandbox`.

#### S4: print mode can't show a trust prompt

The ticket is: “`devin -p` works on my laptop but fails in our CI job in a
freshly cloned repo.” Record `devin -p "summarize the repo"` in a fresh
untrusted directory only if the trust message appears before auth. If it only
shows a login error, report that. Also record `devin --help | grep -A3 trust`.
The version, auth status, and directory listing can be simulated.

Cause: print mode can't show the workspace-trust prompt. Fix: pass
`--respect-workspace-trust false` in CI or trust the directory first.
Distractors: `DEVIN_MODEL`, `--sandbox`, or `-c`.

#### S5: team policy still asks in dangerous mode

The ticket is: “I run with `--permission-mode dangerous` but Devin still asks
before every git push. Bug?” Simulate the local config files without ask
rules and the missing `config.local.json`. Record a normal `devin doctor`.
Simulated evidence may show `team_settings.bin` in `~/.cache/devin` and
`strings ~/.cache/devin/team_settings.bin | grep -i push` with an ask rule.

Cause: an org or team ask rule cannot be overridden by a permission mode or
local config. The admin must change Team Settings. Distractors: deprecated
dangerous mode, project config overriding CLI flags, model judgment, a local
allow rule, `/bypass`, or deleting the cache.

#### S6: an old binary comes first on PATH

The ticket is: “I ran `devin update` twice and it says I'm on the latest, but
`devin --version` still shows an old version.” Simulate an old version and
`type -a devin` or `which -a devin` showing `/usr/local/bin/devin` before
`/home/dev/.local/bin/devin`. Simulate PATH with `/usr/local/bin` first
and the newer version from `~/.local/bin/devin --version`. Record
`ls ~/.local/share/devin/cli/_versions` with the path scrubbed. Simulate
`ls -la /usr/local/bin/devin` showing an old, root-owned file.

Cause: a second old copy earlier on PATH hides the updated binary. Fix the
PATH order or remove the stale copy, run `hash -r`, and check `type -a devin`.
Distractors: `devin update --force`, clearing the cache, or reinstalling with
sudo.

#### S7: Devin imported a Claude hook

The ticket is: “Some hook keeps blocking my commands with ‘blocked by policy’
but I have no Devin hooks configured.” Simulate no `.devin` directory, a
minimal user config, `.claude/settings.json`, and a hook that prints the
message and exits 2. Include `devin --version`.

Cause: Devin imports hooks from `.claude/settings.json` because
`read_config_from.claude` is on by default. Fix the hook or set
`read_config_from.claude=false` in user config, then use `/hooks` to confirm
the source. Distractors: org policy, sandbox, damaged sessions DB, or
Windsurf rules.

#### S8: the MCP package name is misspelled

The fault is an stdio server called `fs` whose command is
`npx -y @modelcontextprotocol/server-filesystm /home/dev/docs`. With a
temporary home, record `devin mcp list`, `devin mcp get fs`, and the MCP
config file actually written by `devin mcp add`; don't create that file by
hand. Use command output as evidence only when it shows useful status.
Simulated npm output may show the E404 response for the misspelled package.
Include `devin --version`.

Cause: the package name typo stops the server from starting. Remove `fs` and
add it again with `@modelcontextprotocol/server-filesystem`; run the command
manually to verify it. Distractors: org MCP policy, `devin mcp login`, HTTP
transport, enabling the server, restarting the terminal, or changing the
allow list.

## Tests and checks

Tests use `unittest`; interactive and CLI tests isolate progress in a
temporary state directory. They cover answer
normalization, keyword grading, multiple choice, Leitner transitions and due
dates, due-first selection, the five-new-card cap, seeded order, combo
matching and scoring, content validation, command coverage, and a piped
end-to-end run that saves `state.json`. Content checks also validate required
fields, unique IDs, multiple-choice answer indexes, regex patterns, reachable
optimal commands, and reachable evidence commands. The drill set is checked
against the installed CLI; if a drill doesn't match, fix it or remove it and
record why.

Run:

```text
python3 -m unittest discover -s tests -v
flake8 --max-line-length 120 dojo.py tests/
```
