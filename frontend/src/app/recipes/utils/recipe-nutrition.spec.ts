import { describe, expect, it } from 'vitest';
import { foodstuffSummary } from '../../testing/foodstuff.fixtures';
import { calculateDraftNutrition } from './recipe-nutrition';

describe('calculateDraftNutrition', () => {
  it('calculates nutrition per serving for ingredients measured in grams', () => {
    const result = calculateDraftNutrition(
      [{ foodstuffId: 1, amount: 200 }],
      2,
      [foodstuffSummary({ id: 1, kcal: 120 })],
    );

    expect(result.status).toBe('ready');
    if (result.status === 'ready') {
      expect(result.nutrition.kcal).toEqual({ status: 'exact', value: 120 });
      expect(result.nutrition.protein).toEqual({
        status: 'unknown',
        value: null,
      });
    }
  });

  it('rejects zero servings', () => {
    expect(calculateDraftNutrition([], 0, [])).toEqual({ status: 'invalid' });
  });

  it('uses the expanded ingredient amount limit in draft nutrition', () => {
    const foodstuff = foodstuffSummary({ id: 1, kcal: 100 });
    for (const [amount, expected] of [
      [10000, { status: 'exact', value: 10000 }],
      [100000000, { status: 'unknown', value: null }],
    ] as const) {
      const result = calculateDraftNutrition([{ foodstuffId: 1, amount }], 1, [
        foodstuff,
      ]);
      expect(result.status).toBe('ready');
      if (result.status === 'ready')
        expect(result.nutrition.kcal).toEqual(expected);
    }
  });
});
