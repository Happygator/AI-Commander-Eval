"""Show candidate-visible text and tool definitions, or export the bare prompts."""
from argparse import ArgumentParser
from pathlib import Path
import json
from zipfile import ZipFile, ZIP_DEFLATED

from question_bank import IDS
from suite import build_samples, MODES, DEFAULT_MODE


def export(folder):
    rows = build_samples("closed_book", prompts_only=True)
    with ZipFile(folder, "x", compression=ZIP_DEFLATED) as out:
        for row in rows:
            out.writestr(row["id"] + ".txt", row["input"] + "\n")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("qid", nargs="?", default="Q00", choices=IDS)
    parser.add_argument("--mode", choices=MODES, default=DEFAULT_MODE)
    parser.add_argument("--export", type=Path, help="Create a new ZIP of all 18 plain prompts.")
    args = parser.parse_args()
    if args.export:
        export(args.export)
    else:
        sample = next(s for s in build_samples(args.mode, prompts_only=True) if s["id"] == args.qid)
        print(sample["input"])
        if args.mode == DEFAULT_MODE:
            from commander import research_tools
            from inspect_ai.tool import ToolDef
            tools = [ToolDef(tool) for tool in research_tools(args.qid)]
            print("\nAvailable tools\n")
            print(json.dumps([{"name": t.name, "description": t.description,
                               "parameters": t.parameters.model_dump(exclude_none=True)} for t in tools],
                             indent=2, ensure_ascii=False))
