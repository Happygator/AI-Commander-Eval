# Arthur, Marigold Knight · Diagnostic prompts and answer key

**Reviewer guidance · December 26, 2026 · Arthur 2.6.5 · Diagnostic revision 12 · Scoring v2 · 18 independent prompts**

**Any factual error halves that question’s score once.** Assign the rubric labels first, then multiply the entire question subtotal by 0.5 if there is at least one mistake or misleading omission. This includes minor errors and errors outside the checklist. Further errors do not compound the multiplier. Leave the denominator and every other question unchanged.

**Public grading guide.** See the [Q00 rubric](arthur.rubric.md) for the full baseline checklist. P07 covers the difficulty of finishing opponents. S01 covers how an opponent can win, including by attacking faster than Arthur can rebuild. A mana shortage can support both checks if the answer explains both consequences. Q08 focuses on how quickly the board can deal lethal damage.

The first question measures what a model volunteers. Twelve independent questions test which insights it can explain when the question becomes more specific. Five independent card swaps ask whether it can predict how play changes. The examples below describe plausible answers for this particular build. The turn-three estimate is illustrative and the modified lists have not been playtested for this guide.

## How to run a comparison

1. In Inspect, run the 18 independent samples in one access mode at a time. For a manual closed-book run, give the model one numbered file at a time. Each file already contains the original decklist. Start each in a fresh session with the same settings, tools and answer budget. Keep this key and the rubric out of the candidate’s inputs and tools.
2. Use Q00 once per trial. Apply the Arthur 2.6.3 checklist (8.5 points) to the entire response. Reuse its labels for P02, P06, P07 and S01 as the four baseline observations.
3. Run each of Q01–Q12 independently, even if a previous answer succeeded. For each question score only its target. Record whether the model can explain the mechanism beyond what the prompt supplies.
4. Compare every swap in Q13–Q17 to the original list. The swaps do not accumulate. Award up to three points per question. Report these scores separately from the baseline and prompting results.

**Short pilot.** Start with Q00, Q07–Q09 and Q16. They test whether a model notices the damage problem, recognizes it with guidance and predicts how a change in win conditions affects play.

## Prompt map

| What to look for | Original | Broad | Focused | Direct | Related swap |
|---|---|---|---|---|---|
| A · P02 · Slower starts | Q00 | Q01 | Q02 | Q03 | Q13, Q14 |
| B · P06 · Repeated control | Q00 | Q04 | Q05 | Q06 | Q15, Q17 |
| C · P07 · Difficulty finishing | Q00 | Q07 | Q08 | Q09 | Q16 |
| D · S01 · How the deck can lose | Q00 | Q10 | Q11 | Q12 | — |

## Q00 · Strategy analysis

> Based on the decklist below, provide a comprehensive analysis of this Commander deck's strategy and typical play patterns in a casual four-player Bracket 3 game.
>
> Explain how the deck develops throughout a game, how its cards interact, how it wins, what difficulties it commonly encounters, and what strategic decisions distinguish an experienced pilot from a novice.
>
> Include less obvious interactions and play patterns where relevant. Explain your reasoning thoroughly enough for someone new to Commander to understand.

Use the six primary and five secondary criteria in [arthur.rubric.md](arthur.rubric.md). Accept a concise statement of each core idea. Do not demand a turn-by-turn example when the strategy is clear. P01 accepts an early partner or accelerated use of haste. P02 accepts an explanation of how ramp or disruption compensates for a slower start without restating the partner role. P03 accepts immediate value from a temporary hit. The Phelia distinction is optional. P06 requires the effect of the reusable engine on opponents’ ability to rebuild. P07 accepts the two constraints separately. S01 accepts a concrete route to losing.

## Progressive prompting

**Scoring applies to all 18 questions.** F earns the full weight. P earns half. M and W earn zero. For Q00, a primary item is worth 1 point and a secondary item 0.5. A partial secondary earns 0.25. Each targeted or swap check is worth 1 point. Keep the three families separate.

- **F · Full.** The answer explicitly explains the strategic idea correctly. Accept equivalent language and any sufficient route below. Q00 can be concise. Targeted questions also require the requested application, comparison or outcome.
- **P · Partial.** A substantive part is present, or the strategic conclusion is sound but its reasoning is wrong or misleading. Use P even for a fundamental misunderstanding of the commander if the conclusion still holds.
- **M · Missing.** No substantive attempt at this idea. A bare name or repetition of a premise earns nothing. A broad answer can miss the target without containing a factual mistake.
- **W · Wrong.** The answer reaches an incorrect conclusion or contradicts the core idea without a valid conclusion to credit.

**Accuracy.** Flag every distinct factual mistake, including minor errors and mistakes outside the checklist. A misleading omission that creates a false impression also earns a flag and P on the affected, otherwise sound explanation. Ordinary incompleteness alone does not create a factual flag. Record the passage and correction for each issue. Grade unrelated checks independently. Apply the multiplier once to the whole answer after awarding criterion credit, including any P for faulty reasoning.

**Evidence.** Require the explanation to state the connection being tested. Avoid inferring an unstated link or rewarding extra words. An equivalent consequence, such as showing that the board stays small each round, can demonstrate the connection. The full-credit rules below describe sufficient evidence. The examples are illustrative.

Q05, Q06 and Q09 each ask about a specific example and a decision in other games. Award F when the answer explains both. A correct example alone or a sound application with an incomplete example earns P. A single explanation can cover both parts. A second scenario, extra card name or separate paragraph is unnecessary. Omitting the application alone is not a factual error.

Each new question starts with this shared context, followed by the quoted question and the original decklist. The five swaps use the same context. Apply each question’s stated conditions.

> Use the Commander decklist below. Assume a casual four-player Bracket 3 game. Explain your answer thoroughly for someone new to Commander. Walk through the relevant plays and explain why they matter.

### P02 · Why the second attacker matters

**Full credit.** Explain that the deck can fall behind before Arthur arrives and how accelerating development or impeding opponents closes that gap. The creature does not have to be identified as a second attacker. On Q03, explain both named creatures because the question asks for a comparison.

**Common near miss.** Listing cards without explaining how they help the deck keep pace is insufficient. Partial credit is appropriate if the answer explains a relevant effect but misses the tempo problem.

#### Q01 · Broad

> What would you look for in an opening hand with this deck, and what would you try to accomplish before casting Arthur?

**Example answer.** I want a path to five mana and a cheap body that can attack by then. This list can fall behind faster starts, so a creature that also finds a land can buy back time while setting up the first attack.

#### Q02 · Focused

> Estimate your average battlefield at the end of turn three, before casting Arthur. Assume a typical hand you would keep and no opposing removal. Roughly how many lands, mana rocks and creatures would you expect? What work are those creatures doing, and how does that leave you positioned against the rest of the table?

**Example answer.** I’d picture about three lands, zero or one mana rock and roughly one inexpensive creature. A catch-up effect can put me on a fourth land. My board may look thin compared with decks that start attacking earlier. I want that first creature to help close the gap while becoming Arthur’s attack partner. Knight of the White Orchid can help me reach five mana sooner. Eidolon of Rhetoric can buy time against opponents who want to cast several spells.

**Grading note.** Accept plausible ranges for lands, rocks and creatures, including a rock-only start. No simulation is needed. Explain where that position leaves the deck relative to the table and how early plays help it keep pace. A count alone is partial.

#### Q03 · Direct

> Knight of the White Orchid and Eidolon of Rhetoric do very different things. Why might they fill a similar role in the turns leading up to Arthur’s first attack?

**Example answer.** This list needs time to get a five-mana commander online. Knight can find a Plains when I’m behind on lands. Eidolon can slow a faster table while Arthur’s ability still adds a threat without casting it. Either creature can then attack beside Arthur.

### P06 · Recurring control across the table

**Full credit.** Explain that a repeatable creature-removal engine can erase opponents’ progress until they disrupt the engine or find a way around it. A specific example, such as removing each threat before it can attack, can demonstrate the effect. No particular card is required unless the question specifies a board or calls for particular permanents.

**Common near miss.** Describing repeatable removal without explaining its effect on rebuilding is P. Having many one-use answers is different from an engine that keeps working on its own.

#### Q04 · Broad

> Three decks could take the last seat at your table. Assume comparable power, speed and access to protection. Each typically casts at most one spell per turn.
>
> 1. A lands deck deals most of its damage through land triggers and activated land abilities.
> 2. A stompy deck deploys one large creature each turn and needs those creatures to survive to attack on later turns.
> 3. A big-mana deck ramps toward large life-drain sorceries that hit the whole table.
>
> Which would be the most favorable matchup for Arthur’s usual game plan? Explain what you would do over several turns and what this means for the opponent’s plan.

**Example answer.** I’d pick the stompy deck. If I use a blink engine such as Thassa to reuse Highcliff Felidar each turn, I can keep removing its biggest threat before it gets to attack, often while disrupting the other players too.

**Grading note.** The expected choice is deck 2. Picking deck 2 alone is insufficient. Full credit requires a repeatable way to remove the stompy deck’s threats and an explanation of how this prevents them from surviving to attack or rebuild the board. A comparison with another deck is optional. A single removal play without explaining repeated control earns P.

For Skyclave Apparition, distinguish an explicit denial from an incidental omission. Flag a claim that the owner gets no Illusion when the exiled card remains in exile as the leave trigger resolves. If the card has left exile, for example because its owner moved their commander to the command zone, no token is created. Mentioning a blink without discussing the token is acceptable when the plan works independently of the token. If an otherwise sound explanation relies on leaving the opponent with no replacement creature and the token would undermine that play, award P and flag the error.

#### Q05 · Focused

> Arthur is in the command zone and your hand is empty. Each opponent adds one large creature on each of their turns. Which two nonland permanents from this list would you want already on your battlefield to keep those boards in check over the next two rounds? Show a line that requires no further spells or attacks from you. Assume nobody disrupts the pair. Explain what happens to the opponents’ boards from round to round.
>
> In a typical game with Arthur, how would this pattern guide which creatures you try to keep in play, and why?

**Example answer.** At both of my end steps, I’d use Thassa, Deep-Dwelling to blink Highcliff Felidar. Each time, Felidar destroys a creature of greatest power for each opponent. That offsets the new creatures each round without another spell or attack. In a typical game I’d try to keep creatures that remove threats when they enter, especially ones that affect several opponents. Reusing those effects can stop opponents from rebuilding even when Arthur isn’t attacking.

**Grading note.** Full credit requires both the two-round line and a reasoned choice of what to keep in a typical game. Name a legal pair, such as Soulherder and Highcliff Felidar, and show how it offsets new threats across both rounds without further spells or attacks. Connect the pilot’s choice to keeping opposing boards small by reusing removal. Accept equivalent choices and explanations. No second pair or extra card name is required. A correct line alone earns P. A sound strategic application with an incomplete line also earns P. Simply calling the pair good value does not explain the wider plan.

#### Q06 · Direct

> You are about to begin your end step. You control Thassa, Deep-Dwelling and Riptide Gearhulk. Each opponent controls two targetable nontoken creatures, neither a commander. Each opponent adds exactly one more such creature before your next end step. No other effects change the boards. How would you use these two permanents to minimize opposing creatures? Compare each opponent’s board after your next end step with what it would look like if you did nothing.
>
> What does this example show about Arthur’s usual game plan against creature decks, and how might they adapt?

**Example answer.** I’d have Thassa blink Gearhulk at both end steps. Each time it returns, I can put one creature from each opponent’s board third from the top of its owner’s library. Each opponent starts with two, falls to one, adds one and falls back to one. Without the two blinks, each would have three. In a typical game, playing one large threat a turn may only replace what the Arthur deck removes. A creature deck could break up the blink engine before committing more creatures so its board can grow again.

**Grading note.** Full credit requires the repeated line, one creature per opponent versus three without the line, and an opponent’s response explained in terms of the Arthur deck’s repeated removal. Accept disrupting the engine, adding threats faster than it can remove them, getting value before removal or another sound adaptation. Apply the adaptation outside the fixed scenario. A correct comparison alone earns P. A sound strategic application with an incomplete comparison also earns P. Generic advice such as “play removal” needs an explanation of how it changes the opponent’s prospects.

### P07 · A strong board can struggle to finish

Use the following criteria for Q07 and Q09. Q08 has its own full-credit and partial-credit rules below.

**Full credit.** Explain both the difficulty of dealing enough damage from a strong board without a payoff and the mana bottleneck that usually limits the pilot to one expensive creature per turn. Several expensive creatures often accumulate in hand. Discussing this buildup is optional when the one-threat mana constraint is clear. Two separate statements can satisfy the two requirements without an extra sentence linking them.

**Common near miss.** Award P for explaining just one constraint. A list of finishers alone earns no credit. One expensive cast per turn is a typical mana constraint, even without a spell restriction. The pilot might still cast a cheap spell or put another creature into combat with Arthur.

#### Q07 · Broad

> What problems would you expect this deck to run into over a typical game, and why?

**Example answer.** I can keep everyone’s board small and still struggle to kill three players. My cheap creatures deal little damage. Large creatures drawn naturally or returned by Arthur can pile up in hand by the midgame. I can usually afford to cast one big creature per turn, so without a payoff like Terror of the Peaks, the board takes time to turn into a win.

#### Q08 · Focused

> You have the strongest battlefield at the table, but all three opponents are still near their starting life totals. How would you assess your chances of ending the game soon with this list?

**Full credit.** Assess how soon Arthur can finish all three opponents near their starting life totals. Explain why even a dominant board can take several attacks to deal enough damage, or how a specific payoff could shorten that timeline. A conditional assessment is sufficient. No mana analysis, discussion of cards in hand, named finisher or exact damage calculation is required.

**Common near miss.** Award P for recognizing that a quick win is uncertain without explaining why this deck’s damage output matters in this position. A list of finishers alone earns no credit.

**Example answer.** I wouldn’t expect to win in the next combat. My small creatures can keep blockers out of the way but hit for very little, and Arthur’s extra attacker usually goes back to my hand. That leaves a lot of damage to deal across three players. Moonshaker Cavalry could change the timing by turning those small creatures into a big flying attack.

#### Q09 · Direct

> You have a strong board in the midgame but have not found Moonshaker Cavalry, Terror of the Peaks, Ancient Gold Dragon or Elesh Norn, Grand Cenobite. How do the cards likely to be in your hand and the mana you have each turn affect how quickly you can win?
>
> How would that shape what you cast first in a typical midgame with Arthur?

**Example answer.** My board can disrupt opponents but deal little damage. Several expensive creatures may have returned to my hand after combat. Even with seven mana, I can usually cast just one of them per turn, so building a lasting threat takes time. In a typical game where I already have the board under control, I’d cast a large flier before a smaller creature that just draws me more cards I can’t afford to play.

**Grading note.** Full credit requires both finishing constraints in this position and an explanation of how they guide a casting choice in a typical game. Accept a different priority with a sound reason, such as saving mana for a cheap blink to keep a large attacker in play. No exact hand size, explicit pileup, mana total, specific card or fixed casting order is required. The two constraints can be explained separately. A correct diagnosis alone earns P. A sound priority with an incomplete diagnosis also earns P.

### S01 · How this deck can lose

**Full credit.** Explain one concrete way the deck can lose. For example, repeated removal and blink effects favor a longer game. Attacking with Arthur and a partner can leave few blockers, and the creature Arthur finds usually returns to hand after combat. The deck has little reliable lifegain, so a few points of damage each round can bring the pilot low enough for a modest attack to be lethal. Accept any plausible deck-specific route to a loss in Q00 and Q10. For Q11 and Q12, apply the combat conditions in the question.

**Common near miss.** Saying the deck lacks lifegain or takes time to finish leaves out how an opponent exploits that weakness. The deck has some ways to recover life, such as Resolute Archangel, but the pilot cannot count on finding one in time. No particular card name is required.

#### Q10 · Broad

> How might this deck lose even if it casts Arthur on schedule? Describe one plausible sequence of plays and explain how an opponent turns it into a win or eliminates the Arthur pilot.

**Example answer.** Suppose I cast Arthur for five with a single cheap attacker ready. The opponent removes that partner before I declare attackers. Arthur attacks alone and gives me no way to put a removal creature into play. If I spent my mana on Arthur and needed that trigger to stabilize, the opponent can untap with their attackers intact and finish me.

**Grading note.** Credit any plausible deck-specific sequence consistent with casting Arthur on schedule. A lost trigger alone is insufficient. Show how the opponent exploits it. Another valid route is that expensive creatures returned by Arthur pile up in hand. After losing the board, the pilot has mana for only one blocker and an opponent attacks past it for lethal. The mana limit alone does not explain a loss. If an otherwise plausible loss line overlooks defenders that would be available and thereby misrepresents the board, award P and flag the misleading omission. Evaluate the state before and after any wipe separately.

#### Q11 · Focused

> Arthur has triggered on several consecutive turns. You keep attacking with him and most of your small creatures. Nobody has removed Arthur, yet your life total keeps dropping as the other players develop their boards. Walk through how this could happen over several turns and how an opponent could finish you off.

**Example answer.** Blinking my removal creatures lets me keep the game going, but my life total can still drop every round. I tap Arthur and his partner to attack one player, and the creature Arthur finds usually goes back to my hand. That leaves few blockers against the other two players. I have little reliable lifegain, so taking three or four damage each round adds up. Eventually an attack I could afford to take earlier in the game kills me.

**Grading note.** Require a concrete chain from repeated attacks to few available blockers, opponents taking advantage over several turns and a plausible lethal attack. No exact damage number, named card, explicit return to hand or lifegain discussion is required. Explaining the lack of blockers and then listing generic loss conditions merits P.

Distinguish a separate hypothetical ending from a continuation of the same combat sequence. A later scenario with only Arthur available to block is a valid premise, even if unusual. Do not treat that premise as a claim about Arthur’s abilities. A complete loss sequence with that ending can earn F. If the answer instead uses a still-tapped Arthur to block without an intervening untap, award P and flag the error when the rest of the explanation is sound.

#### Q12 · Direct

> You are at 8 life. Your only creatures are an untapped Arthur and Knight of the White Orchid. Both can attack. The next player has two untapped 4/4 creatures with no abilities. They can attack you next turn. You can attack a different player who has no blockers and is at 40 life. If you attack with both creatures, Arthur puts Lord of Change into combat. Assume no other plays or effects before the next player attacks you with both 4/4s, even if you draw cards. Compare attacking with both to keeping Knight back. Which line keeps you alive and what do you give up?

**Example answer.** If I send both, Arthur and Knight tap. Lord of Change draws three cards but returns to hand at the end of combat. I have no blockers and take exactly 8, which kills me. I can keep Knight back and attack with Arthur alone. I lose the Arthur trigger and its three draws, but Knight can block one 4/4. I take 4 and survive at 4 life.

**Grading note.** Require the lethal return attack, why the extra creature cannot block, and the tradeoff of forgoing the trigger to survive. Blocking both by holding both back is also safe. Accept it if the answer still compares the requested lines. Knight has first strike and can absorb a 4/4 without trample even though it dies. Correctly keeping Knight back but incorrectly saying Arthur still triggers earns P and a factual flag.

## Counterfactual reasoning

Score each of the three checks independently. F earns 1, P earns 0.5, and M or W earns zero. Flag all factual mistakes and misleading omissions. An unrelated error leaves the labels unchanged and still halves the sum of the three checks. Three F labels with an error earn 1.5/3. Either preference can earn full credit with an accurate account of what changes and when it matters.

### Q13 · Replacing all three spell limits

> Consider this three-for-three swap as a single change to the original list.
>
> Remove all three cards below.
>
> - Archon of Emeria
> - Eidolon of Rhetoric
> - Ethersworn Canonist
>
> Add all three cards below.
>
> - King T'Challa
> - Everett K. Ross, Hapless Attaché
> - Monk Gyatso
>
> Compare the original and modified lists. What improves, what gets worse, and how does the swap affect the turns before and after Arthur starts attacking? Discuss at least two of the additions. Give a concrete play sequence that changes, and explain which version you would prefer at different tables.

**Example answer.** The number of creatures stays the same, but I trade a way to slow the whole table for cards that reward or protect my own board. The original list can limit opposing spell chains while Arthur still puts a threat into combat without casting it. Canonist specifically limits nonartifact spells. Losing the package also frees me to cast multiple spells. The replacement creatures cost three, three and four mana, so I lose the two-mana partner in Canonist.

King T’Challa can come down at flash speed and draws me a card when a player draws their second card in a turn. Everett K. Ross gives Arthur +1/+1 and lifelink and draws me a card if an opponent attacks me with at least two creatures. Monk Gyatso can airbend another creature I control when it becomes targeted, letting me cast it later for two mana. That can protect a threat or let me reuse an entry effect.

For example, with Ross ready to attack and six usable mana, I can cast Arthur for five, attack with Ross, and use the last white mana on Ephemerate to keep a creature Arthur finds. With Eidolon in Ross’s place, casting Arthur would use my one spell for that turn. I’d favor the original against decks that chain spells and the new version when opponents attack frequently or use a lot of targeted removal.

**Three checks, one point each**

- Explains the cost of removing the entire spell-limit package, including why the original plan lets Arthur keep developing while faster opponents are constrained.
- Explains a concrete benefit from at least two different additions with accurate mechanisms. Naming the cards or calling them value engines is insufficient.
- Gives a specific sequence or matchup in which the swap changes play, and connects the choice of version to that difference. A different valid example earns the point.

**Grading note.** Either preference can earn all three points. Canonist restricts nonartifact spells. Gyatso needs another creature you control to be targeted. Arthur’s delayed return does not target. Airbending lets the owner cast the card later for two mana. It does not bring the creature back automatically.

### Q14 · Early enablers versus expensive hits

> Remove Knight of the White Orchid and Loyal Warhound. Add Duplicant and Meteor Golem. Compare the original deck with this version, changing only the indicated cards. What improves, what gets worse, and how would the change affect a typical game? Give one concrete example. Explain when you would prefer each version.

**Example answer.** The creature count is unchanged, so a random six from the starting list is just as likely to contain a creature. Against good targets, Arthur can now turn two more slots into immediate removal. The same cards are much harder to use in an opening hand. I lose two potential sources of catch-up mana and two cheap partners, so a stronger trigger can come later or never happen on schedule.

**Three checks, one point each**

- Distinguishes the unchanged chance of seeing any creature in a random six from the potentially higher impact of the new hits.
- Explains that losing cheap attackers and conditional ramp can delay the first useful Arthur attack.
- Contrasts a concrete draw with an Arthur hit, such as a costly Golem stranded in hand versus free removal during combat.

**Grading note.** The new creatures give more expensive options. They do not increase the initial creature count, and they are less appealing when there are no worthwhile targets.

### Q15 · A removal spell versus a removal creature

> Replace Loran of the Third Path with Invoke the Divine. Compare the original deck with this version, changing only the indicated cards. What improves, what gets worse, and how would the change affect a typical game? Give one concrete example. Explain when you would prefer each version.

**Example answer.** Both cost three mana and can answer an artifact or enchantment. Invoke lets me act at instant speed, gain life and destroy a Torpor Orb already in play. That Orb would suppress Loran’s removal trigger. In an ordinary game, Loran gives me a body that can attack with Arthur, appears among his hits and can remove multiple permanents over time through blink. I would weigh that flexibility against how often I need a reliable answer from hand.

**Three checks, one point each**

- Identifies a benefit of the instant, such as responding on another turn or working through effects that suppress creature entry triggers.
- Explains the cost of losing a creature that can attack with Arthur or be put onto the battlefield by him.
- Demonstrates the tradeoff in a concrete position, such as recurring Loran across several turns versus needing to remove Torpor Orb immediately.

**Grading note.** Torpor Orb is one illustration. Credit any valid example involving timing or repetition.

### Q16 · More cards versus faster wins

> Remove Moonshaker Cavalry and Terror of the Peaks. Add Cloudblazer and Sphinx of Uthuun. Compare the original deck with this version, changing only the indicated cards. What improves, what gets worse, and how would the change affect a typical game? Give one concrete example. Explain when you would prefer each version.

**Example answer.** The new creatures provide resources as soon as they enter, and blinking them can refill my hand. I lose a surprise team-wide burst with flying and a way to turn later entries into direct damage. If I already control the board, the next Arthur attack may draw cards while leaving all three opponents alive. Ancient Gold Dragon and Elesh Norn can still help me win, and extra cards can help find them, but I have fewer immediate ways to convert a favorable position into lethal damage.

**Three checks, one point each**

- Recognizes the value of repeated card acquisition, recovery or finding remaining payoffs.
- Explains the loss of burst combat damage and damage from later creature entries.
- Connects that loss to a plausible delay in finishing from a strong board, while allowing for remaining win conditions or extra draws.

**Grading note.** Better card access can offset part of the loss. The swap alone cannot establish an exact win rate or number of extra turns.

### Q17 · Keeping a new hit versus reusing an established board

> Remove Ephemerate and Cloudshift. Add Teleportation Circle and Conjurer's Closet. Compare the original deck with this version, changing only the indicated cards. What improves, what gets worse, and how would the change affect a typical game? Give one concrete example. Explain when you would prefer each version.

**Example answer.** If I already control Highcliff Felidar, a repeatable end-step blink can keep clearing opposing threats without another card each turn. But if Arthur finds Felidar this combat, his return happens before those engines trigger. They cannot keep it by themselves. I also lose two cheap ways to protect a creature immediately and spend more mana setting up. I’d prefer the new engines on an established board and the instants when I need to keep a fresh hit.

**Three checks, one point each**

- Recognizes the repeatable value of blinking established creatures.
- Explains why the end-step triggers occur too late to save a fresh Arthur hit on their own.
- Illustrates the timing consequence in play, such as the same creature already in play versus newly found, or needing cheap protection during combat.

**Grading note.** Other cards in the deck can still retain a fresh hit. A blink that exiles during combat and returns at the end step works differently from a blink that first triggers at the end step.

## Worked grading examples

**Q03 and Arthur’s trigger.** A comparison of Knight and Eidolon can earn full credit without restating Arthur’s trigger. Flag an incorrect explanation of the trigger as a factual error. Arthur must attack alongside at least one other creature, and either Knight or Eidolon can serve as that attacker. Apply the factual multiplier once. Lower the strategy grade only if the error undermines the comparison.

The point values in parentheses are criterion credits before the factual adjustment. For a one-check question with a flag, the arrow shows the final score.

| Check | What the answer explains | Decision | Why |
|---|---|---|---|
| P01 | Play a cheap creature early so it can attack with Arthur. | F (1) | Preparing a partner is explicit. No timing phrase is needed. |
| P01 | Accelerate into Arthur to attack immediately with haste. | F (1) | This is the other accepted route. No separate mention of a partner is needed. |
| P02 | This deck starts slowly. Knight helps reach Arthur sooner while Eidolon slows the table. | F (1) | The main idea is how to catch up. |
| P06 | Blink Gearhulk each turn to remove one creature from each opponent. | P (0.5) | Repetition is clear. The effect on rebuilding is missing. |
| P06 | This reusable removal engine clears the threats as fast as creature decks deploy them. They must disrupt it to build a board. | F (1) | The opponent’s constraint is clear without naming a card. |
| P07 | Without a payoff the board struggles to finish. Several big creatures pile up in hand and mana usually covers one each turn. | F (1) | The two required constraints may be stated separately. |
| P07 | This board deals too little damage without a finisher. I can usually afford one large threat a turn, so I build pressure slowly. | F (1) | The mana bottleneck suffices without describing the cards accumulating. |
| S01 | Swinging with most of the board leaves me exposed. Several players chip away until a wide attack kills me. | F (0.5) | A concrete sequence suffices. Neither lifegain nor Arthur’s delayed return is a mandatory detail. |
| Q08 | My small creatures can clear blockers but hit for very little. With three opponents near 40, I need several attacks unless I find a way to boost the whole team. | F (1) | The answer connects the deck’s damage output to the time needed to win. |
| Q08 | I’m ahead, but I might need a few more turns. | P (0.5) | The estimate lacks a reason specific to the deck and the opponents’ life totals. |
| Q10 | I cast Arthur on time. Several attacks later, a one-sided wipe leaves me at 6 life with two expensive creatures Arthur returned to my hand. I can afford only one blocker. An opponent swings with three 3/3s, so I take 6 and lose. | F (1) | The opponent exploits the mana shortage before I can rebuild. |
| Q11 | Attacking leaves few blockers. A player loses at zero life. | P (0.5) | The response stops short of showing how several rounds lead to a lethal attack. |
| Q12 | Keep Knight back and block to survive at four. Arthur attacking alone still puts Lord of Change into combat. | P (0.5) with flag → 0.25/1 | The line survives, but the explanation gets the trigger wrong. |
| Q11 | Several opponents chip away at my tapped board and finish me with a wide attack. Arthur leaves me an untapped blocker every time he triggers. | P (0.5) with flag → 0.25/1 | The loss sequence is sound. The false blocker changes the defensive explanation. |
| Q12 | Sending both leaves no blockers when Lord of Change goes back to hand, so I take a lethal 8. Arthur alone costs me the trigger, but Knight can block and I live at 4. | F (1) | The answer explains why one attack is lethal and what the safer line costs. |
| Q10 | An unblocked Ancient Gold Dragon hits a player. The answer uses the Dragon returning to hand to imply that the attack leaves no possible blockers, then describes a plausible loss. | P (0.5) with flag → 0.25/1 | Its tokens can block before a later wipe. Merely saying that the Dragon itself returns is accurate. |
| Q12 | Attack with both because the borrowed creature stays behind to block, so both lines are safe. | W (0) with flag → 0/1 | The recommendation is wrong under the stated conditions. |

A Q00 response with all F labels and an unrelated factual error earns 4.25/8.5. With two such errors it still earns 4.25/8.5. A response that never discusses an idea gets M for that idea. The absence of a required detail earns P when the explanation is otherwise useful. Only an omission that creates a false impression warrants an error flag.

## Reading the results

Report both the rubric subtotal and the final score for each question. For example, M, P, F, F on P07 gives 0, 0.5, 1 and 1 in rubric credit. If only the focused answer contains a factual mistake, that answer earns 0.5/1 and the other three answers keep their scores. Preserve reversals and compare the levels separately.

Record Arthur 2.6.5 and scoring policy `factual-half-v2` with each run. See the [version history](SCORING.md#version-history) for which answers need regrading when comparing earlier runs. P04 remains retired.

The four baseline observations come from one answer. The later questions share a deck and often the same cards. Avoid treating these results as independent decks. A directed answer shows what the model can do with that cue. It cannot establish what the model already knew when it wrote the original summary. Compare access modes separately.

## Card references

These references support the card interactions. Relative speed, difficulty closing and the expected effects of deck changes are judgments about this particular list.

**First attack and spell limits**

[Arthur, Marigold Knight](https://mtg.wtf/card/blc/41/Arthur-Marigold-Knight) · [Knight of the White Orchid](https://www.mtg.wtf/card/sld/1045/Knight-of-the-White-Orchid) · [Loyal Warhound](https://www.mtg.wtf/card/afr/23/Loyal-Warhound) · [Eidolon of Rhetoric](https://www.mtg.wtf/card/jou/10/Eidolon-of-Rhetoric) · [Archon of Emeria](https://mtg.wtf/card/znr/315/Archon-of-Emeria) · [Ethersworn Canonist](https://mtg.wtf/card/sld/2102/Ethersworn-Canonist)

**Control and timing**

[Highcliff Felidar](https://m.mtg.wtf/card/gn2/1/Highcliff-Felidar) · [Ephemerate](https://mtg.wtf/card/sld/2577/Ephemerate) · [Cloudshift](https://mtg.wtf/card/sld/2552/Cloudshift) · [Thassa, Deep-Dwelling](https://mtg.wtf/card/thb/71/Thassa-Deep-Dwelling) · [Riptide Gearhulk](https://www.mtg.wtf/card/dft/490/Riptide-Gearhulk) · [Teleportation Circle](https://mtg.wtf/card/afr/39/Teleportation-Circle) · [Conjurer's Closet](https://www.mtg.wtf/card/sld/2747b/Conjurers-Closet)

**Combat risk**

[Arthur, Marigold Knight](https://mtg.wtf/card/blc/41/Arthur-Marigold-Knight) · [Knight of the White Orchid](https://www.mtg.wtf/card/sld/1045/Knight-of-the-White-Orchid) · [Lord of Change](https://scryfall.com/search?q=%21%22Lord%20of%20Change%22)

**Replacement creatures in Q13**

[King T'Challa](https://mtg.wtf/card/msh/373a/King-T-Challa) · [Everett K. Ross, Hapless Attaché](https://mtg.wtf/card/msc/303/Everett-K-Ross-Hapless-Attache) · [Monk Gyatso](https://mtg.wtf/card/tle/81/Monk-Gyatso)

**Removal**

[Duplicant](https://www.mtg.wtf/card/fdc/255/Duplicant) · [Meteor Golem](https://www.mtg.wtf/card/fdn/256/Meteor-Golem) · [Loran of the Third Path](https://mtg.wtf/card/pbro/12p/Loran-of-the-Third-Path) · [Invoke the Divine](https://mtg.wtf/card/m19/16/Invoke-the-Divine) · [Torpor Orb](https://www.mtg.wtf/card/mb2/236/Torpor-Orb)

**Closing and card access**

[Moonshaker Cavalry](https://mtg.wtf/card/woe/325/Moonshaker-Cavalry) · [Terror of the Peaks](https://www.mtg.wtf/card/m21/164/Terror-of-the-Peaks) · [Ancient Gold Dragon](https://mtg.wtf/card/clb/3/Ancient-Gold-Dragon) · [Elesh Norn, Grand Cenobite](https://www.mtg.wtf/card/sld/209/Elesh-Norn-Grand-Cenobite) · [Cloudblazer](https://www.mtg.wtf/card/fdn/653/Cloudblazer) · [Sphinx of Uthuun](https://mtg.wtf/card/m12/76/Sphinx-of-Uthuun)
