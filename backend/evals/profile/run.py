import argparse
import asyncio
import json
import os
from datetime import datetime
from pathlib import Path
from statistics import mean

from pydantic_ai.exceptions import UnexpectedModelBehavior

from adapter.inbound.agent.profile import create_profile_agent
from domain.profile import Profile
from evals.profile.metrics import FIELDS, consistency_score, evaluate

BASE_DIR = Path(__file__).parent
DATASET_DIR = BASE_DIR / "dataset"
OUTPUT_DIR = BASE_DIR / "outputs"
RESULT_DIR = BASE_DIR / "results"
RUNS = 3
ACCURACY_METRICS = (
    "experience",
    "educations",
    "languages",
    "other_skills",
    "highlight_text",
    "highlight_skills",
    "exact_text",
)


def average(values):
    valid = [v for v in values if v is not None]
    return mean(valid) if valid else None


def failed_run_scores(expected):
    scores = dict.fromkeys(ACCURACY_METRICS, 0.0)
    scores["hallucination_count"] = 0

    for field in FIELDS:
        scores[f"{field}_extracted"] = 0.0 if getattr(expected, field) else None

    return scores


async def generate_outputs():
    agent = create_profile_agent(os.environ["LLM_MODEL"])
    OUTPUT_DIR.mkdir(exist_ok=True)
    for path in sorted(DATASET_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        for run in range(1, RUNS + 1):
            output_path = OUTPUT_DIR / f"{path.stem}_run{run}.json"
            if output_path.exists():
                continue
            print(f"{path.stem} | Run {run}/{RUNS}")
            try:
                result = await agent.run(data["resume"])
            except UnexpectedModelBehavior as exc:
                print(f"FAILED: {exc} | Reason: {exc.__cause__}")
                output_path.write_text(
                    json.dumps({"error": str(exc)}, indent=2),
                    encoding="utf-8",
                )
                continue
            output_path.write_text(result.output.model_dump_json(indent=2), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--generate", action="store_true")
    if parser.parse_args().generate:
        asyncio.run(generate_outputs())

    results, all_scores, missing, failed = [], [], [], []
    paths = sorted(DATASET_DIR.glob("*.json"))
    for path in paths:
        data = json.loads(path.read_text(encoding="utf-8"))
        expected = Profile.model_validate(data["expected"])
        outputs, runs = [], []
        for run in range(1, RUNS + 1):
            output_path = OUTPUT_DIR / f"{path.stem}_run{run}.json"
            if not output_path.exists():
                missing.append(output_path.name)
                continue
            output = json.loads(output_path.read_text(encoding="utf-8"))
            if "error" in output:
                failed.append(output_path.name)
                scores = failed_run_scores(expected)
                all_scores.append(scores)
                runs.append({"run": run, "error": output["error"], "scores": scores})
                continue

            actual = Profile.model_validate(output)
            scores, diff = evaluate(data["resume"], expected, actual)
            outputs.append(actual)
            all_scores.append(scores)
            runs.append(
                {
                    "run": run,
                    "actual": actual.model_dump(mode="json"),
                    "scores": scores,
                    "diff": diff,
                }
            )
            print(f"{path.stem} | Run {run}\n{json.dumps(scores, indent=2)}")
        results.append(
            {
                "case": path.stem,
                "expected": expected.model_dump(mode="json"),
                "runs": runs,
                "consistency": (
                    consistency_score(outputs)
                    if len(outputs) == RUNS
                    else 0.0
                    if len(runs) == RUNS
                    else None
                ),
            }
        )
    if not all_scores:
        print("No agent outputs found.")
        return

    summary = {k: average(s[k] for s in all_scores) for k in all_scores[0]}
    summary["hallucination_count"] = sum(s["hallucination_count"] for s in all_scores)
    summary["consistency"] = average(r["consistency"] for r in results)
    summary["output_availability"] = (len(all_scores) - len(failed)) / (len(paths) * RUNS)
    summary["overall_score"] = average(summary[k] for k in ACCURACY_METRICS)
    summary["exact_text_evaluated_runs"] = sum(s["exact_text"] is not None for s in all_scores)
    for field in FIELDS:
        rate = summary[f"{field}_extracted"]
        summary[f"{field}_empty_rate"] = 1 - rate if rate is not None else None

    report = {
        "total_runs": len(all_scores),
        "successful_runs": len(all_scores) - len(failed),
        "failed_runs": failed,
        "missing_runs": missing,
        "summary": summary,
        "results": results,
    }
    RESULT_DIR.mkdir(exist_ok=True)
    result_path = RESULT_DIR / f"{datetime.now():%Y%m%d_%H%M%S}.json"
    result_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"\nSUMMARY\n{json.dumps(summary, indent=2)}")
    print(
        f"Evaluated runs: {len(all_scores)} | "
        f"Failed runs: {len(failed)} | Missing runs: {len(missing)}"
    )
    print(f"Saved: {result_path}")


if __name__ == "__main__":
    main()
