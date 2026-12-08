# Brief: per-step ingredient amounts for Clousto cook cards

You are writing DATA, not code. For each assigned recipe you read one input file and write one annotation file. Nothing else: no database, no network, no other files.

Folder: <cards_dir> (an export of the cards: in/<id>.json per card, see merge.py)
- Input:  `in/<id>.json` has the card's ingredient list (`ingredients_card`: qty, item, prep), `prep` (strings) and `steps` (index + text). It also carries the recipe's verbatim `method_ingredients` list (the `## Ingredients` section of the written method), `ingredients_oneliner`, `adaptations` and `servesNote`.
- Output: `out/<id>.json`.
- Worked example, finished and validated: `out/chilli-con-carne.json` against `in/chilli-con-carne.json`. Read both before you start.
- Validator: `python3 -I validate.py . <id> [<id> ...]`, run from the folder. It must report 0 errors for every card you write.

## Why this exists
Karl cooks from cook mode on his phone. He doesn't measure up front. He keeps the spice pot, jar or bag beside him and measures at the step that uses it. So every time a step or prep line mentions an ingredient, the app will show that step's amount in brackets right after the mention, e.g. "Add the cumin (2 tsp) and cinnamon (½ tsp)". You are writing those amounts.

## Output shape
```json
{
  "id": "<recipe id>",
  "steps": { "<step index>": [ {"at": "<exact text>", "q": "<amount>"}, ... ] },
  "prep":  { "<prep index>": [ ... ] },
  "flags": [ "<anything you could not derive reliably, one line each>" ]
}
```
- `at` is an **exact, case-sensitive substring** of that step's (or prep line's) text: the words that name the ingredient. The bracket is inserted right after it. It must not contain or cut through HTML tags (`<b>`, `</b>`). If the text is inside bold, choose words inside the bold run.
- If the same words occur more than once in one text and you mean a later one, add `"n": 2` (or 3…), the 1-based occurrence. Annotating each occurrence separately is how you cover repeated mentions.
- `q` is the amount **for that step**, plain text, **no brackets** (the app adds them). Use the card's own units and wording style: "2 tsp", "250 g", "1, diced", "2 × 400 g", "½ lime", "1½–3 tsp".
- Skip indexes with nothing to annotate.

## The rules (Karl's, and they are strict)
1. **Every mention, every ingredient.** That includes meat, fish, veg, anything already prepped, stock, water named as an ingredient, oil, butter, salt. Karl, verbatim intent: don't do it just for the ones where it makes sense, do it for all of them. Group mentions ("all the spices", "the veg", "the dressing ingredients") get a `q` listing each constituent with its amount, as in the example.
2. **The amount for THAT step, not the recipe total.** If the mince goes in in thirds, "A third of the mince" is 250 g; when it all goes back later, say "all 750 g, browned". "Half the lime" is "½ lime", and the rest of it later is "the other ½ lime". Work splits out from the step's own words plus the card and the method.
3. **Never invent and never show 0.** If the card and the method give no number: "to taste", "to serve" or "a splash" where the text itself says so; otherwise "no amount on card". If you can't work out a split share from what is written, don't guess. Use "no amount on card" for that mention AND add a line to `flags` naming the step and ingredient.
4. **Where the text already states the amount right at the mention** ("1 tsp oil", "35 g rice", "a pinch of salt", "¾ tsp salt"), don't annotate that mention. It would only repeat itself.
5. **A mention that says the ingredient is NOT used now** ("Do not season the meat yet", "salt draws water out") gets no bracket. Pronouns ("them", "it") are not mentions.
6. **Card vs method disagreement.** The card's `ingredients_card` is what the cook mode shows and wins for totals. If the method's `## Ingredients` list disagrees in a way that matters for a step amount, use the card and add a `flags` line.
7. **Don't edit the step text.** You only point at it. Don't reword `at` to fit; copy it exactly.

## Finish
- Run the validator on every card you wrote and fix every ERROR. WARN lines about un-annotated ingredients mean go back and check. If the ingredient truly is never mentioned in any step or prep text, it can stay unannotated: say so in `flags` ("garnish X never named in a step").
- Reply with one line per card: id, number of annotations, number of flags, and the flags themselves. Nothing else.
