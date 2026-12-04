import { signal } from '@angular/core';
import { MacroChartComponent } from '../../../core/components/macro-chart/macro-chart.component';
import { TestBed } from '@angular/core/testing';
import {
  ActivatedRoute,
  convertToParamMap,
  provideRouter,
} from '@angular/router';
import { MatDialog } from '@angular/material/dialog';
import { Subject } from 'rxjs';
import { afterEach, describe, expect, it, vi } from 'vitest';

afterEach(() => vi.restoreAllMocks());
import { ActiveUserService } from '../../../core/services/active-user.service';
import { PageHeaderService } from '../../../core/services/page-header.service';
import { SnackBarService } from '../../../core/services/snack-bar.service';
import { conversationRecipe } from '../../../testing/conversation.fixtures';
import { RecipeBackendService } from '../../services/recipe-backend.service';
import { RecipeImageService } from '../../services/recipe-image.service';
import { RecipePatchDialogComponent } from '../../dialogs/recipe-patch-dialog/recipe-patch-dialog.component';
import { RecipePageComponent } from './recipe-page.component';

async function setup() {
  const source = conversationRecipe();
  const original = structuredClone(source);
  const changes = new Subject<void>();
  const getRecipeVersion = vi.fn().mockResolvedValue(source);
  const notifyRecipesChanged = vi.fn();
  const open = vi.fn();
  TestBed.configureTestingModule({
    providers: [
      provideRouter([]),
      {
        provide: ActivatedRoute,
        useValue: {
          snapshot: {
            paramMap: convertToParamMap({
              lineageId: source.recipeLineageId,
              recipeVersionId: source.recipeVersionId,
            }),
          },
        },
      },
      {
        provide: RecipeBackendService,
        useValue: {
          recipesChanged$: changes,
          getRecipeVersion,
          notifyRecipesChanged,
        },
      },
      {
        provide: ActiveUserService,
        useValue: { activeUser: signal({ id: 1 }) },
      },
      { provide: PageHeaderService, useValue: { updateHeader: vi.fn() } },
      { provide: RecipeImageService, useValue: {} },
      { provide: SnackBarService, useValue: { open: vi.fn() } },
      { provide: MatDialog, useValue: { open } },
    ],
  });
  TestBed.overrideComponent(MacroChartComponent, { set: { template: '' } });
  const fixture = TestBed.createComponent(RecipePageComponent);
  await fixture.whenStable();
  fixture.detectChanges();
  const host = fixture.nativeElement as HTMLElement;
  const plus = host.querySelector<HTMLButtonElement>(
    'button[aria-label="Portionen erhöhen"]',
  )!;
  return {
    fixture,
    host,
    plus,
    getRecipeVersion,
    notifyRecipesChanged,
    open,
    source,
    original,
  };
}

describe('saved recipe servings', () => {
  it('opens the editor with authored data after scaling', async () => {
    const v = await setup();
    v.plus.click();
    v.fixture.detectChanges();
    expect(v.host.querySelector<HTMLInputElement>('input')!.value).toBe('3');
    expect(v.host.querySelector('.amount')!.textContent).toContain('150');
    v.host
      .querySelector<HTMLButtonElement>(
        'button[aria-label="Rezept bearbeiten"]',
      )!
      .click();
    expect(v.open).toHaveBeenCalledWith(
      RecipePatchDialogComponent,
      expect.objectContaining({ data: { recipeVersion: v.original } }),
    );
    expect(v.source).toEqual(v.original);
  });

  it('changes the display without requests or persistence', async () => {
    const v = await setup();
    expect(v.getRecipeVersion).toHaveBeenCalledTimes(1);
    const fetch = vi.spyOn(window, 'fetch');
    const xhr = vi.spyOn(XMLHttpRequest.prototype, 'open');
    v.plus.click();
    v.fixture.detectChanges();
    expect(v.host.querySelector('.amount')!.textContent).toContain('150');
    expect(fetch).not.toHaveBeenCalled();
    expect(xhr).not.toHaveBeenCalled();
    expect(v.getRecipeVersion).toHaveBeenCalledTimes(1);
    expect(v.notifyRecipesChanged).not.toHaveBeenCalled();
  });
});
