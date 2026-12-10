import { provideHttpClient } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { By } from '@angular/platform-browser';
import { describe, expect, it, vi } from 'vitest';
import { ArcElement } from 'chart.js';
import { userEvent } from 'vitest/browser';
import { MacroChartComponent } from '../../../core/components/macro-chart/macro-chart.component';
import { FoodstuffFormComponent } from './foodstuff-form.component';

describe('nutrition chart in the foodstuff form', () => {
  it('updates the rendered ring and legend as a nutrient is cleared and restored', async () => {
    TestBed.configureTestingModule({ providers: [provideHttpClient()] });
    const fixture = TestBed.createComponent(FoodstuffFormComponent);
    fixture.componentRef.setInput('submitLabel', 'Save');
    fixture.componentInstance.form.patchValue({
      name: 'Oats',
      unit: 'G',
      kcal: 300,
      carbs: 10,
      protein: 5,
      fat: 3.5,
      fiber: 7,
    });
    fixture.detectChanges();
    const host = fixture.nativeElement as HTMLElement;
    const chart = fixture.debugElement.query(By.directive(MacroChartComponent))
      .componentInstance as MacroChartComponent;
    const input = host.querySelector<HTMLInputElement>(
      'input[aria-label="Ballaststoffe"]',
    )!;
    const rows = () => [...host.querySelectorAll('app-chart-legend-element')];
    const percentages = () => host.querySelectorAll('.value-percentage');
    const arcs = () => chart.chart!.getDatasetMeta(0).data;
    const expectChartWeights = async (weights: number[]) => {
      expect(chart.chart!.data.datasets[0].data).toEqual(weights);
      await vi.waitFor(
        () => {
          expect(arcs()).toHaveLength(weights.length);
          weights.forEach((weight, i) => {
            expect((arcs()[i] as ArcElement).circumference).toBeCloseTo(
              (weight / 300) * 2 * Math.PI,
            );
          });
        },
        { timeout: 5000 },
      );
    };
    const setFiber = async (value: string) => {
      await userEvent.clear(input);
      if (value) await userEvent.fill(input, value);
      fixture.detectChanges();
      await fixture.whenStable();
    };
    const expectEmptyChart = async () => {
      await expect.poll(() => arcs().length).toBe(1);
      await expect
        .poll(() => (arcs()[0] as ArcElement).circumference, { timeout: 5000 })
        .toBeCloseTo(2 * Math.PI);
      expect((arcs()[0] as ArcElement).options.backgroundColor).toBe(
        'rgb(157, 145, 129)',
      );
      expect(chart.chart!.data.datasets[0].data).toEqual([1]);
      expect(chart.chart!.data.datasets[0].backgroundColor).toEqual([
        'rgb(157, 145, 129)',
      ]);
      expect(percentages()).toHaveLength(0);
    };

    expect(rows()).toHaveLength(4);
    expect(percentages()).toHaveLength(4);
    await expectChartWeights([40, 20, 31.5, 14, 194.5]);
    const colors = chart.chart!.data.datasets[0].backgroundColor as string[];
    rows().forEach((row, i) =>
      expect(
        getComputedStyle(row.querySelector('.color-indicator')!)
          .backgroundColor,
      ).toBe((arcs()[i] as ArcElement).options.backgroundColor),
    );
    arcs().forEach((arc, i) =>
      expect((arc as ArcElement).options.backgroundColor).toBe(colors[i]),
    );
    expect(colors[3]).not.toBe(colors[4]);
    await setFiber('');
    await expectEmptyChart();

    await setFiber('12');
    await expectChartWeights([40, 20, 31.5, 24, 184.5]);
    expect(percentages()).toHaveLength(4);
    arcs().forEach((arc, i) =>
      expect((arc as ArcElement).options.backgroundColor).toBe(colors[i]),
    );
    expect(
      rows()[3]
        .querySelector('.value-percentage')!
        .textContent.replace(/\s/g, ''),
    ).toBe('8%');
    await setFiber('');
    await expectEmptyChart();
  });
});
it.each([
  { name: 'zero estimates', values: [0, 0, 0, 0], count: 5 },
  { name: 'equality', values: [10, 5, 3.5, 7], count: 4, kcal: 105.5 },
  { name: 'overage', values: [10, 5, 3.5, 7], count: 4, kcal: 50 },
])('renders $name as a full ring', ({ values, count, kcal = 100 }) => {
  TestBed.configureTestingModule({ providers: [provideHttpClient()] });
  const fixture = TestBed.createComponent(FoodstuffFormComponent);
  fixture.componentRef.setInput('submitLabel', 'Save');
  fixture.componentInstance.form.patchValue({
    name: 'Oats',
    unit: 'G',
    kcal,
    carbs: values[0],
    protein: values[1],
    fat: values[2],
    fiber: values[3],
  });
  fixture.detectChanges();
  const chart = (
    fixture.debugElement.query(By.directive(MacroChartComponent))
      .componentInstance as MacroChartComponent
  ).chart!;
  chart.update('none');
  const arcs = chart.getDatasetMeta(0).data;
  expect(arcs).toHaveLength(count);
  if (values.every((value) => value === 0)) {
    arcs
      .slice(0, 4)
      .forEach((arc) => expect((arc as ArcElement).circumference).toBe(0));
    expect((arcs[4] as ArcElement).circumference).toBeCloseTo(2 * Math.PI);
  }
  expect(
    arcs.reduce((sum, arc) => sum + (arc as ArcElement).circumference, 0),
  ).toBeCloseTo(2 * Math.PI);
});
