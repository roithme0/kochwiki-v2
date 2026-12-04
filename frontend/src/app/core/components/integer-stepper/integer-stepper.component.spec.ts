import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { describe, expect, it } from 'vitest';
import { IntegerStepperComponent } from './integer-stepper.component';

@Component({
  imports: [IntegerStepperComponent],
  template: `<app-integer-stepper
    label="Menge"
    decrementLabel="Weniger"
    incrementLabel="Mehr"
    [value]="value"
    [min]="5"
    [max]="7"
    (valueChange)="changed($event)"
  />`,
})
class Host {
  value: number | null = 6;
  events: (number | null)[] = [];
  changed(value: number | null): void {
    this.events.push(value);
    this.value = value;
  }
}

function mount(value = 6) {
  const fixture = TestBed.createComponent(Host);
  fixture.componentInstance.value = value;
  fixture.detectChanges();
  const host = fixture.nativeElement as HTMLElement;
  const field = host.querySelector<HTMLInputElement>('input')!;
  const minus = host.querySelector<HTMLButtonElement>(
    'button[aria-label="Weniger"]',
  )!;
  const plus = host.querySelector<HTMLButtonElement>(
    'button[aria-label="Mehr"]',
  )!;
  const input = (value: string) => {
    field.value = value;
    field.dispatchEvent(new Event('input'));
    fixture.detectChanges();
  };
  return { fixture, field, minus, plus, input };
}

describe('integer stepper', () => {
  it.each([
    { label: 'changed', input: '7', expected: [7] },
    { label: 'unchanged', input: '6', expected: [] },
    { label: 'empty', input: '', expected: [] },
    { label: 'fractional', input: '5.5', expected: [] },
    { label: 'below', input: '4', expected: [] },
    { label: 'above', input: '8', expected: [] },
  ])(
    'emits only valid changed value for $label input',
    ({ input, expected }) => {
      const v = mount();
      v.input(input);
      expect(v.fixture.componentInstance.events).toEqual(expected);
    },
  );

  it.each([
    { value: 5, stepDownDisabled: true, stepUpDisabled: false },
    { value: 7, stepDownDisabled: false, stepUpDisabled: true },
  ])(
    'applies custom bounds and disables outward button at $value',
    ({ value, stepDownDisabled, stepUpDisabled }) => {
      const v = mount(value);
      expect(v.field.min).toBe('5');
      expect(v.field.max).toBe('7');
      expect(v.minus.disabled).toBe(stepDownDisabled);
      expect(v.plus.disabled).toBe(stepUpDisabled);
    },
  );

  it.each([
    { button: 'minus' as const, expected: 5 },
    { button: 'plus' as const, expected: 7 },
  ])(
    'steps from committed value with a draft when button $button is activated',
    ({ button, expected }) => {
      const v = mount(5);
      v.input('6');
      v.field.focus();
      v.input('4');
      v[button].click();
      v.fixture.detectChanges();
      expect(v.fixture.componentInstance.events).toEqual([6, expected]);
      expect(v.field.value).toBe(String(expected));
    },
  );
});
