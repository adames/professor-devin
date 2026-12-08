# Terminal design and voice

Use a plain terminal layout with the ember prompt color. See [SPEC.md](SPEC.md)
for the game and scoring rules.

## The Professor's voice

Say what worked. If it didn't work, show why and give the next step.
One small otter joke per screen is enough. Keep jokes out of commands,
error details, and source quotes. Never joke about the learner.

## Allowed styles
| token   | terminal form                          | use |
|---------|----------------------------------------|-----|
| ink     | default fg, no SGR                     | all content and most chrome |
| muted   | SGR 2 (dim)                            | metadata: xp, streak, turns, [sim]/[rec], hints labels |
| strong  | SGR 1 (bold)                           | display titles, positive state labels |
| accent  | ember: `38;5;208` default; `DOJO_ACCENT` = `0..255` -> `38;5;N`, or `#rrggbb` -> `38;2;r;g;b`; invalid -> default | ONLY the `❭` input marker in front of every prompt. Nothing else. |
| danger  | SGR 1;7 (bold + inverse fill)          | negative outcomes, such as `not quite` |

Do not set foreground or background colors outside the prompt accent. Default
ink, dim, bold, and inverse work on both light and dark terminals.

## Labels and lesson text
- chrome = labels the game owns (headers, prompt labels, status lines, summary/stats labels, level titles, banners).
  Write source strings in natural case and pass them through `chrome()`, which lowercases at render time
  except for the proper names `Professor Devin` and `Devin CLI`.
- Content includes card questions, answers, explanations, hints, ticket
  titles and text, choices, command output, and user input. Preserve case.
  Write full questions in sentence case, including the Professor's prompts.

## Glyphs (no emoji)
`❭` prompt marker, `✱` question marker, `●` found/filled/correct, `○` not found/missed-item bullet, `·` separator,
`✕` give-up/quit notice.
Rules: strong rule `━`, hairline `─`. ScoreBar cells: filled `━` (ink), empty `─` (muted).
ASCII fallback when `sys.stdout.encoding` is not UTF-8: `❭`->`>`, `✱`->`*`, `●`->`*`, `○`->`o`, `·`->`-`, `✕`->`x`,
`━`->`=`, `─`->`-`, `↵`->`enter`.

## Layout
Use the terminal width, from 20 to 120 columns. Use 72 if the size is unknown.
Leave one column free on older Windows consoles (`os.name == "nt"` without
`WT_SESSION`) because they wrap at the last column. `visible_length` counts
wide and fullwidth characters as two cells and combining marks as zero.

Wrapping: all prose (questions, choices, answers, explains, hints, tips, footers, ticket text, menu rows,
banner lines, summary items) is word-wrapped to W by `say()` with a hanging indent under the content column
(marker lines indent 2, numbered choices 4, labelled lines the label width, help-screen key rows wrap
under their description column via `say_help`); styles are closed and reopened
across the break; words are never split. Rules and KVList rows are never wrapped; DataTable rows never wrap
but their ScoreBar shrinks from 10 cells to 4 as the width tightens and disappears when fewer than 4 fit
(tables fit from 42 columns up; full bars from 54); footers break only between hints; help excerpts are
muted without their source prefixes and exact duplicates; simulated/recorded shell output, fix-card error blocks and CLI help stay
verbatim.

### Screen model

Menus are temporary. Lessons stay on screen so you can review them.
Put menus on the alternate screen, a temporary terminal page. Keep
standalone command output on the normal screen so it stays after exit.

| Screen | What happens | Why |
| --- | --- | --- |
| Home, courses, study hall, setup selection, orientation, and report card | Start a clean alternate-screen page when it fits; otherwise append so the whole page can be reviewed. Redraw only on navigation. | Focus on the current choices without filling shell scrollback or hiding the top of a long page. |
| Standalone stats/help and setup result | Append in the normal buffer. | Output stays readable and copyable after exit. |
| Lesson intro | Return to the normal buffer and start a new section with a lesson heading and rule. | Give every lesson a clear start without deleting prior shell output. |
| Cards and rounds | Append the question, learner input, and round outcome; never clear between rounds. | Learners can scroll back while studying. |
| Feedback, hints, and retries | Keep feedback, correct answers, hints and submissions; use brief retry messages rather than redraw the whole question. | Preserve what the learner tried and what helped. |
| Exam evidence and lab output | Append evidence and real output; clear the temporary running status when the lab command finishes. | Preserve what happened rather than the waiting message. |
| End-of-lesson summary | Keep it in the normal buffer, including after returning to the menu or exiting. | Make results and review notes available after the lesson. |
| Temporary prompts | Clear the prompt and reply after Enter for confirmations, marking your own answer, and moving on. Keep the result. | These replies aren't study answers. |
| Errors, quit, Ctrl-C, and exit | Show errors where they happen. Restore the normal screen on menu exit. Keep lesson output and progress. | Don't hide the learner's work. |

Cursor and alternate-screen controls require terminal input and output,
at least 46 layout columns, a non-dumb terminal, and no `NO_COLOR`.
They work on ANSI-capable Linux/macOS terminals and Windows Terminal;
legacy Windows consoles, narrow windows, and pipes use append-only output.
The alternate screen is used only when the page and its prompt fit the terminal
height; it may not provide scrollback.

Session header (once, at start of `train` and `play`):
```
Professor Devin · play · 6 pop quizzes · 2 labs · 4 pop quizzes · 1 exam
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  (strong rule, W wide)
next time: professor-devin play                                  (muted; only when launched from the menu)
```
Train uses `Professor Devin · train · 10 command rounds · 1 exam`. The muted third line is the exact
CLI equivalent of the menu choice.

### Vertical rhythm

Use two blank lines before every round header and before the lesson-notes heading.
Use one blank line between blocks inside a round; never use zero or two or more.
Do not add blank lines inside a block. Skip empty blocks without leaving doubled
gaps. Keep round blocks in this order: header, prompt (`✱` and its content),
choices, answer box, outcome, reveal facts, help source, explanation and
confidence, extras.

The answer box is one block: tip, footer, opening hairline, `❭` input,
in-box re-prompts and hints, and closing hairline. Do not put blank lines
between any of them. The line after its closing hairline is blank.

Round header:
```
(blank line)
(blank line)
round 04/13 · pop quiz · models & context pebble pup · 12% · 420 xp · x1.75
```
Left part ink, right part muted, right-aligned to W (if it doesn't fit, put the right part on its own line).
Numbers zero-padded to the width of total rounds. The topic uses the course's
display title, not its ID. Train headers are the same (`round 03/10 · sessions · recall`),
except the hairline under the header is omitted — the answer box provides the rules.

Questions and the answer box: a round prompt starts with `✱`
(plain ink, question text stays in sentence case). Only the home menu and
orientation questions say `Professor Devin:`; mid-lesson the task speaks for itself. Keep saved tasks and questions as written.
Put one blank line between the prompt, choices, answer box, outcome, reveal
facts, help source, explanation/confidence, and extras when those blocks exist.
The answer box has a muted `·`-separated footer of key hints (`? hint · skip · quit`,
`1-4 to choose · ? hint · skip · quit`, ...), a hairline, and a bare `❭ ` input
line with no label; the question and footer already say what to type. Only the
marker is accented. Re-prompts inside the box (for example, after an empty
answer or a hint) print no new rules.
The exam shell prompt is `❭ ` + the scenario's own prompt string (content, keep case), with
the turn budget, a reminder that you can type `solve` when ready, and a footer printed after the ticket text.
Drills use the same bare prompt and list how to submit (`↵ check work` or `type your answer`),
run a command in the arena, give up, or quit. Only long free-text flashcards
show the muted self-grade prompt `❭ does your answer mean the same thing? y/n`.
Command cards and other flashcards are judged automatically.
Numbered options: `  1 choice` with the digit muted; the selected/default row shows an accent
`❭ ` marker and a strong title (menu).

The plain banner shows the Professor's name in strong text and the two caption
lines in muted text. The splash uses its own two muted caption lines.

After the banner, show the dim progress line
(`pebble pup · 0% · 0 cards due today`, with the overall grade between
progress and due count when any course is started), the question
`✱ Professor Devin: What shall we practice today?`, numbered choices, the footer
`0-4 to choose · ↵ today's class · q quit`, and a bare `❭ ` prompt.
Courses and study hall show only their heading, options, and footer. The courses
page gives each course two lines: the title in an 18-character name column and
a muted blurb on the first; a muted status and mastered-card count on the
second, indented to the blurb column. The `next` marker stays strong. There is
no blank line between courses, and wrapped text hangs under the blurb. Typed
course titles and IDs select the same course.
Orientation appears first at 0. Today's class at 1 carries the default marker.
Courses marks the first unfinished course next. Study hall lists three practice
formats with no default. Report card begins with the equally weighted overall
grade and shows each course's plus/minus grade and correct/attempt count, or
not started.
For a wrong entry, show what to type. Do not redraw the menu.
If `devin --version` cannot report a version, the plain banner says
`installed cli version unavailable`; the splash says `Devin CLI not found`.

The first home menu opens on the splash. Orientation (also `professor-devin setup`)
is one screen: a three-row books icon (UTF-8 terminals only) sits left of the
`orientation` heading on the icon's middle row. A strong rule follows, then
five short lines (two pairs with a blank line between), then
`✱ Professor Devin: How familiar are you with the Devin CLI?` with the current
profile marked. The key list is omitted because every round footer already
shows it. Keep its lines under 33 columns. Footer: `1-2 to choose · ↵ back · q quit`.

Coach tips: on the beginner profile, one muted chrome line `tip  <text>` is printed between the question and
the footer the first two times a form is seen.

Outcomes:
- Correct: after a blank line, strong `● well reasoned` (commands) or `● well recalled` (flashcards) + muted `+N xp`.
  When the streak is at least two, append muted `· N in a row`.
- Long-prose flashcard self-grade: strong `● self-assessed` + muted `+N xp`.
- Wrong/skip: danger chrome `✕ not quite`, then aligned answer facts. Keep matching
  help-source lines in their own muted block, with path/line prefixes removed
  and exact duplicates omitted; follow with explanation and confidence.
- Drill pass: strong `● drill passed: full marks`; fail/give up: danger `drill not passed`.
- combo: after each command, command output (content) then muted status line `evidence ●●○ · combo x2 · turns 2/8`
  (SignalDots: ● per key evidence found, ○ per remaining). `[sim]`/`[rec]` provenance tag muted, appended to output from
  simulated/recorded commands (add `[rec]`; today only `[sim]` shows).
- Evidence answer wrong: danger `evidence doesn't support that answer` + muted `-20 xp`; right: strong `● evidence understood`.
- Exam score: before awarding XP, a new personal best is strong `● new best <N>` with optional muted `· was <M>`; a lower or tied score is muted `best <N> · fewer turns or more evidence beats it`.
- Level up: strong `● level up: river developer` plus muted ` · 41%`, only when a round crosses into a new band, after the outcome (after the reveal for exams).

Exam reveal order is outcomes (`● evidence understood`, `● next step accepted`,
or `✕ not quite`), aligned facts (`what the evidence shows`, `recommended next
step`, `optimal chain`), explanation and confidence, then extras (evidence dots,
best score, and level up).

Exam intro: `✱ ` + strong chrome label `exam` + ` · <title>` (title is content), strong
rule, then the brief, the turn limit, and a muted footer explaining
`problem`, `hint (-10 xp)`, `solve`, and `quit`. Professor Devin asks
“What does the evidence tell you?” with its numbered choices and a
`1-4 to choose or type the answer` footer. “What would you do next?” asks
the specific typed command, with a `type the command` footer and a bare
`❭ ` answer box. An empty reply prints `type a command` and prompts again.
A wrong command prints danger chrome `✕ not quite` before the reveal. The reveal
shows aligned answer facts, then matching muted help-source lines without their
source prefixes or exact duplicates, then explanation and confidence.

Summary and stats (app data surfaces):
- section title strong chrome (`lesson notes`, `stats`), strong rule `━` under it.
- Lesson facts align keys to the longest visible key plus two columns; values
  wrap under the value column. Summary keys are muted chrome and values stay ink.
- DataTable for per-course accuracy: thead `course  right  seen  acc  ` (muted chrome), strong rule under thead, rows with
  right-aligned numbers and a 10-cell ScoreBar for acc. In course order, using display titles.
- weakest courses, missed items (`○ <question>` then aligned answer facts), due tomorrow, best combo, leitner boxes
  (stats: `box 1  box 2 ...` as a DataTable header with counts).
- level progress in stats: strong `shallows intern` + ScoreBar of progress within the current band + muted `41% · next: boulder engineer at 60%`; at the top band, show only the percent. Add an `overall grade` row, with `not graded` when no course is started; keep XP as its own row.

## Mascot

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/otter-dark.svg">
  <img src="../assets/otter.svg" alt="PROF DEVIN above a stack of books, next to an otter with a laptop">
</picture>

The mascot is based on Cognition's Devin otter holding a laptop. The
words “PROF DEVIN” sit above three books beside the otter. The
[terminal splash](../assets/home.png) uses 74
columns and 22 rows of half-blocks. Each cell holds two vertical pixels.
There are no smaller or ASCII versions.

The splash replaces the plain title on the first home or setup screen. One
blank line separates the art from two lines centered under it:
`teaches Devin using CLI` and `lessons from <version> · your version <version>`.
The tagline keeps this casing. The splash only shows when the whole page and
prompt fit in a UTF-8 terminal with screen effects. Otherwise, try the text-only
page before giving up the alternate screen. Later menus, non-UTF-8 output, and
append-only terminals use the plain banner.

To copy the terminal art to the SVGs, run this from the project folder:

    python3 tools/otter_svg.py > assets/otter.svg
    python3 tools/otter_svg.py --dark > assets/otter-dark.svg

READMEs pick one with `<picture>` so GitHub's dark theme gets light pixels.

## NO_COLOR / non-TTY
No SGR at all. `FORCE_COLOR` (any value except `""`/`0`) forces color on even when piped. Lowercase chrome,
glyphs and layout still apply. Danger labels use brackets (for example,
`[not quite]`) instead of inverse fill.
