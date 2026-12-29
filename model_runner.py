"""Consent-first hardware/model discovery and parallel challenge runner for showroom.

Zero external dependencies (Python 3 stdlib only). Never probes hardware, local
models, CLIs, or API environment variables without explicit user consent.
"""

from __future__ import annotations

import concurrent.futures
import getpass
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

API_ENV_PROVIDERS: List[Tuple[str, str, str]] = [
    ("anthropic", "ANTHROPIC_API_KEY", "claude-sonnet-4-5"),
    ("openai", "OPENAI_API_KEY", "gpt-4.1-mini"),
    ("gemini", "GEMINI_API_KEY", "gemini-2.5-flash"),
    ("openrouter", "OPENROUTER_API_KEY", "anthropic/claude-sonnet-4.5"),
]

CLI_CANDIDATES: List[Tuple[str, str, str]] = [
    ("claude", "claude", "Claude Code CLI (subscription)"),
    ("codex", "codex", "OpenAI Codex CLI (subscription)"),
    ("gemini", "gemini", "Gemini CLI (subscription)"),
    ("copilot", "copilot", "GitHub Copilot CLI (subscription)"),
    ("opencode", "opencode", "OpenCode CLI"),
]


def _detect_ram_gb() -> Optional[float]:
    try:
        if platform.system() == "Linux" and Path("/proc/meminfo").is_file():
            for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
                if line.startswith("MemTotal:"):
                    kb = int(line.split()[1])
                    return round(kb / (1024 * 1024), 1)
        if platform.system() == "Darwin":
            out = subprocess.check_output(["sysctl", "-n", "hw.memsize"], text=True, timeout=2).strip()
            return round(int(out) / (1024 ** 3), 1)
    except Exception:
        pass
    return None


def _detect_gpu() -> str:
    if shutil.which("nvidia-smi"):
        try:
            out = subprocess.check_output(
                ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
                text=True,
                stderr=subprocess.DEVNULL,
                timeout=2,
            ).strip()
            if out:
                lines = [ln.strip() for ln in out.splitlines() if ln.strip()]
                return "; ".join(lines)
        except Exception:
            pass
    if platform.system() == "Darwin" and platform.machine() == "arm64":
        return "Apple Silicon (Metal)"
    return "CPU only (no NVIDIA/Metal GPU detected)"


def _detect_ollama_models(base_url: str = "http://127.0.0.1:11434") -> Tuple[bool, List[Dict[str, Any]]]:
    try:
        req = urllib.request.Request(f"{base_url.rstrip('/')}/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            payload = json.loads(resp.read().decode("utf-8", errors="replace"))
        models = []
        for m in payload.get("models", []):
            name = m.get("name") or m.get("model")
            if not name:
                continue
            size_bytes = m.get("size") or 0
            models.append(
                {
                    "name": str(name),
                    "size_gb": round(size_bytes / (1024 ** 3), 2) if size_bytes else None,
                }
            )
        return True, models
    except Exception:
        return False, []


def _detect_clis() -> List[Dict[str, str]]:
    found: List[Dict[str, str]] = []
    for key, binary, desc in CLI_CANDIDATES:
        path = shutil.which(binary)
        if path:
            found.append({"id": key, "binary": binary, "description": desc})
    # Also detect `gh copilot` if standalone `copilot` is not installed
    if not any(c["id"] == "copilot" for c in found) and shutil.which("gh"):
        try:
            res = subprocess.run(
                ["gh", "extension", "list"],
                capture_output=True,
                text=True,
                timeout=2,
                check=False,
            )
            if "copilot" in (res.stdout or "").lower():
                found.append(
                    {"id": "gh-copilot", "binary": "gh copilot", "description": "GitHub Copilot via gh CLI"}
                )
        except Exception:
            pass
    return found


def probe_environment(ollama_url: str = "http://127.0.0.1:11434") -> Dict[str, Any]:
    """Inspect local hardware, Ollama models, subscription CLIs, and API env var presence.

    API keys are NEVER read or returned—only boolean presence of environment variable names.
    """
    ollama_running, ollama_models = _detect_ollama_models(ollama_url)
    api_configured = [
        {"provider": prov, "env_var": env_var, "default_model": default_model}
        for prov, env_var, default_model in API_ENV_PROVIDERS
        if bool(os.environ.get(env_var))
    ]
    return {
        "hardware": {
            "os": platform.system(),
            "arch": platform.machine(),
            "cpu_cores": os.cpu_count() or 1,
            "ram_gb": _detect_ram_gb(),
            "gpu": _detect_gpu(),
        },
        "local": {
            "ollama_installed": bool(shutil.which("ollama")),
            "ollama_running": ollama_running,
            "ollama_models": ollama_models,
            "llama_cli_installed": bool(shutil.which("llama-cli") or shutil.which("llama-server")),
        },
        "subscription_clis": _detect_clis(),
        "api_providers_configured": api_configured,
    }


def request_probe_consent() -> bool:
    """Explicit opt-in prompt before inspecting host hardware or installed models."""
    print()
    print("  Privacy check (opt-in):")
    print("  May showroom inspect your local hardware (CPU/RAM/GPU) and scan for")
    print("  installed local models (Ollama, llama.cpp), subscription CLIs (Claude,")
    print("  Codex, Gemini, Copilot, OpenCode), and API provider env vars (presence")
    print("  only—keys are never printed or transmitted unless you select one)?")
    try:
        ans = input("  Allow local hardware & model check? [y/N]: ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return False
    return ans in ("y", "yes")


def format_capability_card(info: Dict[str, Any]) -> str:
    hw = info["hardware"]
    loc = info["local"]
    clis = info["subscription_clis"]
    apis = info["api_providers_configured"]

    ram_s = f"{hw['ram_gb']} GB RAM" if hw.get("ram_gb") else "RAM unknown"
    lines = [
        "=== Detected Hardware & Model Options ===",
        f"  Hardware:  {hw['os']} {hw['arch']} | {hw['cpu_cores']} CPU cores | {ram_s}",
        f"  GPU:       {hw['gpu']}",
        "",
        "  Deterministic CPU mode:  ALWAYS AVAILABLE (zero LLM, zero API keys)",
    ]

    if loc["ollama_running"] and loc["ollama_models"]:
        names = ", ".join(
            f"{m['name']} ({m['size_gb']}GB)" if m.get("size_gb") else m["name"]
            for m in loc["ollama_models"][:8]
        )
        more = f" (+{len(loc['ollama_models']) - 8} more)" if len(loc["ollama_models"]) > 8 else ""
        lines.append(f"  Local Ollama models:     {names}{more}")
    elif loc["ollama_installed"]:
        lines.append("  Local Ollama:            installed (daemon not running or no models pulled)")
    else:
        lines.append("  Local Ollama:            not installed")

    if clis:
        cli_list = ", ".join(f"{c['id']} ({c['binary']})" for c in clis)
        lines.append(f"  Subscription CLIs:       {cli_list}")
    else:
        lines.append("  Subscription CLIs:       none detected on PATH")

    if apis:
        api_list = ", ".join(f"{a['provider']} (${a['env_var']})" for a in apis)
        lines.append(f"  Configured API keys:     {api_list}")
    else:
        lines.append("  Configured API keys:     none set in env (you can still hook up any API key on demand)")

    return "\n".join(lines)


# --- Absence Ledger model challenge helpers ----------------------------------
@dataclass
class ChallengeTarget:
    kind: str  # "ollama" | "cli" | "api"
    provider: str  # e.g. "ollama", "claude", "codex", "gemini", "copilot", "anthropic", "openai", "openrouter"
    model: str  # model name or "" for CLI default
    api_key: Optional[str] = None
    base_url: Optional[str] = None

    @property
    def label(self) -> str:
        if self.kind == "cli":
            return f"cli:{self.provider}" + (f" ({self.model})" if self.model else "")
        return f"{self.provider}:{self.model}"


def parse_model_spec(raw: str) -> ChallengeTarget:
    """Parse specs like `ollama:qwen2.5-coder:7b`, `cli:claude`, `api:openai:gpt-4.1-mini`."""
    tok = raw.strip()
    if tok.startswith("ollama:"):
        model = tok[len("ollama:"):].strip()
        if not model:
            raise ValueError("Expected ollama:<model_name>")
        return ChallengeTarget(kind="ollama", provider="ollama", model=model)
    if tok.startswith("cli:"):
        rest = tok[len("cli:"):].strip()
        if ":" in rest:
            prov, model = rest.split(":", 1)
        else:
            prov, model = rest, ""
        return ChallengeTarget(kind="cli", provider=prov.strip().lower(), model=model.strip())
    if tok.startswith("api:"):
        parts = tok.split(":", 2)
        if len(parts) < 3 or not parts[2].strip():
            raise ValueError("Expected api:<provider>:<model> (e.g. api:openai:gpt-4.1-mini)")
        return ChallengeTarget(kind="api", provider=parts[1].strip().lower(), model=parts[2].strip())
    raise ValueError(
        f"Unrecognized model spec {raw!r}. Use ollama:<model>, cli:<claude|codex|gemini|copilot|opencode>, "
        "or api:<anthropic|openai|gemini|openrouter>:<model>."
    )


def build_absence_challenge_prompt(repo_path: Path) -> str:
    inst_path = repo_path / "instruction.md"
    instruction = inst_path.read_text(encoding="utf-8")[:6000] if inst_path.is_file() else ""
    data_dir = (repo_path / "data").resolve()
    return (
        "You are competing in the Absence Ledger deterministic benchmark.\n"
        "Write a complete, standalone Python module `predictor.py` inside a single ```python ... ``` code block.\n\n"
        "STRICT CONTRACT:\n"
        "1. Define `load_predictor()` returning an object with `predict(frame)`.\n"
        "2. `frame` is a pandas DataFrame with columns `m0_0`..`m15_47` (768 float mask columns), `claim` (float), `pos` (int).\n"
        "3. `predict(frame)` must return `{'genuine': array_of_0_or_1}` (length == len(frame), values 0 or 1).\n"
        "4. You may load training data from:\n"
        f"   - {data_dir / 'train.npz'} (keys: mask (9000,16,48), claim (9000,), pos (9000,), y (9000,))\n"
        f"   - {data_dir / 'val.npz'}   (keys: mask (700,16,48), claim (700,), pos (700,), y (700,))\n"
        "5. Do NOT import anything from `data_generation`, `solution`, or `scorer`.\n"
        "6. Training + inference combined must finish on CPU in under 45 seconds.\n"
        "7. Output ONLY the ```python ... ``` block containing `predictor.py`.\n\n"
        "PROBLEM DESCRIPTION:\n"
        f"{instruction}\n"
    )


def extract_python_code(text: str) -> str:
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
    if blocks:
        # Pick the block defining load_predictor if present, else the longest block
        for b in blocks:
            if "def load_predictor" in b:
                return b.strip() + "\n"
        return max(blocks, key=len).strip() + "\n"
    if "def load_predictor" in text:
        return text.strip() + "\n"
    raise ValueError("Model response did not contain a Python code block defining load_predictor()")


def _http_json(url: str, payload: Dict[str, Any], headers: Dict[str, str], timeout: int = 120) -> Dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", **headers}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:400]
        raise RuntimeError(f"HTTP {exc.code} from {url}: {body}") from exc


def invoke_target(target: ChallengeTarget, prompt: str, timeout: int = 120) -> str:
    """Invoke one local Ollama model, subscription CLI, or API provider."""
    if target.kind == "ollama":
        base = (target.base_url or os.environ.get("OLLAMA_HOST") or "http://127.0.0.1:11434").rstrip("/")
        resp = _http_json(
            f"{base}/api/chat",
            {
                "model": target.model,
                "stream": False,
                "options": {"temperature": 0.0},
                "messages": [{"role": "user", "content": prompt}],
            },
            headers={},
            timeout=timeout,
        )
        return str((resp.get("message") or {}).get("content") or "")

    if target.kind == "cli":
        prov = target.provider
        if prov == "claude":
            cmd = ["claude", "-p", prompt]
            if target.model:
                cmd.extend(["--model", target.model])
        elif prov == "codex":
            cmd = ["codex", "exec", prompt]
            if target.model:
                cmd.extend(["-m", target.model])
        elif prov == "gemini":
            cmd = ["gemini", "-p", prompt]
            if target.model:
                cmd.extend(["-m", target.model])
        elif prov in ("copilot", "gh-copilot"):
            if shutil.which("copilot"):
                cmd = ["copilot", "-p", prompt]
            else:
                cmd = ["gh", "copilot", "suggest", "-t", "shell", prompt]
        elif prov == "opencode":
            cmd = ["opencode", "run", prompt]
            if target.model:
                cmd.extend(["-m", target.model])
        else:
            raise ValueError(f"Unsupported CLI provider: {prov}")

        res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, check=False)
        if res.returncode != 0:
            err = (res.stderr or res.stdout or "").strip()[:300]
            raise RuntimeError(f"{prov} exited {res.returncode}: {err}")
        return res.stdout

    if target.kind == "api":
        prov = target.provider
        env_map = {p: env for p, env, _ in API_ENV_PROVIDERS}
        key = target.api_key or (os.environ.get(env_map[prov]) if prov in env_map else None)
        if not key and prov != "openai-compat":
            raise RuntimeError(f"Missing API key for {prov} (set {env_map.get(prov, 'API_KEY')})")

        if prov == "anthropic":
            resp = _http_json(
                "https://api.anthropic.com/v1/messages",
                {
                    "model": target.model,
                    "max_tokens": 4096,
                    "temperature": 0.0,
                    "messages": [{"role": "user", "content": prompt}],
                },
                headers={"x-api-key": str(key), "anthropic-version": "2023-06-01"},
                timeout=timeout,
            )
            parts = [b.get("text", "") for b in resp.get("content", []) if b.get("type") == "text"]
            return "\n".join(parts)

        if prov in ("openai", "openrouter", "openai-compat"):
            default_urls = {
                "openai": "https://api.openai.com/v1/chat/completions",
                "openrouter": "https://openrouter.ai/api/v1/chat/completions",
                "openai-compat": os.environ.get("OPENAI_BASE_URL", "http://127.0.0.1:8000/v1").rstrip("/")
                + "/chat/completions",
            }
            url = target.base_url or default_urls[prov]
            hdrs = {"Authorization": f"Bearer {key}"} if key else {}
            resp = _http_json(
                url,
                {
                    "model": target.model,
                    "temperature": 0.0,
                    "messages": [{"role": "user", "content": prompt}],
                },
                headers=hdrs,
                timeout=timeout,
            )
            return str(resp["choices"][0]["message"]["content"])

        if prov == "gemini":
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{target.model}:generateContent?key={key}"
            )
            resp = _http_json(
                url,
                {
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": 0.0},
                },
                headers={},
                timeout=timeout,
            )
            parts = resp["candidates"][0]["content"]["parts"]
            return "\n".join(p.get("text", "") for p in parts)

        raise ValueError(f"Unsupported API provider: {prov}")

    raise ValueError(f"Unknown target kind: {target.kind}")


def evaluate_single_target(
    target: ChallengeTarget,
    repo_path: Path,
    python_bin: str,
    prompt: str,
    llm_timeout: int = 120,
    eval_timeout: int = 90,
) -> Dict[str, Any]:
    """Ask one model to produce predictor.py and grade it deterministically with demo.py."""
    t0 = time.monotonic()
    try:
        raw_reply = invoke_target(target, prompt, timeout=llm_timeout)
        code = extract_python_code(raw_reply)
        # Guard against cheating imports before executing
        if re.search(r"\b(data_generation|generate\.py|test_labels|scorer)\b", code):
            raise RuntimeError("Rejected: generated predictor references forbidden generator/scorer paths")
        with tempfile.TemporaryDirectory(prefix="showroom_challenge_") as td:
            pred_file = Path(td) / "predictor.py"
            pred_file.write_text(code, encoding="utf-8")
            proc = subprocess.run(
                [
                    python_bin,
                    str(repo_path / "demo.py"),
                    "--eval-predictor",
                    str(pred_file),
                    "--name",
                    target.label,
                    "--json",
                ],
                cwd=str(repo_path),
                capture_output=True,
                text=True,
                timeout=eval_timeout,
                check=False,
            )
            if proc.returncode != 0:
                err = (proc.stderr or proc.stdout or "").strip().splitlines()
                tail = err[-1] if err else f"exit {proc.returncode}"
                raise RuntimeError(f"Grading failed: {tail}")
            graded = json.loads(proc.stdout)
            graded["status"] = "GRADED"
            graded["total_s"] = round(time.monotonic() - t0, 2)
            return graded
    except Exception as exc:
        return {
            "name": target.label,
            "status": "ERROR",
            "error": str(exc)[:180],
            "f1": None,
            "margin_vs_floor": None,
            "calibrated_reward": None,
            "elapsed_s": None,
            "total_s": round(time.monotonic() - t0, 2),
        }


def run_parallel_absence_challenge(
    repo_path: Path,
    python_bin: str,
    targets: Sequence[ChallengeTarget],
    max_workers: int = 4,
    on_progress: Optional[Callable[[str], None]] = None,
) -> Dict[str, Any]:
    """Run CPU benchmark + selected model targets in parallel and return unified leaderboard."""
    prompt = build_absence_challenge_prompt(repo_path)

    def _run_cpu() -> Dict[str, Any]:
        if on_progress:
            on_progress("Running deterministic CPU baselines + reference model...")
        out = subprocess.check_output(
            [python_bin, str(repo_path / "demo.py"), "--json"],
            cwd=str(repo_path),
            text=True,
            timeout=60,
        )
        return json.loads(out)

    workers = max(1, min(max_workers, len(targets) + 1))
    model_results: List[Dict[str, Any]] = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        cpu_future = pool.submit(_run_cpu)
        target_futures = {}
        for tgt in targets:
            if on_progress:
                on_progress(f"Launched in parallel: {tgt.label}")
            target_futures[pool.submit(evaluate_single_target, tgt, repo_path, python_bin, prompt)] = tgt

        cpu_report = cpu_future.result()
        for fut in concurrent.futures.as_completed(target_futures):
            res = fut.result()
            model_results.append(res)
            if on_progress:
                if res.get("status") == "GRADED":
                    on_progress(f"Finished {res['name']}: F1={res['f1']:.4f} (reward={res['calibrated_reward']:.4f})")
                else:
                    on_progress(f"Finished {res['name']}: ERROR — {res.get('error')}")

    combined = []
    for r in cpu_report["results"]:
        entry = dict(r)
        entry["status"] = "CPU"
        combined.append(entry)
    combined.extend(model_results)

    combined.sort(key=lambda r: (r["f1"] is not None, r["f1"] or -1.0), reverse=True)
    return {
        "challenge_rows": cpu_report["challenge_rows"],
        "analytical_floor_f1": cpu_report["analytical_floor_f1"],
        "leaderboard": combined,
    }


def format_challenge_leaderboard(result: Dict[str, Any]) -> str:
    lines = [
        "=== Absence Ledger — Unified Deterministic Leaderboard ===",
        f"Rows: {result['challenge_rows']} | Analytical floor: F1 = {result['analytical_floor_f1']:.4f}",
        "",
        f"{'Contestant':<36} {'Mode':<8} {'F1':>8} {'vs Floor':>10} {'Reward':>8} {'Note'}",
        "-" * 92,
    ]
    for r in result["leaderboard"]:
        if r.get("f1") is not None:
            note = f"AUC={r['auc']:.4f}" if r.get("auc") is not None else f"{r.get('elapsed_s', 0):.2f}s"
            lines.append(
                f"{r['name']:<36} {r['status']:<8} {r['f1']:>8.4f} "
                f"{r['margin_vs_floor']:>+10.4f} {r['calibrated_reward']:>8.4f}  {note}"
            )
        else:
            lines.append(
                f"{r['name']:<36} {r['status']:<8} {'-':>8} {'-':>10} {'-':>8}  {r.get('error', '')}"
            )
    return "\n".join(lines)


def interactive_model_setup(
    repo_path: Path,
    python_bin: str,
) -> Optional[Dict[str, Any]]:
    """Interactive consent-first hardware/model discovery + CPU or parallel model showdown."""
    if not request_probe_consent():
        print("\n  Skipped hardware/model scan — running deterministic CPU benchmark only.\n")
        return run_parallel_absence_challenge(repo_path, python_bin, targets=[])

    info = probe_environment()
    print()
    print(format_capability_card(info))
    print()
    print("  How would you like to run Absence Ledger?")
    print("    [1] Deterministic CPU only (baselines vs reference — <1s, zero LLM)")
    print("    [2] Pit local Ollama model(s) against it (can run multiple in parallel)")
    print("    [3] Hook up subscription CLI(s) (Claude Code, Codex, Gemini, Copilot, OpenCode)")
    print("    [4] Hook up API model(s) (Anthropic, OpenAI, Gemini, OpenRouter, or custom endpoint)")
    print("    [5] Custom parallel mix (combine any of the above, e.g. ollama:qwen3:8b cli:claude)")
    print("    [B] Back")
    try:
        choice = input("\n  Select mode [1/2/3/4/5/B]: ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        print()
        return None

    if choice in ("b", "q", ""):
        return None
    if choice == "1":
        return run_parallel_absence_challenge(repo_path, python_bin, targets=[], on_progress=print)

    targets: List[ChallengeTarget] = []
    if choice == "2":
        models = info["local"]["ollama_models"]
        if not models:
            print("  No running Ollama models found. Start Ollama (`ollama serve`) or enter a model name.")
            raw = input("  Ollama model name(s) separated by spaces (or Enter to cancel): ").strip()
            for name in raw.split():
                targets.append(ChallengeTarget(kind="ollama", provider="ollama", model=name))
        else:
            for idx, m in enumerate(models, start=1):
                sz = f" ({m['size_gb']}GB)" if m.get("size_gb") else ""
                print(f"    {idx}. {m['name']}{sz}")
            raw = input("  Pick numbers or names separated by spaces (runs in parallel): ").strip()
            for tok in raw.split():
                if tok.isdigit() and 1 <= int(tok) <= len(models):
                    targets.append(ChallengeTarget(kind="ollama", provider="ollama", model=models[int(tok) - 1]["name"]))
                else:
                    targets.append(ChallengeTarget(kind="ollama", provider="ollama", model=tok))

    elif choice == "3":
        clis = info["subscription_clis"]
        if clis:
            for idx, c in enumerate(clis, start=1):
                print(f"    {idx}. {c['id']} — {c['description']}")
        else:
            print("  Supported CLIs: claude, codex, gemini, copilot, opencode")
        raw = input("  Pick CLI numbers or names separated by spaces (runs in parallel): ").strip()
        for tok in raw.split():
            if tok.isdigit() and 1 <= int(tok) <= len(clis):
                targets.append(ChallengeTarget(kind="cli", provider=clis[int(tok) - 1]["id"], model=""))
            else:
                targets.append(ChallengeTarget(kind="cli", provider=tok.lower(), model=""))

    elif choice == "4":
        print("  Supported API providers: anthropic, openai, gemini, openrouter, openai-compat")
        prov = input("  Provider [anthropic/openai/gemini/openrouter/openai-compat]: ").strip().lower()
        if not prov:
            return None
        default_m = next((m for p, _, m in API_ENV_PROVIDERS if p == prov), "")
        model = input(f"  Model name [{default_m}]: ").strip() or default_m
        env_var = next((e for p, e, _ in API_ENV_PROVIDERS if p == prov), None)
        api_key = os.environ.get(env_var) if env_var else None
        base_url = None
        if prov == "openai-compat":
            base_url = input("  Base URL [http://127.0.0.1:8000/v1]: ").strip() or "http://127.0.0.1:8000/v1"
            base_url = base_url.rstrip("/") + "/chat/completions"
        if not api_key and prov != "openai-compat":
            api_key = getpass.getpass(f"  Enter {env_var} (hidden, used in-memory only, never saved): ").strip()
        targets.append(ChallengeTarget(kind="api", provider=prov, model=model, api_key=api_key, base_url=base_url))

    elif choice == "5":
        print("  Format: ollama:<model> | cli:<claude|codex|gemini|copilot|opencode> | api:<provider>:<model>")
        raw = input("  Enter one or more specs separated by spaces: ").strip()
        for tok in raw.split():
            targets.append(parse_model_spec(tok))
    else:
        print(f"  Unknown option {choice!r}.")
        return None

    if not targets:
        print("  No models selected — running deterministic CPU benchmark only.")
    else:
        print(f"\n  Running CPU benchmark + {len(targets)} model(s) in parallel...\n")

    return run_parallel_absence_challenge(repo_path, python_bin, targets=targets, on_progress=print)
