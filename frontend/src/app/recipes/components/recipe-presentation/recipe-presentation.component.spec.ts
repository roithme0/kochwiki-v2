import { TestBed } from '@angular/core/testing';
import { By } from '@angular/platform-browser';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { MacroChartComponent } from '../../../core/components/macro-chart/macro-chart.component';
import { NutritionCardComponent } from '../../../core/components/nutrition-card/nutrition-card.component';
import { foodstuffSummary } from '../../../testing/foodstuff.fixtures';
import type {
  RecipePresentation,
  RecipePresentationIngredient,
} from '../../models/recipe-presentation';
import { RecipePresentationComponent } from './recipe-presentation.component';

function recipe(): RecipePresentation {
  return {
    servings: 3,
    preptime: 15,
    kcal: { status: 'exact', value: 321 },
    fiber: { status: 'minimum', value: 3.5 },
    protein: { status: 'unknown', value: null },
    carbs: { status: 'exact', value: 12 },
    fat: { status: 'exact', value: 10 },
    ingredients: [{ index: 1, amount: 100, foodstuff: foodstuffSummary() }],
    steps: [{ index: 1, description: 'Mix well' }],
  };
}

function mount(data: RecipePresentation) {
  const fixture = TestBed.createComponent(RecipePresentationComponent);
  fixture.componentRef.setInput('recipe', data);
  fixture.detectChanges();
  const host = fixture.nativeElement as HTMLElement;
  const select = (value: string) => {
    const field = host.querySelector<HTMLInputElement>('input')!;
    field.value = value;
    field.dispatchEvent(new Event('input'));
    fixture.detectChanges();
  };
  return { fixture, host, select };
}

beforeEach(() =>
  TestBed.overrideComponent(MacroChartComponent, {
    set: { template: '' },
  }),
);
describe('recipe presentation serving adjustment', () => {
  it('emits the exact authored ingredient after scaling', () => {
    const data = recipe();
    const originalAmount = data.ingredients[0].amount;
    const view = mount(data);
    view.fixture.componentRef.setInput('interactiveIngredients', true);
    view.fixture.detectChanges();
    const activated =
      vi.fn<(ingredient: RecipePresentationIngredient) => void>();
    view.fixture.componentInstance.ingredientActivated.subscribe(activated);
    view.select('2');
    view.host.querySelector<HTMLButtonElement>('button.foodstuff')!.click();
    expect(activated).toHaveBeenCalledOnce();
    expect(activated.mock.calls[0][0]).toBe(data.ingredients[0]);
    expect(activated.mock.calls[0][0].amount).toBe(originalAmount);
  });

  it('keeps preparation instructions unchanged', () => {
    const data = recipe();
    const view = mount(data);
    const description = data.steps[0].description;
    expect(
      view.host.querySelector('app-steps-grid .grid')!.textContent,
    ).toContain(description);
    view.select('2');
    expect(
      view.host.querySelector('app-steps-grid .grid')!.textContent,
    ).toContain(description);
  });

  it('keeps preparation time unchanged', () => {
    const data = recipe();
    const view = mount(data);
    const expectedTime = `${data.preptime} min`;
    const time = view.host.querySelector('app-steps-grid mat-card-subtitle')!;
    expect(time.textContent).toContain(expectedTime);
    view.select('2');
    expect(
      view.host.querySelector('app-steps-grid mat-card-subtitle')!.textContent,
    ).toContain(expectedTime);
  });

  it('keeps the original recipe as per-serving nutrition after scaling', () => {
    const data = recipe();
    const view = mount(data);
    const nutritionCard = view.fixture.debugElement.query(
      By.directive(NutritionCardComponent),
    ).componentInstance as NutritionCardComponent;
    expect(nutritionCard.nutrition()).toBe(data);
    view.select('2');
    expect(nutritionCard.nutrition()).toBe(data);
  });
});
