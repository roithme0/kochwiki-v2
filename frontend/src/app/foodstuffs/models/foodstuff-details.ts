import { trimApiWhitespace } from '../../core/api/validation/api-text-validation';

export function normalizeFoodstuffDetails(value: string | null): string | null {
  return value === null ? null : trimApiWhitespace(value) || null;
}
