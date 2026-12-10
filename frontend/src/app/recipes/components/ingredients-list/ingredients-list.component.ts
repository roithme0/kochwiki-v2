import { Component, computed, input, output } from '@angular/core';
import { MatListModule } from '@angular/material/list';
import { FoodstuffDisplayComponent } from '../../../foodstuffs/components/foodstuff-display/foodstuff-display.component';
import { foodstuffCategoryChoices } from '../../../foodstuffs/constants/foodstuff-labels';
import { RecipePresentationIngredient } from '../../models/recipe-presentation';

function categoryOrder(
  category: RecipePresentationIngredient['foodstuff']['category'],
): number {
  const index = foodstuffCategoryChoices.findIndex(
    (choice) => choice.value === category,
  );
  return index === -1 ? foodstuffCategoryChoices.length : index;
}

function compareFoodstuffs(
  a: RecipePresentationIngredient,
  b: RecipePresentationIngredient,
): number {
  return (
    a.foodstuff.name.localeCompare(b.foodstuff.name, undefined, {
      sensitivity: 'base',
    }) || a.index - b.index
  );
}

@Component({
  selector: 'app-ingredients-list',
  imports: [MatListModule, FoodstuffDisplayComponent],
  templateUrl: './ingredients-list.component.html',
  styleUrl: './ingredients-list.component.scss',
})
export class IngredientsListComponent {
  readonly ingredients =
    input.required<readonly RecipePresentationIngredient[]>();
  readonly interactive = input(false);
  readonly amountLabels = input<ReadonlyMap<number, string>>(new Map());

  readonly activated = output<RecipePresentationIngredient>();

  readonly ingredientsSorted = computed(() =>
    [...this.ingredients()].sort(
      (a, b) =>
        categoryOrder(a.foodstuff.category) -
          categoryOrder(b.foodstuff.category) || compareFoodstuffs(a, b),
    ),
  );
}
