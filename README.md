# Professor Devin

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/otter-dark.svg">
  <img src="assets/otter.svg" alt="PROF DEVIN above a stack of books, next to an otter with a laptop" width="148">
</picture>

Learn the Devin CLI with command practice, pop quizzes (flashcards), and simulated problem sets. No Devin account is needed for these activities.

**[Play in your browser](https://adames.github.io/professor-devin/)**, phone included. Nothing to install. It's the same game, rebuilt from `main` on every merge. Labs need a real terminal, so they only work in the install below.

## Install and start

On macOS or Linux, you'll need Git and Python 3.8 or newer.

```sh
curl -fsSL https://raw.githubusercontent.com/adames/professor-devin/main/get.sh | bash
professor-devin
```

Already cloned the repo? Run `./professor-devin` from the project folder, no install needed.

Choose your experience level, then press Enter for **Today’s class**. Pick **Courses** to follow the suggested order.

## Keep practicing

- `professor-devin train --rounds 3` — a short lesson
- `professor-devin play --mode flash` — a pop quiz
- `professor-devin stats` — level, accuracy, and cards due

## Learn more

- [Player guide](dojo/README.md) — install options, all activities, and commands
- [Study guide](GUIDE.md) — a four-week plan and hands-on practice
- [Devin CLI reference](docs/README.md) — saved docs used by the lessons
- [Contributing](dojo/CONTRIBUTING.md) · [Game rules](dojo/SPEC.md) · [Terminal design](dojo/DESIGN.md)
