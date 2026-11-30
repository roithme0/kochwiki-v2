import { TestBed } from '@angular/core/testing';
import { MatDialog } from '@angular/material/dialog';
import { Subject } from 'rxjs';
import { page, userEvent } from 'vitest/browser';
import { foodstuffOut } from '../../../testing/foodstuff.fixtures';
import { FoodstuffBackendService } from '../../services/foodstuff-backend.service';
import { FoodstuffImageService } from '../../services/foodstuff-image.service';
import { RecipeBackendService } from '../../../recipes/services/recipe-backend.service';
import { PageHeaderService } from '../../../core/services/page-header.service';
import { SnackBarService } from '../../../core/services/snack-bar.service';
import { Router } from '@angular/router';
import { FoodstuffsPageStateService } from '../../services/foodstuffs-page-state.service';
import { FoodstuffsPageComponent } from './foodstuffs-page.component';

it('centers the empty search and retains it after a refresh failure', async () => {
  const getAllFoodstuffs = vi.fn().mockResolvedValue([]);
  vi.spyOn(console, 'error').mockImplementation(() => {});
  TestBed.configureTestingModule({
    providers: [
      {
        provide: FoodstuffBackendService,
        useValue: { getAllFoodstuffs, foodstuffsChanged$: new Subject<void>() },
      },
      {
        provide: RecipeBackendService,
        useValue: { recipesChanged$: new Subject<void>() },
      },
      { provide: FoodstuffImageService, useValue: {} },
      { provide: PageHeaderService, useValue: { updateHeader: vi.fn() } },
      { provide: SnackBarService, useValue: { open: vi.fn() } },
      { provide: MatDialog, useValue: { open: vi.fn() } },
    ],
  });
  const fixture = TestBed.createComponent(FoodstuffsPageComponent);
  const host = fixture.nativeElement as HTMLElement;
  host.style.height = '600px';
  host.style.width = '320px';
  fixture.detectChanges();
  await fixture.whenStable();
  fixture.componentInstance.foodstuffsPageState.searchBy = 'missing';
  fixture.detectChanges();

  const viewport = host.querySelector<HTMLElement>('app-foodstuffs-list')!;
  const message = host.querySelector<HTMLElement>('.empty-state p')!;
  const reset = host.querySelector<HTMLElement>('.empty-state button')!;
  const viewportRect = viewport.getBoundingClientRect();
  const messageRect = message.getBoundingClientRect();
  const resetRect = reset.getBoundingClientRect();
  expect(messageRect.left + messageRect.width / 2).toBeCloseTo(
    viewportRect.left + viewportRect.width / 2,
    0,
  );
  expect((messageRect.top + resetRect.bottom) / 2).toBeCloseTo(
    viewportRect.top + viewportRect.height / 2,
    0,
  );

  getAllFoodstuffs.mockRejectedValueOnce(new Error('failed'));
  await fixture.componentInstance.catalogue.refresh();
  fixture.detectChanges();
  expect(host.querySelector('app-foodstuffs-list')).not.toBeNull();
  expect(host.querySelector('app-error-hint')).toBeNull();
  fixture.destroy();
});

it('centers the error state after an initial load failure', async () => {
  vi.spyOn(console, 'error').mockImplementation(() => {});
  TestBed.configureTestingModule({
    providers: [
      {
        provide: FoodstuffBackendService,
        useValue: {
          getAllFoodstuffs: vi.fn().mockRejectedValue(new Error('failed')),
          foodstuffsChanged$: new Subject<void>(),
        },
      },
      {
        provide: RecipeBackendService,
        useValue: { recipesChanged$: new Subject<void>() },
      },
      { provide: FoodstuffImageService, useValue: {} },
      { provide: PageHeaderService, useValue: { updateHeader: vi.fn() } },
      { provide: SnackBarService, useValue: { open: vi.fn() } },
      { provide: MatDialog, useValue: { open: vi.fn() } },
    ],
  });
  const fixture = TestBed.createComponent(FoodstuffsPageComponent);
  const host = fixture.nativeElement as HTMLElement;
  host.style.height = '600px';
  host.style.width = '320px';
  fixture.detectChanges();
  await fixture.whenStable();
  fixture.detectChanges();
  const container = host
    .querySelector<HTMLElement>('main')!
    .getBoundingClientRect();
  const hint = host.querySelector<HTMLElement>('app-error-hint')!;
  const bounds = hint.getBoundingClientRect();
  expect(bounds.left + bounds.width / 2).toBeCloseTo(
    container.left + container.width / 2,
    0,
  );
  expect(bounds.top + bounds.height / 2).toBeCloseTo(
    container.top + container.height / 2,
    0,
  );
  expect(hint.querySelector('mat-icon')?.getAttribute('fontIcon')).toBe(
    'error',
  );
  expect(hint.querySelector('p')?.textContent?.trim()).toBe(
    'Zutaten konnten nicht geladen werden.',
  );
  fixture.destroy();
});

it.each([320, 640])(
  'keeps the final row above floating controls, resets scrolling on search and supports native keyboard activation at %i px',
  async (width) => {
    await page.viewport(width, 800);
    const open = vi.fn();
    const navigate = vi.fn();
    const records = Array.from({ length: 30 }, (_, id) =>
      foodstuffOut({ id, name: `Item ${String(id).padStart(2, '0')}` }),
    );
    let resolveRefresh!: (value: typeof records) => void;
    const getAllFoodstuffs = vi.fn().mockResolvedValue(records);
    TestBed.configureTestingModule({
      providers: [
        {
          provide: FoodstuffBackendService,
          useValue: {
            getAllFoodstuffs,
            foodstuffsChanged$: new Subject<void>(),
          },
        },
        {
          provide: RecipeBackendService,
          useValue: { recipesChanged$: new Subject<void>() },
        },
        { provide: FoodstuffImageService, useValue: {} },
        { provide: PageHeaderService, useValue: { updateHeader: vi.fn() } },
        { provide: SnackBarService, useValue: { open: vi.fn() } },
        { provide: MatDialog, useValue: { open } },
        { provide: Router, useValue: { navigate } },
      ],
    });
    const fixture = TestBed.createComponent(FoodstuffsPageComponent);
    const host = fixture.nativeElement as HTMLElement;
    host.style.height = '600px';
    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();
    let viewport = host.querySelector<HTMLElement>('app-foodstuffs-list')!;
    expect(viewport.scrollHeight).toBeGreaterThan(viewport.clientHeight);
    viewport.scrollTop = viewport.scrollHeight;
    expect(viewport.scrollTop).toBeGreaterThan(0);
    getAllFoodstuffs.mockReturnValueOnce(
      new Promise<typeof records>((resolve) => {
        resolveRefresh = resolve;
      }),
    );
    const refresh = fixture.componentInstance.catalogue.refresh();
    fixture.detectChanges();
    expect(host.querySelector('app-foodstuffs-list')).not.toBeNull();
    resolveRefresh(records);
    await refresh;
    fixture.detectChanges();
    await fixture.whenStable();
    viewport = host.querySelector<HTMLElement>('app-foodstuffs-list')!;
    expect(viewport.scrollTop).toBeGreaterThan(0);
    const rows = host.querySelectorAll<HTMLButtonElement>(
      'button[mat-list-item]',
    );
    viewport.scrollTop = viewport.scrollHeight;
    const controls = host.querySelector<HTMLElement>('.bottom-elements')!;
    expect(viewport.getBoundingClientRect().bottom).toBeLessThanOrEqual(
      controls.getBoundingClientRect().top,
    );
    expect(rows[29].getBoundingClientRect().bottom).toBeLessThanOrEqual(
      viewport.getBoundingClientRect().bottom - 32,
    );
    expect(host.querySelector('.bottom-elements-placeholder')).toBeNull();
    expect(getComputedStyle(viewport).backgroundColor).toBe('rgba(0, 0, 0, 0)');
    rows[29].focus();
    await userEvent.keyboard('{Tab}');
    await userEvent.keyboard('{Shift>}{Tab}{/Shift}');
    expect(document.activeElement).toBe(rows[29]);
    expect(rows[29].matches(':focus-visible')).toBe(true);
    await userEvent.keyboard('{Enter}');
    expect(navigate).toHaveBeenCalledWith(['/foodstuffs', records[29].id]);
    expect(
      fixture.componentInstance.foodstuffsPageState.scrollTop,
    ).toBeGreaterThan(0);
    await userEvent.keyboard(' ');
    expect(navigate).toHaveBeenCalledTimes(2);
    fixture.componentInstance.foodstuffsPageState.searchBy = 'Item 00';
    fixture.detectChanges();
    await fixture.whenStable();
    expect(viewport.scrollTop).toBe(0);
    fixture.destroy();
  },
);

it('restores the filtered list offset once and clamps it after the catalogue shrinks', async () => {
  const records = Array.from({ length: 40 }, (_, id) =>
    foodstuffOut({ id: id + 1, name: `Item ${String(id).padStart(2, '0')}` }),
  );
  const getAllFoodstuffs = vi.fn().mockResolvedValue(records);
  TestBed.configureTestingModule({
    providers: [
      {
        provide: FoodstuffBackendService,
        useValue: { getAllFoodstuffs, foodstuffsChanged$: new Subject<void>() },
      },
      {
        provide: RecipeBackendService,
        useValue: { recipesChanged$: new Subject<void>() },
      },
      { provide: FoodstuffImageService, useValue: {} },
      { provide: PageHeaderService, useValue: { updateHeader: vi.fn() } },
      { provide: SnackBarService, useValue: { open: vi.fn() } },
      { provide: MatDialog, useValue: { open: vi.fn() } },
      { provide: Router, useValue: { navigate: vi.fn() } },
    ],
  });
  const state = TestBed.inject(FoodstuffsPageStateService);
  state.searchBy = 'Item';
  state.scrollTop = 100000;
  state.restoreScroll = true;
  const fixture = TestBed.createComponent(FoodstuffsPageComponent);
  const host = fixture.nativeElement as HTMLElement;
  host.style.height = '600px';
  document.body.appendChild(host);
  fixture.detectChanges();
  await fixture.whenStable();
  fixture.detectChanges();
  await fixture.whenStable();
  const viewport = host.querySelector<HTMLElement>('app-foodstuffs-list')!;
  expect(viewport.scrollTop).toBeGreaterThan(0);
  expect(viewport.scrollTop).toBeCloseTo(
    viewport.scrollHeight - viewport.clientHeight,
    0,
  );
  expect(state.restoreScroll).toBe(false);
  viewport.scrollTop = 100;
  await fixture.componentInstance.catalogue.refresh();
  fixture.detectChanges();
  await fixture.whenStable();
  expect(viewport.scrollTop).toBe(100);
  state.searchBy = 'Item 00';
  fixture.detectChanges();
  await fixture.whenStable();
  expect(viewport.scrollTop).toBe(0);
  expect(state.scrollTop).toBe(0);
  fixture.destroy();
});
