# Game rules

Professor Devin teaches the Devin CLI through command rounds, pop quizzes,
exams, and live labs. Progress is saved by item ID in
`$PROFESSOR_HOME/state.json`, then `$DOJO_HOME`, then
`~/.professor-devin/state.json`.

## Courses and content

The command deck has five ordered courses:

| ID | Title | Cards |
| --- | --- | ---: |
| `start` | start | 5 |
| `sessions` | sessions | 7 |
| `modes` | modes & plans | 8 |
| `models` | models & context | 7 |
| `account` | repo & account | 6 |

Flashcards, exams, and labs use one of these IDs as their topic. Commands live
in `content/commands.json`; flashcards in `content/cards*.json`; exams in
`content/scenarios*.json`; labs in `content/drills.json`. Saved CLI help in
`content/help/` is the grading source for command cards.

## Lessons

In a terminal, `professor-devin` opens the menu. Piped input starts today's
class. Today's class has four command rounds across courses. A course lesson
runs three command rounds and one pop quiz for that course.

`professor-devin train [COURSE ...] --rounds N --tier 1|2|3 --seed N` starts
command practice. `play` offers pop quizzes (3 questions), labs (1 lab), exams
(1 scenario), or mixed mode (3 pop quizzes and 1 exam). `stats`, `categories`,
`list`, `reset`, `setup`, and `help` show progress or manage the game. A seed
makes practice order repeatable. A tier limit includes lower tiers.

Lessons stay in scrollback. A heavy rule marks the start of each new round
after the first. Questions, numbered choices, hints, and answer reveals use
distinct formatting and labels. Basic ANSI colors distinguish commands, hints,
and correct and incorrect outcomes. `NO_COLOR` and redirected output show
plain text; `FORCE_COLOR` can enable styling on redirected output unless
`NO_COLOR` is set.

Each item saves only `seen`, `correct`, and `missed` — no dates or schedules.
A session pulls up to two missed cards first, then unseen cards (lowest tier
first, rotating across courses), and falls back to remaining missed or
lowest-accuracy cards. With tips on (`with tips`), cards progress by pass
count: 0 passes uses `recognize`, 1 pass uses `fill in`, and 2 or more passes
uses `recall`, with short tips on new card types. With tips off (`no tips`),
write cards go straight to `recall` without tips. A card is mastered after 2
or more passes without a current miss.

## Command rounds

Cards use `recognize`, `fill in`, `recall`, or `fix`. Recognition choices are
unique tasks from the same command kind, preferring the same course. Fix cards
show the broken command and error.

The parser reads commands and flags from saved help. It requires `devin`,
resolves subcommands, matches flag aliases and values independent of option
order, and checks positional arguments in order. Placeholders match one token,
except a final free-text slash placeholder. Typed commands are parsed, never
executed.

An answer is judged against the card's accepted commands. A miss stays wrong
and reveals the answer, a short explanation of what the command does, and
confidence if set. Hints halve command-round XP. Repeated empty answers do
not count as attempts.

## Pop quizzes

Flashcards accept their saved answers or required keywords. Multiple-choice
answers are selected by number, letter, or exact text. A wrong answer reveals
the answer and explanation. Only long free-text answers offer self-grading;
accepting an equivalent answer halves XP. Command-style and multiple-choice
answers are judged automatically.

## Exams

An exam simulates commands against its saved patterns and output. Each command
uses one turn; new evidence builds a combo, while other commands reset it.
Unknown commands return the saved unknown-command response. `problem` repeats
the brief, `hint` costs 10 XP, `solve` starts the questions, and `quit` ends
the exam.

The evidence question uses four choices. The next-step question requires a
typed Devin command. A correct evidence answer marks the exam correct; a
correct next step adds 25 XP. Each exam keeps its best combo score before the
global streak multiplier. Replays show whether the score is a new best.

## Live labs

Labs run only in the installed terminal version. Each run recreates
`$PROFESSOR_HOME/arena/<lab-id>/`, uses it as the working directory, and sets
`DOJO_ARENA`. `!<command>` runs a command in that arena. Answer labs compare
normalized output; check labs pass when their check command succeeds. Cleanup
runs on completion or interruption.

A lab is skipped when its platform or required program is unavailable, auth
is required but missing, `--no-live` is set, or it may spend credits without
`--allow-credits`.

## XP, grades, and levels

Command rounds award 5 XP for recognition, 10 for fill-in, and 15 for recall
or fix. Pop quizzes award 10 XP, or 5 with a hint or self-grade. Labs award
25 XP plus a speed bonus up to 15. Exams award 50 XP, 10 per evidence command,
and 5 per unused turn, multiplied by the best combo. A wrong evidence answer
costs 20 XP; a hint costs 10 XP. The streak multiplier is `1 + 0.25 × streak`,
capped at x3.

Course accuracy is saved correct/seen across commands, flashcards, labs, and
exams. A course is started after any attempt. The overall grade is the equal
mean of started-course percentages; with none started it is not graded.
Grade floors are A+ 97%, A 93%, A- 90%, B+ 87%, B 83%, B- 80%, C+ 77%,
C 73%, C- 70%, D+ 67%, D 63%, D- 60%, and F below 60%.

Curriculum progress is the share of command cards, flashcards, and exams with
at least one saved correct answer. Labs do not count. Levels start at 0%
Pebble pup, 20% Shallows intern, 40% River developer, 60% Boulder engineer,
80% Bedrock architect, and 95% Deep-sea CTO. XP does not set the level. A
level-up appears only when a round crosses a band.
