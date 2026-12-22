import { describe, expect, it } from 'vitest';
import { userEvent } from 'vitest/browser';
import {
  preptimeMin,
  preptimeMax,
  servingsMin,
  servingsMax,
} from '../../../core/api/rules/recipe-write-rules';
import { mountRecipeEditor } from './recipe-editor.test-helpers';

const contains = (value: object): unknown => expect.objectContaining(value);

async function replace(input: HTMLInputElement, value: string): Promise<void> {
  await userEvent.click(input);
  await userEvent.clear(input);
  if (value) await userEvent.type(input, value);
}

describe('recipe editor native number drafts', () => {
  it.each([
    {
      field: 'Portionen',
      minimum: servingsMin,
      maximum: servingsMax,
      property: 'servings',
    },
    {
      field: 'Zubereitungszeit',
      minimum: preptimeMin,
      maximum: preptimeMax,
      property: 'preptime',
    },
  ] as const)(
    'restores invalid $field drafts on blur',
    async ({ field, minimum, maximum, property }) => {
      const v = await mountRecipeEditor();
      const input = v.host.querySelector<HTMLInputElement>(
        `input[aria-label="${field}"]`,
      )!;
      for (const value of [minimum, maximum]) {
        await replace(input, String(value));
        v.fixture.detectChanges();
        await v.editor.onSubmit('publish');
        expect(v.submitted).toHaveBeenLastCalledWith(
          contains({
            recipeVersion: contains({ [property]: value }),
          }),
        );
      }
      v.submitted.mockClear();
      for (const value of [
        String(minimum - 1),
        String(maximum + 1),
        '1.5',
        '-',
      ]) {
        await replace(input, value);
        v.fixture.detectChanges();
        if (value === '-') expect(input.validity.badInput).toBe(true);
        const lastValid =
          property === 'servings'
            ? v.editor.recipeForm.controls.ingredientsFormGroup.controls
                .servings.value
            : v.editor.recipeForm.controls.preparationFormGroup.controls
                .preptime.value;
        input.blur();
        v.fixture.detectChanges();
        expect(input.value).toBe(String(lastValid ?? ''));
        await v.editor.onSubmit('publish');
        expect(v.submitted).toHaveBeenLastCalledWith(
          contains({ recipeVersion: contains({ [property]: lastValid }) }),
        );
      }
    },
  );

  it('submits cleared preparation time as null and increments by ten', async () => {
    const v = await mountRecipeEditor();
    const input = v.host.querySelector<HTMLInputElement>(
      'input[aria-label="Zubereitungszeit"]',
    )!;
    await replace(input, '20');
    v.fixture.detectChanges();
    expect(input.value).toBe('20');
    expect(
      v.editor.recipeForm.controls.preparationFormGroup.controls.preptime.value,
    ).toBe(20);
    await replace(input, '');
    v.fixture.detectChanges();
    await v.editor.onSubmit('publish');
    expect(v.submitted).toHaveBeenLastCalledWith(
      contains({
        recipeVersion: contains({ preptime: null }),
      }),
    );
    await replace(input, '20');
    v.fixture.detectChanges();
    const plus = v.host.querySelector<HTMLButtonElement>(
      'button[aria-label="Zubereitungszeit erhöhen"]',
    )!;
    await userEvent.click(plus);
    v.fixture.detectChanges();
    await v.editor.onSubmit('publish');
    expect(v.submitted).toHaveBeenLastCalledWith(
      contains({
        recipeVersion: contains({ preptime: 30 }),
      }),
    );
  });
});
