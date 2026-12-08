# Devin CLI field guide

The commands you'll actually reach for, on one page. Command practice uses
Devin CLI **v3000.16.16**. If your CLI disagrees with this page, trust
`devin <cmd> --help` for your version.

[Professor Devin](README.md) turns these into quick rounds and three short
exams. Play until you can type them without looking, and then try to beat your
own best.

---

## Start, ask, come back

```
devin                          # open a session here
devin -- fix the flaky test    # open a session with a first prompt
devin -p "summarize README"    # print mode: one answer to stdout, then exit
devin -c                       # continue the latest conversation in this folder
devin -r [ID]                  # resume one by ID, or pick from a list
devin list                     # browse recent sessions in this folder
devin --model opus             # pick the model for this session
devin --permission-mode accept-edits
devin --cloud                  # run the session on Devin Cloud instead
```

Closing the CLI doesn't end a session. `devin -r` brings it back.

## Inside a session

| Type | What it does |
|---|---|
| `/ask`, `/plan` | ask questions or make a plan without changing files |
| `/mode` | see or change the interaction mode |
| `/model` | switch models mid-session |
| `/usage`, `/context` | estimated credit use, and how full the context window is |
| `/compact`, `/clear` | shrink or reset the conversation |
| `/btw <question>` | ask a quick side question without adding it to the conversation |
| `/goal <objective>` | keep Devin working until it's done or blocked |
| `/revert <step>` | roll file changes back to an earlier step |
| `/resume`, `/handoff` | reopen another session, or move this work to the cloud and back |
| `/copy`, `/help`, `/shortcuts` | copy the last reply, list commands, browse key bindings |

A new message steers Devin right away without losing a long-running command.

## Teach Devin your repo

- **Rules** are standing instructions. Put team rules in the repo's
  `AGENTS.md` and your own in `~/.config/devin/AGENTS.md`. Check with
  `devin rules list`.
- **Skills** are named procedures anyone can invoke, kept in
  `.devin/skills/<name>/SKILL.md`. Check with `devin skills list` or
  `devin skills show <name>`.

## Account and updates

```
devin auth login               # sign in
devin auth status              # who you're signed in as
devin models list              # models you can pick
devin update                   # get the latest CLI
devin --version
```

More: the [saved docs](docs/README.md) and the
[changelog](https://docs.devin.ai/cli/changelog/stable).
