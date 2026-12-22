import { FormControl } from '@angular/forms';
import { describe, expect, it } from 'vitest';
import cases from '../../../../../../test-fixtures/form-text-normalization.json';
import { normalizeFoodstuffDetails } from '../../../foodstuffs/models/foodstuff-details';
import { getTextLimits, trimApiWhitespace } from './api-text-validation';
import { textValidator } from './api-text-validation';
import {
  zFoodstuffCreate,
  zFoodstuffUpdate,
  zRecipeVersionWrite,
  zStepWrite,
} from '../generated/zod.gen';

const fields = [
  {
    name: 'foodstuff create name',
    rule: zFoodstuffCreate.shape.name,
    required: true,
  },
  {
    name: 'foodstuff edit name',
    rule: zFoodstuffUpdate.shape.name,
    required: true,
  },
  {
    name: 'foodstuff create brand',
    rule: zFoodstuffCreate.shape.brand,
    required: false,
  },
  {
    name: 'foodstuff edit brand',
    rule: zFoodstuffUpdate.shape.brand,
    required: false,
  },
  {
    name: 'foodstuff create details',
    rule: zFoodstuffCreate.shape.details,
    required: false,
  },
  {
    name: 'foodstuff edit details',
    rule: zFoodstuffUpdate.shape.details,
    required: false,
  },
  { name: 'recipe name', rule: zRecipeVersionWrite.shape.name, required: true },
  {
    name: 'step description',
    rule: zStepWrite.shape.description,
    required: true,
  },
];

describe.each(fields)('$name text contract', ({ rule, required }) => {
  const { min, max } = getTextLimits(rule, required);
  const validate = textValidator(min, max, required);
  it.each(cases)('$name', ({ input, required: expectedRequired, optional }) => {
    const expected = required ? expectedRequired : optional;
    const error = validate(new FormControl(input));
    if (input.includes('\0') || (required && expected === null))
      expect(error).not.toBeNull();
    else {
      expect(error).toBeNull();
      expect(
        required ? trimApiWhitespace(input) : normalizeFoodstuffDetails(input),
      ).toBe(expected);
    }
  });

  it('accepts normalized Unicode bounds and rejects one code point beyond', () => {
    const minimum = 'x'.repeat(Math.max(1, min));
    const maximum = 'x'.repeat(max - 1) + '🍎';
    for (const value of [minimum, maximum]) {
      const padded = `\u0085${value} `;
      expect(validate(new FormControl(padded))).toBeNull();
      expect(
        required
          ? trimApiWhitespace(padded)
          : normalizeFoodstuffDetails(padded),
      ).toBe(value);
    }
    expect(validate(new FormControl(`${maximum}x`))).not.toBeNull();
    if (required) expect(validate(new FormControl(''))).not.toBeNull();
  });
});
