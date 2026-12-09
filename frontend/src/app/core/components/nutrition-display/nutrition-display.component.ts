import { NativeNumberValidationDirective } from '../../api/native-number-validation.directive';
import { Component, computed, input } from '@angular/core';
import { ReactiveFormsModule } from '@angular/forms';
import type { FormControl } from '@angular/forms';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { nutritionLabels } from '../../constants/nutrition-labels';
import { NutritionSummary } from '../../models/nutrition-result';
import { buildNutritionLegend, macroKeys } from '../../utils/nutrition-legend';
import { ChartLegendElementComponent } from '../chart-legend-element/chart-legend-element.component';
import { MacroChartComponent } from '../macro-chart/macro-chart.component';
import { NutritionValueComponent } from '../nutrition-value/nutrition-value.component';

interface NutrientControls {
  readonly kcal: FormControl<number | null>;
  readonly carbs: FormControl<number | null>;
  readonly protein: FormControl<number | null>;
  readonly fat: FormControl<number | null>;
  readonly fiber: FormControl<number | null>;
}

@Component({
  selector: 'app-nutrition-display',
  imports: [
    MacroChartComponent,
    ChartLegendElementComponent,
    NutritionValueComponent,
    ReactiveFormsModule,
    MatFormFieldModule,
    MatInputModule,
    NativeNumberValidationDirective,
  ],
  templateUrl: './nutrition-display.component.html',
  styleUrl: './nutrition-display.component.scss',
})
export class NutritionDisplayComponent {
  readonly nutrition = input.required<NutritionSummary>();
  readonly chartMaxDiameter = input('26rem');
  readonly nutrientControls = input<NutrientControls>();

  readonly macroKeys = macroKeys;
  readonly nutritionLabels = nutritionLabels;

  readonly legend = computed(() => buildNutritionLegend(this.nutrition()));
}
