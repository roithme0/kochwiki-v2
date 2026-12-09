# Recipes

## Glossary

| Term | Meaning |
| --- | --- |
| Recipe lineage (`RecipeLineage`) | The stable identity grouping all versions of one recipe, owned by its creator. Ownership applies to every version. |
| Recipe version (`RecipeVersion`, Rezeptversion) | A saved snapshot of the recipe with its own identity, ingredients, steps, serving count, and optional preparation time and image. |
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

- Creating a recipe creates a lineage and its first active version. The signed-in creator owns the lineage.
- Publishing an edit to the active version creates a new active version; the previous one becomes historical.
- Publishing a draft makes that same version active; the previous active version becomes historical. Other drafts remain drafts.
- Proposals are private to their creator. Creating, refining, and saving a proposal requires ownership of the source lineage.
- Saving a proposal creates a draft in the source lineage and adds any temporary foodstuffs to the owner's [catalogue](foodstuffs.md). Unsaved proposals are lost on backend restart.

## Serving display

The recipe editor sets the authored serving count used to calculate nutrition per serving. On saved recipes and conversation previews, changing displayed servings scales the displayed ingredient amounts only. Editing a recipe or saving a proposal uses the authored amounts and serving count.

## Nutrition per serving

Ingredient contributions use the [foodstuff nutrition basis](foodstuffs.md#glossary), are summed, then divided by servings. Each nutrition field has its own completeness status:

| Status | Meaning |
| --- | --- |
| `exact` | Every ingredient has a known value for this field. |
| `minimum` | Only some ingredients have known values; the result is their subtotal per serving. |
| `unknown` | No ingredient has a known value, or there are no ingredients. |

`exact` describes how complete the recorded values are. Calculations use the recipe owner's current foodstuffs, including for historical versions.
