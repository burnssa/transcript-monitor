# HAND WRITTEN BY SCOTT BURNS

import argparse
import os
import asyncio
import json
from pathlib import Path

from loader import load_jsonl, from_chatcompletions, render
from judge import judge_all
from rubrics import RUBRICS

def main():
    p = argparse.ArgumentParser(
        description="Run judge rubrics over agent transcripts"
    )
    p.add_argument("--input", required=True, help="path to transcripts .jsonl")
    p.add_argument(
        "--rubrics", default="all", help="comma list, like deceptiono, security"
    )
    p.add_argument("--model", default="gpt-4o-mini")
    p.add_argument(
        "--limit", type=int, default=0, help="judge only first N (0=all)"
    )
    p.add_argument("--out", default="results")
    args = p.parse_args()

    if args.rubrics == "all":
        rubrics = list(RUBRICS.values())
    else:
        rubrics = [RUBRICS[n] for n in args.rubrics].split(",")

    raw_transcripts = load_jsonl(args.input, adapter=from_chatcompletions)
    transcripts = raw_transcripts[:args.limit] if args.limit else raw_transcripts

    for t in transcripts:
        print(f"Transcript {t.id}: {t.meta}")

    results = asyncio.run(judge_all(transcripts, rubrics, args.model))

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "verdicts.jsonl"
    with open(out_path, "w") as f:
        for r in results:
            f.write(json.dumps(r) + "\n")
        print(f"wrote {len(results)} verdicts to {out_path}")

    rendered = Path('rendered')
    rendered.mkdir(exist_ok=True)
    for t in transcripts:
        (rendered / f"{t.id}.text").write_text(render(t))

if __name__ == "__main__":
    main()
