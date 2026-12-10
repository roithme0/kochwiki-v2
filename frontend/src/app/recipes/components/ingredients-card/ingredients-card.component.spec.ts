import { TestBed } from '@angular/core/testing';
import { describe, expect, it, vi } from 'vitest';
import { foodstuffSummary } from '../../../testing/foodstuff.fixtures';
import type { RecipePresentation } from '../../models/recipe-presentation';
import { IngredientsCardComponent } from './ingredients-card.component';

function recipe(servings = 3, amounts = [100]): RecipePresentation {
  const nutrition = { status: 'unknown' as const, value: null };
  return {
    servings,
    preptime: null,
    kcal: nutrition,
    carbs: nutrition,
    protein: nutrition,
    fat: nutrition,
    fiber: nutrition,
    ingredients: amounts.map((amount, index) => ({
      index,
      amount,
      foodstuff: foodstuffSummary({
        name: `Ingredient ${index}`,
        unitVerbose: index === 1 ? 'Stück' : 'g',
      }),
    })),
    steps: [],
  };
}

function mount(data: RecipePresentation) {
  const fixture = TestBed.createComponent(IngredientsCardComponent);
  fixture.componentRef.setInput('recipe', data);
  fixture.detectChanges();
  const host = fixture.nativeElement as HTMLElement;
  const field = () => host.querySelector<HTMLInputElement>('input')!;
  const buttons = () =>
    Array.from(host.querySelectorAll<HTMLButtonElement>('.stepper button'));
  const amounts = () =>
    Array.from(host.querySelectorAll('.amount'), (element) =>
      element.textContent.trim().replace(/\s+/g, ' '),
    );
  const select = (value: string) => {
    field().value = value;
    field().dispatchEvent(new Event('input'));
    fixture.detectChanges();
  };
  const click = (index: number) => {
    buttons()[index].click();
    fixture.detectChanges();
  };
  return { fixture, host, field, buttons, amounts, select, click };
}

describe('ingredients card servings', () => {
  it('starts with the authored serving count', () => {
    const v = mount(recipe(3));
    expect(v.field().value).toBe('3');
  });

  it('increments the count and amount on each click', () => {
    const v = mount(recipe(1, [150]));
    v.click(1);
    expect(v.field().value).toBe('2');
    expect(v.amounts()).toEqual(['300 g']);
    v.click(1);
    expect(v.field().value).toBe('3');
    expect(v.amounts()).toEqual(['450 g']);
  });

  it('decrements count and amount by one serving', () => {
    const v = mount(recipe(2, [300]));
    v.click(0);
    expect(v.field().value).toBe('1');
    expect(v.amounts()).toEqual(['150 g']);
  });

  it('exposes native number bounds and German control names', () => {
    const v = mount(recipe());
    expect(v.field().type).toBe('number');
    expect(v.field().getAttribute('aria-label')).toBe('Portionen');
    expect(v.field().min).toBe('1');
    expect(v.field().max).toBe('99');
    expect(
      v
        .buttons()
        .map((button) => [button.type, button.getAttribute('aria-label')]),
    ).toEqual([
      ['button', 'Portionen verringern'],
      ['button', 'Portionen erhöhen'],
    ]);
  });

  it.each([
    { name: 'half tie', amount: 0.009, initial: '< 0,1 g', scaled: '0,1 g' },
    {
      name: 'below tie',
      amount: 0.0089,
      initial: '< 0,1 g',
      scaled: '< 0,1 g',
    },
    {
      name: 'positive underflow',
      amount: Number.MIN_VALUE,
      initial: '< 0,1 g',
      scaled: '< 0,1 g',
    },
    { name: 'zero', amount: 0, initial: '0 g', scaled: '0 g' },
    {
      name: 'fraction with omitted trailing zero',
      amount: 0.09,
      initial: '0,1 g',
      scaled: '0,5 g',
    },
  ])(
    'formats $name at authored and adjusted servings',
    ({ amount, initial, scaled }) => {
      const v = mount(recipe(9, [amount]));
      expect(v.amounts()).toEqual([initial]);
      v.select('50');
      expect(v.amounts()).toEqual([scaled]);
    },
  );

  it('always scales from authored quantities rather than rounded output', () => {
    const v = mount(recipe());
    for (const [selection, expected] of [
      ['1', '33,3 g'],
      ['2', '66,7 g'],
      ['1', '33,3 g'],
      ['3', '100 g'],
    ]) {
      v.select(selection);
      expect(v.amounts()).toEqual([expected]);
    }
    expect(v.amounts()).toEqual(mount(recipe()).amounts());
  });

  it('keeps selection independent between cards', () => {
    const data = recipe();
    const a = mount(data);
    const b = mount(data);
    a.select('2');
    expect(a.field().value).toBe('2');
    expect(b.field().value).toBe('3');
  });

  it('resets selection and draft for replacement recipe data', () => {
    const v = mount(recipe());
    v.select('2');
    v.select('');
    v.fixture.componentRef.setInput('recipe', recipe(3, [150]));
    v.fixture.detectChanges();
    expect(v.field().value).toBe('3');
    expect(v.amounts()).toEqual(['150 g']);
  });

  it('renders distinguishable ingredients in index order', () => {
    const data = recipe(3, [100, 2]);
    const v = mount({ ...data, ingredients: [...data.ingredients].reverse() });
    v.select('2');
    expect(
      Array.from(v.host.querySelectorAll('.foodstuff-name'), (name) =>
        name.textContent.trim(),
      ),
    ).toEqual(['Ingredient 0', 'Ingredient 1']);
  });

  it('sorts category groups and keeps amounts and activation attached to original indices', () => {
    const source = recipe(1, [1, 2, 3, 4, 5]);
    const foodstuffs = [
      foodstuffSummary({ name: 'Zucchini', category: 'VEGETABLES' }),
      foodstuffSummary({ name: 'Banana', category: 'FRUIT' }),
      foodstuffSummary({ name: 'apple', category: 'FRUIT' }),
      foodstuffSummary({ name: 'Apple', category: 'FRUIT' }),
      foodstuffSummary({ name: 'Anchovy', category: null }),
    ];
    const expectedNames = ['apple', 'Apple', 'Banana', 'Zucchini', 'Anchovy'];
    const expectedScaledAmounts = ['6 g', '8 g', '4 g', '2 g', '10 g'];
    const expectedSourceIndices = [4, 3, 2, 1, 0];
    const data = {
      ...source,
      ingredients: source.ingredients
        .map((item, index) => ({ ...item, foodstuff: foodstuffs[index] }))
        .reverse(),
    };
    const v = mount(data);
    v.fixture.componentRef.setInput('interactive', true);
    const activated = vi.fn();
    v.fixture.componentInstance.activated.subscribe(activated);
    v.fixture.detectChanges();
    const names = () =>
      Array.from(v.host.querySelectorAll('.foodstuff-name'), (name) =>
        name.textContent.trim(),
      );
    expect(names()).toEqual(expectedNames);
    expect(v.host.querySelectorAll('mat-action-list')).toHaveLength(1);
    const list = v.host.querySelector('mat-action-list')!;
    expect(list.children).toHaveLength(5);
    expect(
      Array.from(list.children).every((child) =>
        child.matches('button.foodstuff'),
      ),
    ).toBe(true);
    v.select('2');
    expect(v.amounts()).toEqual(expectedScaledAmounts);
    v.host.querySelector<HTMLButtonElement>('mat-action-list button')!.click();
    expect(activated).toHaveBeenCalledWith(data.ingredients[2]);
    expect(data.ingredients.map((item) => item.index)).toEqual(
      expectedSourceIndices,
    );
  });

  it('displays all category groups in shopping order with uncategorized last', () => {
    const source = recipe(1, [1, 1, 1, 1, 1, 1, 1, 1, 1, 1]);
    const foodstuffs = [
      foodstuffSummary({ name: 'Unknown', category: null }),
      foodstuffSummary({ name: 'Drink', category: 'BEVERAGES' }),
      foodstuffSummary({ name: 'Spice', category: 'SPICES' }),
      foodstuffSummary({ name: 'Frozen', category: 'FROZEN' }),
      foodstuffSummary({ name: 'Pantry', category: 'PANTRY_AND_SPECIALTIES' }),
      foodstuffSummary({
        name: 'Bread',
        category: 'BREAD_SPREADS_AND_CEREALS',
      }),
      foodstuffSummary({ name: 'Cheese', category: 'COLD_CUTS_AND_CHEESE' }),
      foodstuffSummary({ name: 'Milk', category: 'EGGS_AND_DAIRY' }),
      foodstuffSummary({ name: 'Vegetable', category: 'VEGETABLES' }),
      foodstuffSummary({ name: 'Fruit', category: 'FRUIT' }),
    ];
    const v = mount({
      ...source,
      ingredients: source.ingredients.map((item, index) => ({
        ...item,
        foodstuff: foodstuffs[index],
      })),
    });
    expect(
      Array.from(v.host.querySelectorAll('.foodstuff-name'), (name) =>
        name.textContent.trim(),
      ),
    ).toEqual([
      'Fruit',
      'Vegetable',
      'Milk',
      'Cheese',
      'Bread',
      'Pantry',
      'Frozen',
      'Spice',
      'Drink',
      'Unknown',
    ]);
  });

  it('retains authored units after scaling', () => {
    const v = mount(recipe(3, [100, 2]));
    v.select('2');
    expect(v.amounts()).toEqual(['66,7 g', '1,3 St\u00fcck']);
  });

  it('does not mutate authored data when adjusted', () => {
    const data = recipe(3, [100, 2]);
    const copy = structuredClone(data);
    const v = mount(data);
    v.select('2');
    expect(data).toEqual(copy);
  });
});
