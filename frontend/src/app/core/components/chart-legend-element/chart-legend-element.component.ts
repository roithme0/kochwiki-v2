import { Component, computed, input } from '@angular/core';
import type { FormControl } from '@angular/forms';
import { ChartLegendElement } from '../../models/chart-legend-element';
import { NutritionAmountComponent } from '../nutrition-amount/nutrition-amount.component';

@Component({
  selector: 'app-chart-legend-element',
  imports: [NutritionAmountComponent],
  templateUrl: './chart-legend-element.component.html',
  styleUrl: './chart-legend-element.component.scss',
})
export class ChartLegendElementComponent {
  legendElement = input.required<ChartLegendElement>();
  readonly control = input<FormControl<number | null>>();

  displayedValuePercentage = computed((): number | null => {
    const valuePercentage: number | null | undefined =
      this.legendElement().valuePercentage;
    return valuePercentage == null ? null : this.round(valuePercentage, 1);
  });

  private round(value: number, precision: number): number {
    const multiplier = Math.pow(10, precision);
    return Math.round(value * multiplier) / multiplier;
  }
}
