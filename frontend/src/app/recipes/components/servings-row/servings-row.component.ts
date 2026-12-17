import {
  servingsMin,
  servingsMax,
} from '../../../core/api/rules/recipe-write-rules';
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
  readonly servingsMin = servingsMin;
  readonly servingsMax = servingsMax;

  readonly servings = input.required<number>();
  readonly resetKey = input(0);
  readonly editing = input(false);

  readonly servingsChange = output<number>();

  setServings(value: number | null): void {
    if (value !== null) this.servingsChange.emit(value);
  }
}
