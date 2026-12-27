"""Compare the candidate input in scored and prompt-only runs across all modes."""
from case_data import SCORING_POLICY, require
from suite import MODES, build_samples


def main():
    for mode in MODES:
        scored = build_samples(mode)
        unscored = build_samples(mode, prompts_only=True)
        require(len(scored) == len(unscored) == 18, "Expected 18 questions.")
        for a, b in zip(scored, unscored, strict=True):
            require((a["id"], a["input"]) == (b["id"], b["input"]), "Prompt mismatch.")
            require(a["target"] != "{}" and b["target"] == "{}", "Wrong grading scope.")
            require(a["metadata"]["references"] == b["metadata"]["references"], "Snapshot mismatch.")
        print(mode, len(scored), "prompts matched", SCORING_POLICY)


if __name__ == "__main__":
    main()
