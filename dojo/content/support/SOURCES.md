# Sources (every card/scenario `source` field maps here)

Evidence comes from hands-on repro sessions and the public docs. Support cases
are generalized: no ticket numbers, customer details, or session links.

| key | evidence | kind |
|---|---|---|
| S-MASTER | Hands-on CLI session: flags verified on v3000.11.3, login flow exercised for real, file-lookup trace of the policy file, shell-function shadowing | own repro |
| S-RE | resource_exhausted / "Connection error" banner repro: invented flags exit 2, tty suspension, model IDs, grep pattern, quota hypothesis | own repro |
| R-WIN-BASH | Windows command never finishes: `bash.exe -c` resolved from PATH, MKS Toolkit vs Git Bash (not reproduced with Git Bash) | generalized support case |
| DOCS | Devin CLI troubleshooting docs (manual token flow, Not authorized, MCP auth per client) | https://docs.devin.ai |
| S-REPROS | Pattern across the retained repro sessions: env mismatch stalled several repros | S-MASTER and S-RE |
