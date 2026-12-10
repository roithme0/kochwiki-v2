import type { AfterViewInit } from '@angular/core';
import {
  Component,
  computed,
  effect,
  ElementRef,
  input,
  inject,
  LOCALE_ID,
  OnDestroy,
  ViewChild,
} from '@angular/core';
import { Chart, DoughnutController, ArcElement } from 'chart.js';
import {
  NutritionSummary,
  formatNutritionResult,
} from '../../models/nutrition-result';
import { energyDistribution } from '../../utils/nutrition-legend';

const PLACEHOLDER_VALUE: number = 1;
const PLACEHOLDER_COLOR = 'rgb(157, 145, 129)';

@Component({
  selector: 'app-macro-chart',
  templateUrl: './macro-chart.component.html',
  styleUrl: './macro-chart.component.scss',
})
export class MacroChartComponent implements OnDestroy, AfterViewInit {
  nutrition = input.required<NutritionSummary>();
  showKcal = input<boolean>(true);

  private readonly locale = inject(LOCALE_ID);

  readonly displayedKcal = computed(
    () =>
      `${formatNutritionResult(this.nutrition().kcal, 0, this.locale)} kcal`,
  );
  readonly chartData = computed(() => {
    const slices = energyDistribution(this.nutrition()) ?? [
      { weight: PLACEHOLDER_VALUE, color: PLACEHOLDER_COLOR },
    ];
    return {
      data: slices.map((slice) => slice.weight),
      backgroundColor: slices.map((slice) => slice.color),
    };
  });

  @ViewChild('canvas')
  readonly canvas: ElementRef<HTMLCanvasElement> | undefined;

  chart: Chart | null = null;

  constructor() {
    this.createChartUpdateEffect();
  }

  private createChartUpdateEffect(): void {
    effect(() => {
      const projection = this.chartData();
      const chart = this.chart;
      const dataSet = chart?.data.datasets[0];
      if (chart == null || dataSet == null) return;
      dataSet.data = projection.data;
      dataSet.backgroundColor = projection.backgroundColor;
      chart.update();
    });
  }

  ngAfterViewInit(): void {
    Chart.register(DoughnutController, ArcElement);
    const canvasElement = this.canvas?.nativeElement;
    if (canvasElement != undefined) {
      this.chart = new Chart(canvasElement, {
        type: 'doughnut',
        options: { cutout: '70%' },
        data: { datasets: [{ ...this.chartData(), borderWidth: 0 }] },
      });
    }
  }

  ngOnDestroy(): void {
    this.chart?.destroy();
    this.chart = null;
  }
}
