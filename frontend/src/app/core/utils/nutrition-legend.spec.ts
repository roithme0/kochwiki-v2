import { describe, expect, it } from 'vitest';
import { nutritionSummary } from '../../testing/nutrition.fixtures';
import { buildNutritionLegend, energyDistribution } from './nutrition-legend';

const exact = (value: number) => ({ status: 'exact' as const, value });
const summary = (
  kcal: number,
  carbs: number,
  protein: number,
  fat: number,
  fiber: number,
) =>
  nutritionSummary({
    kcal: exact(kcal),
    carbs: exact(carbs),
    protein: exact(protein),
    fat: exact(fat),
    fiber: exact(fiber),
  });

describe('nutrition energy shares', () => {
  it('uses recorded calories for ordered shares, including zero and overage', () => {
    const legend = buildNutritionLegend(summary(300, 10, 5, 3.5, 7));
    expect(Object.keys(legend)).toEqual(['carbs', 'protein', 'fat', 'fiber']);
    expect(
      Object.values(legend).map(
        (row) => Math.round(row.valuePercentage! * 10) / 10,
      ),
    ).toEqual([13.3, 6.7, 10.5, 4.7]);
    expect(
      buildNutritionLegend(summary(300, 0, 5, 3.5, 7))['carbs'].valuePercentage,
    ).toBe(0);
    expect(
      Object.values(buildNutritionLegend(summary(10, 10, 5, 3.5, 7))).reduce(
        (sum, row) => sum + row.valuePercentage!,
        0,
      ),
    ).toBeGreaterThan(100);
  });

  it.each([
    {
      name: 'residual',
      input: summary(100, 1.234, 2, 3, 4),
      weights: [4.936, 8, 27, 8, 52.064],
    },
    {
      name: 'equality',
      input: summary(47, 1, 2, 3, 4),
      weights: [4, 8, 27, 8],
    },
    {
      name: 'floating equality',
      input: summary(0.058, 0.001, 0, 0.006, 0),
      weights: [0.004, 0, 0.054, 0],
    },
    {
      name: 'small residual',
      input: summary(0.0580000001, 0.001, 0, 0.006, 0),
      weights: [0.004, 0, 0.054, 0, 0.0000000001],
    },
    { name: 'overage', input: summary(10, 1, 2, 3, 4), weights: [4, 8, 27, 8] },
  ])('retains unrounded weights for $name', ({ input, weights }) => {
    const slices = energyDistribution(input)!;
    expect(slices).toHaveLength(weights.length);
    if (weights.length === 5) expect(slices[4].color).toBe('transparent');
    slices.forEach((slice, index) =>
      expect(slice.weight).toBeCloseTo(weights[index], 12),
    );
  });

  it.each(['kcal', 'carbs', 'protein', 'fat', 'fiber'] as const)(
    'hides shares when %s is incomplete',
    (key) => {
      for (const result of [
        { status: 'unknown' as const, value: null },
        { status: 'minimum' as const, value: 1 },
      ]) {
        const value = { ...summary(100, 1, 2, 3, 4), [key]: result };
        expect(energyDistribution(value)).toBeNull();
        expect(
          Object.values(buildNutritionLegend(value)).every(
            (row) => row.valuePercentage === null,
          ),
        ).toBe(true);
      }
    },
  );

  it('hides shares for zero calories', () => {
    expect(energyDistribution(summary(0, 1, 2, 3, 4))).toBeNull();
  });
});
