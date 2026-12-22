import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from aegis.evaluation.benchmark import records_as_dicts
from aegis.evaluation.datasets import EVALUATION_TASKS
from aegis.evaluation.metrics import summarize
from aegis.evaluation.runner import run_local_benchmark


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Aegis 30-task benchmark.")
    parser.add_argument("--model", default="llama3:latest")
    parser.add_argument("--output", type=Path, default=Path("data/aegis-benchmark.json"))
    args = parser.parse_args()

    records = run_local_benchmark(args.model)
    report = {
        "dataset": "aegis-30-task-v1",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "model": args.model,
        "task_count": len(EVALUATION_TASKS),
        "metrics": summarize(records),
        "records": records_as_dicts(records),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"Saved {len(records)} run records to {args.output}")
    print(json.dumps(report["metrics"], indent=2))


if __name__ == "__main__":
    main()
