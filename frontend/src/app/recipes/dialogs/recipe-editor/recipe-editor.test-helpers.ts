import { provideHttpClient } from '@angular/common/http';
import { NutritionDisplayComponent } from '../../../core/components/nutrition-display/nutrition-display.component';
import { TestBed } from '@angular/core/testing';
import { By } from '@angular/platform-browser';
import { MatDialog } from '@angular/material/dialog';
import { Subject } from 'rxjs';
import { vi } from 'vitest';
import type {
  FoodstuffSummaryOut,
  RecipeVersionOut,
} from '../../../core/api/generated';
import { RecipeImageService } from '../../services/recipe-image.service';
import type { ImageEditorClient } from '../../../core/services/image-editor-state.service';
import { RecipeBackendService } from '../../services/recipe-backend.service';
import { RecipeIngredientsFormComponent } from '../forms/recipe-ingredients-form/recipe-ingredients-form.component';
import { RecipePreparationFormComponent } from '../forms/recipe-preparation-form/recipe-preparation-form.component';
import {
  RecipeEditorComponent,
  type RecipeEditorSubmission,
} from './recipe-editor.component';

export async function mountRecipeEditor(
  version?: RecipeVersionOut,
  imageClient?: ImageEditorClient,
) {
  const selection = new Subject<FoodstuffSummaryOut[] | undefined>();
  const open = vi.fn(() => ({ afterClosed: () => selection.asObservable() }));
  TestBed.configureTestingModule({
    providers: [
      provideHttpClient(),
      ...(imageClient
        ? [{ provide: RecipeImageService, useValue: imageClient }]
        : []),
      { provide: MatDialog, useValue: { open } },
      {
        provide: RecipeBackendService,
        useValue: {
          getActiveRecipeVersion: vi.fn().mockResolvedValue(version),
        },
      },
    ],
  });
  TestBed.overrideComponent(NutritionDisplayComponent, {
    set: { template: '' },
  });
  const fixture = TestBed.createComponent(RecipeEditorComponent);
  if (version)
    fixture.componentRef.setInput('recipeLineageId', version.recipeLineageId);
  const submitted = vi.fn<(payload: RecipeEditorSubmission) => void>();
  fixture.componentInstance.submitted.subscribe(submitted);
  fixture.detectChanges();
  await fixture.whenStable();
  fixture.detectChanges();
  const ingredients = fixture.debugElement.query(
    By.directive(RecipeIngredientsFormComponent),
  ).componentInstance as RecipeIngredientsFormComponent;
  const preparation = fixture.debugElement.query(
    By.directive(RecipePreparationFormComponent),
  ).componentInstance as RecipePreparationFormComponent;
  if (!version)
    fixture.componentInstance.recipeForm.controls.metaFormGroup.controls.name.setValue(
      'Soup',
    );
  fixture.detectChanges();
  return {
    fixture,
    editor: fixture.componentInstance,
    host: fixture.nativeElement as HTMLElement,
    ingredients,
    preparation,
    submitted,
    selection,
    open,
  };
}
