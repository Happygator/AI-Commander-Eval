# Run or extend the Commander evaluation

Copy this task into your agent and fill in the brackets. Choose one scope so the agent knows how much work to run.

> Read GUIDE.md. Evaluate [provider/model] using [provider/judge] as the grader. Run [Q03 only / all 18 Arthur questions] in [restricted_research / closed_book / card_text]. My spending limit is [amount or offline only]. Check the setup first. Use a fresh log directory and keep the candidate isolated from the repository, answer key and prior sessions. If a credential or spending limit is missing, stop before paid calls and tell me what’s missing. Report model IDs, settings, completion counts, unscored questions, scores by question group, audit errors and the local report path. Never print credentials.

Jump to [running a model](#run-it-on-your-model), [adding a deck](#add-a-deck-and-answer-key), [editing Arthur](#edit-an-arthur-question-or-answer-key) or [adding a question](#add-a-new-question).

## Run it on your model

You need [uv](https://docs.astral.sh/uv/), Python 3.11 or newer, and API keys for the model you're testing (the candidate) and the model that grades it (the judge). Run everything from this repository's folder. You don't need to know Magic.

**1. See what the model sees.** This is free and needs no packages or API key.

~~~sh
python preview.py Q03 --mode closed_book
~~~

**2. Download the card and rules data.** You only need to do this once. The judge needs it in every mode.

~~~sh
uv run python prepare_references.py --rebuild-cards
~~~

**3. Set your API keys** as environment variables, such as `OPENAI_API_KEY` and `ANTHROPIC_API_KEY`. ChatGPT and Claude Max subscription logins won't work here.

**4. Try one question.** Replace `CANDIDATE` and `JUDGE` with model IDs. Pick a strong judge from a different provider if possible, and label any same-model grading. **This makes paid API calls for both models.**

~~~sh
uv run --extra openai --extra anthropic inspect eval commander.py --model openai/CANDIDATE --model-role grader=anthropic/JUDGE --sample-id Q03 --log-dir logs/arthur-q03
uv run python report.py logs/arthur-q03
~~~

**5. Run all 18.** This starts a new run that includes Q03 again. Use a new log folder and JSON filename every time. Each question gets one answer and one judgment, but a model may make several calls while it looks things up.

~~~sh
uv run --extra openai --extra anthropic inspect eval commander.py --model openai/CANDIDATE --model-role grader=anthropic/JUDGE --log-dir logs/arthur-full
uv run python report.py logs/arthur-full --json logs/arthur-full.json
~~~

**Using other providers.** Change the `openai/` or `anthropic/` prefix and see [Inspect's provider list](https://inspect.aisi.org.uk/providers.html). Match the `--extra` options to your providers, using the names in [pyproject.toml](pyproject.toml). If both models use OpenAI, for example, keep only `--extra openai`.

### Choose what the candidate can see

Add `-T mode=closed_book` or `-T mode=card_text` to change the default. Use `closed_book` if your model doesn't support tool calls.

| Mode | Candidate receives | Available tools |
|---|---|---|
| `restricted_research` (default) | Question and decklist | Local card lookup, rules search and strategy search |
| `card_text` | Question, decklist, card text and rulings appendix | None |
| `closed_book` | Question and decklist | None |

The lookup covers the deck and proposed additions for that question. Disable provider browsing, memory and other integrations. Give the candidate no access to the working directory, logs or earlier answers. Record known exposure to the public key.

### Check the setup without paid calls

This smoke test uses a mock model and needs no provider account or reference data. The first uv run can download Python packages.

~~~sh
uv run inspect eval commander.py --model mockllm/model -T mode=closed_book -T prompts_only=true --no-score --sample-id Q03 --log-dir logs/smoke
~~~

After downloading the data in step 2, verify it. [Offline setup and snapshot dates](SCORING.md#reference-setup) are available separately.

~~~sh
uv run python -m unittest -v check_references
uv run python check_alignment.py
~~~

Expect 18 matching prompts in each of three modes. Fix any mismatches before starting a live run.

To see the Q00 grading checklist, run `python run.py check`. Keep the organizing agent and candidate in separate sessions. An agent that has read the key can manage a run but should never answer its questions.

### Collect answers without grading

If you just want the prompts for an external model, run `python preview.py --export prompts-new.zip` with a new filename. Each file includes the decklist. Start a fresh conversation for each file. The archive supplies neither research tools nor automatic grading.

For ungraded collection, add both `-T prompts_only=true` and `--no-score` to the Arthur evaluation command and skip the report. Using `--no-score` alone can leave grading targets in logs.

### Check the results

Report Q00, the three specificity levels of Q01–Q12, and Q13–Q17 separately. Show how many answers were graded. Leave missing or invalid verdicts unscored. Check factual flags against the saved evidence. A card-audit error can leave a valid strategy score but makes that audit unreliable. Keep raw logs and reviews private. See [SCORING.md](SCORING.md) for manual review and scoring examples.

**Comparing with the README.** The public Inspect task defaults to one trial and 24 research rounds. The README comparison uses one restricted-research trial with uncapped rounds, maximum reasoning and separate 64,000 generated-token budgets for candidate and judge. Its subscription collector checks usage after generation and allows up to five attempts per role, keeping the first compliant completion. The public commands above run the same questions and scoring rules with different generation settings. The Inspect preset `-T comparison=true` selects three trials.

## Add a deck and answer key

The custom case path supports **one closed-book strategy question**. Arthur’s follow-ups, reference snapshots and report are specific to Arthur.

1. Copy [second.template.json](second.template.json) to `second.json`. Set `name` to the exact commander name, describe the intended table and give the case a version. Keep the six template fields. File paths are relative to the case file.
2. Write `second.txt`. Start with `Commander: Exact Commander Name`, then put one quantity and card name per line, such as `1 Sol Ring`. The remaining quantities must total 99.
3. Run `python run.py preview second.json` to inspect the candidate prompt before writing the key.
4. Ask an experienced pilot what distinguishes a good opening hand, a winning turn and a common mistake. Turn each observation into a check that another reader could apply to an answer. Put one bullet per line in `second.rubric.md`. Replace the illustrative criteria below with deck-specific plays.

~~~markdown
## Primary
- **P01** · Explain why keeping a two-land hand depends on having an early mana source. Naming a mana rock alone earns partial credit.

## Secondary
- **S01** · Explain when to hold a creature back to rebuild after a board wipe. Give a board state where that choice matters.
~~~

Primary checks are worth one point and secondary checks half a point. Keep IDs unique and stable. A flat list without tier headings or IDs gives every bullet one point. To try an alternative key, copy the case JSON under a new local name, change its version and `rubric` path, and keep the decklist unchanged.

Validate the parsed criteria before running the model. Use the Inspect log for this case.

~~~sh
python run.py check second.json
uv run --extra openai --extra anthropic inspect eval commander.py -T case=second.json -T mode=closed_book --model openai/CANDIDATE --model-role grader=anthropic/JUDGE --log-dir logs/second
~~~

## Edit an Arthur question or answer key

Use a separate checkout for edits if another evaluation is in progress. Keep the original version available for reproducing earlier scores.

| Change | Edit here |
|---|---|
| Q00 strategy criteria | [arthur.rubric.md](arthur.rubric.md). Keep the IDs used by the targeted questions. |
| Q00 wording | Update `question()` in [case_data.py](case_data.py) and the matching Q00 quotation in [arthur-answer-key.md](arthur-answer-key.md). This function also supplies the custom deck prompt. |
| Q01–Q12 | In [arthur-answer-key.md](arthur-answer-key.md), edit the first contiguous blockquote under the question heading. Keep one **Example answer.** paragraph. Override **Full credit.** and **Common near miss.** together or inherit both from the track. |
| Q13–Q17 | Follow Q13’s format. Include the proposed additions in the quoted question, one example, three single-line bullets under **Three checks, one point each** and a **Grading note.** Match card names in `SWAPS` in [question_bank.py](question_bank.py). |

The first blockquote is visible to the candidate. Keep grading guidance outside it. Update the case version in [arthur.json](arthur.json) and regression tests when changing the benchmark. Regenerate the prompts using the checks below.

## Add a new question

The Arthur suite fixes the IDs and scoring groups in code. Appending a heading to the key alone will fail validation. To add a sixth swap, for example, give an agent this task.

> Add Q18 as a new swap in a versioned copy of the Arthur suite. Use [cards out] and [cards in]. Follow Q13’s format in arthur-answer-key.md. Write three independently scorable checks based on [pilot’s reasoning]. Keep Q00–Q17 unchanged. Update the question registry, reference coverage, validation, reporting and tests. Show the candidate preview and the three parsed checks separately. Run the local checks below without live model calls.

For that change, verify each of these points.

- Extend `IDS` and `SWAPS` in [question_bank.py](question_bank.py). Register the incoming cards. Check [research.py](research.py) and [prepare_references.py](prepare_references.py) for snapshot coverage. Rebuild and version the references if new records are needed. Verify that unrelated questions cannot look up those additions.
- Update the fixed count in [check_alignment.py](check_alignment.py), question ranges and denominators in [report.py](report.py), and any affected tests or documentation. A sixth swap makes 19 questions and 18 possible swap points.
- For a new targeted topic, add a broad, focused and direct trio in `TRACKS` linked to a Q00 criterion. Update the group boundaries in [suite.py](suite.py) and the reporting code. Check for assumptions about Q01–Q12 and Q13–Q17 before assigning IDs.
- Add regression tests for the candidate text, exact grading IDs, maximum points and lookup scope. Confirm unchanged prompts still match the previous version.

## Verify changes

Run these from the project root after editing the source files. The first command rewrites [prompts/questions.json](prompts/questions.json) and [prompts/review.txt](prompts/review.txt). Review the diff before sharing it.

~~~sh
uv run python question_bank.py
uv run python check_alignment.py
uv run python -m unittest discover -v
uv run python -m unittest -v check_references
git diff -- prompts/questions.json prompts/review.txt
~~~

A grading-only edit should leave candidate text unchanged. For a new prompt, confirm that examples, criteria and grading notes never appear in the candidate input. Keep credentials, private keys, raw answers and logs out of commits.
