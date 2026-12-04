import type { NutritionValues } from '../models/nutrition-values';

export const nutritionLabels = {
  kcal: 'Kalorien',
  carbs: 'Kohlenhydrate',
  protein: 'Protein',
  fat: 'Fett',
  fiber: 'Ballaststoffe',
} satisfies Record<keyof NutritionValues, string>;
