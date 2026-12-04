import { Component, input } from '@angular/core';
import { MatCardModule } from '@angular/material/card';
import { NutritionSummary } from '../../models/nutrition-result';
import { NutritionDisplayComponent } from '../nutrition-display/nutrition-display.component';

@Component({
  selector: 'app-nutrition-card',
  imports: [MatCardModule, NutritionDisplayComponent],
  templateUrl: './nutrition-card.component.html',
})
export class NutritionCardComponent {
  readonly nutrition = input.required<NutritionSummary>();
  readonly basis = input.required<string>();
  readonly showHeader = input(true);
}
