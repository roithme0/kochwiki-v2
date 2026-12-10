import { provideHttpClient } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import textNormalizationCases from '../../../../../../test-fixtures/form-text-normalization.json';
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

describe('foodstuff input synchronization', () => {
  it('submits a category selection when creating a foodstuff', async () => {
    const created = mount(false);
    created.fixture.componentInstance.form.controls.category.setValue('FRUIT');
    await created.fixture.componentInstance.onSubmit();
    expect(created.submitted).toHaveBeenCalledExactlyOnceWith(
      expect.objectContaining({ category: 'FRUIT' }),
    );
  });

  it('submits a changed category when editing a foodstuff', async () => {
    const edited = mount(true);
    edited.fixture.componentRef.setInput('foodstuff', {
      name: 'Oats',
      unit: 'G',
      category: 'FRUIT',
    });
    edited.fixture.detectChanges();
    expect(edited.fixture.componentInstance.form.controls.category.value).toBe(
      'FRUIT',
    );
    edited.fixture.componentInstance.form.controls.category.setValue('FROZEN');
    await edited.fixture.componentInstance.onSubmit();
    expect(edited.submitted).toHaveBeenLastCalledWith(
      expect.objectContaining({ category: 'FROZEN' }),
    );
  });

  it('submits a cleared category when editing a foodstuff', async () => {
    const edited = mount(true);
    edited.fixture.componentRef.setInput('foodstuff', {
      name: 'Oats',
      unit: 'G',
      category: 'FROZEN',
    });
    edited.fixture.detectChanges();
    expect(edited.fixture.componentInstance.form.controls.category.value).toBe(
      'FROZEN',
    );
    edited.fixture.componentInstance.form.controls.category.setValue(null);
    await edited.fixture.componentInstance.onSubmit();
    expect(edited.submitted).toHaveBeenLastCalledWith(
      expect.objectContaining({ category: null }),
    );
  });

  it('updates the form when the foodstuff changes within update mode', async () => {
    const { fixture } = mount(true);
    expect(fixture.componentInstance.form.controls.name.value).toBe('Oats');

    fixture.componentRef.setInput('foodstuff', { name: 'Barley', unit: 'ML' });
    fixture.detectChanges();
    await fixture.whenStable();

    expect(fixture.componentInstance.form.controls.name.value).toBe('Barley');
    expect(fixture.componentInstance.form.controls.unit.value).toBe('ML');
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
    it.each(
      textNormalizationCases.filter(({ input }) => !input.includes('\0')),
    )('$name', async ({ input, optional }) => {
      const { enterDetails, fixture, submit, submitted } = mount(editing);
      enterDetails(input);

      submit.click();
      await fixture.whenStable();
      expect(submitted).toHaveBeenCalledExactlyOnceWith(
        expect.objectContaining({ details: optional }),
      );
    });
  });
});

describe.each([
  { mode: 'create', editing: false },
  { mode: 'edit', editing: true },
])('$mode submission', ({ editing }) => {
  it('normalizes entered text and emits nutrition values as numbers or null', async () => {
    const { host, fixture, submit, submitted } = mount(editing);
    for (const [field, value] of [
      ['name', '  Barley  '],
      ['brand', '  Brand  '],
      ['details', '  '],
    ] as const) {
      const input = host.querySelector<HTMLInputElement>(
        `input[formControlName="${field}"]`,
      )!;
      input.value = value;
      input.dispatchEvent(new Event('input'));
    }
    fixture.componentInstance.form.patchValue({
      kcal: 0,
      carbs: 12.5,
      protein: null,
    });
    fixture.detectChanges();
    submit.click();
    await fixture.whenStable();
    expect(submitted).toHaveBeenCalledExactlyOnceWith(
      expect.objectContaining({
        name: 'Barley',
        brand: 'Brand',
        details: null,
        kcal: 0,
        carbs: 12.5,
        protein: null,
      }),
    );
  });

  it.each([null, 'invalid'] as const)(
    'rejects an absent or tampered unit %s',
    async (unit) => {
      const { fixture, submitted } = mount(editing);
      fixture.componentInstance.form.controls.unit.setValue(unit as never);
      await fixture.componentInstance.onSubmit();
      expect(submitted).not.toHaveBeenCalled();
    },
  );
});

describe.each([
  { mode: 'create', editing: false },
  { mode: 'edit', editing: true },
])('$mode unit selector', ({ editing }) => {
  it('presents localized enum options and submits the selected value', async () => {
    const { host, fixture, submitted } = mount(editing);
    (host.querySelector('mat-select') as HTMLElement).click();
    fixture.detectChanges();
    await fixture.whenStable();
    const options = Array.from(
      document.querySelectorAll<HTMLElement>('mat-option'),
    );
    expect(options.map((option) => option.textContent?.trim())).toEqual([
      'Gramm',
      'Milliliter',
      'Stück',
    ]);
    options[1].click();
    fixture.detectChanges();
    await fixture.componentInstance.onSubmit();
    expect(submitted).toHaveBeenCalledExactlyOnceWith(
      expect.objectContaining({ unit: 'ML' }),
    );
  });

  it('emits null for a blank brand', async () => {
    const { host, fixture, submitted } = mount(editing);
    fixture.componentInstance.form.controls.brand.setValue('Existing brand');
    fixture.detectChanges();
    const brand = host.querySelector<HTMLInputElement>(
      'input[formControlName="brand"]',
    )!;
    brand.value = '  ';
    brand.dispatchEvent(new Event('input'));
    await fixture.componentInstance.onSubmit();
    expect(submitted).toHaveBeenCalledExactlyOnceWith(
      expect.objectContaining({ brand: null }),
    );
  });
});
