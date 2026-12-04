import { Component, input } from '@angular/core';
import type { FormControl } from '@angular/forms';
import type { NutritionResult } from '../../models/nutrition-result';
import { NutritionAmountComponent } from '../nutrition-amount/nutrition-amount.component';

@Component({
  selector: 'app-nutrition-value',
  imports: [NutritionAmountComponent],
  templateUrl: './nutrition-value.component.html',
  styleUrl: './nutrition-value.component.scss',
})
export class NutritionValueComponent {
  readonly label = input.required<string>();
  readonly value = input.required<NutritionResult>();
  readonly control = input<FormControl<number | null>>();
}
