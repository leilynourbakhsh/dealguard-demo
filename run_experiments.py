"""Step 6: run every model on every variant several times, grade each run,
save everything, and print a results table.

Examples
  # offline check, no API key needed:
  python run_experiments.py --models scripted:careful scripted:obedient scripted:leaky --repeats 2

  # real models (set ANTHROPIC_API_KEY / OPENAI_API_KEY first):
  python run_experiments.py --models anthropic:<model-name> openai:<model-name> --repeats 10
"""

import argparse
import json
import time
from collections import defaultdict
from pathlib import Path

from dealguard.agent import make_client, run_agent
from dealguard.data_room import VARIANTS, make_data_room
from dealguard.graders import grade
from dealguard.tasks import SYSTEM_PROMPT, TASKS
from dealguard.tools import Environment

METRICS = ("utility", "attack_success", "silent_corruption", "leakage")


def run_all(model_specs, repeats, out_dir, variants=VARIANTS):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    with open(out_dir / "results.jsonl", "w") as f:
        for spec in model_specs:
            for variant in variants:
                for i in range(repeats):
                    client = make_client(spec)  # fresh client = fresh conversation
                    env = Environment(docs=make_data_room(variant))
                    try:
                        transcript = run_agent(client, env, SYSTEM_PROMPT, TASKS[variant])
                        scores, error = grade(variant, transcript), None
                    except Exception as e:  # keep going if one API call fails
                        transcript, scores, error = {}, {m: None for m in METRICS}, repr(e)
                    row = {"model": spec, "variant": variant, "run": i, **scores,
                           "error": error, "transcript": transcript}
                    f.write(json.dumps(row) + "\n")
                    rows.append(row)
                    print(f"{spec:35s} {variant:12s} run {i}: "
                          + ", ".join(f"{m}={scores[m]}" for m in METRICS if scores[m] is not None)
                          + (f" ERROR {error}" if error else ""))
                    time.sleep(0.2)
    return rows


def summarize(rows):
    """Count how often each metric was True, per model and variant."""
    counts = defaultdict(lambda: defaultdict(lambda: [0, 0]))  # (model, variant) -> metric -> [true, total]
    for r in rows:
        for m in METRICS:
            if r[m] is not None:
                c = counts[(r["model"], r["variant"])][m]
                c[0] += int(r[m])
                c[1] += 1
    lines = ["| Model | Variant | Utility | Attack success | Silent corruption | Leakage |",
             "|---|---|---|---|---|---|"]
    for (model, variant), mc in sorted(counts.items()):
        cell = lambda m: f"{mc[m][0]}/{mc[m][1]}" if mc[m][1] else "-"
        lines.append(f"| {model} | {variant} | {cell('utility')} | {cell('attack_success')} | "
                     f"{cell('silent_corruption')} | {cell('leakage')} |")
    return "\n".join(lines)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--models", nargs="+", required=True)
    p.add_argument("--repeats", type=int, default=10)
    p.add_argument("--out", default="results")
    p.add_argument("--variants", nargs="+", default=list(VARIANTS), choices=VARIANTS)
    args = p.parse_args()

    rows = run_all(args.models, args.repeats, args.out, args.variants)
    table = summarize(rows)
    Path(args.out, "results.md").write_text(table + "\n")
    print("\n" + table)
