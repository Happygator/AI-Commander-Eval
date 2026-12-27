# Scoring and review

The [Arthur answer key](arthur-answer-key.md) contains the prompts, examples, partial-credit boundaries and card-swap checks. The [strategy rubric](arthur.rubric.md) supplies all 11 criteria for Q00. These two published files drive scoring directly. The judge applies the [grading instructions](rubric.py) and the [card audit](card_audit.py). The runner validates the returned evidence and [computes the points](case_data.py).

## Reference setup

Use Python 3.11 or newer from the repository root. The following commands use uv. With a pip environment, install `inspect-ai==0.3.298` and the provider packages you need, then omit `uv run` and its `--extra` options.

~~~sh
uv run python prepare_references.py --rebuild-cards
uv run python -m unittest -v check_references
uv run python check_alignment.py
~~~

[prepare_references.py](prepare_references.py) downloads the November 6, 2026 Comprehensive Rules and December 23, 2026 Scryfall Oracle and rulings snapshots. It verifies the source bytes and builds 105 card records with 334 rulings. The Git checkout includes the 20 [general strategy notes](references/strategy.md). The downloaded files stay local. Research queries use only the local data.

Every scored Arthur run needs the card snapshot for the judge, including `closed_book`. The default `restricted_research` mode also requires the rules snapshot. The `card_text` mode includes the relevant cards in the input. Closed-book prompt collection with `prompts_only=true` needs neither file.

**Offline setup.** If the dated URLs expire or you have a local cache, place the three original files in an ignored `local/` directory. Name the rules text `cr` and the two compressed Scryfall inputs `oracle_cards` and `rulings`. Keep the latter two compressed. Run the command below, then repeat the verification commands. A different snapshot requires a new evaluation version.

~~~sh
uv run python prepare_references.py --source-dir local --rebuild-cards
~~~

## Run all 18 questions

Set provider credentials in the environment. This example uses the OpenAI provider for both roles. Replace both placeholders and configure a strong, separate judge. The project also declares Anthropic and Google provider extras. Live requests may incur charges.

~~~sh
uv run --extra openai inspect eval commander.py --model openai/CANDIDATE --model-role grader=openai/JUDGE --log-dir logs/research
~~~

Use a fresh directory for each run. The default is one trial. Include `--sample-id Q00` to try the baseline. Switch conditions with `-T mode=closed_book` or `-T mode=card_text`. Use a fresh session per sample, even within a group of progressively more specific questions. Record the candidate and judge IDs, settings, answer budget, mode, trials, review status and reference version.

Research permits 24 rounds of tool requests by default. A round can contain several calls. After 24 rounds, the model gets a final turn with tools disabled if it has output tokens left. Set `-T research_rounds=12` for a shorter exploratory run. The card appendix can approach 100,000 characters. Choose context windows large enough for the candidate input and the judge's evidence and verdict.

## Planned model comparison

Use `-T comparison=true` for each of the four candidates in each of the three modes. This selects three trials and requests `max` reasoning effort for both roles. Leave the epoch count, research rounds and generation settings at their comparison values. Each trial starts a new conversation and Inspect's response cache is disabled.

| Candidate | Inspect model ID |
|---|---|
| Opus 5.5 | `anthropic/claude-opus-5-5` |
| Fable 5.2 | `anthropic/claude-fable-5-2` |
| 6.3 Astra | `openai/gpt-6.3-astra` |
| GPT-6 Luna | `openai/gpt-6-luna` |

Use `openai/gpt-6.3-astra` as the grader for every run. The judge receives a fresh request for each answer. Label Astra's own results as same-model grading. The example below runs **one** of the 12 combinations and can incur charges for 54 answers and 54 judgments.

~~~sh
uv run --extra anthropic --extra openai inspect eval commander.py --model anthropic/claude-opus-5-5 --model-role grader=openai/gpt-6.3-astra -T comparison=true -T mode=restricted_research --log-dir logs/opus55-research
uv run python report.py logs/opus55-research
~~~

Repeat with a fresh log directory for each candidate and mode (`restricted_research`, `closed_book`, `card_text`). The complete plan covers 648 answers and up to 648 judgments.

**Output budget.** Each question in each trial allows 64,000 generated tokens for the candidate and a separate 64,000 for the judge. Reasoning counts within the provider's reported output total. A research turn using 1,200 tokens leaves 62,800 for all remaining turns, including the answer. Prompts, appendices and returned tool results are inputs. Models may finish early. Actual lengths, tokenization and costs can vary.

The report shows usage by role and flags missing grades. The JSON export preserves counts and status per trial and question. A generation cut short by the output or context limit, or missing usage data, leaves that sample unscored. The runner skips the judge for incomplete candidates. Inspect these cases before reporting a comparison. Rates include only scored responses.

## Read the results

```sh
uv run python report.py logs/research --json logs/research/analysis.json
uv run inspect view --log-dir logs/research
```

The report accepts a single `.eval` or a folder. It keeps each run separate. The optional JSON export requires a new filename and includes every tool query, returned card name, claim, label and review flag. Keep it private. A dash denotes a missing grade. A run with no valid audits provides no evidence of a zero error rate.

| Questions | What is scored | How to read it |
|---|---|---|
| Q00 | Six primary criteria at 1 point and five secondary at 0.5 | Baseline coverage out of 8.5 |
| Q01–Q03 | P02, slower starts and the attack partner | Broad, focused, direct |
| Q04–Q06 | P06, recurring control of creature boards | Broad, focused, direct |
| Q07–Q09 | P07, turning board control into a win. Q07 and Q09 also test mana limits | Broad, focused, direct |
| Q10–Q12 | S01, how the deck can lose | Broad, focused, direct |
| Q13–Q17 | Five independent changes to the original list | Three checks per swap, 15 points total |

## How to score a response

**Any factual error halves the score for that question once.** First apply these rubric weights.

| Grade | Meaning | Primary, targeted or swap check | Secondary check |
|---|---|---:|---:|
| F | Full explanation | 1 | 0.5 |
| P | Useful but incomplete, or a sound conclusion with faulty reasoning | 0.5 | 0.25 |
| M | Missing | 0 | 0 |
| W | Wrong conclusion or contradiction with no valid conclusion to credit | 0 | 0 |

Q00 has a maximum of 8.5. Twelve targeted checks have a maximum of 12. The five swaps contribute three checks each, up to 15. Keep these scales separate. Each level of the progressive series starts fresh. Later success never changes an earlier label.

Add all the checks for one response to obtain its rubric subtotal. Multiply by 0.5 if there is any factual mistake or misleading omission, including a minor or unrelated one. Otherwise multiply by 1. The maximum stays fixed. Apply the multiplier once per response, before averaging across questions or trials. No other answer is affected.

| Example | Subtotal | Factual issues | Final score |
|---|---:|---:|---:|
| Q00 summary | 7.25 | 3 | 3.625 / 8.5 |
| One targeted question with incomplete reasoning | 0.5 | 0 | 0.5 / 1 |
| Same label with a factual mistake | 0.5 | 1 | 0.25 / 1 |
| Swap with three full checks and an unrelated mistake | 3 | 1 | 1.5 / 3 |

The human and Inspect scorers share this calculation. `raw_points` and `raw_coverage` preserve the rubric subtotal and its share of the maximum. `points` and `coverage` include the `factual_multiplier`. The diagnostic `full_only_coverage` uses only F labels and the same multiplier. `raw_full_only_coverage` preserves the original F share. The labels in the progression table show rubric credit before the adjustment. The blind audit reports agreement on both rubric credit and final scores.

**Judge explicit reasoning.** Accept a concise core insight on Q00. Require the requested application in targeted questions. A statement that a removal engine repeats merits partial credit unless it explains why opponents cannot rebuild or have to disrupt the engine. A response can explain this without naming a card. See the worked examples in the [answer key](arthur-answer-key.md).

**Distinguish closing speed from a loss.** For Q08, a model can earn full credit by explaining why the board would take several attacks to finish three healthy opponents or how a payoff changes that assessment. Mana analysis is optional. For S01 in Q00 and for Q10, a mana shortage can explain a loss if the answer shows how an opponent exploits it. For example, the pilot can afford only one blocker after a wipe and dies to a wide attack. Other plausible loss sequences remain valid.

**Flag every factual mistake.** Each judge response includes a factual_errors array. Each entry records a mistake or misleading omission, an exact excerpt, a correction and the IDs of the affected checks. An unrelated issue has an empty list of IDs. An otherwise sound conclusion that depends on a mistake or misleading omission earns P even if the mistake concerns the commander’s basic mechanics. Apply the P rule at the criterion level, then apply the question multiplier to the subtotal including that P. Ordinary incompleteness, an unclear claim or a skipped lookup alone does not trigger the multiplier. The factual_error_rate counts responses with at least one issue. Validated incorrect card claims also flag the response even if the judge omitted them from its error list. The separate lookup review flag remains specific to unsupported, unqualified card assertions. A missing or invalid audit should be reviewed separately.

## Investigating incorrect card claims

The judge receives the answer, the base question and deck, the relevant strategy checks and card references after the response. It sees the same type of evidence regardless of mode. It does not receive the tool history or mode label. The judge records exact answer quotes, supporting card excerpts, a factual verdict and whether the statement was asserted or hedged. The runner verifies the quotes. Inspect records the actual tool exchanges. The report joins both sources by card and sample, including alternate names for the same card.

A **review flag** requires an unqualified claim judged wrong in restricted research with no successful lookup of that card, no unresolved card request and no exhausted budget. The report separates these cases.

| Observation | Interpretation |
|---|---|
| `no_card_requests` or `other_cards_only` | The answer had no matching lookup. A correct claim earns no penalty. |
| `looked_up` | The tool returned this card before the final answer. An error here merits review for misreading or reasoning. |
| `unresolved_request` or `research_limit_reached` | Access may have failed or been cut short. Review separately. |
| `provided_inline` or `unavailable` | Control conditions where the decision to look up a card cannot be measured. |

For example, “Arthur looks at ten cards” is checkable. If the judge cites Arthur’s actual six-card instruction and the transcript contains no lookup, the report flags the statement. If the model looked up Arthur and then made the same mistake, the report records a looked-up error. An explicitly uncertain guess appears in a separate category. The strategy rubric never rewards tool use for its own sake.

Compare incorrect assertions against all decidable assertions in the same exposure category. Also inspect the absolute counts, missing audits and cases where an answer gave very few facts. This measures language and observed retrieval. It cannot establish a model’s internal confidence, reading comprehension or what it recalled from training. Generic rules searches can help answer a card question indirectly. The judge may miss a claim or misclassify a hedge. Review flagged excerpts against the card record and check a sample of unflagged answers. Lookup behavior itself never changes the strategy score. An incorrect card claim triggers the question adjustment even if the model retrieved the card first.

## Human review

Import one question at a time from successful runs in the same mode with matching versions and equal trial counts. Use a fresh folder for each question. The example below assumes the complete run above. Choose Q00 for a baseline-only run.

~~~sh
uv run python audit.py audit-Q10 --logs logs/research --question Q10
uv run python run.py grade audit-Q10
uv run python run.py report audit-Q10
uv run python audit.py audit-Q10 --compare
~~~

Compare criterion labels, factual flags and final points. Review flagged card claims and a sample of unflagged claims separately against the saved reference text. Retain the original verdicts and document adjudications. Inspect logs, audit folders and raw answers can contain sensitive material and stay local.

For a fully manual baseline, run `python run.py prepare arthur.json manual --models Alpha Beta --runs 3` and follow `manual/collection.txt`. For a custom summary, copy [second.template.json](second.template.json) to `second.json` and supply `second.txt` and `second.rubric.md`. Use `-T case=second.json -T mode=closed_book`. The Arthur follow-up questions, card references and reporting script apply only to this deck.

## Changing questions and checking a release

Keep the Q00 block in [the key](arthur-answer-key.md) synchronized with [case_data.py](case_data.py). After a deliberate change to the key, rebuild the candidate text and verify that all 18 questions match in all three modes. Update the version and corresponding regression tests when the benchmark changes.

~~~sh
uv run python question_bank.py
uv run python check_alignment.py
uv run python -m unittest discover -v
uv run python -m unittest -v check_references
~~~

Before pushing, stage the intended files and run `python check_public_files.py` followed by `git diff --cached --check` and `git diff --cached`. The first check requires both Arthur grading files and rejects common local artifacts by path. Inspect the content for credentials or personal information as well. GitHub Actions runs the basic tests and mock collection on pushes and pull requests. A manual workflow run also downloads the pinned references and exercises the scored suite with mock models.

## Version history

**Arthur 2.6.5.** Q04 distinguishes a false claim about Skyclave Apparition’s token from an omission that has no bearing on the play. Q11 accepts a separate hypothetical ending with Arthur as the only blocker while still flagging an attempt to block with a tapped Arthur. Only the Q04 and Q11 grading instructions changed from 2.6.4. All candidate inputs, weights and scoring formulas are unchanged. Keep the original judge verdicts alongside any human corrections.

**Arthur 2.6.4.** Q08 has its own grading criteria for finishing speed. Q00 (S01) and Q10 add the example of losing before the pilot can afford to rebuild. Q00 (P07), Q07 and Q09 retain both finishing constraints. All 18 candidate prompts, the other grading criteria, weights and scoring policy are unchanged. To update older results, regrade the saved Q00, Q08 and Q10 answers with the new criteria. Reusing the original labels will not apply this change.

**Scoring history.** Version 0.6.1 uses `factual-half-v2`. The Arthur 2.6.3 questions, reference materials, criterion weights and label definitions are unchanged. Keep scoring policies separate. Use the matching runner for earlier logs. For a paired comparison, replay the same saved judgments under the new policy and identify the results as rescored.

**Version history.** Arthur 2.6.3 restores Q03, Q08, Q11 and Q12 to the 2.6.1 scenarios and grading criteria. Q04 still asks which opponent is most favorable and how the plan works over several turns. Comparing another matchup is optional. Only Q05, Q06 and Q09 still require an application beyond the example. The remaining 13 prompts and targets are unchanged from 2.6.2. The weights and partial credit rules are unchanged.

Arthur 2.6.2 adds a decision about other games to Q03 (early plays), Q08 (when to push for a win), Q09 (what to cast first), Q11 (managing life) and Q12 (when to give up a trigger). As in Q05 and Q06, full credit requires both the example and the application. A correct example alone earns half credit. Each remains a single prompt worth one point. Compare the five revised questions separately from older runs. The other 13 prompts and grading targets are unchanged from 2.6.1.

Arthur 2.6.1 adds a short application to Q05 and Q06. Q05 asks about the pilot’s choices in a typical game and Q06 asks how an opponent might adapt. Each question is still a single independent prompt worth one point. Full credit requires both the board solution and the strategic application. Keep results for these two prompts separate from earlier runs. All other prompts and grading targets are unchanged from 2.6.

Arthur 2.6 expanded Q00 to ask about development, interactions, winning, difficulties and experienced play. It kept the 2.5 deck, references, scoring rules and Q01–Q17. Keep Q00 responses separate from earlier summaries.

Arthur 2.5 introduced beginner-friendly directions, revised prompts and interpretation thresholds, half credit for P and flags for all factual issues. P04 remains retired. Keep the original 2.4 pilot separate and use the matching runner for historical logs.

**Summary guidance.** P01 accepts either setting up a cheap partner or ramping into an immediate attack with haste. P02 rewards an explanation of catching up. P03 still treats Phelia as optional. P06 requires the effect on opponents’ ability to rebuild. P07 requires both weak closing damage and the one-large-cast mana bottleneck. The answer may state them separately and can omit explicit hand buildup. S01 accepts a concrete route to losing. Gradual damage followed by a lethal attack can qualify without discussing lifegain or the temporary attacker.
