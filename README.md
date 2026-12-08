# Professor Devin

I built Professor Devin so you can get comfortable with the Devin CLI a few
minutes at a time. Write the commands you'd use at work, investigate a mystery
ticket, and come back to the cards you missed. You don't need the Devin CLI
or a Devin account for command rounds, flashcards, or mystery tickets.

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

## Your first lesson

1. Pick *new to it* for multiple choice and short tips, or *already using it*
   to write full commands from the start.
2. Press Enter at the home menu for **Quick start**: 10 command rounds and a
   mystery ticket. For a shorter lesson, run `professor-devin train --rounds 3`.
3. Stuck on a card? Type `?` for a hint or `skip` to see the answer. Type
   `quit` to stop and save your progress.

Want to practice a particular topic? Choose **Pick a topic**, then type its
number or name. I kept the menu optional; either profile can use subcommands
directly. Change profiles any time with `professor-devin setup`.

![First run](assets/first-run.png)

## What you practice

| Mode | What happens | Start it |
| - | - | - |
| Command rounds | Find the right `devin` command for a task. Start with multiple choice or go straight to typing commands. | menu 1 or 2 · `professor-devin train [topic]` |
| Mystery tickets | Follow a realistic problem report. Try simulated shell commands to gather evidence, then choose the cause and fix. | menu 4 · `professor-devin play --mode combo` |
| Flashcards | Short questions on config, hooks, skills, rules, and the shell. | menu 3 · `professor-devin play --mode flash` |
| Live drills | Real `devin` commands on your machine (version, doctor, rules, MCP). Credit-using drills stay off unless you opt in. | menu 5 · `professor-devin play --mode drill` |

![A training round](assets/train.png)

Only **live drills** run real commands on your machine. Install the
[Devin CLI](https://docs.devin.ai/cli/introducing-devin-cli) to try them,
or use `professor-devin play --no-live` to skip them in mixed practice.
If a live drill is unavailable, Professor Devin explains why and looks for
a flashcard instead.

![A mystery ticket](assets/ticket.png)

## How it teaches

- **Real answers.** I check command cards against the Devin CLI's own help, so a wrong flag gets a precise correction, not just "wrong".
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
- Command practice follows Devin CLI 3000.16.16. The menu shows which version
  the cards teach and which version is on your PATH. Some mystery tickets
  reenact issues from earlier releases. Slash commands can vary by host and
  account; check `/help` in your own session to see what's available.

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
