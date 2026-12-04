import {
  Component,
  computed,
  input,
  OnChanges,
  output,
  signal,
  SimpleChanges,
} from '@angular/core';
import { MatCardModule } from '@angular/material/card';
import { formatScaledNumber } from '../../../core/utils/format-scaled-number';
import { RecipePresentation } from '../../models/recipe-presentation';
import type { RecipePresentationIngredient } from '../../models/recipe-presentation';
import { IngredientsListComponent } from '../ingredients-list/ingredients-list.component';
import { ServingsRowComponent } from '../servings-row/servings-row.component';

@Component({
  selector: 'app-ingredients-card',
  imports: [MatCardModule, IngredientsListComponent, ServingsRowComponent],
  templateUrl: './ingredients-card.component.html',
  styleUrl: './ingredients-card.component.scss',
})
export class IngredientsCardComponent implements OnChanges {
  readonly recipe = input.required<RecipePresentation>();
  readonly recipeIdentity = input<string | undefined>();
  readonly interactive = input(false);

  readonly activated = output<RecipePresentationIngredient>();

  readonly servings = signal(1);
  readonly resetKey = signal(0);
  readonly amountLabels = computed(() => {
    const recipe = this.recipe();
    return new Map(
      recipe.ingredients.map((ingredient) => {
        return [
          ingredient.index,
          formatScaledNumber(
            ingredient.amount,
            this.servings(),
            recipe.servings,
          ),
        ];
      }),
    );
  });

  ngOnChanges(changes: SimpleChanges): void {
    const recipeChange = changes['recipe'];
    const recipeIdentityChange = changes['recipeIdentity'];
    const previous = recipeChange?.previousValue as
      RecipePresentation | undefined;
    if (
      (recipeChange &&
        (!previous ||
          (this.recipeIdentity() === undefined && previous !== this.recipe()) ||
          previous.servings !== this.recipe().servings)) ||
      (recipeIdentityChange && !recipeIdentityChange.firstChange)
    ) {
      this.servings.set(this.recipe().servings);
      this.resetKey.update((value) => value + 1);
    }
  }
}
