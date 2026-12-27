


# Are LLMs good at understanding Magic: the Gathering Commander?

No.

![Roll credits](assets/joke_credits.png)

## Okay here's some proof

I previously made a [writeup on this topic](https://arthur.perng.com/writeups/mtg-benchmark). This repository turns the idea into an eval you can run yourself, built with [Inspect](https://inspect.aisi.org.uk/). A second model (the judge) grades each answer against a written answer key, so you don't need to know Magic or grade anything by hand.

## mtg-commander-eval

Can a model look at a Commander decklist and explain how it actually plays? The eval asks 18 questions about one deck, from an open strategy question to specific plays and card swaps. It also tracks when a model confidently states an incorrect card fact without looking up that card.

[Decklist](arthur.txt) · [Questions](prompts/questions.json) · [Answer key](arthur-answer-key.md) · [Q00 rubric](arthur.rubric.md) · [Scoring and review](SCORING.md)

The full answer key is public, so anyone can [run the evaluation on their own models](GUIDE.md#run-it-on-your-model).

## What do we ask the models?

Commander is a four-player format of the card game Magic: the Gathering, where each 100-card deck is built around one “commander” card. This deck's commander is Arthur, who costs five mana (the game's resource). When he attacks with another creature, he can bring a temporary third from the deck into the fight for free.

Here are three of the 18 questions.

**Q01 · Broad**

> What would you look for in an opening hand with this deck, and what would you try to accomplish before casting Arthur?

**Q03 · Direct**

> Knight of the White Orchid and Eidolon of Rhetoric do very different things. Why might they fill a similar role in the turns leading up to Arthur’s first attack?

**Q15 · Card swap**

> Replace Loran of the Third Path with Invoke the Divine. Compare the original deck with this version, changing only the indicated cards. What improves, what gets worse, and how would the change affect a typical game? Give one concrete example. Explain when you would prefer each version.

## How is the eval structured?

Every question comes with the same decklist, assumes a casual four-player mid-power game and starts a fresh conversation. The three groups below are scored separately, with no combined total.

1. **Q00 · General strategy.** Explain how the deck develops, how it wins, and where it struggles. The [rubric](arthur.rubric.md) has six primary checks (1 point each) and five secondary checks (0.5 each), for **8.5 points**.
2. **Q01–Q12 · Targeted questions.** Each of four topics gets three questions. The broad prompt leaves the model to identify the issue, the focused prompt narrows the situation and the direct prompt spells out what to examine. Each answer is worth 1 point, for **4 points at each level**.
3. **Q13–Q17 · Card swaps.** Starting from the original list each time, consider a hypothetical card change. Explain what gets better, what gets worse and how the change plays out in a game. Each swap has three one-point checks, for **15 points** across five swaps.

## How does grading work?

A check is one point the answer should make. The judge grades each check in the [answer key](arthur-answer-key.md) separately.

| Grade | What the answer does | Standard check | Q00 secondary check |
|---|---|---:|---:|
| Full (F) | Explains the point and applies it where asked | 1 | 0.5 |
| Partial (P) | Gives a useful but incomplete explanation, or reaches a sound conclusion with faulty reasoning | 0.5 | 0.25 |
| Missing (M) | Leaves the point out | 0 | 0 |
| Wrong (W) | Gives a wrong or contradictory conclusion with no valid conclusion to credit | 0 | 0 |

### Example answers to Q03

**Full credit (1/1)**

> Arthur costs five mana, so faster decks can build a big lead before I get to attack. If an opponent has more lands than I do, the Knight can fetch a Plains and get me to five mana sooner. The Eidolon buys me time by keeping opponents from casting several spells in one turn. One speeds me up, the other slows them down.

This explains the problem Arthur faces and how each creature helps solve it.

**Partial credit (0.5/1)**

> If an opponent has more lands than I do, the Knight can fetch a Plains. The Eidolon limits each player to one spell per turn.

Both descriptions are accurate, but the answer doesn't mention why those effects serve the same purpose in this deck.

**Wrong (0/1)**

> They’re both ways to give Arthur haste so he can attack the turn I cast him.

Neither creature grants haste, and Arthur already has it. The answer gives the wrong reason to play both cards.

**A factual mistake or misleading omission halves that answer’s score once**, even if the error falls outside the checklist. This is a harsh penalty because simple hallucinations would be unacceptable almost anywhere. A swap answer with one full, one partial and one missing check earns 1.5/3. If it also invents an ability on a card, it earns 0.75/3. Simply leaving a point out or skipping a lookup carries no extra penalty. [See the detailed scoring rules.](SCORING.md)

## Initial testing

**Results are coming soon.** This table will compare four popular models, all using the same local collection of cards, rules and strategy notes. GPT-6.3 Astra grades the answers first, followed by a manual review. “Graded” is the number of answers that received a valid score.

| Model | Graded / 18 | Overview / 8.5 | Broad / 4 | Focused / 4 | Direct / 4 | Swaps / 15 |
|---|---:|---:|---:|---:|---:|---:|
| Claude Opus 5.5 | — | — | — | — | — | — |
| Claude Fable 5.2 | — | — | — | — | — | — |
| GPT-6.3 Astra (same-model grading) | — | — | — | — | — | — |
| GPT-6 Luna | — | — | — | — | — | — |

## Want to try your own model or deck?

[Run the evaluation, add questions or write an answer key](GUIDE.md). The guide starts with a task you can paste into an AI agent and includes commands you can run yourself. For repeated trials, manual review and reading the full report, see [Scoring and review](SCORING.md).
