import {
  getStringMaxLength,
  trimApiWhitespace,
} from '../../core/api/api-text-validation';
import {
  zFoodstuffCreate,
  zFoodstuffUpdate,
} from '../../core/api/generated/zod.gen';

export const createDetailsMaxLength = getStringMaxLength(
  zFoodstuffCreate.shape.details,
);
export const updateDetailsMaxLength = getStringMaxLength(
  zFoodstuffUpdate.shape.details,
);

export function normalizeFoodstuffDetails(value: string | null): string | null {
  return value === null ? null : trimApiWhitespace(value) || null;
}
