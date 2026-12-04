import { nutritionLabels } from '../constants/nutrition-labels';
import { ChartLegendElement } from '../models/chart-legend-element';
import { NutritionSummary } from '../models/nutrition-result';

const MACROS = [
  { key: 'carbs', color: 'rgb(105, 153, 174)' },
  { key: 'protein', color: 'rgb(139, 166, 96)' },
  { key: 'fat', color: 'rgb(201, 92, 82)' },
] as const;

export type MacroKey = (typeof MACROS)[number]['key'];
export const macroKeys: readonly MacroKey[] = MACROS.map(({ key }) => key);

export function hasMacroDistribution(nutrition: NutritionSummary): boolean {
  const { carbs, protein, fat } = nutrition;
  return (
    carbs.status === 'exact' &&
    protein.status === 'exact' &&
    fat.status === 'exact' &&
    carbs.value + protein.value + fat.value > 0
  );
}

export function buildNutritionLegend(
  nutrition: NutritionSummary,
): Record<string, ChartLegendElement> {
  const total = hasMacroDistribution(nutrition)
    ? (nutrition.carbs.value ?? 0) +
      (nutrition.protein.value ?? 0) +
      (nutrition.fat.value ?? 0)
    : null;
  return Object.fromEntries(
    MACROS.map(({ key, color }) => {
      const result = nutrition[key];
      const value = result.value;
      return [
        key,
        {
          displayName: nutritionLabels[key],
          color,
          value: result,
          valuePercentage:
            total === null || value === null ? null : (value / total) * 100,
        },
      ];
    }),
  );
}
