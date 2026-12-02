# Professor Devin

I built Professor Devin to practice the Devin CLI without having to look up
the same flags every time. It asks you to write real `devin` commands, checks
them against the CLI's own `--help` output, and brings back the ones you miss.

![Professor Devin home menu](assets/home.png)

## Install (about a minute)

You'll need Git and Python 3.8 or newer. On macOS, `xcode-select --install`
installs the command-line tools if they're missing.

    curl -fsSL https://raw.githubusercontent.com/adames/professor-devin/main/get.sh | bash
    professor-devin

Or from a clone:

    git clone https://github.com/adames/professor-devin.git
    cd professor-devin
    bash install.sh
    professor-devin

`install.sh` links `professor-devin` into `~/.local/bin` and offers to add
that folder to your PATH. Prefer not to install? `./professor-devin` runs it
from the repo.

On the first run, pick *new to it* for multiple choice first and short tips.
Pick *already using it* to write full commands from the start, without tips.
I kept the menu optional: either profile can run subcommands directly.
Use `professor-devin setup` to change the profile.
Press Enter at the home menu for Quick start. If you want to pick a topic,
enter its number or name; the picker suggests close matches without
selecting them for you.

![First run](assets/first-run.png)

## What you practice

| Mode | What happens | Start it |
| - | - | - |
| Command rounds | A task appears; you type the `devin` command that does it. Multiple choice first, then fill-in-the-blank, then full recall. | menu 1 or 2 · `professor-devin train [topic]` |
| Mystery tickets | A broken setup is presented as a realistic report. You run shell commands in a simulated machine, find the evidence, name the root cause and the fix. | menu 4 · `professor-devin play --mode combo` |
| Flashcards | Short questions on config, hooks, skills, rules, and the shell. | menu 3 · `professor-devin play --mode flash` |
| Live drills | Real `devin` commands on your machine (version, doctor, rules, MCP). Credit-using drills stay off unless you opt in. | menu 5 · `professor-devin play --mode drill` |

![A training round](assets/train.png)

Command rounds and tickets only check your input; they don't run it. Live
drills do run commands on your machine. Use `play --no-live` to exclude live
drills. Install the Devin CLI separately if you want to run those drills.
If a planned drill is unavailable, the game explains why and tries a
flashcard instead. Tickets show the turn budget before your first command.

![A mystery ticket](assets/ticket.png)

## How it teaches

- **Real answers.** Every `devin` command card is validated against the captured `devin <cmd> --help` text in `dojo/content/help/` (CLI 3000.15.14), so a wrong flag gets a precise correction, not just "wrong".
- **Spaced repetition.** Each card sits in one of five boxes. Get it right and it moves up and comes back later (1, 3, 7, 21 days); miss it and it returns to box 1.
- **Harder as you learn.** Box 1 cards are multiple choice, box 2 fill-in, box 3+ full recall. Fix cards show a broken command and its error.
- **XP and levels.** Streaks multiply XP up to 3x. Levels run Otter Pup, Rock Picker, Shell Cracker, Brisk Otter, Sidekick, Raft Captain, Dangerous Otter, Keystone Otter, Laptop Otter, then Devin Deity.

![Progress](assets/stats.png)

## Topics

I picked 101 command cards across 12 topics: launch, sessions, auth,
config-rules, skills, mcp, plugins, models, cloud, maintenance, slash (REPL
commands), and shell (diagnostic one-liners). The deck covers the commands I
wanted to practice, not every flag. There are also 71 flashcards, 11 mystery
tickets, and 13 live drills.

## From the command line

    professor-devin                     home menu
    professor-devin train --rounds 3    quick lesson: 3 rounds, then a ticket
    professor-devin train mcp           10 rounds on one topic, then a ticket
    professor-devin play --mode flash   flashcards only
    professor-devin stats               level, accuracy by topic, cards due
    professor-devin setup               beginner or veteran profile
    professor-devin help train          flags and examples for command rounds

Progress stays on disk in `~/.professor-devin/state.json`. Set
`PROFESSOR_HOME` to keep a separate practice profile; the older
`DOJO_HOME` setting still works. `professor-devin reset` clears the selected
profile and its progress.

## Study material

- [GUIDE.md](GUIDE.md): the written course the game is built from — a four-week plan, the CLI's file layout, labs, break-it drills, and a troubleshooting checklist. The shell commands in section 4 are the answers to the `shell` cards and the mystery tickets.
- [cards.tsv](cards.tsv) + `./drill.sh [N] [regex]`: the same flashcards as a plain bash drill.
- [docs/README.md](docs/README.md): offline snapshots of the docs.devin.ai CLI pages the content cites.

## Requirements and limits

- macOS or Linux, Python 3.8+, no dependencies. Shell examples follow the platform assumptions in [GUIDE.md](GUIDE.md); some diagnostic tools differ between operating systems.
- Content is pinned to Devin CLI 3000.15.14; the menu shows your installed version next to it. The command deck covers a curated core, not every command or flag.

## Contributing

- [dojo/README.md](dojo/README.md): the player's manual (every screen, key, and score).
- [dojo/CONTRIBUTING.md](dojo/CONTRIBUTING.md): where facts come from and how to add cards.
- [dojo/SPEC.md](dojo/SPEC.md) and [dojo/DESIGN.md](dojo/DESIGN.md): exact behaviour and terminal styling.

I run these from a clone before changing the engine or deck:

    cd dojo
    python3 -m unittest discover -s tests -v
    flake8 --max-line-length 120 dojo.py tests/

After a UI change, regenerate the README images from the repo root:
`python3 tools/screenshots.py`. PNG generation needs `rsvg-convert` or
ImageMagick's `magick`.
