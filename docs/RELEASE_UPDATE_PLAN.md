# CLI release update plan

## Goal

Keep the cards right for new CLI releases. Teach the main commands, not every
new flag.

## Proposed steps

1. **Check:** compare the installed/release version with the pin in
   `content/help/VERSION`; stop if there is no newer release to review.
2. **Refresh:** capture CLI help, refresh the selected documentation snapshots,
   update the version pin, and regenerate the slash manifest from current
   references plus explicitly retained historical-only commands.
3. **Review:** have a person compare the new material with the curriculum and
   approve every content change before it is accepted.

## What a tool can do and what a person must review

A future local tool could detect a version change, capture help, refresh
snapshots and the pin, regenerate the manifest, relink GUIDE citations, and
report textual differences. Human judgment is still required to keep, cut, or
add cards; rewrite GUIDE prose; curate flashcards; and decide whether a release
change is important enough to teach.

## Which commands to teach

Consider each new command or flag. Add a card only if it's worth teaching.

## Slash-command limits

`slash-help.txt` is a historical REPL capture. Slash-command lists vary by
host and account, and refreshing a live REPL capture requires a logged-in
session.

## Proposed review report

Summarize new and removed commands and flags, changed help lines behind
retained cards, changelog entries since the current pin, broken citations, and
stale references to removed commands.

## Manual checklist until tooling exists

1. Compare the release version with `content/help/VERSION`; record the target
   binary and source bundle.
2. Capture the help files and refresh the approved documentation snapshots,
   version pin, and slash manifest.
3. Review card keep/cut/add decisions, GUIDE prose, flashcards, and all
   remaining references by hand. Leave `slash-help.txt` historical unless a
   logged-in REPL capture is explicitly approved.
4. Run `cd dojo && python3 -m unittest discover -s tests -v`.
5. Run `cd dojo && flake8 --max-line-length 120 dojo.py tests/`.
6. Run `python3 tools/relink_guide_sources.py` twice and confirm the second
   run changes nothing.
7. Run `python3 tools/screenshots.py` and confirm the expected PNGs exist.
8. Search for the old version and removed commands, then report the remaining
   historical references and the working-tree diff.

## Not built yet

This is a plan. There is no updater, automation, or release workflow yet.
