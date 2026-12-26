# Foodstuffs

Foodstuffs are user-owned catalogue entries used by [recipes](recipes.md) as ingredients.

## Glossary

| Term | Meaning |
| --- | --- |
| Foodstuff (`Foodstuff`, Lebensmittel) | A named food or product with a unit, optional category, brand and descriptive details, nutrition values, and image. |
| Brand (`brand`, Marke) | Optional manufacturer or product brand distinguishing a foodstuff. |
| Details (`details`) | Optional state or variety of the catalogue item, such as peeled/raw potatoes or green/spicy peppers. |
| Unit (`unit`, Einheit) | How an ingredient amount is measured: grams (`G`, g), millilitres (`ML`, ml), or pieces (`PIECE`, Stk.). |
| Category (`category`, Kategorie) | An optional shopping category used to order [recipe ingredients](recipes.md#ingredient-order). |
| Nutrition values (Nährwerte) | Energy (`kcal`) and amounts of carbohydrate (`carbs`), protein (`protein`), fat (`fat`), and dietary fiber (`fiber`, grams). Each value may be unknown independently. |
| Nutrition basis | Values apply per 100 g, per 100 ml, or per piece, according to the foodstuff's unit. |

## Important distinctions

- A foodstuff describes the catalogue item; an [ingredient](recipes.md#glossary) records how much of it a recipe version uses.
- A name and brand combination is unique within each owner's catalogue. A blank brand is treated as unknown for this check.
- Details describe the catalogue item for selection and nutrition research. Put recipe-specific preparation actions in recipe instructions.
- Set a category in the foodstuff form or select “Ohne Kategorie” to clear it. The catalogue stays alphabetical.
- Each known nutrition value, including zero, has its own nutrient row. Unknown values have no row and are returned as `null` in foodstuff responses.
- Each nutrient row can carry one complete citation with an absolute HTTP or HTTPS source URL, the date consulted, a source category (manufacturer, retailer, or third party), and a flag indicating whether the value is estimated.
- Manual edits save changed values without citations and remove the rows for explicitly cleared values. Omitted values and values equal at stored precision retain their citations.
- The nutrition chart uses the foodstuff's nutrition basis to estimate [energy shares](recipes.md#energy-shares).
- Lists, selection, and personal AI search are scoped to the user's catalogue. Only the owner can modify, delete, or use an entry in a recipe they author.
- Signed-in users can read another user's foodstuff by its detail URL or through a recipe that uses it. These entries are read-only.
- Recipe versions reference the owner's live catalogue entries. See [nutrition per serving](recipes.md#nutrition-per-serving) for how versions use current values.
- A foodstuff cannot be deleted while any recipe version references it.

## Nutrition source categories

Source categories describe how directly the evidence applies to a particular foodstuff. For branded products, use this order when evaluating evidence for each nutrient.

1. **Manufacturer.** The manufacturer's nutrition information for the exact product is the strongest evidence.
2. **Retailer.** A retailer listing for the exact product is a strong secondary source. Its data may differ from the manufacturer's information.
3. **Third party.** A reference such as the Bundeslebensmittelschlüssel (BLS) can provide high-quality nutrition data for a comparable food. How closely that food matches the branded product is less certain. A value taken from a comparable food is an estimate for the branded product.

A foodstuff can have citations from several categories. For example, carbohydrate, protein, and fat can cite the manufacturer while fiber cites a retailer or a comparable BLS entry. Each nutrient stores its own source category and estimate flag.
