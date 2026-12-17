import { describe, expect, it } from 'vitest';
import type { CdkDragDrop } from '@angular/cdk/drag-drop';
import type { FormGroup } from '@angular/forms';
import {
  ingredientLimit,
  ingredientMinIndex,
  stepLimit,
  stepMinIndex,
} from '../../../core/api/rules/recipe-write-rules';
import { foodstuffSummary } from '../../../testing/foodstuff.fixtures';
import { recipeVersionOut } from '../../../testing/recipe.fixtures';
import type { StepFormControls } from '../forms/recipe-preparation-form/recipe-preparation-form.component';
import { mountRecipeEditor } from './recipe-editor.test-helpers';

const contains = (value: object): unknown => expect.objectContaining(value);

describe('recipe editor collection limits', () => {
  it('caps ingredient selection and permits removing and adding again', async () => {
    const v = await mountRecipeEditor();
    for (let id = 1; id < ingredientLimit; id++)
      v.ingredients.addIngredient(foodstuffSummary({ id }), 1);
    v.ingredients.openFoodstuffSelectionDialog();
    expect(v.open).toHaveBeenCalledWith(
      expect.anything(),
      contains({
        data: {
          existingFoodstuffIds: Array.from(
            { length: ingredientLimit - 1 },
            (_, index) => index + 1,
          ),
        },
      }),
    );
    v.selection.next([
      foodstuffSummary({ id: 1 }),
      foodstuffSummary({ id: ingredientLimit }),
      foodstuffSummary({ id: ingredientLimit + 1 }),
    ]);
    v.fixture.detectChanges();
    expect(v.ingredients.ingredients.length).toBe(ingredientLimit);
    expect(
      v.ingredients.ingredients.getRawValue().map((row) => row.foodstuffId),
    ).toEqual(Array.from({ length: ingredientLimit }, (_, index) => index + 1));
    expect(
      v.host.querySelector<HTMLButtonElement>('.add-ingredient-button')!
        .disabled,
    ).toBe(true);
    v.ingredients.addIngredient(
      foodstuffSummary({ id: ingredientLimit + 2 }),
      1,
    );
    expect(v.ingredients.ingredients.length).toBe(ingredientLimit);
    v.ingredients.removeIngredient(0);
    v.ingredients.addIngredient(
      foodstuffSummary({ id: ingredientLimit + 2 }),
      1,
    );
    expect(v.ingredients.ingredients.length).toBe(ingredientLimit);
  });

  it('caps steps and permits removing and adding again', async () => {
    const v = await mountRecipeEditor();
    for (let i = 0; i < stepLimit; i++) v.preparation.addStep();
    v.fixture.detectChanges();
    expect(
      v.host.querySelector<HTMLButtonElement>(
        '.preparation-mat-step .add-button',
      )!.disabled,
    ).toBe(true);
    expect(v.host.textContent).toContain(`Maximal ${stepLimit}`);
    v.preparation.addStep();
    expect(v.preparation.steps.length).toBe(stepLimit);
    v.preparation.removeStep(0);
    v.preparation.addStep();
    expect(v.preparation.steps.length).toBe(stepLimit);
  });

  it('submits empty collections', async () => {
    const v = await mountRecipeEditor();
    await v.editor.onSubmit('publish');
    expect(v.submitted).toHaveBeenCalledExactlyOnceWith(
      contains({
        recipeVersion: contains({ ingredients: [], steps: [] }),
      }),
    );
  });

  it('maps indexes in displayed order after edits', async () => {
    const v = await mountRecipeEditor();
    for (const id of [1, 2, 3])
      v.ingredients.addIngredient(foodstuffSummary({ id }), id);
    v.ingredients.removeIngredient(1);
    v.ingredients.addIngredient(foodstuffSummary({ id: 4 }), 4);
    for (const description of ['first', 'second', 'third']) {
      v.preparation.addStep();
      v.preparation.steps
        .at(v.preparation.steps.length - 1)
        .controls.description.setValue(description);
    }
    v.preparation.removeStep(1);
    v.preparation.dropStep({ previousIndex: 1, currentIndex: 0 } as CdkDragDrop<
      FormGroup<StepFormControls>[]
    >);
    await v.editor.onSubmit('publish');
    expect(v.submitted).toHaveBeenCalledExactlyOnceWith(
      contains({
        recipeVersion: contains({
          ingredients: [
            { index: ingredientMinIndex, foodstuffId: 1, amount: 1 },
            { index: ingredientMinIndex + 1, foodstuffId: 3, amount: 3 },
            { index: ingredientMinIndex + 2, foodstuffId: 4, amount: 4 },
          ],
          steps: [
            { index: stepMinIndex, description: 'third' },
            { index: stepMinIndex + 1, description: 'first' },
          ],
        }),
      }),
    );
  });

  it.each([0, -1, 1.5, null])(
    'rejects invalid ingredient ID %s',
    async (id) => {
      const v = await mountRecipeEditor();
      v.ingredients.addIngredient(foodstuffSummary(), 1);
      v.ingredients.ingredients.at(0).controls.foodstuffId.setValue(id);
      await v.editor.onSubmit('publish');
      expect(v.submitted).not.toHaveBeenCalled();
    },
  );

  it('rejects duplicate IDs inserted into the form', async () => {
    const v = await mountRecipeEditor();
    v.ingredients.addIngredient(foodstuffSummary({ id: 1 }), 1);
    v.ingredients.addIngredient(foodstuffSummary({ id: 2 }), 1);
    v.ingredients.ingredients.at(1).controls.foodstuffId.setValue(1);
    await v.editor.onSubmit('publish');
    expect(v.submitted).not.toHaveBeenCalled();
  });

  it.each(['ingredients', 'steps'] as const)(
    'retains and can remove excess edit %s',
    async (collection) => {
      const version = recipeVersionOut({
        ingredients:
          collection === 'ingredients'
            ? Array.from({ length: ingredientLimit + 1 }, (_, index) => ({
                id: index + 1,
                index: index + 1,
                amount: 1,
                foodstuff: foodstuffSummary({ id: index + 1 }),
                recipeVersionId: 'v',
              }))
            : [],
        steps:
          collection === 'steps'
            ? Array.from({ length: stepLimit + 1 }, (_, index) => ({
                id: index + 1,
                index: index + 1,
                description: 'Stir',
                recipeVersionId: 'v',
              }))
            : [],
      });
      const v = await mountRecipeEditor(version);
      const rows =
        collection === 'ingredients'
          ? v.ingredients.ingredients
          : v.preparation.steps;
      expect(rows.length).toBe(
        (collection === 'ingredients' ? ingredientLimit : stepLimit) + 1,
      );
      await v.editor.onSubmit('publish');
      expect(v.submitted).not.toHaveBeenCalled();
      if (collection === 'ingredients') v.ingredients.removeIngredient(0);
      else v.preparation.removeStep(0);
      await v.editor.onSubmit('publish');
      expect(v.submitted).toHaveBeenCalledOnce();
    },
  );
});

describe('recipe form input binding', () => {
  it('submits trimmed name and step entered through the form', async () => {
    const v = await mountRecipeEditor();
    const name = v.host.querySelector<HTMLInputElement>(
      'input[formControlName="name"]',
    )!;
    name.value = '  Stew  ';
    name.dispatchEvent(new Event('input'));
    v.preparation.addStep();
    v.fixture.detectChanges();
    const step = v.host.querySelector<HTMLTextAreaElement>(
      'textarea[formControlName="description"]',
    )!;
    step.value = '  Stir  ';
    step.dispatchEvent(new Event('input'));
    await v.editor.onSubmit('publish');
    expect(v.submitted.mock.calls[0][0].recipeVersion).toMatchObject({
      name: 'Stew',
      steps: [{ index: stepMinIndex, description: 'Stir' }],
    });
  });

  it('blocks blank or overprecision amount and emits valid entered amount as a number', async () => {
    const v = await mountRecipeEditor();
    v.ingredients.addIngredient(foodstuffSummary(), null);
    v.fixture.detectChanges();
    const amount = v.host.querySelector<HTMLInputElement>(
      '.amount-field input',
    )!;
    for (const value of ['', '1.00001']) {
      amount.value = value;
      amount.dispatchEvent(new Event('input'));
      await v.editor.onSubmit('publish');
      expect(v.submitted).not.toHaveBeenCalled();
    }
    amount.value = '1.25';
    amount.dispatchEvent(new Event('input'));
    await v.editor.onSubmit('publish');
    expect(v.submitted.mock.calls[0][0].recipeVersion.ingredients).toEqual([
      { index: ingredientMinIndex, foodstuffId: 1, amount: 1.25 },
    ]);
  });
});
