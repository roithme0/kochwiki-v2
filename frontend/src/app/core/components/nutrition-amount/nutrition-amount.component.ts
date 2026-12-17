import { NativeNumberValidationDirective } from '../../api/validation/native-number-validation.directive';
import { Component, computed, inject, input, LOCALE_ID } from '@angular/core';
import { type FormControl, ReactiveFormsModule } from '@angular/forms';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import {
  formatNutritionResult,
  type NutritionResult,
} from '../../models/nutrition-result';

@Component({
  selector: 'app-nutrition-amount',
  imports: [
    ReactiveFormsModule,
    MatFormFieldModule,
    MatInputModule,
    NativeNumberValidationDirective,
  ],
  templateUrl: './nutrition-amount.component.html',
  styleUrl: './nutrition-amount.component.scss',
})
export class NutritionAmountComponent {
  readonly label = input.required<string>();
  readonly value = input.required<NutritionResult>();
  readonly control = input<FormControl<number | null>>();

  private readonly locale = inject(LOCALE_ID);

  readonly displayedValue = computed((): string => {
    const value = this.value();
    const formatted = formatNutritionResult(value, 1, this.locale);
    return value.status === 'unknown' ? formatted : `${formatted}\u00a0g`;
  });
}
