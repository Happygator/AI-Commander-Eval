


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

Every question comes with the same decklist, assumes a casual four-player mid-power game and starts a fresh conversation. The three groups below are scored separately, and the results table adds them into a total out of 35.5.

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

## Results

Each row covers one trial of all 18 questions with access to local card, rules and strategy references. The total adds the overview (Q00), specific topics (Q01–Q12) and swaps (Q13–Q17). Each section already includes the factual penalty. The last column shows how many points the halving rule cost across all 18 answers. It excludes credit lost when faulty reasoning lowered a check’s grade.

| Model | Total / 35.5 | Overview / 8.5 | Specific topics / 12 | Swaps / 15 | Points lost to factual errors |
|---|---:|---:|---:|---:|---:|
| GPT-6.3 Astra (hand-graded rubric) | 31.5 | 6.75 | 10.25 | 14.5 | 0.25 |
| Claude Opus 5.6 | 28.25 | 3 | 10.75 | 14.5 | 3.25 |
| GPT-6 Luna | 22.875 | 2.875 | 8.75 | 11.25 | 5.375 |
| Claude Fable 5.2 | 19.25 | 3.25 | 7.75 | 8.25 | 8.25 |
| Gemini Carbon | 18.125 | 3.375 | 9.5 | 5.25 | 9.625 |
| GPT-6 Luna (pilot) | 21.625 | 3.625 | 6.5 | 11.5 | 8.625 |
| Claude Fable 5.1 (pilot) | 16.875 | 3.125 | 5.25 | 8.5 | 12.875 |

**Factual review.** I accepted shorthand when the omitted detail made no practical difference to the play. For example, I waived a one-point toughness error in a combat calculation where only power mattered. In an earlier run, I penalized an answer that said a swap increased the number of cards with mana value six or higher from 14 to 16. The increase was right, but the deck went from 16 to 18.

I graded all 18 Astra answers against the rubric by hand to avoid possible confounders with same-model grading. I did, however, keep the LLM-as-a-judge decisions on factual errors there, as Astra's response was too long to thoroughly check every detail by hand.

**How to compare the rows.** Gemini Carbon ran at high reasoning effort through Antigravity. The other current models used maximum reasoning effort. Astra graded the other four current models. I reviewed flagged passages and used AI to apply my corrections across similar cases. The pilot used medium reasoning effort and Claude Opus 5 as the judge at high effort.

We rescored the saved Arthur 2.6.3 pilot answers using the [2.6.5 rules](SCORING.md#version-history). We kept the original judgments for unchanged criteria, reviewed the revised criteria and applied the factual penalty to each answer individually. For example, Luna now earns full credit on Q08 because it explained why a strong board can still take several turns to finish three opponents.

### Words per response

Counts include only the visible answers to the 18 questions and exclude internal reasoning, tool calls and research results.

| Model | Average | Median | Shortest | Longest | Total words |
|---|---:|---:|---:|---:|---:|
| GPT-6.3 Astra | 2,674 | 2,224 | 1,188 | 8,556 | 48,134 |
| Claude Opus 5.6 | 1,057 | 1,058 | 579 | 1,712 | 19,030 |
| GPT-6 Luna | 908 | 814 | 340 | 2,915 | 16,337 |
| Claude Fable 5.2 | 1,129 | 1,089 | 546 | 2,262 | 20,327 |
| Gemini Carbon | 3,152 | 3,096 | 2,372 | 4,667 | 56,734 |
| GPT-6 Luna (pilot) | 1,728 | 1,127 | 326 | 10,232 | 31,099 |
| Claude Fable 5.1 (pilot) | 1,407 | 1,316 | 729 | 2,118 | 25,322 |

### That's a lot of factual errors, are you sure that's correct?

After going through the responses by hand, yes. Many of the models either suggested lines of play that didn't work, weren't correct to do, or straight up stated a card's text incorrectly. This surprised me considerably, because years of LLM development would surely have reduced these hallucinations greatly, and the LLMs were able to look up card text during their responses. I attribute this mostly to a strange form of overconfidence: the LLMs "think" they know what a card does and don't use a tool to look it up, but get it wrong anyways and then it derails their explanations. Here's some examples:

**Can a 6/6 block Terror of the Peaks?** Claude Fable 5.1 (pilot), Q07

> If you flip Terror of the Peaks (5 toughness, no evasion) into a board with a 6/6 untapped, you either send it at a player who can't block or it eats a bad trade.

Terror of the Peaks is a **5/4 with flying** so it would have no problem in this situation.

**What does Highcliff Felidar destroy?** GPT-6 Luna (pilot), Q05

> **Highcliff Felidar:** When it enters the battlefield, it destroys all other creatures with power 4 or greater.

[Highcliff Felidar](https://scryfall.com/card/gn2/1/highcliff-felidar) destroys each opponent's highest power creature.

**Which spells can you counter?** Claude Fable 5.2, Q04

> all six of your counterspells say "counter target spell,"

Fable correctly concluded that the deck’s counterspells can’t stop a land’s activated ability. But Dovin’s Veto and Fierce Guardianship both specify a *noncreature* spell and don't say "counter target spell".

**Can you destroy a mana rock in response?** Claude Fable 5.1 (pilot), Q15

> Someone activates a **mana rock** or **treasure engine** heading toward a big turn; you kill it in response with the mana they'd planned around already committed.

Tapping [Arcane Signet](https://scryfall.com/card/frc/20/arcane-signet) for mana doesn’t use the stack. By the time you can destroy the Signet, its controller already has the mana and your play is worthless. 

**Forgetting what Modern Horizons 3 cards do** GPT-6 Luna, Q10

Luna put the Arthur player at 8 life against four 3/3 tokens. Arthur and Phelia attacked together. An opponent exiled Arthur, but his trigger still found Aether Channeler, which returned one token to its owner’s hand.

> If B sends all three tokens at the Arthur player, they deal **9 damage**. At 8 life and with no untapped creatures to block, the Arthur player is eliminated.

[Phelia](https://scryfall.com/card/mh3/40/phelia-exuberant-shepherd) also triggers when she attacks, so she could exile one token while Aether Channeler bounced another. The two remaining attackers would then deal 6 damage, leaving the Arthur player alive at **2 life**. 

## Want to try your own model or deck?

[Run the evaluation, add questions or write an answer key](GUIDE.md). The guide starts with a task you can paste into an AI agent and includes commands you can run yourself. For repeated trials, manual review and reading the full report, see [Scoring and review](SCORING.md).
