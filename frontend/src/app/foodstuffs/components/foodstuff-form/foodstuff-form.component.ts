import { ImageEditorComponent } from '../../../core/components/image-editor/image-editor.component';
import {
  Component,
  DestroyRef,
  computed,
  effect,
  inject,
  input,
  output,
  untracked,
} from '@angular/core';
import type { Signal } from '@angular/core';
import { takeUntilDestroyed, toSignal } from '@angular/core/rxjs-interop';
import { NutritionDisplayComponent } from '../../../core/components/nutrition-display/nutrition-display.component';
import type { NutritionSummary } from '../../../core/models/nutrition-result';
import { toNutritionSummary } from '../../../core/models/nutrition-result';
import { ImageEditorState } from '../../../core/services/image-editor-state.service';
import { FormBuilder, ReactiveFormsModule } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import type {
  FoodstuffCategory,
  FoodstuffCreate,
  FoodstuffOut,
  Unit,
} from '../../../core/api/generated';
import {
  getTextLimits,
  trimApiWhitespace,
} from '../../../core/api/validation/api-text-validation';
import {
  foodstuffCategoryChoices,
  foodstuffFieldLabels,
  foodstuffUnitChoices,
} from '../../constants/foodstuff-labels';
import { MatIconModule } from '@angular/material/icon';
import { MatCardModule } from '@angular/material/card';
import { decimalValidator } from '../../../core/api/validation/decimal-validation';
import { nutritionRules } from '../../../core/api/rules/foodstuff-write-rules';
import { textValidator } from '../../../core/api/validation/api-text-validation';
import {
  zFoodstuffCreate,
  zFoodstuffUpdate,
} from '../../../core/api/generated/zod.gen';
import { FoodstuffImageService } from '../../services/foodstuff-image.service';
import { foodstuffImagePlaceholder } from '../../../core/constants/image-assets';
import { normalizeFoodstuffDetails } from '../../models/foodstuff-details';

const textRules = {
  create: {
    name: zFoodstuffCreate.shape.name,
    brand: zFoodstuffCreate.shape.brand,
    details: zFoodstuffCreate.shape.details,
  },
  update: {
    name: zFoodstuffUpdate.shape.name,
    brand: zFoodstuffUpdate.shape.brand,
    details: zFoodstuffUpdate.shape.details,
  },
};

const textConstraints = {
  create: {
    name: getTextLimits(textRules.create.name, true),
    brand: getTextLimits(textRules.create.brand, false),
    details: getTextLimits(textRules.create.details, false),
  },
  update: {
    name: getTextLimits(textRules.update.name, true),
    brand: getTextLimits(textRules.update.brand, false),
    details: getTextLimits(textRules.update.details, false),
  },
};

@Component({
  selector: 'app-foodstuff-form',
  providers: [ImageEditorState],
  imports: [
    ImageEditorComponent,
    NutritionDisplayComponent,
    ReactiveFormsModule,
    MatButtonModule,
    MatFormFieldModule,
    MatInputModule,
    MatSelectModule,
    MatIconModule,
    MatCardModule,
  ],
  templateUrl: './foodstuff-form.component.html',
  styleUrl: './foodstuff-form.component.scss',
})
export class FoodstuffFormComponent {
  private readonly fb = inject(FormBuilder);
  readonly image = inject(ImageEditorState);
  private readonly destroyRef = inject(DestroyRef);

  readonly foodstuff = input<Partial<FoodstuffOut> | null>(null);
  readonly submitLabel = input.required<string>();
  readonly submitting = input(false);

  readonly submitted = output<FoodstuffCreate>();
  readonly uploadingChanged = output<boolean>();

  readonly busy = this.image.busy;

  readonly imagePlaceholder = foodstuffImagePlaceholder;
  readonly unitChoices = foodstuffUnitChoices;
  readonly categoryChoices = foodstuffCategoryChoices;
  readonly fieldLabels = foodstuffFieldLabels;

  private readonly mode = computed(() =>
    this.foodstuff() ? 'update' : 'create',
  );
  readonly detailsMaxLength = computed(
    () => textConstraints[this.mode()].details.max,
  );

  readonly form = this.fb.group({
    name: this.fb.nonNullable.control('', (control) => {
      const limits = textConstraints[this.mode()].name;
      return textValidator(limits.min, limits.max, true)(control);
    }),
    brand: this.fb.control<string | null>('', (control) => {
      const limits = textConstraints[this.mode()].brand;
      return textValidator(limits.min, limits.max, false)(control);
    }),
    details: this.fb.control<string | null>(null, (control) => {
      const limits = textConstraints[this.mode()].details;
      return textValidator(limits.min, limits.max, false)(control);
    }),
    unit: this.fb.control<Unit | null>(null, (control) =>
      zFoodstuffCreate.shape.unit.safeParse(control.value).success
        ? null
        : { invalidUnit: true },
    ),
    category: this.fb.control<FoodstuffCategory | null>(null),
    kcal: this.fb.control<number | null>(null, (control) =>
      decimalValidator(nutritionRules.kcal[this.mode()])(control),
    ),
    carbs: this.fb.control<number | null>(null, (control) =>
      decimalValidator(nutritionRules.carbs[this.mode()])(control),
    ),
    protein: this.fb.control<number | null>(null, (control) =>
      decimalValidator(nutritionRules.protein[this.mode()])(control),
    ),
    fat: this.fb.control<number | null>(null, (control) =>
      decimalValidator(nutritionRules.fat[this.mode()])(control),
    ),
    fiber: this.fb.control<number | null>(null, (control) =>
      decimalValidator(nutritionRules.fiber[this.mode()])(control),
    ),
  });

  readonly nutrition: Signal<NutritionSummary>;

  constructor() {
    this.nutrition = this.createNutritionSummary();
    this.syncFormWithFoodstuff();
    this.revalidateFormOnModeChange();
    this.syncFormWithBusyState();
    this.connectImageEditor();
  }

  async onSubmit(): Promise<void> {
    if (this.busy() || this.image.invalidImageSelection()) return;
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    const {
      name,
      brand,
      details,
      unit,
      category,
      kcal,
      carbs,
      protein,
      fat,
      fiber,
    } = this.form.getRawValue();
    if (unit === null) return;
    await this.image.submit((imageIdChange) => {
      this.submitted.emit({
        name: trimApiWhitespace(name),
        brand: normalizeFoodstuffDetails(brand),
        details: normalizeFoodstuffDetails(details),
        unit,
        category,
        kcal,
        carbs,
        protein,
        fat,
        fiber,
        ...(imageIdChange === undefined ? {} : { imageId: imageIdChange }),
      });
    });
  }

  private createNutritionSummary(): Signal<NutritionSummary> {
    const formValue = toSignal(this.form.valueChanges, {
      initialValue: this.form.getRawValue(),
    });
    return computed(() => toNutritionSummary(formValue()));
  }

  private syncFormWithFoodstuff(): void {
    effect(() => {
      const foodstuff = this.foodstuff();
      if (foodstuff) untracked(() => this.form.patchValue(foodstuff));
    });
  }

  private revalidateFormOnModeChange(): void {
    effect(() => {
      this.mode();
      Object.values(this.form.controls).forEach((control) =>
        control.updateValueAndValidity({ emitEvent: false }),
      );
    });
  }

  private syncFormWithBusyState(): void {
    effect(() => {
      if (this.busy()) this.form.disable({ emitEvent: false });
      else this.form.enable({ emitEvent: false });
    });
  }

  private connectImageEditor(): void {
    this.image.connect(
      inject(FoodstuffImageService),
      computed(() => this.foodstuff()?.imageId ?? null),
      this.submitting,
    );
    this.image.preparingChanged
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe((busy) => this.uploadingChanged.emit(busy));
  }
}
