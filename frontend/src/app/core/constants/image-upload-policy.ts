import contract from '../api/generated/openapi.json';

const recipe =
  contract.paths['/recipe-image-uploads'].post['x-image-upload-policy'];
const foodstuff =
  contract.paths['/foodstuff-image-uploads'].post['x-image-upload-policy'];
if (
  JSON.stringify(recipe) !== JSON.stringify(foodstuff) ||
  typeof recipe.contentType !== 'string' ||
  typeof recipe.extension !== 'string' ||
  typeof recipe.minBytes !== 'number' ||
  typeof recipe.maxBytes !== 'number'
)
  throw new Error('Missing or inconsistent image upload policy');
export const imageUploadPolicy = recipe;
export const imageUploadHint = `Bitte ein ${imageUploadPolicy.extension.slice(1).toUpperCase()} zwischen ${imageUploadPolicy.minBytes} Byte und ${imageUploadPolicy.maxBytes / (1024 * 1024)} MiB auswählen.`;
