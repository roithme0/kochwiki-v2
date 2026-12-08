import { provideHttpClient } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import detailsNormalizationCases from '../../../../../../test-fixtures/foodstuff-details-normalization.json';
import type { FoodstuffCreate } from '../../../core/api/generated';
import contract from '../../../core/api/generated/openapi.json';
import { NutritionDisplayComponent } from '../../../core/components/nutrition-display/nutrition-display.component';
import { FoodstuffFormComponent } from './foodstuff-form.component';

type FoodstuffInputSchema = 'FoodstuffCreate' | 'FoodstuffUpdate';

function detailsLimit(schema: FoodstuffInputSchema): number {
  const details = contract.components.schemas[schema].properties.details;
  const limit = details.anyOf.find(
    (option) => option.type === 'string',
  )?.maxLength;
  if (limit === undefined)
    throw new Error(`${schema}.details has no maximum length`);
  return limit;
}

function mount(editing: boolean) {
  const fixture = TestBed.createComponent(FoodstuffFormComponent);
  const { componentInstance } = fixture;
  const submitted = vi.fn<(payload: FoodstuffCreate) => void>();
  componentInstance.submitted.subscribe(submitted);
  fixture.componentRef.setInput('submitLabel', 'Speichern');
  if (editing) {
    fixture.componentRef.setInput('foodstuff', { name: 'Oats', unit: 'G' });
  } else {
    componentInstance.form.patchValue({ name: 'Oats', unit: 'G' });
  }
  fixture.detectChanges();

  const host = fixture.nativeElement as HTMLElement;
  const details = host.querySelector<HTMLInputElement>(
    'input[formControlName="details"]',
  )!;
  const submit = host.querySelector<HTMLButtonElement>(
    'button[type="submit"]',
  )!;
  const enterDetails = (value: string): void => {
    details.value = value;
    details.dispatchEvent(new Event('input'));
    details.dispatchEvent(new Event('blur'));
    fixture.detectChanges();
  };
  return { fixture, host, details, submit, submitted, enterDetails };
}

beforeEach(() => {
  TestBed.configureTestingModule({ providers: [provideHttpClient()] });
  TestBed.overrideComponent(NutritionDisplayComponent, {
    set: { template: '' },
  });
});

describe('foodstuff details validation', () => {
  it.each([
    { mode: 'create', schema: 'FoodstuffCreate', editing: false },
    { mode: 'edit', schema: 'FoodstuffUpdate', editing: true },
  ] as const)(
    'submits $mode details with exactly the contract limit of Unicode characters after trimming',
    async ({ schema, editing }) => {
      const { details, enterDetails, fixture, submit, submitted } =
        mount(editing);
      const value = '🍎'.repeat(detailsLimit(schema));
      enterDetails(`\u0085${value}\u001c `);

      expect(details.hasAttribute('maxlength')).toBe(false);
      expect(submit.disabled).toBe(false);
      submit.click();
      await fixture.whenStable();
      expect(submitted).toHaveBeenCalledExactlyOnceWith(
        expect.objectContaining({ details: value }),
      );
    },
  );

  it('shows the contract limit and prevents submitting one character over it', async () => {
    const { host, enterDetails, fixture, submit, submitted } = mount(true);
    const maxLength = detailsLimit('FoodstuffUpdate');
    enterDetails(` ${'🍎'.repeat(maxLength + 1)} `);

    expect(host.querySelector('mat-error')?.textContent?.trim()).toBe(
      `Bitte höchstens ${maxLength} Zeichen eingeben.`,
    );
    expect(submit.disabled).toBe(true);
    await fixture.componentInstance.onSubmit();
    expect(submitted).not.toHaveBeenCalled();
  });

  describe.each([
    { mode: 'create', editing: false },
    { mode: 'edit', editing: true },
  ])('$mode details normalization', ({ editing }) => {
    it.each(detailsNormalizationCases)('$name', async ({ input, expected }) => {
      const { enterDetails, fixture, submit, submitted } = mount(editing);
      enterDetails(input);

      submit.click();
      await fixture.whenStable();
      expect(submitted).toHaveBeenCalledExactlyOnceWith(
        expect.objectContaining({ details: expected }),
      );
    });
  });
});
