# showroom

**Interactive live demo & public execution-log archive for Alexander Sorrell's top 6 public programs.**

> **The thesis:** Models propose; **deterministic execution owns the verdict.**  
> Every tool here is a public repository on [`github.com/Alexander-Sorrell-IT`](https://github.com/Alexander-Sorrell-IT). Run all 6 live at once, pick a themed path, run a single program, pit local/CLI/API models in parallel against `absence-ledger` (with an explicit opt-in hardware & model check), or inspect and SHA-256 verify my verbatim public execution logs offline with zero installs.

---

## Quick Start

```bash
git clone https://github.com/Alexander-Sorrell-IT/showroom.git
cd showroom
./showroom
```

Running `./showroom` opens the interactive menu:

- **`[A]` Run ALL 6 programs live** (auto-clones each public repo from `Alexander-Sorrell-IT` on demand; deterministic CPU — zero LLM/API key required)
- **`[1]` Path: `break-it`** — Evals, Forensics & Hardened ML (`verdict-bench`, `hexbreaker`, `absence-ledger`)
- **`[2]` Path: `guard-it`** — Policy & PR Audits (`robotruth`, `sentinel`)
- **`[3]` Path: `prove-it`** — Local Privacy & Kernel Proofs (`starreckon`)
- **`[P]` Pick individual program(s)** (`1`–`6` or by slug)
- **`[M]` Absence Ledger Model Showdown** — asks explicit consent before inspecting your hardware & installed models, then lets you run on **CPU**, pit **local Ollama models** in parallel, or hook up **subscription CLIs** (Claude Code, Codex, Gemini CLI, GitHub Copilot, OpenCode) or **API models** (Anthropic, OpenAI, Gemini, OpenRouter, or custom OpenAI-compatible endpoints)
- **`[L]` View my committed public raw logs** (fully offline, zero installs)
- **`[V]` Verify public logs integrity** (checks every log against `logs/SHA256SUMS` and `logs/manifest.json`)

### Non-Interactive / CLI Usage

```bash
./showroom --list                             # list paths, tools, and public repo links
./showroom --all                              # run all 6 programs live (CPU / deterministic)
./showroom --path break-it                    # run one themed path (break-it | guard-it | prove-it)
./showroom --tool hexbreaker absence-ledger   # run specific tools by slug or number (1-6)
./showroom --probe-env                        # opt-in hardware, Ollama, CLI & API capability card
./showroom --challenge                        # opt-in interactive Absence Ledger CPU/model showdown
./showroom --challenge ollama:qwen3:8b cli:claude --workers 4
                                              # run multiple models in parallel vs CPU reference
./showroom --logs                             # read all verbatim public logs offline
./showroom --logs absence-ledger              # read one tool's verbatim public log offline
./showroom --verify-logs                      # verify logs/ against SHA256SUMS + manifest.json
./showroom --split                            # two-terminal tmux mode (program left, narration right)
```

---

## The 6 Public Programs

| # | Program | Path | Public Repo | What Running It Proves |
|---|---|---|---|---|
| 1 | **verdict-bench** | `break-it` | [Alexander-Sorrell-IT/verdict-bench](https://github.com/Alexander-Sorrell-IT/verdict-bench) | Regenerates World 1 (125 files, 25 tasks, 87 criteria), verifies `FREEZE_world1.json` hashes, proves an independent solver scores **25/25 (87/87)** from public files while empty answers score **0/25**, and recomputes the **100% AF2 vs 72% A vs 68% B** table straight from committed JSONL logs. |
| 2 | **hexbreaker** | `break-it` | [Alexander-Sorrell-IT/hexbreaker](https://github.com/Alexander-Sorrell-IT/hexbreaker) | Runs **184 anti-tamper & judge tests** and verifies the cryptographic hash chains across all **5 real NIST CFReDS Hacking Case transcripts** (`run1`–`run5`, 4/4 deleted executables recovered, F1 = 1.0). |
| 3 | **robotruth** | `guard-it` | [Alexander-Sorrell-IT/robotruth](https://github.com/Alexander-Sorrell-IT/robotruth) | Runs **81 deterministic engine/scanner tests** and audits a deceptive PR claiming `"only settings"` while removing `csrfProtection()` -> **`SNEAKY` / Grade `D`** with zero LLM calls in the verdict path. |
| 4 | **sentinel** | `guard-it` | [Alexander-Sorrell-IT/sentinel](https://github.com/Alexander-Sorrell-IT/sentinel) | Runs **47 policy/interceptor tests** and runs the claims agent with hook OFF (**0/100 FAILED**, 3 violations) vs hook ON (**100/100 CERTIFIED**, 3/3 blocked before execution) with side-by-side Reliability Leaderboard. |
| 5 | **starreckon** | `prove-it` | [Alexander-Sorrell-IT/starreckon](https://github.com/Alexander-Sorrell-IT/starreckon) | Runs **142 zero-dependency invariant tests** (privacy, redaction, output scrubbing, star silhouette geometry, determinism, scorecard signature verification), renders a deterministic fixture skill star (never reading personal session logs), and runs `starreckon prove` for an honest OS-level confinement check. |
| 6 | **absence-ledger** | `break-it` | [Alexander-Sorrell-IT/absence-ledger](https://github.com/Alexander-Sorrell-IT/absence-ledger) | Runs deterministic CPU benchmark on 3,000 held-out forgetting ledgers: raw Linear (`0.4894`) & GBT (`0.5032`) baselines stay below the `2/3` analytical floor (`0.6667`, reward `0.0`), while the 13.5 KB trajectory-inversion + fading-residue reference reaches **F1 = 0.8652, AUC = 0.8992** in `<0.1s` on CPU. Optional `--challenge` pits local/CLI/API models against it in parallel. |

---

## Consent-First Hardware & Model Discovery (`--challenge` / `[M]`)

`showroom` **never** silently inspects your hardware, local models, CLIs, or API environment variables:

1. In interactive mode (`[M]` or `./showroom --challenge`), it asks your permission first (`[y/N]`). Say **No** to skip probing completely and run straight on deterministic CPU.
2. If you opt in, it reports CPU cores, RAM, GPU, running Ollama models, installed subscription CLIs (`claude`, `codex`, `gemini`, `copilot`, `opencode`), and API key *presence* (keys are never printed or saved).
3. You can then run **CPU only**, or run **one or many local/CLI/API models in parallel** (`--workers N`) against `absence-ledger`, with every generated `predictor.py` graded by the exact same deterministic F1 scorer on a unified leaderboard.

---

## Transparent Public Logs (`logs/`)

Every run I publish is committed verbatim under [`logs/`](logs/) so anyone can audit exact commands, exact GitHub commit SHAs, full stdout/stderr, skips, durations, and exit codes—even without running anything locally:

- [`logs/manifest.json`](logs/manifest.json) — UTC capture timestamp, platform/runtime versions, pinned commit SHA per repo, step exit codes, durations, and SHA-256 digests.
- [`logs/SHA256SUMS`](logs/SHA256SUMS) — standard checksum file verifiable with either:
  ```bash
  sha256sum -c logs/SHA256SUMS
  # or
  ./showroom --verify-logs
  ```
- [`logs/verdict-bench/run.log`](logs/verdict-bench/run.log)
- [`logs/hexbreaker/run.log`](logs/hexbreaker/run.log)
- [`logs/robotruth/run.log`](logs/robotruth/run.log)
- [`logs/sentinel/run.log`](logs/sentinel/run.log)
- [`logs/starreckon/run.log`](logs/starreckon/run.log)
- [`logs/absence-ledger/run.log`](logs/absence-ledger/run.log)

> **Privacy & Honesty Guarantees:**
> - Logs are captured from **fresh clones of the public GitHub repos**—never private branches or unpublished local edits.
> - `starreckon` runs exclusively on its built-in invariant test suites and a fixed synthetic fixture; no personal AI session logs are read or included.
> - Nothing is cherry-picked: skipped tests and host confinement notes appear verbatim in the public logs.

---

## Requirements

- **Offline log viewing & SHA-256 verification:** Python 3.10+ only (zero dependencies).
- **Live execution:**
  - `git`
  - Python 3.11+ (automatically creates an isolated `.showroom_venv` for tools needing Python packages; `verdict-bench` uses Python stdlib only)
  - Node.js 18+ (for `starreckon`; zero `npm install` needed)
  - Optional: `tmux` (for `--split` two-terminal mode), Ollama / subscription CLIs / API keys (only if you choose `--challenge` model showdown)

---

## License

See [LICENSE](LICENSE) (PolyForm Noncommercial 1.0.0).
