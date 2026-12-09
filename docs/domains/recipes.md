# Recipes

A recipe has a stable identity across versions. Each version contains ingredients, preparation steps, a serving count, and optionally a preparation time and image.

Recipe names and step descriptions are trimmed when submitted and must contain non-whitespace text.

## Glossary

| Term | Meaning |
| --- | --- |
| Recipe lineage (`RecipeLineage`) | The stable identity grouping all versions of one recipe, owned by its creator. Ownership applies to every version. |
| Recipe version (`RecipeVersion`, Rezeptversion) | A persisted recipe with its own content, identity, and state: `active`, `draft`, or `historical`. |
| Active version (`active`) | The currently published version of a lineage. |
| Draft (`draft`, Entwurf) | A persisted alternative within a lineage. It can be edited, published, or discarded. Multiple drafts may coexist. |
| Historical version (`historical`) | A formerly active version retained after another version replaces it. Its recipe content cannot be edited. |
| Ingredient (`Ingredient`, Zutat) | An ordered entry referencing a [foodstuff](foodstuffs.md) with a positive amount in that foodstuff's unit. A foodstuff occurs at most once per version. |
| Step (`Step`, Zubereitungsschritt) | An ordered preparation instruction belonging to a version. |
| Servings (`servings`, Portionen) | The number of portions produced by the ingredient amounts. A saved recipe version must have between 1 and 99 servings. |
| Preparation time (`preptime`) | Optional preparation duration from 1 to 999 minutes. |
| Proposal (`RecipeProposal`, Vorschlag) | An unsaved recipe suggestion tied to a source version. It may reference existing foodstuffs or define temporary ones. |
| Presentation | A view of recipe content enriched with resolved foodstuffs and calculated nutrition. Resolving it does not save a recipe. |

## Version lifecycle

- Creating a recipe requires a valid local session and creates a lineage owned by that user, with its active version. The server assigns ownership; recipe content cannot select an owner.
- Publishing an edit to the active version creates a new active version; the previous one becomes historical.
- Publishing a draft makes that same version active; the previous active version becomes historical. Other drafts remain drafts.
- Saving a proposal creates a draft in the source version's lineage and creates any temporary foodstuffs in the owner's [catalogue](foodstuffs.md). Saving does not publish it.
- Proposals are private to their creator. Creating, refining, and saving them requires ownership of the source recipe lineage.
- Proposals are held in memory and do not survive a backend restart. Persisted drafts do.

## Serving display

In the recipe editor, the servings control in **Zutaten** sets the saved number of portions. New recipes start at 2, and existing recipes start at their saved count. The control accepts whole numbers from 1 through 99. Invalid entries stay in the field when it loses focus and block saving until resolved. A valid count updates the editor's nutrition preview per serving while keeping the entered ingredient amounts.

Readers can adjust the displayed servings from 1 through 99 on saved recipes and conversation previews. The display control restores the last valid value when an invalid entry loses focus. Ingredient amounts scale from the authored quantities and serving count, using German number formatting with at most one decimal place. Positive amounts that round to zero appear as `< 0,1` with their unit.

Each card starts at the authored count and keeps its selection local. Reopening the card, replacing the saved recipe data, switching to a different conversation artifact, or changing the authored serving count resets the selection and clears any uncommitted input. When a conversation preview receives an updated snapshot of the same artifact with the same authored serving count, the card preserves the selection and any uncommitted input and scales the latest authored ingredients.

Serving adjustments only affect the display and require no server request. Recipe editing and proposal saving use the authored amounts and serving count. Preparation steps, preparation time, and nutrition per serving stay the same as the displayed serving count changes.

## Preparation time

The **Zubereitungszeit** control in the recipe editor starts empty for new recipes and shows the saved duration when editing. Authors can enter whole minutes from 1 through 999 or clear the field to remove the duration. Invalid entries stay in the field when it loses focus and block saving until resolved.

The plus and minus buttons move to the next multiple of ten in their direction and stop at the nearest bound. From an empty field, plus sets the duration to 10 minutes.

## Nutrition per serving

Ingredient contributions use the [foodstuff nutrition basis](foodstuffs.md#glossary), are summed, then divided by servings. Each nutrition field has its own completeness status:

| Status | Meaning |
| --- | --- |
| `exact` | Every ingredient has a known value for this field. |
| `minimum` | Only some ingredients have known values; the result is their subtotal per serving. |
| `unknown` | No ingredient has a known value, or there are no ingredients. |

`exact` describes completeness of the recorded data, not measurement accuracy. Calculations use the recipe owner's current foodstuffs, including for historical versions.
