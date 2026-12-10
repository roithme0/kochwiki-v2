import { describe, expect, it } from 'vitest';
import {
  conversationProposal,
  conversationRecipe,
} from '../../testing/conversation.fixtures';
import {
  mapConversationArtifact,
  recipeArtifact,
} from './recipe-conversation-contract';

describe('recipe category artifacts', () => {
  it('projects supplied and null foodstuff categories', () => {
    const recipe = conversationRecipe();
    const ingredient = recipe.ingredients[0];
    const payload = recipeArtifact('recipe', 'Recipe', {
      ...recipe,
      ingredients: [
        {
          ...ingredient,
          foodstuff: { ...ingredient.foodstuff, category: 'FROZEN' },
        },
        {
          ...ingredient,
          index: 2,
          foodstuff: { ...ingredient.foodstuff, category: null },
        },
      ],
    }).payload as { ingredients: { foodstuff: { category: string | null } }[] };
    expect(payload.ingredients[0].foodstuff.category).toBe('FROZEN');
    expect(payload.ingredients[1].foodstuff.category).toBeNull();
  });

  it('accepts null categories and rejects omitted or invalid categories', () => {
    const artifact = conversationProposal();
    const payload = structuredClone(artifact.content.payload) as {
      ingredients: { foodstuff: { category?: string | null } }[];
    };
    delete payload.ingredients[0].foodstuff.category;
    const mapped = (categoryPayload: typeof payload) =>
      mapConversationArtifact({
        ...artifact,
        content: { ...artifact.content, payload: categoryPayload },
      });
    expect(mapped(payload).type).toBe('kochwiki-unsupported');
    payload.ingredients[0].foodstuff.category = null;
    expect(mapped(payload).type).toBe('kochwiki-recipe');
    payload.ingredients[0].foodstuff.category = 'WRONG';
    expect(mapped(payload).type).toBe('kochwiki-unsupported');
  });
});
