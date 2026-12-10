import {
  AfterViewInit,
  Component,
  computed,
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
  readonly value = input.required<number | null>();
  readonly min = input.required<number>();
  readonly max = input.required<number>();
  readonly stepSize = input(1);
  readonly allowEmpty = input(false);
  readonly editing = input(false);
  readonly unit = input('');
  readonly label = input.required<string>();
  readonly decrementLabel = input.required<string>();
  readonly incrementLabel = input.required<string>();

  readonly valueChange = output<number | null>();

  readonly decrementDisabled = computed(() => {
    const value = this.value();
    return value === null || value <= this.min();
  });

  readonly incrementDisabled = computed(() => {
    const value = this.value();
    return value !== null && value >= this.max();
  });

  private readonly field =
    viewChild.required<ElementRef<HTMLInputElement>>('field');

  private emittedValue: number | null | undefined;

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
    if (this.allowEmpty() && field.value === '' && !field.validity.badInput) {
      this.emitValue(null);
      return;
    }

    if (
      field.value !== '' &&
      Number.isInteger(value) &&
      value >= this.min() &&
      value <= this.max()
    ) {
      this.emitValue(value);
    }
  }

  onBlur(): void {
    this.restoreDisplayedValue();
  }

  restoreDisplayedValue(): void {
    this.field().nativeElement.value = String(this.value() ?? '');
  }

  step(direction: -1 | 1): void {
    const value = this.value();
    const size = this.stepSize();
    if (value === null && direction === -1) {
      this.field().nativeElement.value = '';
      return;
    }

    const current = (value ?? 0) / size;
    const multiple = direction === 1 ? Math.floor(current) : Math.ceil(current);
    const next = Math.min(
      this.max(),
      Math.max(this.min(), (multiple + direction) * size),
    );
    this.emitValue(next);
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

  private emitValue(value: number | null): void {
    if (value !== this.value()) {
      this.emittedValue = value;
      this.valueChange.emit(value);
    }
  }
}
