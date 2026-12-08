# Terminal design and voice

Use the adames ember palette and a plain notebook layout. See [SPEC.md](SPEC.md)
for scoring and mechanics.

## The Professor's voice

Write like an instructor at office hours: give the next step, name what
worked, and show the evidence when it didn't. A small joke belongs in a
greeting or a tip, not in a command, a diagnostic detail, or a source quote.
One otter pun is plenty for a screen. Keep errors actionable and never joke
about the person answering.

## Tokens (the only styles allowed)
| token   | terminal form                          | use |
|---------|----------------------------------------|-----|
| ink     | default fg, no SGR                     | all content and most chrome |
| muted   | SGR 2 (dim)                            | metadata: xp, streak, turns, [sim]/[rec], hints labels |
| strong  | SGR 1 (bold)                           | display titles, positive state labels |
| accent  | ember: `38;5;208` default; `DOJO_ACCENT` = `0..255` -> `38;5;N`, or `#rrggbb` -> `38;2;r;g;b`; invalid -> default | ONLY the `❭` input marker in front of every prompt. Nothing else. |
| danger  | SGR 1;7 (bold + inverse fill)          | negative outcomes, such as `not quite` |

Do not set foreground or background colors outside the prompt accent. Default
ink, dim, bold, and inverse work on both light and dark terminals.

## Chrome vs content
- chrome = labels the game owns (headers, prompt labels, status lines, summary/stats labels, level titles, banners).
  Write source strings in natural case and pass them through `chrome()` which lowercases at render time.
- Content includes card questions, answers, explanations, hints, ticket
  titles and text, choices, command output, and user input. Preserve case.
  Write full questions in sentence case, including the Professor's prompts.

## Glyphs (no emoji)
`❭` prompt marker, `✱` question marker, `●` found/filled/correct, `○` not found/missed-item bullet, `·` separator,
`✕` give-up/quit notice.
Rules: strong rule `━`, hairline `─`. ScoreBar cells: filled `━` (ink), empty `─` (muted).
ASCII fallback when `sys.stdout.encoding` is not UTF-8: `❭`->`>`, `✱`->`*`, `●`->`*`, `○`->`o`, `·`->`-`, `✕`->`x`,
`━`->`=`, `─`->`-`, `↵`->`enter`; the banner uses an ASCII otter on non-UTF-8 output.

## Layout
Width `W = clamp(shutil.get_terminal_size((72, 24)).columns - margin, 20, 120)`: the layout follows the live
terminal width up to 120 columns (readability cap) and down to 20; 72 is only the fallback when the size is
unknown (piped output). `margin` is 1 on the legacy Windows console (`os.name == "nt"` without `WT_SESSION`,
which wraps eagerly on the last column) and 0 elsewhere. Widths are measured with `visible_length`, which
counts East Asian wide/fullwidth characters as 2 cells and combining marks as 0.

Wrapping: all prose (questions, choices, answers, explains, hints, tips, footers, ticket text, menu rows,
banner lines, summary items) is word-wrapped to W by `say()` with a hanging indent under the content column
(marker lines indent 2, numbered choices 4, labelled lines the label width, help-screen key rows wrap
under their description column via `say_help`); styles are closed and reopened
across the break; words are never split. Rules and KVList rows are never wrapped; DataTable rows never wrap
but their ScoreBar shrinks from 10 cells to 4 as the width tightens and disappears when fewer than 4 fit
(tables fit from 42 columns up; full bars from 54); footers break only between hints; help excerpts hang under their `path: `
prefix when ≥ 30 columns remain; simulated/recorded shell output, fix-card error blocks and CLI help stay
verbatim.

Session header (once, at start of `train` and `play`):
```
professor devin · play · 6 flash · 2 drill · 4 flash · 1 ticket   (strong chrome line)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  (strong rule, W wide)
next time: professor-devin play                                  (muted; only when launched from the menu)
```
Train uses `professor devin · train · 10 command rounds · 1 mystery ticket`. The muted third line is the exact
CLI equivalent of the menu choice.

Round header:
```
(blank line)
round 04/13 · flash · hooks            l3 shell cracker · 420 xp · x1.75
```
Left part ink, right part muted, right-aligned to W (if it doesn't fit, put the right part on its own line).
Numbers zero-padded to the width of total rounds. Train headers are the same (`round 03/10 · launch · recall`),
except the hairline under the header is omitted — the answer box provides the rules.

Questions and the answer box: a round question starts with `✱ ` (plain ink marker, text keeps content case).
Then a blank line, a muted `·`-separated footer of key hints (`? hint · skip · quit`,
`1-4 to choose · ? hint · skip · quit`, ...), a hairline, and the input line
(`❭ command:`, `❭ choice:`, or `❭ answer:`). The label is muted, and only the
marker is accented. A closing hairline precedes the outcome. Re-prompts
inside the box (for example, after an empty answer or a hint) print no new rules.
The combo shell is exempt: its prompt is `❭ ` + the scenario's own prompt string (content, keep case), with
the turn budget, a reminder that you can type `solve` when ready, and a footer printed after the ticket text.
Drills label the prompt `❭ drill:` and list how to submit (`↵ check work` or `type your answer`),
run a command in the arena, give up, or quit. The count-it prompt is `❭ count it as correct? y/n ` (muted chrome label,
no rules). Numbered options: `  1 choice` with the digit muted; the selected/default row shows an accent
`❭ ` marker and a strong title (menu).

Professor banner (home menu):
```
    ╭◜╮─────╭◝╮
   ╭╯         ╰╮
   │  ●     ●  │      professor devin
   ╰╮ ╲─▼─╱  ╭╯       devin cli office hours · shell we begin?
   ╭╰╭───────╮╯╮      practice for devin cli <content> · installed <ver>
   │●│  ❯_   │●│  ╭╮
   ╰─╰───────╯─╯╭─╯│
    ╭──╮   ╭──╮─╯ ╭╯
    ╰──┴───┴──┴───╯
```
The otter adapts [Cognition's Devin plush with its laptop][devin-plush] from
the Cognition × Talofa Games campaign. It stays in plain ink. The Professor's
name is strong; the two lines below it are muted. Below 46 columns the otter
stacks above the text instead of squeezing it into a narrow column.

[devin-plush]: https://www.talofagames.com/devin-for-gaming/#plushie

The banner is followed by the muted progress line
(`l1 otter pup · 0 xp · 0 cards due today`), the question
`✱ Which lesson shall we tackle?`, numbered choices, the footer
`1-7 to choose · ↵ quick start · q quit`, and the `❭ lesson:` prompt.
Invalid input gets a short recovery line without redrawing the menu.
If `devin --version` cannot report a version, the banner says `installed cli version unavailable`.

The setup wizard (first run or `professor-devin setup`) reuses the same banner with the version line reading
`first run · practice for devin cli <content> · installed <ver>` (or
`setup · ...`), then a placement question with the same numbered choices
and a `❭ profile:` prompt. Its footer lists the default and how to cancel.

Coach tips: on the beginner profile, one muted chrome line `tip  <text>` is printed between the question and
the footer the first two times a form is seen.

Outcomes:
- Correct: strong `● well reasoned` (commands) or `● well recalled` (flashcards) + muted `+N xp`.
- Self-graded: strong `● self-assessed` + muted `+N xp`.
- Wrong/skip: danger label `not quite`, then `answer  <answer>` and the explanation in ink.
- Drill pass: strong `● drill passed: full marks`; fail/give up: danger `drill not passed`.
- combo: after each command, command output (content) then muted status line `evidence ●●○ · combo x2 · turns 2/8`
  (SignalDots: ● per key evidence found, ○ per remaining). `[sim]`/`[rec]` provenance tag muted, appended to output from
  simulated/recorded commands (add `[rec]`; today only `[sim]` shows).
- Root cause wrong: danger `diagnosis not supported` + muted `-20 xp`; right: strong `● root cause`.
- Level up: strong `● level up: promoted to l4 brisk otter`, after the outcome (after the reveal for tickets).

Mystery ticket intro: `✱ ` + strong chrome label `mystery ticket` + ` · <title>` (title is content), strong
rule, then ticket text, the turn limit, and a muted footer explaining
`ticket`, `hint (-10 xp)`, `solve`, and `quit`. Root-cause and fix questions print as `✱ root cause  <q>` / `✱ fix  <q>` with muted labels,
numbered muted-digit choices, a `1-4 to choose or type the answer` footer, and the `❭ ` answer box.

Summary and stats (app data surfaces):
- section title strong chrome (`lesson notes`, `stats`), strong rule `━` under it.
- KVList: keys muted chrome left-aligned to a fixed width (14), values ink; numbers right-aligned in a fixed width
  (tabular): e.g. `xp gained        390`, `accuracy       7/13  53.8%`.
- DataTable for per-topic accuracy: thead `topic  right  seen  acc  ` (muted chrome), strong rule under thead, rows with
  right-aligned numbers and a 10-cell ScoreBar for acc. Sorted by topic.
- weakest topics, missed items (`○ <question>` then indented `<answer>`), due tomorrow, best combo, leitner boxes
  (stats: `box 1  box 2 ...` as a DataTable header with counts).
- level progress in stats: `l3 shell cracker` + ScoreBar of progress to next level + muted `420/450 xp`, followed by a muted `next: l4 brisk otter in 30 xp` line.

## NO_COLOR / non-TTY
No SGR at all. `FORCE_COLOR` (any value except `""`/`0`) forces color on even when piped. Lowercase chrome,
glyphs and layout still apply. Danger labels use brackets (for example,
`[not quite]`) instead of inverse fill.
