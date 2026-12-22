import { describe, expect, it } from 'vitest';
import {
  servingsMin,
  servingsMax,
} from '../../core/api/rules/recipe-write-rules';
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

describe('draft nutrition eligibility', () => {
  it.each([
    { name: 'minimum', value: servingsMin, valid: true },
    { name: 'maximum', value: servingsMax, valid: true },
    { name: 'below minimum', value: servingsMin - 1, valid: false },
    { name: 'above maximum', value: servingsMax + 1, valid: false },
    { name: 'fraction', value: 1.5, valid: false },
    { name: 'missing', value: null, valid: false },
  ])('handles $name servings', ({ value, valid }) => {
    expect(calculateDraftNutrition([], value, []).status).toBe(
      valid ? 'ready' : 'invalid',
    );
  });

  it.each([
    { name: 'invalid amount', foodstuffId: 1, amount: -1 },
    { name: 'invalid ID', foodstuffId: 0, amount: 100 },
    { name: 'missing amount', foodstuffId: 1, amount: null },
    { name: 'missing ID', foodstuffId: null, amount: 100 },
  ])('does not add nutrition from $name', ({ foodstuffId, amount }) => {
    const foodstuffs = [
      foodstuffSummary({ id: 1, kcal: 100 }),
      foodstuffSummary({ id: 0, kcal: 900 }),
    ];
    const baseline = calculateDraftNutrition(
      [{ foodstuffId: 1, amount: 100 }],
      1,
      foodstuffs,
    );
    const mixed = calculateDraftNutrition(
      [
        { foodstuffId: 1, amount: 100 },
        { foodstuffId, amount },
      ],
      1,
      foodstuffs,
    );
    expect(baseline.status).toBe('ready');
    expect(mixed.status).toBe('ready');
    if (baseline.status === 'ready' && mixed.status === 'ready') {
      expect(mixed.nutrition.kcal.value).toBe(baseline.nutrition.kcal.value);
    }
  });
});

describe('mixed nutrition completeness', () => {
  it('distinguishes exact, minimum, and unknown totals', () => {
    const result = calculateDraftNutrition(
      [
        { foodstuffId: 1, amount: 100 },
        { foodstuffId: 2, amount: 100 },
      ],
      1,
      [
        foodstuffSummary({ id: 1, kcal: 100, protein: 10 }),
        foodstuffSummary({ id: 2, kcal: 200 }),
      ],
    );
    expect(result.status).toBe('ready');
    if (result.status === 'ready') {
      expect(result.nutrition.kcal).toEqual({ status: 'exact', value: 300 });
      expect(result.nutrition.protein).toEqual({
        status: 'minimum',
        value: 10,
      });
      expect(result.nutrition.fiber).toEqual({
        status: 'unknown',
        value: null,
      });
    }
  });
});
