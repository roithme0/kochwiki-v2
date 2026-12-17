/// <reference types="node" />
import { TestBed } from '@angular/core/testing';
import {
  servingsMin,
  servingsMax,
} from '../../../core/api/rules/recipe-write-rules';
import { page, userEvent } from 'vitest/browser';
import { afterEach, describe, expect, it } from 'vitest';
import { foodstuffSummary } from '../../../testing/foodstuff.fixtures';
import type { RecipePresentation } from '../../models/recipe-presentation';
import { IngredientsCardComponent } from '../ingredients-card/ingredients-card.component';

function recipe(servings = 2): RecipePresentation {
  const nutrition = { status: 'unknown' as const, value: null };
  return {
    servings,
    preptime: null,
    kcal: nutrition,
    carbs: nutrition,
    protein: nutrition,
    fat: nutrition,
    fiber: nutrition,
    ingredients: [{ index: 1, amount: 150, foodstuff: foodstuffSummary() }],
    steps: [],
  };
}

function mount(servings = 2) {
  const fixture = TestBed.createComponent(IngredientsCardComponent);
  fixture.componentRef.setInput('recipe', recipe(servings));
  fixture.detectChanges();
  const host = fixture.nativeElement as HTMLElement;
  const field = host.querySelector<HTMLInputElement>('input')!;
  const minus = host.querySelector<HTMLButtonElement>(
    'button[aria-label="Portionen verringern"]',
  )!;
  const plus = host.querySelector<HTMLButtonElement>(
    'button[aria-label="Portionen erh\u00f6hen"]',
  )!;
  const amount = () =>
    host.querySelector('.amount')!.textContent.trim().replace(/\s+/g, ' ');
  const detect = () => fixture.detectChanges();
  return { fixture, host, field, minus, plus, amount, detect };
}

async function replace(field: HTMLInputElement, text: string): Promise<void> {
  await userEvent.click(field);
  await userEvent.clear(field);
  if (text) await userEvent.type(field, text);
}

async function draft(field: HTMLInputElement, text: string): Promise<void> {
  if (text === '2e') {
    await userEvent.click(field);
    await userEvent.keyboard('{End}e');
  } else if (text === '100') await userEvent.fill(field, text);
  else await replace(field, text);
}

describe('native servings interactions', () => {
  it('updates while typing with the number field focused', async () => {
    const v = mount(1);
    await replace(v.field, '4');
    v.detect();
    expect(document.activeElement).toBe(v.field);
    expect(v.field.value).toBe('4');
    expect(v.amount()).toBe('600 g');
  });

  it.each([
    { name: 'empty', text: '', validity: null },
    { name: 'incomplete exponent', text: '2e', validity: 'badInput' },
    { name: 'fractional', text: '2.5', validity: 'stepMismatch' },
    { name: 'underflow', text: '0', validity: 'rangeUnderflow' },
    { name: 'overflow', text: '100', validity: 'rangeOverflow' },
  ] as const)(
    'preserves amount while editing $name draft',
    async ({ text, validity }) => {
      const v = mount();
      await draft(v.field, text);
      v.detect();
      expect(document.activeElement).toBe(v.field);
      expect(v.field.value).toBe(text === '2e' ? '' : text);
      if (validity) expect(v.field.validity[validity]).toBe(true);
      expect(v.amount()).toBe('150 g');
    },
  );
});

function layout() {
  const v = mount(1);
  v.fixture.componentRef.setInput('recipe', {
    ...recipe(1),
    ingredients: [
      { index: 1, amount: 123456789, foodstuff: foodstuffSummary() },
    ],
  });
  v.host.style.display = 'block';
  v.host.style.width = '100%';
  v.detect();
  const servingsRow = v.host.querySelector<HTMLElement>('.servings-row')!;
  const servingsLabel = servingsRow.querySelector('span')!;
  const servingsStepper = servingsRow.querySelector<HTMLElement>('.stepper')!;
  const ingredientsList = v.host.querySelector<HTMLElement>(
    'app-ingredients-list',
  )!;
  return { servingsRow, servingsLabel, servingsStepper, ingredientsList };
}

describe('servings layout', () => {
  afterEach(async () => {
    await page.viewport(390, 844);
  });

  it('fits the label and controls without overlap at 320 px', async () => {
    await page.viewport(320, 844);
    const { servingsRow, servingsLabel, servingsStepper } = layout();
    const rowRect = servingsRow.getBoundingClientRect();
    const labelRect = servingsLabel.getBoundingClientRect();
    const stepperRect = servingsStepper.getBoundingClientRect();
    expect(labelRect.left).toBeGreaterThanOrEqual(rowRect.left);
    expect(labelRect.right).toBeLessThanOrEqual(stepperRect.left);
    expect(stepperRect.right).toBeLessThanOrEqual(rowRect.right);
    expect(servingsRow.scrollWidth).toBeLessThanOrEqual(
      servingsRow.clientWidth,
    );
  });

  it('fits a long ingredient quantity beside its name at 320 px', async () => {
    await page.viewport(320, 844);
    const { ingredientsList } = layout();
    const listRect = ingredientsList.getBoundingClientRect();
    const nameRect = ingredientsList
      .querySelector('.foodstuff-name')!
      .getBoundingClientRect();
    const amountRect = ingredientsList
      .querySelector('.amount')!
      .getBoundingClientRect();
    expect(nameRect.right).toBeLessThanOrEqual(amountRect.left);
    expect(amountRect.left).toBeGreaterThanOrEqual(listRect.left);
    expect(amountRect.right).toBeLessThanOrEqual(listRect.right);
    expect(ingredientsList.scrollWidth).toBeLessThanOrEqual(
      ingredientsList.clientWidth,
    );
  });
});

describe('accessible serving controls', () => {
  it('exposes recipe controls by their German roles and names', () => {
    const v = mount();
    const root = page.elementLocator(v.host);
    expect(
      root
        .getByRole('spinbutton', { name: 'Portionen', exact: true })
        .element(),
    ).toBe(v.field);
    expect(
      root
        .getByRole('button', { name: 'Portionen verringern', exact: true })
        .element(),
    ).toBe(v.minus);
    expect(
      root
        .getByRole('button', { name: 'Portionen erh\u00f6hen', exact: true })
        .element(),
    ).toBe(v.plus);
  });
});

describe('generated servings limits', () => {
  it('scales at both endpoints and disables the outward buttons', async () => {
    const v = mount(1);
    await replace(v.field, String(servingsMax));
    v.detect();
    expect(v.amount()).toBe(`${(150 * servingsMax).toLocaleString('de-DE')} g`);
    expect(v.plus.disabled).toBe(true);
    await replace(v.field, String(servingsMin));
    v.detect();
    expect(v.amount()).toBe('150 g');
    expect(v.minus.disabled).toBe(true);
  });
});
