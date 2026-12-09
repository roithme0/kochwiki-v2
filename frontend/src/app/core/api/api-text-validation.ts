import type { ValidatorFn } from '@angular/forms';
import { toJSONSchema } from 'zod/mini';
import type { ZodMiniType } from 'zod/mini';

// Match Python's str.strip() whitespace, including U+001C through U+001F.
const apiBoundaryWhitespace = new RegExp(
  String.raw`^[\p{White_Space}\u001c-\u001f]+|[\p{White_Space}\u001c-\u001f]+$`,
  'gu',
);

export function trimApiWhitespace(value: string): string {
  return value.replace(apiBoundaryWhitespace, '');
}

export function getTextLimits(
  field: ZodMiniType,
  required: boolean,
): { min: number; max: number } {
  const schema = toJSONSchema(field);
  const stringSchema =
    schema.type === 'string'
      ? schema
      : schema.anyOf?.find((option) => option.type === 'string');
  if (
    stringSchema?.maxLength === undefined ||
    (required && stringSchema.minLength === undefined)
  )
    throw new Error('Missing write text constraints');
  return { min: stringSchema.minLength ?? 0, max: stringSchema.maxLength };
}

export function textValidator(
  min: number,
  max: number,
  required: boolean,
): ValidatorFn {
  return (control) => {
    const value: unknown = control.value;
    if (value === null || value === '')
      return required ? { required: true } : null;
    if (typeof value !== 'string' || value.includes('\0'))
      return { invalidText: true };
    const length = Array.from(trimApiWhitespace(value)).length;
    return length < min || length > max ? { invalidText: true } : null;
  };
}
