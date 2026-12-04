import { Component } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { page, userEvent } from 'vitest/browser';
import { describe, expect, it } from 'vitest';
import { IntegerStepperComponent } from './integer-stepper.component';

@Component({
  imports: [IntegerStepperComponent],
  template: `<app-integer-stepper
    label="Count"
    decrementLabel="Decrease"
    incrementLabel="Increase"
    [value]="value"
    [min]="1"
    [max]="max"
    [stepSize]="stepSize"
    [allowEmpty]="allowEmpty"
    (valueChange)="value = $event"
  />`,
})
class StepperHost {
  value: number | null = 2;
  max = 99;
  stepSize = 1;
  allowEmpty = false;
}

function mount(
  value: number | null = 2,
  { max = 99, stepSize = 1, allowEmpty = false } = {},
) {
  const fixture = TestBed.createComponent(StepperHost);
  fixture.componentInstance.value = value;
  fixture.componentInstance.max = max;
  fixture.componentInstance.stepSize = stepSize;
  fixture.componentInstance.allowEmpty = allowEmpty;
  fixture.detectChanges();
  const host = fixture.nativeElement as HTMLElement;
  const field = host.querySelector<HTMLInputElement>('input')!;
  const minus = host.querySelector<HTMLButtonElement>(
    'button[aria-label="Decrease"]',
  )!;
  const plus = host.querySelector<HTMLButtonElement>(
    'button[aria-label="Increase"]',
  )!;
  const detect = () => fixture.detectChanges();
  return { fixture, host, field, minus, plus, detect };
}

async function replace(field: HTMLInputElement, text: string): Promise<void> {
  await userEvent.click(field);
  await userEvent.clear(field);
  if (text) await userEvent.type(field, text);
}

async function draft(
  field: HTMLInputElement,
  text: string,
  entry: 'append exponent' | 'fill' | 'replace',
): Promise<void> {
  if (entry === 'append exponent') {
    await userEvent.click(field);
    await userEvent.keyboard('{End}e');
  } else if (entry === 'fill') await userEvent.fill(field, text);
  else await replace(field, text);
}

describe('native integer stepper interactions', () => {
  it('updates while typing with the number field focused', async () => {
    const v = mount(1);
    await replace(v.field, '4');
    v.detect();
    expect(document.activeElement).toBe(v.field);
    expect(v.field.value).toBe('4');
    expect(v.fixture.componentInstance.value).toBe(4);
  });

  it('clears an optional value while the number field stays focused', async () => {
    const v = mount(17, { allowEmpty: true });
    await replace(v.field, '');
    v.detect();
    expect(document.activeElement).toBe(v.field);
    expect(v.field.value).toBe('');
    expect(v.fixture.componentInstance.value).toBeNull();
  });

  it.each([
    { start: 1, key: 'ArrowDown' },
    { start: 99, key: 'ArrowUp' },
  ])('clamps the outward arrow at $start', async ({ start, key }) => {
    const v = mount(start);
    await userEvent.click(v.field);
    await userEvent.keyboard(`{${key}}`);
    v.detect();
    expect(v.field.value).toBe(String(start));
    expect(String(v.fixture.componentInstance.value)).toBe(String(start));
  });

  it.each([
    { start: 1, key: 'ArrowUp', expected: '2' },
    { start: 99, key: 'ArrowDown', expected: '98' },
  ])('steps inward from $start', async ({ start, key, expected }) => {
    const v = mount(start);
    await userEvent.click(v.field);
    await userEvent.keyboard(`{${key}}`);
    v.detect();
    expect(v.field.value).toBe(expected);
    expect(String(v.fixture.componentInstance.value)).toBe(expected);
  });

  it.each([
    { start: 995, key: 'ArrowUp', expected: '999' },
    { start: 5, key: 'ArrowDown', expected: '1' },
  ])(
    'stops at the bound when stepping from $start',
    async ({ start, key, expected }) => {
      const v = mount(start, { max: 999, stepSize: 10 });
      await userEvent.click(v.field);
      await userEvent.keyboard(`{${key}}`);
      v.detect();
      expect(v.field.value).toBe(expected);
      expect(String(v.fixture.componentInstance.value)).toBe(expected);
    },
  );

  it.each([
    { name: 'empty', text: '', entry: 'replace' as const, validity: undefined },
    {
      name: 'incomplete exponent',
      text: '2e',
      entry: 'append exponent' as const,
      validity: 'badInput' as const,
    },
    {
      name: 'fractional',
      text: '2.5',
      entry: 'replace' as const,
      validity: 'stepMismatch' as const,
    },
    {
      name: 'underflow',
      text: '0',
      entry: 'replace' as const,
      validity: 'rangeUnderflow' as const,
    },
    {
      name: 'overflow',
      text: '100',
      entry: 'fill' as const,
      validity: 'rangeOverflow' as const,
    },
  ])(
    'preserves committed value while editing $name draft',
    async ({ text, entry, validity }) => {
      const v = mount();
      await draft(v.field, text, entry);
      v.detect();
      expect(document.activeElement).toBe(v.field);
      expect(v.field.value).toBe(text === '2e' ? '' : text);
      if (validity) expect(v.field.validity[validity]).toBe(true);
      expect(String(v.fixture.componentInstance.value)).toBe('2');
    },
  );

  it('restores a draft on physical Enter', async () => {
    const v = mount();
    await replace(v.field, '0');
    await userEvent.keyboard('{Enter}');
    v.detect();
    expect(v.field.value).toBe('2');
    expect(String(v.fixture.componentInstance.value)).toBe('2');
  });

  it('restores latest committed value on physical Escape', async () => {
    const v = mount();
    await replace(v.field, '3');
    v.detect();
    await replace(v.field, '0');
    await userEvent.keyboard('{Escape}');
    v.detect();
    expect(v.field.value).toBe('3');
    expect(String(v.fixture.componentInstance.value)).toBe('3');
  });

  it.each([
    { key: 'ArrowUp', expected: '3' },
    { key: 'ArrowDown', expected: '1' },
  ])(
    'steps from last committed count with $key and a draft',
    async ({ key, expected }) => {
      const v = mount();
      await replace(v.field, '0');
      await userEvent.keyboard(`{${key}}`);
      v.detect();
      expect(v.field.value).toBe(expected);
      expect(String(v.fixture.componentInstance.value)).toBe(expected);
    },
  );

  it('normalizes an invalid draft on an outward arrow at a bound', async () => {
    const v = mount(1);
    await replace(v.field, '0');
    await userEvent.keyboard('{ArrowDown}');
    v.detect();
    expect(v.field.value).toBe('1');
    expect(String(v.fixture.componentInstance.value)).toBe('1');
  });

  it('restores an empty value when invalid input loses focus', async () => {
    const v = mount(null, { allowEmpty: true });
    await replace(v.field, '0');
    await userEvent.tab();
    v.detect();
    expect(v.field.value).toBe('');
    expect(v.fixture.componentInstance.value).toBeNull();
  });

  it.each(['', '0'])(
    'restores the committed value when a required field containing %j loses focus',
    async (draftValue) => {
      const v = mount();
      await replace(v.field, draftValue);
      await userEvent.tab();
      v.detect();
      expect(v.field.value).toBe('2');
      expect(v.fixture.componentInstance.value).toBe(2);
    },
  );

  it.each(['Enter', 'blur'])(
    'normalizes a legal noncanonical integer on %s',
    async (method) => {
      const v = mount();
      await replace(v.field, '003');
      v.detect();
      expect(v.field.value).toBe('003');
      expect(String(v.fixture.componentInstance.value)).toBe('3');
      if (method === 'Enter') await userEvent.keyboard('{Enter}');
      else await userEvent.tab();
      v.detect();
      expect(v.field.value).toBe('3');
      expect(String(v.fixture.componentInstance.value)).toBe('3');
    },
  );

  it.each(['0', '3'])(
    'prevents implicit form submission on Enter for %s',
    async (value) => {
      const v = mount();
      const form = document.createElement('form');
      form.noValidate = true;
      v.host.before(form);
      form.append(v.host);
      const submit = document.createElement('button');
      submit.type = 'submit';
      form.append(submit);
      let submissions = 0;
      form.addEventListener('submit', (event) => {
        event.preventDefault();
        submissions++;
      });
      await replace(v.field, value);
      await userEvent.keyboard('{Enter}');
      expect(submissions).toBe(0);
    },
  );

  it.each([
    { start: 2, expected: ['minus', 'field', 'plus'] },
    { start: 1, expected: ['field', 'plus'] },
    { start: 99, expected: ['minus', 'field'] },
  ])('tabs through enabled controls at $start', async ({ start, expected }) => {
    const v = mount(start);
    const before = document.createElement('button');
    const after = document.createElement('button');
    v.host.before(before);
    v.host.after(after);
    before.focus();
    const controls: Record<string, HTMLElement> = {
      minus: v.minus,
      field: v.field,
      plus: v.plus,
    };
    for (const name of expected) {
      await userEvent.tab();
      expect(document.activeElement).toBe(controls[name]);
    }
    await userEvent.tab();
    expect(document.activeElement).toBe(after);
    before.remove();
    after.remove();
  });

  it('shows a visible focus outline on each control', async () => {
    const v = mount();
    const before = document.createElement('button');
    v.host.before(before);
    before.focus();
    const context = document.createElement('canvas').getContext('2d')!;
    const channels = (color: string) => {
      context.clearRect(0, 0, 1, 1);
      context.fillStyle = color;
      context.fillRect(0, 0, 1, 1);
      return Array.from(context.getImageData(0, 0, 1, 1).data);
    };
    const surface = channels(getComputedStyle(v.host).backgroundColor);
    for (const element of [v.minus, v.field, v.plus]) {
      await userEvent.tab();
      expect(document.activeElement).toBe(element);
      const css = getComputedStyle(element);
      expect(css.outlineStyle).not.toBe('none');
      expect(parseFloat(css.outlineWidth)).toBeGreaterThan(0);
      const outline = channels(css.outlineColor);
      expect(outline[3]).toBeGreaterThan(0);
      expect(outline).not.toEqual(surface);
    }
    before.remove();
  });
});

describe('accessible integer stepper', () => {
  it('exposes custom roles and names', () => {
    const v = mount();
    const root = page.elementLocator(v.host);
    expect(
      root.getByRole('spinbutton', { name: 'Count', exact: true }).element(),
    ).toBe(v.field);
    expect(
      root.getByRole('button', { name: 'Decrease', exact: true }).element(),
    ).toBe(v.minus);
    expect(
      root.getByRole('button', { name: 'Increase', exact: true }).element(),
    ).toBe(v.plus);
  });
});
