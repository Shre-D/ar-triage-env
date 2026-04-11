"""
Multi-model benchmark runner for the AR Triage environment.

Runs each model against every task, collects terminal scores, and produces
charts and a markdown table you can drop straight into the README.

Usage:
  python benchmark.py
  python benchmark.py --models qwen2.5:72b llama3.3:70b mistral:7b
  python benchmark.py --no-guardrails --output-dir results/
  python benchmark.py --tasks easy_charging_fault hard_misleading_battery
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import requests
from openai import OpenAI

from inference import (
    HARD_DIFFICULTY_HINT,
    MAX_STEPS_PER_EPISODE,
    SYSTEM_PROMPT,
    SUCCESS_SCORE_THRESHOLD,
    build_user_prompt,
    choose_action_with_guardrails,
    env_reset,
    env_step,
    parse_action,
    validate_action,
    wait_for_env,
)
from server.tasks import TASK_ORDER, TASKS

OLLAMA_BASE_URL = "http://localhost:11434/v1"
ENV_BASE_URL = os.getenv("ENV_BASE_URL", "http://127.0.0.1:8000")
MAX_TOKENS = 400
TEMPERATURE = 0.0

DIFFICULTY_ORDER = ["easy", "medium", "hard", "very_hard"]
DIFFICULTY_LABELS = {"easy": "Easy", "medium": "Medium", "hard": "Hard", "very_hard": "Very Hard"}

DEFAULT_MODELS = [
    "qwen2.5:7b",
    "mistral:7b",
    "phi3.5:mini",
    "gemma2:9b",
]

DISPLAY_NAMES = {
    "qwen2.5:7b":    "Qwen2.5 7B",
    "mistral:7b":    "Mistral 7B",
    "phi3.5:mini":   "Phi3.5 Mini",
    "gemma2:9b":     "Gemma2 9B",
}


def display_name(model: str) -> str:
    return DISPLAY_NAMES.get(model, model)


def check_ollama_model(model: str) -> bool:
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=5)
        if r.status_code != 200:
            return False
        names = [m.get("name", "") for m in r.json().get("models", [])]
        return any(model in n or n in model for n in names)
    except Exception:
        return False


def run_episode(
    client: OpenAI,
    model: str,
    task_id: str,
    use_guardrails: bool,
) -> dict[str, Any]:
    reset_result = env_reset(task_id=task_id)
    observation = reset_result["observation"]
    difficulty = reset_result.get("info", {}).get("difficulty", "")

    system_content = SYSTEM_PROMPT
    if difficulty in ("hard", "very_hard"):
        system_content = SYSTEM_PROMPT + "\n\n" + HARD_DIFFICULTY_HINT

    messages: list[dict[str, str]] = [{"role": "system", "content": system_content}]
    rewards: list[float] = []
    steps_taken = 0
    done = False
    last_info: dict[str, Any] | None = None
    final_score = 0.0

    for step in range(1, MAX_STEPS_PER_EPISODE + 1):
        if done:
            break

        user_prompt = build_user_prompt(step, observation, last_info)
        request_messages = messages + [{"role": "user", "content": user_prompt}]

        try:
            completion = client.chat.completions.create(
                model=model,
                messages=request_messages,
                temperature=TEMPERATURE,
                max_tokens=MAX_TOKENS,
                stream=False,
            )
            text = (completion.choices[0].message.content or "").strip()
            messages.extend([
                {"role": "user", "content": user_prompt},
                {"role": "assistant", "content": text},
            ])
            if len(messages) > 11:
                messages[:] = [messages[0]] + messages[-10:]
            action = validate_action(parse_action(text))
        except Exception as exc:
            print(f"    model error at step {step}: {exc}", flush=True)
            action = {"tool": "run_diagnostic", "args": {"probe": "power_log"}}

        if use_guardrails:
            action = choose_action_with_guardrails(action, observation)

        result = env_step(action)
        observation = result["observation"]
        reward = float(result.get("reward") or 0.0)
        done = bool(result.get("done"))
        info: dict[str, Any] = result.get("info", {}) or {}

        rewards.append(reward)
        steps_taken = step
        last_info = info

        if done:
            final_score = float(info.get("terminal_score", 0.0))
            break

    if not done:
        final_score = max(0.0, sum(rewards) / MAX_STEPS_PER_EPISODE)

    return {
        "task_id": task_id,
        "difficulty": difficulty,
        "score": round(final_score, 4),
        "success": final_score >= SUCCESS_SCORE_THRESHOLD,
        "steps": steps_taken,
    }


def run_benchmark(
    models: list[str],
    task_ids: list[str],
    use_guardrails: bool,
    output_dir: Path,
) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)

    wait_for_env(max_wait=30.0)

    results: dict[str, list[dict[str, Any]]] = {}

    for model in models:
        print(f"\nModel: {display_name(model)}", flush=True)
        if not check_ollama_model(model):
            print(f"  not found in Ollama, skipping", flush=True)
            continue

        client = OpenAI(base_url=OLLAMA_BASE_URL, api_key="ollama")
        model_results = []

        for task_id in task_ids:
            difficulty = TASKS.get(task_id, {}).get("difficulty", "unknown")
            print(f"  [{difficulty:9s}] {task_id} ... ", end="", flush=True)
            t0 = time.time()
            ep = run_episode(client, model, task_id, use_guardrails)
            elapsed = time.time() - t0
            print(f"score={ep['score']:.3f}  steps={ep['steps']}  ({elapsed:.1f}s)", flush=True)
            model_results.append(ep)

        results[model] = model_results

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    mode = "assisted" if use_guardrails else "raw"
    results_path = output_dir / f"benchmark_{mode}_{timestamp}.json"
    with open(results_path, "w") as f:
        json.dump({"mode": mode, "timestamp": timestamp, "results": results}, f, indent=2)
    print(f"\nResults saved to {results_path}", flush=True)

    return results


def build_summary(results: dict[str, list[dict[str, Any]]]) -> dict[str, dict[str, list[float]]]:
    """Build model -> difficulty -> [scores] mapping."""
    summary: dict[str, dict[str, list[float]]] = {}
    for model, episodes in results.items():
        summary[model] = {d: [] for d in DIFFICULTY_ORDER}
        for ep in episodes:
            diff = ep.get("difficulty", "easy")
            if diff in summary[model]:
                summary[model][diff].append(ep["score"])
    return summary


def print_markdown_table(results: dict[str, list[dict[str, Any]]]) -> None:
    summary = build_summary(results)
    models = list(results.keys())

    header = "| Model | Easy | Medium | Hard | Very Hard | Mean |"
    sep    = "|-------|------|--------|------|-----------|------|"
    print("\n" + header)
    print(sep)

    for model in models:
        row_scores = []
        all_scores = []
        for diff in DIFFICULTY_ORDER:
            scores = summary[model][diff]
            if scores:
                mean = sum(scores) / len(scores)
                row_scores.append(f"{mean:.2f}")
                all_scores.extend(scores)
            else:
                row_scores.append("n/a")
        overall = f"{sum(all_scores)/len(all_scores):.2f}" if all_scores else "n/a"
        name = display_name(model)
        print(f"| {name} | {row_scores[0]} | {row_scores[1]} | {row_scores[2]} | {row_scores[3]} | {overall} |")

    print()


def plot_grouped_bar(
    results: dict[str, list[dict[str, Any]]],
    output_dir: Path,
    mode: str,
) -> None:
    try:
        import matplotlib.pyplot as plt
        import numpy as np
    except ImportError:
        print("matplotlib not installed, skipping charts")
        return

    summary = build_summary(results)
    models = list(results.keys())
    if not models:
        return

    n_models = len(models)
    n_diff = len(DIFFICULTY_ORDER)
    x = np.arange(n_diff)
    width = 0.8 / n_models

    fig, ax = plt.subplots(figsize=(10, 5))
    colors = plt.get_cmap("tab10").colors

    for i, model in enumerate(models):
        means = []
        for diff in DIFFICULTY_ORDER:
            scores = summary[model][diff]
            means.append(sum(scores) / len(scores) if scores else 0.0)
        offset = (i - n_models / 2 + 0.5) * width
        bars = ax.bar(x + offset, means, width * 0.9, label=display_name(model), color=colors[i % len(colors)])
        for bar, val in zip(bars, means):
            if val > 0:
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    bar.get_height() + 0.01,
                    f"{val:.2f}",
                    ha="center", va="bottom", fontsize=7,
                )

    ax.set_xlabel("Difficulty Tier")
    ax.set_ylabel("Mean Terminal Score")
    title_mode = "with guardrails" if mode == "assisted" else "raw model (no guardrails)"
    ax.set_title(f"AR Triage Environment: Model Comparison ({title_mode})")
    ax.set_xticks(x)
    ax.set_xticklabels([DIFFICULTY_LABELS[d] for d in DIFFICULTY_ORDER])
    ax.set_ylim(0, 1.1)
    ax.axhline(0.5, color="gray", linestyle="--", linewidth=0.8, alpha=0.5)
    ax.legend(loc="upper right", fontsize=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout()

    path = output_dir / f"benchmark_{mode}_grouped_bar.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Chart saved to {path}")


def plot_heatmap(
    results: dict[str, list[dict[str, Any]]],
    output_dir: Path,
    mode: str,
) -> None:
    try:
        import matplotlib.pyplot as plt
        import matplotlib.colors as mcolors
        import numpy as np
    except ImportError:
        return

    models = list(results.keys())
    if not models:
        return

    sorted_tasks = sorted(
        TASK_ORDER,
        key=lambda t: DIFFICULTY_ORDER.index(TASKS.get(t, {}).get("difficulty", "easy")),
    )

    score_matrix = []
    for model in models:
        ep_map = {ep["task_id"]: ep["score"] for ep in results[model]}
        row = [ep_map.get(t, float("nan")) for t in sorted_tasks]
        score_matrix.append(row)

    import numpy as np
    data = np.array(score_matrix, dtype=float)

    fig, ax = plt.subplots(figsize=(max(12, len(sorted_tasks) * 0.7), max(4, len(models) * 0.6 + 1.5)))
    cmap = plt.get_cmap("RdYlGn")
    cmap.set_bad("lightgrey")
    im = ax.imshow(data, cmap=cmap, vmin=0, vmax=1, aspect="auto")

    ax.set_xticks(range(len(sorted_tasks)))
    short_labels = [t.replace("_", " ").replace("easy ", "").replace("medium ", "").replace("hard ", "").replace("very hard ", "") for t in sorted_tasks]
    ax.set_xticklabels(short_labels, rotation=40, ha="right", fontsize=7)
    ax.set_yticks(range(len(models)))
    ax.set_yticklabels([display_name(m) for m in models], fontsize=8)

    for i in range(len(models)):
        for j in range(len(sorted_tasks)):
            val = data[i, j]
            if not np.isnan(val):
                ax.text(j, i, f"{val:.2f}", ha="center", va="center", fontsize=6,
                        color="black" if 0.3 < val < 0.8 else "white")

    diff_boundaries = []
    prev = None
    for j, t in enumerate(sorted_tasks):
        d = TASKS.get(t, {}).get("difficulty", "easy")
        if d != prev:
            diff_boundaries.append((j, DIFFICULTY_LABELS[d]))
            prev = d

    for j, _ in diff_boundaries[1:]:
        ax.axvline(j - 0.5, color="white", linewidth=1.5)

    for j, label in diff_boundaries:
        ax.text(j, -0.8, label, ha="left", va="bottom", fontsize=7, color="steelblue", fontweight="bold", transform=ax.transData)

    plt.colorbar(im, ax=ax, shrink=0.6, label="Terminal Score")
    title_mode = "with guardrails" if mode == "assisted" else "raw model"
    ax.set_title(f"Score per Task and Model ({title_mode})", pad=20)
    fig.tight_layout()

    path = output_dir / f"benchmark_{mode}_heatmap.png"
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"Chart saved to {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark multiple Ollama models against the AR Triage environment")
    parser.add_argument("--models", nargs="+", default=DEFAULT_MODELS, metavar="MODEL",
                        help="Ollama model names to benchmark")
    parser.add_argument("--tasks", nargs="+", default=None, metavar="TASK_ID",
                        help="Task IDs to run (default: all 17 tasks)")
    parser.add_argument("--no-guardrails", action="store_true",
                        help="Disable deterministic guardrails so model differences are visible")
    parser.add_argument("--output-dir", default="benchmark_results", metavar="DIR",
                        help="Directory for charts and JSON output (default: benchmark_results)")
    parser.add_argument("--env-url", default=ENV_BASE_URL, metavar="URL",
                        help="Environment server URL")
    args = parser.parse_args()

    import inference as _inf
    _inf.ENV_BASE_URL = args.env_url

    task_ids = args.tasks if args.tasks else list(TASK_ORDER)
    unknown = [t for t in task_ids if t not in TASKS]
    if unknown:
        print(f"Unknown task IDs: {unknown}", file=sys.stderr)
        sys.exit(1)

    use_guardrails = not args.no_guardrails
    mode = "assisted" if use_guardrails else "raw"
    output_dir = Path(args.output_dir)

    print(f"Benchmarking {len(args.models)} model(s) across {len(task_ids)} task(s)")
    print(f"Mode: {mode}")
    print(f"Environment: {args.env_url}")
    print()

    results = run_benchmark(args.models, task_ids, use_guardrails, output_dir)

    if not results:
        print("No results collected. Make sure Ollama is running and the requested models are installed.")
        sys.exit(1)

    print_markdown_table(results)
    plot_grouped_bar(results, output_dir, mode)
    plot_heatmap(results, output_dir, mode)

    print(f"\nDone. Charts and JSON saved to {output_dir}/")


if __name__ == "__main__":
    main()
