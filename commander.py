"""Inspect AI entry point. Each sample starts with a fresh model conversation."""
import json

from inspect_ai import Task, task
from inspect_ai.dataset import Sample
from inspect_ai.model import ChatMessageSystem, ChatMessageUser, GenerateConfig, ModelOutput, get_model
from inspect_ai.scorer import Metric, SampleScore, Score, Scorer, Target, metric, scorer
from inspect_ai.solver import Generate, Solver, TaskState, solver
from inspect_ai.tool import Tool, tool

# Inspect removes the task folder from sys.path after loading this file.
# Import everything the scorer needs here so grading can find it.
from card_audit import AUDIT, graded_response, reference_for
from rubric import POLICY, explain, judge_data, metrics, parse
from suite import DEFAULT_MODE, base_prompt, build_samples, summarize
from case_data import require
from question_bank import IDS


COMPARISON = {"trials": 3, "max_tokens": 64_000, "reasoning_effort": "max"}


def generation_options(settings, used=0):
    if not settings:
        return {}
    return dict(max_tokens=settings["max_tokens"] - used,
                reasoning_effort=settings["reasoning_effort"], cache=False)


def output_issue(output: ModelOutput, remaining: int) -> str | None:
    """A partial generation cannot be treated as a finished answer or verdict."""
    if output.stop_reason in ("max_tokens", "model_length"):
        return output.stop_reason
    if output.usage is None:
        return "missing_usage"
    if output.usage.output_tokens > remaining or (
        output.usage.output_tokens == remaining and output.message.tool_calls
    ):
        return "max_tokens"
    return None


@tool
def lookup_card(qid: str) -> Tool:
    from research import card_lookup

    async def execute(name: str) -> str:
        """Read Oracle text, faces and rulings for a listed card or proposed addition.

        Args:
            name: Card name as printed or the name of one of its faces.
        """
        return card_lookup(qid, name)

    return execute


@tool
def search_rules() -> Tool:
    from research import rules

    async def execute(query: str) -> str:
        """Search the local Magic Comprehensive Rules. Return up to five numbered rules.

        Args:
            query: Rules keywords, a phrase, or a rule number such as 101.1.
        """
        return rules().search(query)

    return execute


@tool
def search_strategy() -> Tool:
    from research import strategy

    async def execute(query: str) -> str:
        """Search general Magic strategy and deckbuilding notes in the local collection.

        Args:
            query: Concept or keywords such as mana base, card advantage, or sequencing.
        """
        return strategy().search(query)

    return execute


def research_tools(qid):
    return [lookup_card(qid), search_rules(), search_strategy()]


@solver
def research_answer(rounds: int) -> Solver:
    """Use zero rounds for controls. All turns share the candidate's output budget."""
    async def solve(state: TaskState, generate: Generate) -> TaskState:
        settings = state.metadata.get("comparison")
        used = 0
        if rounds:
            state.tools = research_tools(str(state.sample_id))
        for turn in range(rounds + 1):
            if rounds and turn == rounds:
                state.metadata["research_limit_reached"] = True
                state.tools = []
            options = generation_options(settings, used)
            state = await generate(state, tool_calls="single" if turn < rounds else "none", **options)
            if settings:
                issue = output_issue(state.output, options["max_tokens"])
                if state.output.usage is not None:
                    used += state.output.usage.output_tokens
                state.metadata["candidate_output_tokens"] = used if state.output.usage is not None else None
                if issue:
                    state.metadata["candidate_issue"] = issue
                    return state
            if state.completed or not state.output.message.tool_calls:
                return state
        return state
    return solve


@metric(scores="unreduced")
def family_rates() -> Metric:
    def calculate(scores: list[SampleScore]):
        return summarize((str(s.sample_id), s.score.value) for s in scores)
    return calculate


@scorer(metrics=[family_rates()])
def deck_rubric() -> Scorer:
    """Grade the final answer only. Model roles must explicitly name the judge."""
    async def score(state: TaskState, target: Target) -> Score:
        if issue := state.metadata.get("candidate_issue"):
            return Score.unscored(reason=f"candidate_{issue}", explanation="Check the candidate generation log.")
        answer = state.output.completion
        if not answer.strip() or state.output.message.tool_calls:
            return Score.unscored(reason="no_final_answer", explanation="Inspect the final model turn.")
        judge = get_model(role="grader", required=True)
        # Keep graders blind to mode and tool use. Build references after the answer.
        policy = POLICY
        question = judge_data(base_prompt(state.input_text), answer, target.text)
        if state.sample_id in IDS:
            reference = reference_for(state.sample_id, answer)
            question = json.dumps(dict(json.loads(question), card_reference=reference), ensure_ascii=False)
            policy = POLICY.replace("The two top-level keys are", "The two strategy keys are") + AUDIT
        settings = state.metadata.get("comparison")
        response = await judge.generate([
            ChatMessageSystem(content=policy),
            ChatMessageUser(content=question),
        ], config=GenerateConfig(**generation_options(settings)))
        audit = {}
        if settings:
            audit["grader"] = str(judge)
            audit["grader_output_tokens"] = response.usage.output_tokens if response.usage is not None else None
            if issue := output_issue(response, settings["max_tokens"]):
                return Score.unscored(reason=f"grader_{issue}", explanation="Check the judge generation log.",
                                      metadata={**audit, "raw_verdict": response.completion})
        try:
            if state.sample_id in IDS:
                result, evidence = graded_response(response.completion, answer, target.text, reference)
                audit["card_audit"] = evidence
            else:
                result = parse(response.completion, answer, target.text)
        except ValueError as exc:
            return Score.unscored(
                reason="grader_failed",
                explanation=f"Check the judge response. {exc}",
                metadata={**audit, "raw_verdict": response.completion},
            )
        return Score(value=metrics(result, answer), explanation=explain(result), metadata={**result, **audit})
    return score


@task
def review(case: str = "arthur.json", mode: str = DEFAULT_MODE, research_rounds: int = 24,
           prompts_only: bool = False, comparison: bool = False) -> Task:
    """Evaluate Arthur across all 18 questions, or one summary for a custom case.

    Args:
        prompts_only: Use only the Arthur prompts and omit the scorer and targets.
        case: Case JSON. Use arthur.json for the full suite.
        mode: restricted_research (default), card_text or closed_book.
        research_rounds: Maximum rounds of tool calls before reserving a final answer.
        comparison: Run three trials at maximum effort with separate 64,000-token output budgets.
    """
    require(research_rounds > 0, "Use a positive research budget.")
    rows = build_samples(mode, case, prompts_only=prompts_only)
    if mode == "closed_book" and not prompts_only and rows[0]["id"] in IDS:
        # The judge needs the snapshot even when the candidate gets no tools.
        # Fail before a live request if setup is incomplete.
        from research import cards
        cards()
    for row in rows:
        if mode == DEFAULT_MODE:
            row["metadata"]["research_rounds"] = research_rounds
        if comparison:
            row["metadata"]["comparison"] = COMPARISON.copy()
    return Task(dataset=[Sample(**row) for row in rows],
                epochs=COMPARISON["trials"] if comparison else None,
                config=GenerateConfig(**generation_options(COMPARISON if comparison else None)),
                solver=research_answer(research_rounds if mode == DEFAULT_MODE else 0),
                scorer=None if prompts_only else deck_rubric(),
                metadata={"mode": mode, "case_version": rows[0]["metadata"]["case_version"],
                          "prompts_only": prompts_only})
