import { NgTemplateOutlet } from '@angular/common';
import { Component, computed, input, TemplateRef } from '@angular/core';
import { NutritionSummary } from '../../models/nutrition-result';
import { buildNutritionLegend } from '../../utils/nutrition-legend';
import { ChartLegendElementComponent } from '../chart-legend-element/chart-legend-element.component';
import { MacroChartComponent } from '../macro-chart/macro-chart.component';
import { NutritionValueComponent } from '../nutrition-value/nutrition-value.component';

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
  readonly nutrientRows = input<TemplateRef<unknown>>();

  readonly legend = computed(() =>
    Object.values(buildNutritionLegend(this.nutrition())),
  );
}
