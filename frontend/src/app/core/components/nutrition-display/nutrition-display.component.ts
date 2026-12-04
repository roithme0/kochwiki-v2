import { NgTemplateOutlet } from '@angular/common';
import { Component, computed, input, TemplateRef } from '@angular/core';
import type { FormControl } from '@angular/forms';
import { NutritionSummary } from '../../models/nutrition-result';
import { buildNutritionLegend, macroKeys } from '../../utils/nutrition-legend';
import { ChartLegendElementComponent } from '../chart-legend-element/chart-legend-element.component';
import { MacroChartComponent } from '../macro-chart/macro-chart.component';
import { NutritionValueComponent } from '../nutrition-value/nutrition-value.component';

interface NutrientControls {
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
    NgTemplateOutlet,
  ],
  templateUrl: './nutrition-display.component.html',
  styleUrl: './nutrition-display.component.scss',
})
export class NutritionDisplayComponent {
  readonly nutrition = input.required<NutritionSummary>();
  readonly chartMaxDiameter = input('26rem');
  readonly chartCenter = input<TemplateRef<unknown>>();
  readonly nutrientControls = input<NutrientControls>();

  readonly macroKeys = macroKeys;

  readonly legend = computed(() => buildNutritionLegend(this.nutrition()));
}
