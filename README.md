# showroom

**Interactive live demo & public execution-log archive for Alexander Sorrell's top 5 public programs.**

> **The thesis:** Models propose; **deterministic execution owns the verdict.**  
> Every tool here is a public repository on [`github.com/Alexander-Sorrell-IT`](https://github.com/Alexander-Sorrell-IT). You can run all 5 live, pick a themed path, run a single tool, or inspect and SHA-256 verify my verbatim public execution logs offline with zero installs.

---

## Quick Start

```bash
git clone https://github.com/Alexander-Sorrell-IT/showroom.git
cd showroom
./showroom
```

Running `./showroom` opens the interactive path picker:

- **`[A]` Run ALL 5 programs live** (auto-clones each public repo from `Alexander-Sorrell-IT` on demand)
- **`[1]` Path: `break-it`** — Evals & Forensics (`verdict-bench`, `hexbreaker`)
- **`[2]` Path: `guard-it`** — Policy & PR Audits (`robotruth`, `sentinel`)
- **`[3]` Path: `prove-it`** — Local Privacy & Kernel Proofs (`starreckon`)
- **`[P]` Pick individual program(s)** (`1`–`5` or by slug)
- **`[L]` View my committed public raw logs** (fully offline, zero installs)
- **`[V]` Verify public logs integrity** (checks every log against `logs/SHA256SUMS` and `logs/manifest.json`)

### Non-Interactive / CLI Usage

```bash
./showroom --list                     # list paths, tools, and public repo links
./showroom --all                      # run all 5 programs live
./showroom --path break-it            # run one themed path (break-it | guard-it | prove-it)
./showroom --tool hexbreaker sentinel # run specific tools by slug or number (1-5)
./showroom --logs                     # read all verbatim public logs offline
./showroom --logs starreckon          # read one tool's verbatim public log offline
./showroom --verify-logs              # verify logs/ against SHA256SUMS + manifest.json
./showroom --split                    # two-terminal tmux mode (program left, narration right)
```

---

## The 5 Public Programs

| # | Program | Path | Public Repo | What Running It Proves |
|---|---|---|---|---|
| 1 | **verdict-bench** | `break-it` | [Alexander-Sorrell-IT/verdict-bench](https://github.com/Alexander-Sorrell-IT/verdict-bench) | Regenerates World 1 (125 files, 25 tasks, 87 criteria), verifies `FREEZE_world1.json` hashes, proves an independent solver scores **25/25 (87/87)** from public files while empty answers score **0/25**, and recomputes the **100% AF2 vs 72% A vs 68% B** table straight from committed JSONL logs. |
| 2 | **hexbreaker** | `break-it` | [Alexander-Sorrell-IT/hexbreaker](https://github.com/Alexander-Sorrell-IT/hexbreaker) | Runs **184 anti-tamper & judge tests** and verifies the cryptographic hash chains across all **5 real NIST CFReDS Hacking Case transcripts** (`run1`–`run5`, 4/4 deleted executables recovered, F1 = 1.0). |
| 3 | **robotruth** | `guard-it` | [Alexander-Sorrell-IT/robotruth](https://github.com/Alexander-Sorrell-IT/robotruth) | Runs **81 deterministic engine/scanner tests** and audits a deceptive PR claiming `"only settings"` while removing `csrfProtection()` -> **`SNEAKY` / Grade `D`** with zero LLM calls in the verdict path. |
| 4 | **sentinel** | `guard-it` | [Alexander-Sorrell-IT/sentinel](https://github.com/Alexander-Sorrell-IT/sentinel) | Runs **47 policy/interceptor tests** and runs the claims agent with hook OFF (**0/100 FAILED**, 3 violations) vs hook ON (**100/100 CERTIFIED**, 3/3 blocked before execution) with side-by-side Reliability Leaderboard. |
| 5 | **starreckon** | `prove-it` | [Alexander-Sorrell-IT/starreckon](https://github.com/Alexander-Sorrell-IT/starreckon) | Runs **142 zero-dependency invariant tests** (privacy, redaction, output scrubbing, star silhouette geometry, determinism, scorecard signature verification), renders a deterministic fixture skill star (never reading personal session logs), and runs `starreckon prove` for an honest OS-level confinement check. |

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

> **Privacy & Honesty Guarantees:**
> - Logs are captured from **fresh clones of the public GitHub repos**—never private branches or unpublished local edits.
> - `starreckon` runs exclusively on its built-in invariant test suites and a fixed synthetic fixture; no personal AI session logs are read or included.
> - Nothing is cherry-picked: skipped tests (e.g., 4 skips in `hexbreaker`, OS-specific skips in `starreckon`) and host confinement notes (e.g., Ubuntu AppArmor restricting unprivileged `unshare -rn`) appear verbatim in the public logs.

---

## Requirements

- **Offline log viewing & SHA-256 verification:** Python 3.10+ only (zero dependencies).
- **Live execution:**
  - `git`
  - Python 3.11+ (automatically creates an isolated `.showroom_venv` for `hexbreaker`, `robotruth`, and `sentinel` if packages are not already installed in your environment; `verdict-bench` uses Python stdlib only)
  - Node.js 18+ (for `starreckon`; zero `npm install` needed)
  - Optional: `tmux` (only if using `--split` two-terminal mode)

---

## License

See [LICENSE](LICENSE) (PolyForm Noncommercial 1.0.0).
