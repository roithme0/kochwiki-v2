import { FormControl } from '@angular/forms';
import { describe, expect, it } from 'vitest';
import { decimalValidator, validDecimal } from './decimal-validation';
import { nutritionRules } from '../rules/foodstuff-write-rules';
import { amountRule } from '../rules/recipe-write-rules';

describe('decimal write rules', () => {
  it.each(
    Object.entries(nutritionRules).flatMap(([field, modes]) =>
      Object.entries(modes).map(([mode, rule]) => ({
        name: `${field} ${mode}`,
        rule,
      })),
    ),
  )('enforces $name boundaries and decimal precision', ({ rule }) => {
    expect(validDecimal(0, rule)).toBe(true);
    expect(validDecimal(rule.maximum, rule)).toBe(true);
    expect(validDecimal(rule.maximum + rule.multipleOf, rule)).toBe(false);
    expect(validDecimal(-rule.multipleOf, rule)).toBe(false);
    expect(validDecimal(rule.multipleOf / 10, rule)).toBe(false);
    expect(validDecimal(Infinity, rule)).toBe(false);
    expect(validDecimal(NaN, rule)).toBe(false);
  });

  it('enforces ingredient amount bounds and precision', () => {
    expect(validDecimal(0, amountRule)).toBe(false);
    expect(validDecimal(amountRule.multipleOf, amountRule)).toBe(true);
    expect(validDecimal(amountRule.maximum, amountRule)).toBe(true);
    expect(
      validDecimal(amountRule.maximum + amountRule.multipleOf, amountRule),
    ).toBe(false);
    expect(validDecimal(amountRule.multipleOf / 10, amountRule)).toBe(false);
    expect(validDecimal(Infinity, amountRule)).toBe(false);
  });

  it('handles binary modulo and exponent notation without rounding', () => {
    const rule = { minimum: 0, maximum: 100, multipleOf: 0.0001 };
    expect(validDecimal(0.3, rule)).toBe(true);
    expect(validDecimal(1e-4, rule)).toBe(true);
    expect(validDecimal(1e-5, rule)).toBe(false);
    const exponentRule = { minimum: 0, maximum: 100, multipleOf: 1e-7 };
    expect(validDecimal(1e-7, exponentRule)).toBe(true);
    expect(validDecimal(1e-8, exponentRule)).toBe(false);
    expect(decimalValidator(rule)(new FormControl(1e-5))).toEqual({
      invalidNumber: true,
    });
  });
});
