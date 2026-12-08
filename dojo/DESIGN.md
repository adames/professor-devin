# Terminal design

Use a plain terminal layout and exact words. Say what worked. If it failed,
show why and the next step. One small otter joke per screen is enough.

## Style

| Style | Use |
| --- | --- |
| Ink | Content and most labels |
| Muted | Metadata, controls, help excerpts, XP, turns, and `[sim]` |
| Bold | Titles, lesson questions, choice numbers, and revealed answers |
| Green, bold | Correct outcomes |
| Red, bold | Incorrect outcomes |
| Cyan | Commands shown as part of a question or reveal |
| Yellow | Input marker and bold hint labels |

Use only the terminal's basic ANSI palette. Exact shades depend on the theme.
Labels, glyphs, indentation, and rules carry the same meaning without styling.
`chrome()` lowercases game labels but preserves `Professor Devin`, `Devin CLI`,
and `CTO`. Keep the case of questions, answers, explanations, commands, and
command output.

Use `❭`, `✱`, `●`, `○`, `·`, `✕`, `━`, and `─`. On non-UTF-8 output use
`>`, `*`, `*`, `o`, `-`, `x`, `=`, and `-`.

## Layout

Wrap prose to the terminal width without splitting words. Continuation lines
hang under the value or content column. Count wide characters as two cells.
Keep rules and input boxes intact. Tables shrink or omit score bars before
wrapping numeric rows.

Menus use a clean alternate-screen page when the whole page and prompt fit.
Otherwise, append the page to the normal buffer. Lessons stay in the normal
buffer so answers and results remain in scrollback. Restore the normal screen
on exit.

The first home page shows the terminal otter splash when UTF-8 output, screen
effects, width, and height allow it, falling back to the narrow `PROF DEVIN` +
books art when only that fits, and otherwise to bold `PROFESSOR DEVIN`. Other
menus use the text banner. The root README shows only `assets/home.png`.

## Home and menus

The home progress line shows a visual curriculum progress bar and percentage.

The courses page has two lines per course and no blank row between courses.
Line one has the number, title, and muted blurb. Line two hangs under the
blurb and shows status and mastery; only `next` is strong. Wrap both lines
under the blurb column.

Orientation, courses, study hall, and report card share the home page style.
Orientation puts the full-size books cropped from the home splash on top and
asks whether to toggle tips on (`with tips` or `no tips`).
Report card shows the cropped otter on top when the terminal allows it, the
current level and bar, the equal-weight overall grade with bar, mode and
new/missed counts, and a framed course-grade table with color-coded grades,
bars, and correct/attempt counts.
Menu headings end with a right-aligned muted `Professor Devin`; lesson notes end with the same mark.

## Lessons

Put a heavy rule, with a blank line on either side, before each round after
the first. Use two blank lines before the first round and lesson-notes
heading. Use one blank line between non-empty blocks in a round and none
inside a block. Keep round blocks in this order: header, prompt, choices,
answer box, outcome, answer facts, explanation and confidence, extras.

The answer box is one block: tip, footer, hairline, `❭` input, re-prompts and
hints, closing hairline. The next line is blank.

Correct outcomes show `● well reasoned` or `● well recalled`, then XP. At a
streak of two or more append `· N in a row`. A wrong answer shows `✕ not
quite`, aligned answer facts, then an explanation and confidence if set.
For commands, use a short `->` explanation that reads without color. In
plain words, say what the command does and what to put in any placeholder.

Exam output keeps command results, evidence, and the final reveal in scrollback.
The reveal orders outcomes, aligned facts, explanation and confidence, then
evidence dots, best score, and level-up notice. Level-up follows the outcome
or exam reveal directly.

Labs use the same answer box and retain real command output. Clear only the
temporary running status when a command finishes.
