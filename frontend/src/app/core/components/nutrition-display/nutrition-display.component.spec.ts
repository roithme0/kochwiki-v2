import { TestBed } from '@angular/core/testing';
import { FormControl } from '@angular/forms';
import { By } from '@angular/platform-browser';
import { describe, expect, it, beforeEach } from 'vitest';
import { nutritionSummary } from '../../../testing/nutrition.fixtures';
import { MacroChartComponent } from '../macro-chart/macro-chart.component';
import { NutritionDisplayComponent } from './nutrition-display.component';

const exact = (value: number) => ({ status: 'exact' as const, value });
const nutrition = nutritionSummary({
  kcal: exact(300),
  carbs: exact(10),
  protein: exact(5),
  fat: exact(3.5),
  fiber: exact(7),
});
beforeEach(() =>
  TestBed.overrideComponent(MacroChartComponent, { set: { template: '' } }),
);

describe('nutrition display', () => {
  it('renders ordered nutrient legend entries and shares', () => {
    const fixture = TestBed.createComponent(NutritionDisplayComponent);
    fixture.componentRef.setInput('nutrition', nutrition);
    fixture.detectChanges();
    const rows = [
      ...(fixture.nativeElement as HTMLElement).querySelectorAll(
        'app-chart-legend-element',
      ),
    ];
    expect(
      rows.map((row) => row.querySelector('.display-name')!.textContent.trim()),
    ).toEqual(['Kohlenhydrate', 'Protein', 'Fett', 'Ballaststoffe']);
    expect(
      rows.map((row) =>
        row
          .querySelector('.value-percentage')!
          .textContent.trim()
          .replace(/\s/g, ''),
      ),
    ).toEqual(['13.3%', '6.7%', '10.5%', '4.7%']);
    expect(rows[3].textContent.replace(/\s/g, '')).toContain('7g');
  });

  it('renders an exact zero share', () => {
    const fixture = TestBed.createComponent(NutritionDisplayComponent);
    fixture.componentRef.setInput('nutrition', {
      ...nutrition,
      carbs: exact(0),
    });
    fixture.detectChanges();
    const share = (fixture.nativeElement as HTMLElement).querySelector(
      '.value-percentage',
    )!;
    expect(share.textContent.replace(/\s/g, '')).toBe('0%');
  });

  it('uses recorded calories for an overage total', () => {
    const fixture = TestBed.createComponent(NutritionDisplayComponent);
    fixture.componentRef.setInput('nutrition', {
      ...nutrition,
      kcal: exact(50),
    });
    fixture.detectChanges();
    const shares = [
      ...(fixture.nativeElement as HTMLElement).querySelectorAll(
        '.value-percentage',
      ),
    ];
    expect(
      shares.reduce(
        (sum, share) => sum + Number.parseFloat(share.textContent),
        0,
      ),
    ).toBeGreaterThan(100);
  });

  it('preserves labeled editable controls and units', () => {
    const controls = {
      kcal: new FormControl<number | null>(300),
      carbs: new FormControl<number | null>(10),
      protein: new FormControl<number | null>(5),
      fat: new FormControl<number | null>(3.5),
      fiber: new FormControl<number | null>(7),
    };
    const fixture = TestBed.createComponent(NutritionDisplayComponent);
    fixture.componentRef.setInput('nutrition', nutrition);
    fixture.componentRef.setInput('nutrientControls', controls);
    fixture.detectChanges();
    const host = fixture.nativeElement as HTMLElement;
    for (const label of [
      'Kalorien',
      'Kohlenhydrate',
      'Protein',
      'Fett',
      'Ballaststoffe',
    ])
      expect(host.querySelector(`input[aria-label="${label}"]`)).not.toBeNull();
    expect(host.querySelectorAll('app-chart-legend-element')).toHaveLength(4);
    expect(host.querySelector('.calories-field')!.textContent).toContain(
      'kcal',
    );
    expect(
      [...host.querySelectorAll('app-chart-legend-element')].every((row) =>
        row.textContent.includes('g'),
      ),
    ).toBe(true);
    const fiber = host.querySelector<HTMLInputElement>(
      'input[aria-label="Ballaststoffe"]',
    )!;
    fiber.value = '12';
    fiber.dispatchEvent(new Event('input'));
    expect(controls.fiber.value).toBe(12);
  });
});

it.each(['kcal', 'carbs', 'protein', 'fat', 'fiber'] as const)(
  'shows a placeholder and no percentages when %s is incomplete',
  (key) => {
    for (const result of [
      { status: 'unknown' as const, value: null },
      { status: 'minimum' as const, value: 12.5 },
    ]) {
      const fixture = TestBed.createComponent(NutritionDisplayComponent);
      fixture.componentRef.setInput('nutrition', {
        ...nutrition,
        [key]: result,
      });
      fixture.detectChanges();
      const host = fixture.nativeElement as HTMLElement;
      expect(host.querySelectorAll('.value-percentage')).toHaveLength(0);
      const chart = fixture.debugElement.query(
        By.directive(MacroChartComponent),
      ).componentInstance as MacroChartComponent;
      expect(chart.chartData()).toEqual({
        data: [1],
        backgroundColor: ['rgb(157, 145, 129)'],
      });
      const display =
        key === 'kcal'
          ? chart.displayedKcal()
          : host.querySelectorAll('app-chart-legend-element')[
              ['carbs', 'protein', 'fat', 'fiber'].indexOf(key)
            ].textContent;
      const normalized = display.replace(/\s/g, '');
      expect(normalized).toContain(
        result.status === 'unknown'
          ? '\u2014'
          : key === 'kcal'
            ? '\u226512kcal'
            : '\u226512.5g',
      );
      fixture.destroy();
    }
  },
);

it('shows a placeholder for exact zero calories while preserving amounts', () => {
  const fixture = TestBed.createComponent(NutritionDisplayComponent);
  fixture.componentRef.setInput('nutrition', {
    ...nutrition,
    kcal: exact(0),
    fiber: exact(0),
  });
  fixture.detectChanges();
  const chart = fixture.debugElement.query(By.directive(MacroChartComponent))
    .componentInstance as MacroChartComponent;
  const host = fixture.nativeElement as HTMLElement;
  expect(chart.chartData().data).toEqual([1]);
  expect(chart.displayedKcal()).toBe('0 kcal');
  expect(host.querySelectorAll('.value-percentage')).toHaveLength(0);
  expect(
    host
      .querySelector('app-chart-legend-element:last-child')!
      .textContent.replace(/\s/g, ''),
  ).toContain('0g');
});
