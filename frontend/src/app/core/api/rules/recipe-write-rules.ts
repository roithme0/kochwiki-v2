import contract from '../generated/openapi.json';
import { parseDecimalRule } from '../validation/decimal-validation';
import {
  zIngredientWrite,
  zRecipeVersionWrite,
  zStepWrite,
} from '../generated/zod.gen';
import { getTextLimits } from '../validation/api-text-validation';

const schemas = contract.components.schemas;

export const amountRule = parseDecimalRule(
  schemas.IngredientWrite.properties.amount,
);
export const ingredientMinIndex =
  schemas.IngredientWrite.properties.index.minimum;
export const stepMinIndex = schemas.StepWrite.properties.index.minimum;
export const ingredientLimit =
  schemas.RecipeVersionWrite.properties.ingredients.maxItems;
export const stepLimit = schemas.RecipeVersionWrite.properties.steps.maxItems;
export const stepDescriptionLimits = getTextLimits(
  zStepWrite.shape.description,
  true,
);
export const servingsMin =
  schemas.RecipeVersionWrite.properties.servings.minimum;
export const servingsMax =
  schemas.RecipeVersionWrite.properties.servings.maximum;

const preptime = schemas.RecipeVersionWrite.properties.preptime.anyOf.find(
  (branch) => branch.type === 'integer',
);
if (
  !preptime ||
  typeof preptime.minimum !== 'number' ||
  typeof preptime.maximum !== 'number'
)
  throw new Error('Missing preptime constraints');

export const preptimeMin = preptime.minimum;
export const preptimeMax = preptime.maximum;

export const validServings = (value: unknown): value is number =>
  zRecipeVersionWrite.shape.servings.safeParse(value).success;
export const validFoodstuffId = (value: unknown): value is number =>
  zIngredientWrite.shape.foodstuffId.safeParse(value).success;
export const validPreptime = (value: unknown): boolean =>
  zRecipeVersionWrite.shape.preptime.safeParse(value).success;
