import { Component, input, output } from '@angular/core';
import { IntegerStepperComponent } from '../../../core/components/integer-stepper/integer-stepper.component';

@Component({
  selector: 'app-servings-row',
  imports: [IntegerStepperComponent],
  templateUrl: './servings-row.component.html',
  styleUrl: './servings-row.component.scss',
  host: { class: 'servings-row' },
})
export class ServingsRowComponent {
  readonly authoredServings = input.required<number>();
  readonly servings = input.required<number>();
  readonly resetKey = input.required<number>();

  readonly servingsChange = output<number>();
}
