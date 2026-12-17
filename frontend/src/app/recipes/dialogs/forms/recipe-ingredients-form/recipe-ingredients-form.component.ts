import { decimalValidator } from '../../../../core/api/validation/decimal-validation';
import {
  amountRule,
  ingredientLimit,
  ingredientMinIndex,
  validFoodstuffId,
} from '../../../../core/api/rules/recipe-write-rules';
import type { OnInit } from '@angular/core';
import type {
  IngredientOut,
  RecipeVersionOut,
} from '../../../../core/api/generated';
import {
  Component,
  DestroyRef,
  computed,
  inject,
  input,
  signal,
} from '@angular/core';

import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import {
  FormArray,
  FormControl,
  FormGroup,
  ReactiveFormsModule,
  Validators,
  FormBuilder,
} from '@angular/forms';
import type { FoodstuffSummaryOut } from '../../../../core/api/generated';
import {
  FoodstuffSelectionDialogComponent,
  FoodstuffSelectionDialogData,
} from '../../../../foodstuffs/dialogs/foodstuff-selection-dialog/foodstuff-selection-dialog.component';
import { IngredientFieldComponent } from './ingredient-field/ingredient-field.component';
import { MatDialog } from '@angular/material/dialog';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import { NutritionDisplayComponent } from '../../../../core/components/nutrition-display/nutrition-display.component';
import { ServingsRowComponent } from '../../../components/servings-row/servings-row.component';
import {
  DraftIngredientNutrition,
  DraftNutritionState,
  calculateDraftNutrition,
} from '../../../utils/recipe-nutrition';

export interface IngredientFormControls {
  index: FormControl<number | null>;
  foodstuffId: FormControl<number | null>;
  amount: FormControl<number | null>;
}

export interface RecipeIngredientsFormControls {
  servings: FormControl<number>;
  ingredients: FormArray<FormGroup<IngredientFormControls>>;
}

@Component({
  selector: 'app-recipe-ingredients-form',
  imports: [
    IngredientFieldComponent,
    MatButtonModule,
    ReactiveFormsModule,
    MatIconModule,
    NutritionDisplayComponent,
    ServingsRowComponent,
  ],
  templateUrl: './recipe-ingredients-form.component.html',
  styleUrl: './recipe-ingredients-form.component.scss',
})
export class RecipeIngredientsFormComponent implements OnInit {
  readonly fb: FormBuilder = inject(FormBuilder);
  readonly dialog: MatDialog = inject(MatDialog);
  readonly destroyRef = inject(DestroyRef);

  readonly recipeVersion = input<RecipeVersionOut>();
  readonly ingredientsFormGroup =
    input.required<FormGroup<RecipeIngredientsFormControls>>();

  readonly ingredientLimit = ingredientLimit;

  readonly selectedFoodstuffs = signal<FoodstuffSummaryOut[]>([]);
  readonly ingredientDrafts = signal<DraftIngredientNutrition[]>([]);
  private readonly servings = signal<number | null>(null);
  readonly nutritionState = computed((): DraftNutritionState =>
    calculateDraftNutrition(
      this.ingredientDrafts(),
      this.servings(),
      this.selectedFoodstuffs(),
    ),
  );
  ngOnInit(): void {
    this.populateFormFromRecipeVersion();
    this.keepNutritionDraftInSync();
    this.updateNutritionDraft();
  }

  get ingredients(): FormArray<FormGroup<IngredientFormControls>> {
    return this.ingredientsFormGroup().controls.ingredients;
  }

  setServings(servings: number): void {
    const control = this.ingredientsFormGroup().controls.servings;
    control.markAsDirty();
    control.setValue(servings);
  }

  addIngredient(
    foodstuff: FoodstuffSummaryOut,
    amount: number | null = null,
  ): void {
    if (this.ingredients.length >= ingredientLimit) return;
    this.insertIngredient(foodstuff, amount);
  }

  private insertIngredient(
    foodstuff: FoodstuffSummaryOut,
    amount: number | null,
  ): void {
    this.selectedFoodstuffs.update((foodstuffs) => [
      ...foodstuffs.filter((item) => item.id !== foodstuff.id),
      foodstuff,
    ]);
    this.ingredients.push(
      this.fb.group<IngredientFormControls>({
        index: this.fb.control(
          this.ingredients.length + ingredientMinIndex,
          Validators.required.bind(Validators),
        ),
        foodstuffId: this.fb.control(foodstuff.id, (control) =>
          validFoodstuffId(control.value) ? null : { invalidNumber: true },
        ),
        amount: this.fb.control(amount, decimalValidator(amountRule, true)),
      }),
    );
    this.updateNutritionDraft();
  }

  foodstuffFor(id: number | null): FoodstuffSummaryOut | undefined {
    return this.selectedFoodstuffs().find((foodstuff) => foodstuff.id === id);
  }

  removeIngredient(index: number): void {
    this.ingredients.removeAt(index);
    this.reindexIngredients();
    const remainingIds = new Set(
      this.ingredients.controls.map((row) => row.controls.foodstuffId.value),
    );
    this.selectedFoodstuffs.update((foodstuffs) =>
      foodstuffs.filter((foodstuff) => remainingIds.has(foodstuff.id)),
    );
    this.updateNutritionDraft();
  }

  openFoodstuffSelectionDialog(): void {
    if (this.ingredients.length >= ingredientLimit) return;
    const dialogRef = this.dialog.open<
      FoodstuffSelectionDialogComponent,
      FoodstuffSelectionDialogData,
      FoodstuffSummaryOut[]
    >(FoodstuffSelectionDialogComponent, {
      data: {
        existingFoodstuffIds: this.ingredientDrafts()
          .map((ingredient) => ingredient.foodstuffId)
          .filter((id): id is number => id !== null),
      },
      ariaLabel: 'Zutat hinzufügen',
      width: '100vw',
      maxWidth: 'min(var(--app-max-width), 100vw)',
      height: '100dvh',
      maxHeight: '100dvh',
      position: { top: '0' },
      autoFocus: false,
    });
    dialogRef
      .afterClosed()
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe((foodstuffs) => {
        if (!foodstuffs?.length) return;
        const existingIds = new Set(
          this.ingredientDrafts().map((ingredient) => ingredient.foodstuffId),
        );
        for (const foodstuff of foodstuffs) {
          if (existingIds.has(foodstuff.id)) continue;
          if (this.ingredients.length >= ingredientLimit) break;
          this.addIngredient(foodstuff);
          existingIds.add(foodstuff.id);
        }
      });
  }

  private populateFormFromRecipeVersion(): void {
    const recipeVersion = this.recipeVersion();
    if (recipeVersion === undefined) return;

    this.ingredientsFormGroup().controls.servings.setValue(
      recipeVersion.servings,
    );
    recipeVersion.ingredients.forEach((ingredient: IngredientOut) =>
      this.insertIngredient(ingredient.foodstuff, ingredient.amount),
    );
  }

  private keepNutritionDraftInSync(): void {
    this.ingredientsFormGroup()
      .valueChanges.pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe(() => this.updateNutritionDraft());
  }

  private updateNutritionDraft(): void {
    const rawValue = this.ingredientsFormGroup().getRawValue();
    this.servings.set(rawValue.servings);
    this.ingredientDrafts.set(rawValue.ingredients);
  }

  private reindexIngredients(): void {
    this.ingredients.controls.forEach((ingredient, index) => {
      ingredient
        .get('index')
        ?.setValue(index + ingredientMinIndex, { emitEvent: false });
    });
  }
}
