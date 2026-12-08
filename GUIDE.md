# Devin CLI study guide

This guide uses the saved docs in `docs/`. Command practice uses Devin CLI
**v3000.16.16**. If the docs and your installed CLI disagree, trust
`devin <cmd> --help` for your version. Some examples show an older release.

[Professor Devin](README.md) uses the commands in section 4 for its shell
cards and the examples in section 6 for its simulated problem sets.

---

## 0. How to study

| Step | What to do | Why | Time |
|---|---|---|---|
| 1. **Learn the setup** | Draw the parts in section 2 from memory, then check them | Know where to look when something fails | 20 min, week 1 |
| 2. **Recall** | Try flashcards (`professor-devin` or `./drill.sh`) and guess what commands will print | Practice remembering, not just reading | 10 min daily |
| 3. **Practice** | Try the tasks in section 5 and check your work | See what you still need to learn | 45 min, 4–5 times a week |
| 4. **Find the cause** | Try a practice problem in section 6 | Start from what you see and find the cause | 1–2 times a week |

Study tips:
- Guess what the command will print. Write down surprises in `journal.md`.
- Check `devin <cmd> --help` first, then the docs and changelog.
- Review missed cards sooner. The game and `drill.sh` do this for you.
- Write a one-page guide for another Devin user each week. Study what you couldn't explain.
- Keep a shell open so you can check files, processes, and logs.

### Why permission names can differ
- In 3000.16.16, `--permission-mode` lists `normal`, `accept-edits`, `smart`, `dangerous`, and `autonomous` (requires `--sandbox`). It defaults to `permission_mode` from your config, then `normal` (listed as `auto` in older CLI help).
- The Commands & Flags page describes the interactive modes with names such as Normal, Accept Edits, Smart, Plan, and Bypass.
- Slash commands use names such as `/normal`, `/accept-edits`, `/smart`, `/plan`, `/bypass`, and `/autonomous`; `/dangerous` and `/yolo` are aliases for `/bypass`.

If names differ, check your installed CLI and the current command reference.

---

## 1. A four-week study plan (about an hour a day)

| Week | Study | How to check your work |
|---|---|---|
| 1 | Install, sign in, file paths, sessions, `-p` scripts, basic shell tools (rg, jq, less, find, xargs) | Draw section 2 from memory, finish L1–L3, and score 80% or more in a drill |
| 2 | Config layers, permissions, rules/AGENTS.md, skills, hooks | Finish L4–L7 and predict which settings win |
| 3 | MCP, subagents, plugins, sandbox, logs and traces, proxy and TLS | Finish L8–L11 and solve two problems without looking at the answers |
| 4 | Cloud: `--cloud` / `devin cloud`, `/handoff`, `devin ssh/forward`, `/repo`, `/open`, `/pickup`, `/archive` | Finish L12–L13 and write your own troubleshooting guide |

After week four, solve one problem from section 6 each week. Check the [changelog](https://docs.devin.ai/cli/changelog/stable) for new releases.

---

## 2. What runs and what gets saved

```
             you
              |
       Devin CLI TUI      devin -p       Devin Desktop       ACP clients
            \                |                |                 /
             \_______________|________________|________________/
                             v
                   shared background daemon
                   local sessions by default
                 (multiple clients can join one)
                             |
          --process-model in-process / process_model opt out

          Devin Cloud sessions: --cloud / devin cloud
          /handoff, /pickup, devin ssh, devin forward
```
A shared background process (the daemon) runs local sessions by default.
Closing the CLI or Desktop doesn't end a session. Another client can join it,
and `devin -r` reopens it. Use `devin daemon start|stop|status` to manage the
daemon. It stops about 10 minutes after the last session and client are gone.
Use `--process-model in-process` or the `process_model` setting to run a
session inside its own command instead. See daemon help for how ACP clients
share the background process.

### Files to check on macOS and Linux
| Path | What it is |
|---|---|
| `~/.local/bin/devin` | binary (installer target) |
| `~/.local/share/devin/cli/_versions/` | installed versions |
| `~/.local/share/devin/credentials.toml` | auth credentials (`$XDG_DATA_HOME/devin/credentials.toml` when that variable is set; `devin auth status` prints the path) |
| `~/.local/share/devin/cli/sessions.db` | local session store (SQLite); `DEVIN_SESSION_STORE=files` uses a folder of files instead (experimental, useful for NFS/SMB homes); `DEVIN_SESSIONS_DIR` moves the store |
| `~/.local/share/devin/cli/logs/devin_<ts>_<pid>.log` | one log per run; `.log.gz` after 48h untouched |
| `~/.local/share/devin/mcp/` | MCP state |
| `~/.local/share/devin/summaries/<session>.md` | summarizer agent output |
| `~/.cache/devin/` | caches: `team_settings.bin`, `model_configs.bin`, `cli/unleash_definitions.*.bin` (likely feature flags), `cached_version.json`. Found by tracing file lookups; a suspect when things look stale |
| `/etc/devin/system.json` | MDM-managed system policy (login/proxy pinning; docs: cli/enterprise/system-config) |
| `~/.codeium/windsurf/memories/global_rules.md`, `~/.config/devin/.windsurfrules` | legacy/imported rule paths probed at startup (found by tracing file lookups) |
| `~/.config/devin/config.json` | user config (lowest-priority layer), including `read_config_from.kiro` and `read_config_from.cloud` |
| `.kiro/skills/**/SKILL.md` | project Kiro skills, imported by default unless `read_config_from.kiro: false` |
| `~/.kiro/skills/**/SKILL.md` | global Kiro skills, imported by default unless `read_config_from.kiro: false` |
| `~/.config/devin/mcp_config.json` | user MCP servers (v3000.3+; older versions used `mcpServers` in config.json) |
| `~/.config/devin/AGENTS.md` | global rules |
| `~/.config/devin/skills/<name>/SKILL.md` (also `~/.agents/skills`, `~/.config/cognition/skills`) | user skills |
| `.devin/config.json` / `.devin/config.local.json` | project / personal project config (local is gitignored) |
| `.devin/mcp_config.json` / `.devin/mcp_config.local.json` | project MCP |
| `.devin/hooks.v1.json` | project hooks (the whole file is the hooks object) |
| `.devin/skills/`, `.agents/skills/`, `.cognition/skills/` | project skills |
| `AGENTS.md`, `.windsurf/rules/*.md`, `.cursor/rules/*.md` | project rules |
| `.claude/settings*.json`, `~/.claude/CLAUDE.md` | imported when `read_config_from.claude` is on (default) |

### Which config wins (highest first)
1. Org / team settings (can't be overridden; org deny/ask rules survive even bypass/dangerous mode, and since 3000.11.92 a prompt forced by an org "ask" rule says so)
2. Session approvals (in memory)
3. `.devin/config.local.json`
4. `.devin/config.json`
5. `~/.config/devin/config.json`

---

## 3. Commands to practice first

**Starting sessions**
```
devin                          # REPL
devin -- fix the flaky test    # REPL with initial prompt (-- separates the prompt)
devin -p "summarize README"    # print mode: one shot, stdout, exits
devin --prompt-file task.md    # prompt from file
devin -c / devin -r [ID]       # continue latest in cwd / resume by id or picker
devin --model opus  --permission-mode accept-edits  --sandbox  --export [PATH]
devin --config /tmp/empty.json # isolate user config (great for bisecting a bug)
devin -p --respect-workspace-trust false "..."   # print mode in an untrusted dir
devin --cloud  /  devin cloud  # drive a Devin Cloud session instead of the local agent (same thing)
```
**Subcommands**
```
devin auth login [--force-manual-token-flow] | logout | status
devin doctor [--json]          devin --version     devin update [--force]
devin list [--format json|csv] devin rm <id> [--force]
devin rules list|show|paths    devin skills list|show|paths
devin mcp add|list|get|remove|login    (list/get print a Source: line per server; list supports --json)
devin plugins install|list|remove
devin models list              devin sandbox setup
devin ssh [SESSION] [ssh args]     devin forward <SESSION> 3000 8080:3000
devin daemon start|stop|status
```
Specialized commands: see `docs/cli_reference_commands.md` for `cloud drs`,
`migrate`, `acp`, `setup`, `desktop`, `uninstall`, `connect`, and `worker`.

Global options to know: `--process-model daemon|in-process` selects the local
agent process model; `--verbosity` (or `DEVIN_VERBOSITY`) sets log verbosity,
and `agent.verbosity` configures it.

**Slash commands worth remembering**
`/help /mode /code /plan /ask /smart /bypass /model /fusion /goal /recap /share /clear /steps /fork [step] /revert <step> /resume /ls /rename /btw /hooks /mcp /context /usage /stats /compact /config /billing /bug /cloud /handoff /open /ssh /pickup /add-dir /workspace /login-status /export`

Changed since 3000.11.92 and easy to miss:
- `/goal <objective>` replaces `/loop`; it keeps Devin working across turns until it reports done or blocked, and pauses after 50 turns.
- Steering: a new message interrupts the turn immediately without losing progress on long-running commands.
- `Ctrl+C` clears a non-empty draft (text and images); only with an empty input does it cancel the running task.
- `/rename` with no title generates one from the conversation. `devin list`, `devin -r`, and `/resume` open a session monitor ordered by last activity.
- Approval prompts offer Allow, Bypass mode, or Deny; Allow can be scoped to Once, Session, Project, or Always, and `e` edits the command before approval.
- Approving a plan implements the saved plan. `/pickup` adds cloud-session summary context when continuing locally.
- Hooks support `fail_closed`, `stop`, and `updatedToolOutput` on `PostToolUse`.
- With sandboxing enabled, an enterprise domain allowlist is a hard limit: outside domains are blocked, not prompted.

**Debug environment variables and knobs**
```
RUST_LOG="chisel=trace,windsurf_api_client=trace,connect_rpc=trace,reqwest=trace,hyper=trace,rustls=trace"
CHISEL_LOG_STDOUT=1   # or CHISEL_LOG_STDERR=1 (stdout logging is auto-suppressed in the REPL/ACP)
HTTPS_PROXY / HTTP_PROXY / ALL_PROXY / NO_PROXY   (proxy.mode "system" respects these)
DEVIN_MODEL  DEVIN_PERMISSION_MODE  DEVIN_SANDBOX  DEVIN_REFUSAL_FALLBACK  DEVIN_SESSION_STORE  DEVIN_SESSIONS_DIR  DEVIN_VERBOSITY  DEVIN_API_URL
config.json: typewriter, agent.subagent_model, local_tools_bypass_permissions, disable_osc, sandbox.excluded.allow
```
Trace logs can contain Authorization headers. Scrub them before you share a log.

---

## 4. General CLI commands for investigating Devin

Practice these until they are automatic; each one is a move in a real investigation (and an answer in the game's `shell` deck).
1. Find the newest Devin log: `ls -t ~/.local/share/devin/cli/logs | head -1`
2. Follow it live in a second pane: `tail -F "$(ls -t ~/.local/share/devin/cli/logs/*.log | head -1)"`
3. Search every log, compressed or not: `rg -z -i 'error|panic|denied' ~/.local/share/devin/cli/logs/`
4. Count errors per log file: `rg -z -c -i error ~/.local/share/devin/cli/logs/ | sort -t: -k2 -n`
5. Doctor failures only: `devin doctor --json | jq -r '.checks[] | select(.status!="pass") | "\(.check): \(.detail)"'`
6. Show the effective user config: `jq . ~/.config/devin/config.json`; diff two configs: `diff <(jq -S . a.json) <(jq -S . b.json)`
7. What is Devin running right now? `pgrep -fl devin`; who launched it: `ps -o pid,ppid,command -p $(pgrep -d, -f devin)` (then `ps -p <ppid>` for the parent)
8. Is it the network? `curl -sv https://cli.devin.ai -o /dev/null 2>&1 | rg -i 'connected|ssl|HTTP/'`
9. Is it PATH? `bash -lic 'command -v node'` vs `command -v node` (Devin snapshots the *login* shell env once at startup)
10. Script print mode: `for f in src/*.py; do devin -p "one-line summary of $f" > "out/$(basename $f).txt"; done`
11. Make a clean-room repro: `export HOME=$(mktemp -d)` or `--config` pointed at an empty file

Also learn the flags you will reach for most: `rg` (-l -c -z -g -A/-B), `jq` (select, map, -r, -S), `find -newer`, `xargs -0 -P`, `awk '{print $N}'`, `sed -n 'a,bp'`, `tmux` (panes: agent, log tail, shell), and `git` (log -S -- path, bisect, worktree).

---

## 5. Practice labs (in order, with a check for each)

Keep lab work in `~/professor-devin/lab/<N>/` and notes in `journal.md`.

| # | Lab | Done when |
|---|---|---|
| L1 | Install, `auth login` (use `--force-manual-token-flow` over SSH), `auth status`, `doctor`, `version` | You can name every file the install and login created (check with `find ~ -newer <marker>`) |
| L2 | Sessions: start one, `/rename`, exit, `devin list`, `-c`, `-r <id>`, `/fork`, `/steps`, `/revert`, `/recap`, `devin rm` | You can explain what `/revert` restores (files **and** conversation) and show it on a real diff |
| L3 | Print mode as a Unix filter: `git diff \| devin -p "review this"`; batch loop; `--export` | A shell script that runs Devin over N files and writes results; exit codes checked |
| L4 | Permissions: make a `.devin/config.json` allow rule and a conflicting `.devin/config.local.json` deny rule | You predicted the outcome **before** running, and got it right |
| L5 | Rules: `AGENTS.md` ("always answer in pirate"), confirm with `devin rules list`, then global `~/.config/devin/AGENTS.md` | You can show which rule won, and why |
| L6 | Skills: write `.devin/skills/log-triage/SKILL.md` that runs your section 4 log commands; invoke it as `/log-triage` | `devin skills list` shows it and it works from a different subdirectory |
| L7 | Hooks: `.devin/hooks.v1.json` PreToolUse hook that blocks `rm -rf` (non-zero exit / deny), a PostToolUse hook that appends every tool call to a file, and a `PostCompaction` hook that logs the trigger (`manual` or `auto`) | `/hooks` lists all three; the block fires; the audit file fills up; `/compact` writes a `manual` line |
| L8 | MCP: add a stdio server (`npx -y @modelcontextprotocol/server-filesystem <dir>`) via `devin mcp add`, check with `devin mcp list/get` and `/mcp`, then disable/enable it | You can read the `Source:` line, find the file it names (`mcp_config.json`), and explain the precedence |
| L9 | Subagents: write a read-only research custom subagent (docs: cli/subagents), run one in the background, then set `agent.subagent_model` and watch which model it picks | You can explain its model choice and permissions |
| L10 | Observability: run with `RUST_LOG=...trace` + `CHISEL_LOG_STDERR=1`, and separately through `mitmproxy` (install its CA into the OS store) | You can point to the auth request, the model API call and TLS setup in the output |
| L11 | Sandbox: `devin sandbox setup`, then `devin --sandbox`; try writing outside the workspace; accept the "always run outside the sandbox" offer for one command | You can explain allowed vs. denied operations, what `Write(...)` / `Deny(Read(...))` scopes do, and where `sandbox.excluded.allow` ended up |
| L12 | Cloud: `devin cloud` (or `--cloud`), `/repo`, `/open`, `/handoff` from local, `/pickup` back, `/share`, `/archive` | Round trip local -> cloud -> local with a PR branch checked out |
| L13 | `devin ssh <session>`, `devin forward <session> 3000`, `scp` via the gateway | A dev server on the cloud VM opens at localhost |

---

## 6. Practice problems and problem sets

Set up each problem and reopen the shell. Write five short lines: what you saw, what you checked, the cause, the fix, and how to avoid it next time.
1. Invalid JSON in `~/.config/devin/config.json` (trailing comma). What does the error say? Does `doctor` catch it?
2. `.devin/hooks.v1.json` wrapped in `{"hooks": {...}}` (wrong for this file; correct for config.json). Hooks silently don't load?
3. MCP server command misspelled, and separately a missing env var. Compare what `/mcp`, `devin mcp get` and the logs show.
4. A tool only defined in an interactive-only alias -> agent says "command not found".
5. `HTTPS_PROXY` pointing at a dead port -> auth/model failures. Find it from the trace logs.
6. Print mode in an untrusted directory fails. Find the flag that fixes it.
7. A `.claude/settings.json` hook you forgot about keeps firing. Find its source with `/hooks`, then turn off `read_config_from.claude`.
8. Two skills with the same name in user and project dirs. Which one wins? Prove it.
9. A stale version after `devin update`: inspect `_versions/`, `type -a devin`, and PATH order.
10. An org deny rule vs. `--permission-mode dangerous`. Explain why dangerous mode didn't bypass it.
11. A home directory on NFS or SMB: decide when to use `DEVIN_SESSION_STORE=files` and when to move the store with `DEVIN_SESSIONS_DIR`.

### Troubleshooting checklist
```
devin --version; uname -a; echo $TERM $SHELL
devin auth status
devin doctor --json
ls -la ~/.config/devin .devin 2>/dev/null; jq . ~/.config/devin/config.json
devin rules list; devin skills list; devin mcp list; (in REPL) /hooks /mcp /login-status
newest log -> rg -z -i 'error|warn|panic'
repro: minimal dir + --config empty + print mode, then add layers back one at a time (bisect the config)
network suspect -> RUST_LOG trace / mitmproxy; env suspect -> bash -lic
report: /bug inside the CLI, or support@cognition.ai
```

---

## 7. Daily routine (60 min)
- 10 min: flashcards (`professor-devin play --mode flash` or `./drill.sh`)
- 5 min: read a docs page or changelog entry, then add two cards to `cards.tsv`
- 40 min: one practice task, one practice problem, or one simulated problem set
- 5 min: note what you got wrong and which cards you added

## Short commands for checking problems
- In terminals Devin creates, `type -a devin` shows `devin is a function` before `devin is ~/.local/bin/devin`; call the binary by path or with `command devin`.

## Simulated problem sets

Use **Study hall → Problem set** to practice a Devin workflow without
running commands on your machine. Try resuming a specific review, sharing
a rule or skill with teammates, connecting an MCP server, or figuring out
which setting explains an error or approval prompt. Inspect the clues,
then choose what the evidence tells you and what to do next.
