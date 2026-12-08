import { ImageEditorComponent } from '../../../core/components/image-editor/image-editor.component';
import {
  Component,
  DestroyRef,
  computed,
  effect,
  inject,
  input,
  output,
} from '@angular/core';
import type { Signal } from '@angular/core';
import { takeUntilDestroyed, toSignal } from '@angular/core/rxjs-interop';
import { NutritionDisplayComponent } from '../../../core/components/nutrition-display/nutrition-display.component';
import type { NutritionSummary } from '../../../core/models/nutrition-result';
import { toNutritionSummary } from '../../../core/models/nutrition-result';
import { ImageEditorState } from '../../../core/services/image-editor-state.service';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { MatSelectModule } from '@angular/material/select';
import type {
  FoodstuffCreate,
  FoodstuffOut,
  Unit,
} from '../../../core/api/generated';
import { maxCodePointLengthValidator } from '../../../core/api/api-text-validation';
import {
  foodstuffFieldLabels,
  foodstuffUnitChoices,
} from '../../constants/foodstuff-labels';
import { MatIconModule } from '@angular/material/icon';
import { MatCardModule } from '@angular/material/card';
import { FoodstuffImageService } from '../../services/foodstuff-image.service';
import { foodstuffImagePlaceholder } from '../../../core/constants/image-assets';
import {
  createDetailsMaxLength,
  normalizeFoodstuffDetails,
  updateDetailsMaxLength,
} from '../../models/foodstuff-details';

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
  readonly fieldLabels = foodstuffFieldLabels;

  readonly detailsMaxLength = computed(() =>
    this.foodstuff() ? updateDetailsMaxLength : createDetailsMaxLength,
  );

  readonly form = this.fb.group({
    name: this.fb.nonNullable.control('', Validators.required.bind(Validators)),
    brand: this.fb.control<string | null>(''),
    details: this.fb.control<string | null>(
      null,
      maxCodePointLengthValidator(
        this.detailsMaxLength,
        normalizeFoodstuffDetails,
      ),
    ),
    unit: this.fb.control<Unit | null>(
      null,
      Validators.required.bind(Validators),
    ),
    kcal: this.fb.control<number | null>(null),
    carbs: this.fb.control<number | null>(null),
    protein: this.fb.control<number | null>(null),
    fat: this.fb.control<number | null>(null),
    fiber: this.fb.control<number | null>(null),
  });

  readonly nutrition: Signal<NutritionSummary>;

  constructor() {
    this.nutrition = this.createNutritionSummary();
    this.syncFormWithFoodstuff();
    this.syncFormWithBusyState();
    this.connectImageEditor();
  }

  async onSubmit(): Promise<void> {
    if (this.busy() || this.image.invalidImageSelection()) return;
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    const { name, brand, details, unit, kcal, carbs, protein, fat, fiber } =
      this.form.getRawValue();
    if (unit === null) return;
    await this.image.submit((imageIdChange) => {
      this.submitted.emit({
        name,
        brand,
        details: normalizeFoodstuffDetails(details),
        unit,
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
      if (foodstuff) this.form.patchValue(foodstuff);
      this.form.controls.details.updateValueAndValidity({ emitEvent: false });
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
