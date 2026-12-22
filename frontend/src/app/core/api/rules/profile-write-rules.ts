import { getTextLimits } from '../validation/api-text-validation';
import { zProfileUpdate } from '../generated/zod.gen';

export const noteLimit = getTextLimits(
  zProfileUpdate.shape.agent_note,
  false,
).max;
