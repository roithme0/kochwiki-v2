import contract from '../generated/openapi.json';
import { parseDecimalRule } from '../validation/decimal-validation';
import type { DecimalRule } from '../validation/decimal-validation';

const schemas = contract.components.schemas;

const nutritionFields = ['kcal', 'carbs', 'protein', 'fat', 'fiber'] as const;
export const nutritionRules = Object.fromEntries(
  nutritionFields.map((field) => {
    const create = parseDecimalRule(
      schemas.FoodstuffCreate.properties[field].anyOf.find(
        (branch) => branch.type === 'number',
      ),
    );
    const update = parseDecimalRule(
      schemas.FoodstuffUpdate.properties[field].anyOf.find(
        (branch) => branch.type === 'number',
      ),
    );
    return [field, { create, update }];
  }),
) as Record<
  (typeof nutritionFields)[number],
  { create: DecimalRule; update: DecimalRule }
>;
