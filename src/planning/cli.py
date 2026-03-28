"""Service Planning Agent CLI."""
from __future__ import annotations
import asyncio
import sys
import os

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
sys.path.insert(0, PROJECT_ROOT)


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Service Planning Agent")
    parser.add_argument("input", help="기획 주제 또는 아이디어")
    parser.add_argument("--type", choices=["new_idea", "directive", "competitive_signal"],
                        default="new_idea", help="입력 유형")
    parser.add_argument("--output", default=None, help="출력 디렉토리")
    args = parser.parse_args()

    from src.planning.graph import run_planning

    output_dir = args.output or os.path.join(PROJECT_ROOT, "output", "planning")
    result = asyncio.run(run_planning(args.type, args.input, output_dir))

    brief = result.get("planning_brief")
    if brief:
        print(f"\n{'='*60}")
        print(f"Title: {brief.get('title', 'N/A')}")
        print(f"Confidence: {brief.get('confidence', 0):.0%}")
        print(f"Iterations: {brief.get('iteration_count', 0)}")
        print(f"Ask: {brief.get('executive_summary', {}).get('ask', 'N/A')}")
        print(f"{'='*60}")
    else:
        print("Planning brief generation failed.")
        if result.get("error"):
            print(f"Error: {result['error']}")


if __name__ == "__main__":
    main()
