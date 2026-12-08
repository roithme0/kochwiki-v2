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

export function getStringMaxLength(field: ZodMiniType): number | undefined {
  const schema = toJSONSchema(field);
  const stringSchema =
    schema.type === 'string'
      ? schema
      : schema.anyOf?.find((option) => option.type === 'string');
  return stringSchema?.maxLength;
}

export function maxCodePointLengthValidator(
  getMaxLength: () => number | undefined,
  normalize: (value: string) => string | null = (value) => value,
): ValidatorFn {
  return (control) => {
    const value: unknown = control.value;
    const maxLength = getMaxLength();
    if (typeof value !== 'string' || maxLength === undefined) return null;

    const normalized = normalize(value);
    return normalized !== null && Array.from(normalized).length > maxLength
      ? { maxlength: true }
      : null;
  };
}
