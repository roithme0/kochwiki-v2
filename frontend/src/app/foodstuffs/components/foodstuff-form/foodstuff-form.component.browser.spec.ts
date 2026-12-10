import { provideHttpClient } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { describe, expect, it, vi } from 'vitest';
import { userEvent } from 'vitest/browser';
import type { FoodstuffCreate } from '../../../core/api/generated';
import { FoodstuffFormComponent } from './foodstuff-form.component';

function mountFoodstuffForm() {
  TestBed.configureTestingModule({ providers: [provideHttpClient()] });
  const fixture = TestBed.createComponent(FoodstuffFormComponent);
  fixture.componentRef.setInput('submitLabel', 'Save');
  return fixture;
}

it('offers the default category and ordered choices', async () => {
  const fixture = mountFoodstuffForm();
  fixture.componentInstance.form.patchValue({ name: 'Oats', unit: 'G' });
  fixture.detectChanges();
  await fixture.whenStable();
  fixture.detectChanges();
  const host = fixture.nativeElement as HTMLElement;
  const category = host.querySelector<HTMLElement>(
    'mat-select[formControlName="category"]',
  )!;
  expect(category.textContent).toContain('Ohne Kategorie');
  await userEvent.click(category);
  fixture.detectChanges();
  expect(
    Array.from(document.querySelectorAll('mat-option'), (option) =>
      option.textContent.trim(),
    ),
  ).toEqual([
    'Ohne Kategorie',
    'Obst',
    'Gem\u00fcse',
    'Eier & Milch',
    'Aufschnitt & K\u00e4se',
    'Brot, Aufstrich & Cerealien',
    'Vorratskammer & Spezialit\u00e4ten',
    'Tiefk\u00fchl',
    'Gew\u00fcrze',
    'Getr\u00e4nke',
  ]);
});

describe('native optional nutrition drafts', () => {
  it.each([
    { field: 'kcal', selector: '.calories-field input', recovery: 'clear' },
    { field: 'kcal', selector: '.calories-field input', recovery: 'number' },
    {
      field: 'carbs',
      selector: 'app-nutrition-amount input',
      recovery: 'clear',
    },
    {
      field: 'carbs',
      selector: 'app-nutrition-amount input',
      recovery: 'number',
    },
  ] as const)(
    'blocks malformed $field and recovers by $recovery',
    async ({ field, selector, recovery }) => {
      const fixture = mountFoodstuffForm();
      fixture.componentInstance.form.patchValue({ name: 'Oats', unit: 'G' });
      const submitted = vi.fn<(payload: FoodstuffCreate) => void>();
      fixture.componentInstance.submitted.subscribe(submitted);
      fixture.detectChanges();
      const input = (
        fixture.nativeElement as HTMLElement
      ).querySelector<HTMLInputElement>(selector)!;
      await userEvent.click(input);
      await userEvent.type(input, '-');
      fixture.detectChanges();
      expect(input.validity.badInput).toBe(true);
      await fixture.componentInstance.onSubmit();
      expect(submitted).not.toHaveBeenCalled();
      input.blur();
      fixture.detectChanges();
      await fixture.componentInstance.onSubmit();
      expect(submitted).not.toHaveBeenCalled();
      await userEvent.click(input);
      await userEvent.clear(input);
      if (recovery === 'number') await userEvent.type(input, '12');
      fixture.detectChanges();
      await fixture.componentInstance.onSubmit();
      expect(submitted).toHaveBeenCalledExactlyOnceWith(
        expect.objectContaining({ [field]: recovery === 'clear' ? null : 12 }),
      );
    },
  );
});

describe.each(['create', 'edit'] as const)('%s nutrition binding', (mode) => {
  it('submits zero, a populated number, and an explicitly cleared value', async () => {
    const fixture = mountFoodstuffForm();
    if (mode === 'edit')
      fixture.componentRef.setInput('foodstuff', {
        name: 'Oats',
        unit: 'G',
        protein: 3,
      });
    else
      fixture.componentInstance.form.patchValue({
        name: 'Oats',
        unit: 'G',
        protein: 3,
      });
    const submitted = vi.fn<(payload: FoodstuffCreate) => void>();
    fixture.componentInstance.submitted.subscribe(submitted);
    fixture.detectChanges();
    const inputs = (
      fixture.nativeElement as HTMLElement
    ).querySelectorAll<HTMLInputElement>('app-nutrition-display input');
    await userEvent.fill(inputs[0], '0');
    await userEvent.fill(inputs[1], '12.5');
    await userEvent.clear(inputs[2]);
    fixture.detectChanges();
    await fixture.componentInstance.onSubmit();
    expect(submitted).toHaveBeenCalledExactlyOnceWith(
      expect.objectContaining({ kcal: 0, carbs: 12.5, protein: null }),
    );
  });
});
