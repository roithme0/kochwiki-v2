import type { ValidatorFn } from '@angular/forms';

export interface DecimalRule {
  minimum?: number;
  exclusiveMinimum?: number;
  maximum: number;
  multipleOf: number;
}

export function parseDecimalRule(schema: unknown): DecimalRule {
  if (typeof schema !== 'object' || schema === null)
    throw new Error('Missing numeric write constraints in OpenAPI');
  const rule = schema as Partial<DecimalRule>;
  if (
    typeof rule.maximum !== 'number' ||
    typeof rule.multipleOf !== 'number' ||
    rule.multipleOf <= 0 ||
    (typeof rule.minimum !== 'number' &&
      typeof rule.exclusiveMinimum !== 'number')
  )
    throw new Error('Missing numeric write constraints in OpenAPI');
  if (
    !/^1(?:e-\d+)?$/.test(rule.multipleOf.toString()) &&
    !/^0\.0*1$/.test(rule.multipleOf.toString())
  )
    throw new Error('Expected power-of-ten decimal quantum');
  return rule as DecimalRule;
}

export function validDecimal(
  value: unknown,
  rule: DecimalRule,
): value is number {
  if (
    typeof value !== 'number' ||
    !Number.isFinite(value) ||
    value > rule.maximum ||
    (rule.minimum !== undefined && value < rule.minimum) ||
    (rule.exclusiveMinimum !== undefined && value <= rule.exclusiveMinimum)
  )
    return false;
  const decimalPlaces = (n: number): number => {
    const [coefficient, exponent = '0'] = n.toString().toLowerCase().split('e');
    return Math.max(
      0,
      (coefficient.split('.')[1]?.length ?? 0) - Number(exponent),
    );
  };
  return decimalPlaces(value) <= decimalPlaces(rule.multipleOf);
}

export function decimalValidator(
  rule: DecimalRule,
  required = false,
): ValidatorFn {
  return (control) => {
    if (control.value === null || control.value === '')
      return required ? { required: true } : null;
    return validDecimal(control.value, rule) ? null : { invalidNumber: true };
  };
}
