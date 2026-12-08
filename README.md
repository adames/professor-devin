# Professor Devin

```text
                        ▄▄▄▄███▄▄▄▄▄
                     ▄█▀▀▀        ▀▀▀█▄
                  ▄▄█▀                ▀█▄
             ▄██▀▀                     ▀█▄
             █▀                         ██
             ▀█       ▄███▄        ▄███▄ █▄
              ██      ▀███▀        ▀███▀ ██
             ▄█               ▄██▄       ██
             █▀      █       ▀████▀      █▀
            ██       ▀█▄      ▄▄▄▄▄▄▄▄▄▄█▀
           ▄█          ▀▀█████▀▀▀▀▀▀▀▀▀▀
           █▀   █▄           ▄██████████████████▀
          ▄█     ▀▀▀▀▀▀██▄   █▀               ██
          █▀             ▀█▄▄█               ▄█
          █                ██                █▀
         ██         ▄▄▄▄▄▄▄█▀               ▄█
         ██         █▄▄▄▄▄▄▄▄▄▄▄████▄▄▄▄▄▄██▀█▄
       ▄▄██         ▀▀▀▀▀▀▀▀▀▀▀   ███▀▀▀▀▀    █▀
    ▄█▀▀ ▀█                      ▄██▀        ▄█
  ▄█▀     ▀█                     ███         █▀
 ▄█        ▀█▄▄                 ███         ██
▀██████████████████████████████████████████▀▀
```

Professor Devin helps you learn the Devin CLI. Practice commands, review
flashcards, and solve example problems. Only live drills need the Devin CLI.
The other activities don't need an account.

## Install

You need Git and Python 3.8 or newer. On macOS, `xcode-select --install`
installs the command-line tools if they're missing.

    curl -fsSL https://raw.githubusercontent.com/adames/professor-devin/main/get.sh | bash
    professor-devin

Or from a clone:

    git clone https://github.com/adames/professor-devin.git
    cd professor-devin
    bash install.sh
    professor-devin

`install.sh` links `professor-devin` into `~/.local/bin` and offers to add
that folder to your PATH. To run without installing, use `./professor-devin`
from the project folder.

## Your first lesson

1. Pick *new to it* for multiple choice and short tips, or *already using it*
   to write full commands from the start.
2. Press Enter at the home menu for **Quick start**: 10 command rounds and a
   mystery ticket. For a shorter lesson, run `professor-devin train --rounds 3`.
3. Type `?` for a hint or `skip` to see the answer. Type
   `quit` to stop and save your progress.

To study one topic, choose **Pick a topic** and enter a number or name.
You can also start any activity from the command line. To change profiles,
run `professor-devin setup`.

## What you practice

| Mode | What happens | Start it |
| - | - | - |
| Command rounds | Find the right `devin` command for a task. Start with multiple choice or go straight to typing commands. | menu 1 or 2 · `professor-devin train [topic]` |
| Flashcards | Answer short questions about the CLI and shell. | menu 3 · `professor-devin play --mode flash` |
| Mystery tickets | Use simulated shell commands to find the cause of a problem and choose a fix. | menu 4 · `professor-devin play --mode combo` |
| Live drills | Run real `devin` commands, such as version, doctor, rules, and MCP. Drills that may use credits are off by default. | menu 5 · `professor-devin play --mode drill` |

![A training round](assets/train.png)

Only **live drills** run real commands on your machine. Install the
[Devin CLI](https://docs.devin.ai/cli/introducing-devin-cli) to try them,
or use `professor-devin play --no-live` to skip them in mixed practice.
If a live drill is unavailable, Professor Devin explains why and looks for
a flashcard instead.

![A mystery ticket](assets/ticket.png)

## How practice works

- **Answers.** Command cards use the Devin CLI's own help. After a miss, you can see the right command and why it works.
- **Review.** A correct answer moves a card up one box. Review it again after 1, 3, 7, or 21 days. A miss moves it back to box 1.
- **Difficulty.** In the beginner profile, box 1 uses choices, box 2 leaves a blank, and boxes 3–5 ask for the full command. Fix cards show a broken command and its error.
- **Points and levels.** Correct answers earn XP. A streak can triple it. See the [player guide](dojo/README.md#xp) for level names and scoring.

![Progress](assets/stats.png)

## Topics

There are 101 command cards across 12 topics: launch, sessions, auth,
config-rules, skills, mcp, plugins, models, cloud, maintenance, slash (REPL
commands), and shell (short commands for checking problems). The deck covers
main commands, not every flag. There are also 71 flashcards, 11 mystery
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

- [Study guide](GUIDE.md): a four-week plan, practice tasks, and help with common problems. Section 4 has the commands used in the shell cards and mystery tickets.
- [cards.tsv](cards.tsv) and `./drill.sh [N] [regex]`: flashcards you can run in Bash.
- [CLI reference](docs/README.md): saved copies of the Devin CLI docs used here.

## Requirements and limits

- Use macOS or Linux and Python 3.8 or newer. No Python packages to install. Some shell tools in the [guide](GUIDE.md) differ by system.
- Command practice follows Devin CLI 3000.16.16. The menu shows which version
  the cards teach and which version is on your PATH. Some mystery tickets
  show problems from older versions. Slash commands can vary by host and
  account; check `/help` in your own session to see what's available.

## Contributing

- [Player guide](dojo/README.md): screens, keys, and scores.
- [Contributing](dojo/CONTRIBUTING.md): sources and how to add cards.
- [Game rules](dojo/SPEC.md) and [terminal design](dojo/DESIGN.md): how the game works and what it displays.

Run these checks before changing the game or cards:

    cd dojo
    python3 -m unittest discover -s tests -v
    flake8 --max-line-length 120 dojo.py tests/

After a screen change, run this from the project folder:
`python3 tools/screenshots.py --text-dir dojo/transcripts`. Screenshots need `rsvg-convert` or
ImageMagick's `magick`.
