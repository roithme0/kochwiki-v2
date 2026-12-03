import {
  AfterViewInit,
  Component,
  ElementRef,
  input,
  OnChanges,
  output,
  SimpleChanges,
  viewChild,
} from '@angular/core';

@Component({
  selector: 'app-integer-stepper',
  templateUrl: './integer-stepper.component.html',
  styleUrl: './integer-stepper.component.scss',
})
export class IntegerStepperComponent implements AfterViewInit, OnChanges {
  readonly value = input.required<number>();
  readonly min = input.required<number>();
  readonly max = input.required<number>();
  readonly label = input.required<string>();
  readonly decrementLabel = input.required<string>();
  readonly incrementLabel = input.required<string>();

  readonly valueChange = output<number>();

  private readonly field =
    viewChild.required<ElementRef<HTMLInputElement>>('field');

  private emittedValue: number | undefined;

  ngAfterViewInit(): void {
    this.restoreDisplayedValue();
  }

  ngOnChanges(changes: SimpleChanges): void {
    const change = changes['value'];
    if (
      change &&
      !change.firstChange &&
      change.currentValue !== this.emittedValue
    ) {
      this.restoreDisplayedValue();
    }
    this.emittedValue = undefined;
  }

  onInput(event: Event): void {
    const field = event.target as HTMLInputElement;
    const value = field.valueAsNumber;
    if (
      field.value !== '' &&
      Number.isInteger(value) &&
      value >= this.min() &&
      value <= this.max()
    ) {
      if (value !== this.value()) {
        this.emittedValue = value;
        this.valueChange.emit(value);
      }
    }
  }

  restoreDisplayedValue(): void {
    this.field().nativeElement.value = String(this.value());
  }

  step(delta: number): void {
    const next = Math.min(
      this.max(),
      Math.max(this.min(), this.value() + delta),
    );
    if (next !== this.value()) {
      this.emittedValue = next;
      this.valueChange.emit(next);
    }
    this.field().nativeElement.value = String(next);
  }

  onKeydown(event: KeyboardEvent): void {
    if (event.key === 'Enter' || event.key === 'Escape') {
      event.preventDefault();
      this.restoreDisplayedValue();
    } else if (event.key === 'ArrowUp' || event.key === 'ArrowDown') {
      event.preventDefault();
      this.step(event.key === 'ArrowUp' ? 1 : -1);
    }
  }
}
