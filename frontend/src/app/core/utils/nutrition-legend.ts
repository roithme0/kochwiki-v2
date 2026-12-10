import { nutritionLabels } from '../constants/nutrition-labels';
import { ChartLegendElement } from '../models/chart-legend-element';
import { NutritionSummary } from '../models/nutrition-result';

const MACROS = [
  { key: 'carbs', color: 'rgb(105, 153, 174)', factor: 4 },
  { key: 'protein', color: 'rgb(139, 166, 96)', factor: 4 },
  { key: 'fat', color: 'rgb(201, 92, 82)', factor: 9 },
  { key: 'fiber', color: 'rgb(125, 125, 125)', factor: 2 },
] as const;

export type MacroKey = (typeof MACROS)[number]['key'];
export const macroKeys: readonly MacroKey[] = MACROS.map(({ key }) => key);
export interface EnergySlice {
  weight: number;
  color: string;
}

export function energyDistribution(
  nutrition: NutritionSummary,
): EnergySlice[] | null {
  if (
    nutrition.kcal.status !== 'exact' ||
    nutrition.kcal.value <= 0 ||
    MACROS.some(({ key }) => nutrition[key].status !== 'exact')
  )
    return null;
  const slices: EnergySlice[] = MACROS.map(({ key, factor, color }) => ({
    weight: (nutrition[key].value ?? 0) * factor,
    color,
  }));
  const total = slices.reduce((sum, slice) => sum + slice.weight, 0);
  const remaining = nutrition.kcal.value - total;
  const tolerance = Number.EPSILON * Math.max(nutrition.kcal.value, total) * 4;
  if (remaining > tolerance)
    slices.push({ weight: remaining, color: 'transparent' });
  return slices;
}

export function buildNutritionLegend(
  nutrition: NutritionSummary,
): Record<string, ChartLegendElement> {
  const slices = energyDistribution(nutrition);
  const kcal = nutrition.kcal.value;
  return Object.fromEntries(
    MACROS.map(({ key, color }, index) => [
      key,
      {
        displayName: nutritionLabels[key],
        color,
        value: nutrition[key],
        valuePercentage:
          slices === null || kcal === null
            ? null
            : (slices[index].weight / kcal) * 100,
      },
    ]),
  );
}
