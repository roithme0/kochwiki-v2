import { ImageEditorComponent } from '../../../core/components/image-editor/image-editor.component';
import { recipeImagePlaceholder } from '../../../core/constants/image-assets';
import type { OnInit, AfterViewInit } from '@angular/core';
import type { RecipeVersionOut } from '../../../core/api/generated';
import type { ValidatorFn } from '@angular/forms';

import {
  Component,
  DestroyRef,
  ElementRef,
  QueryList,
  Renderer2,
  ViewChild,
  ViewChildren,
  computed,
  inject,
  input,
  output,
  signal,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { startWith } from 'rxjs';
import {
  FormBuilder,
  FormGroup,
  FormsModule,
  ReactiveFormsModule,
} from '@angular/forms';
import { MatButtonModule } from '@angular/material/button';
import { MatCardModule } from '@angular/material/card';
import { MatDividerModule } from '@angular/material/divider';
import { MatIconModule } from '@angular/material/icon';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import type { RecipeVersionWrite } from '../../../core/api/generated';
import { textValidator } from '../../../core/api/validation/api-text-validation';
import {
  ingredientLimit,
  ingredientMinIndex,
  stepLimit,
  stepMinIndex,
  validFoodstuffId,
  validPreptime,
  validServings,
} from '../../../core/api/rules/recipe-write-rules';
import {
  getTextLimits,
  trimApiWhitespace,
} from '../../../core/api/validation/api-text-validation';
import { zRecipeVersionWrite } from '../../../core/api/generated/zod.gen';
import { RecipeBackendService } from '../../services/recipe-backend.service';
import { ImageEditorState } from '../../../core/services/image-editor-state.service';
import { RecipeImageService } from '../../services/recipe-image.service';
import { SnackBarService } from '../../../core/services/snack-bar.service';
import {
  SectionNavComponent,
  SectionNavItem,
} from '../../../core/components/section-nav/section-nav.component';
import {
  RecipeIngredientsFormComponent,
  type IngredientFormControls,
  type RecipeIngredientsFormControls,
} from '../forms/recipe-ingredients-form/recipe-ingredients-form.component';
import {
  RecipeMetaFormComponent,
  type RecipeMetaFormControls,
} from '../forms/recipe-meta-form/recipe-meta-form.component';
import {
  RecipePreparationFormComponent,
  type RecipePreparationFormControls,
  type StepFormControls,
} from '../forms/recipe-preparation-form/recipe-preparation-form.component';

const recipeNameLimits = getTextLimits(zRecipeVersionWrite.shape.name, true);

function ingredientsValidator(limit: number): ValidatorFn {
  return (control) => {
    const rows = control.getRawValue() as { foodstuffId: number | null }[];
    return rows.length > limit ||
      new Set(rows.map((row) => row.foodstuffId)).size !== rows.length
      ? { invalidIngredients: true }
      : null;
  };
}

type RecipeEditorState =
  | { status: 'loading' }
  | { status: 'ready' }
  | { status: 'error'; source: 'recipeVersion' };

interface RecipeFormControls {
  metaFormGroup: FormGroup<RecipeMetaFormControls>;
  ingredientsFormGroup: FormGroup<RecipeIngredientsFormControls>;
  preparationFormGroup: FormGroup<RecipePreparationFormControls>;
}

type RecipeFormValue = ReturnType<FormGroup<RecipeFormControls>['getRawValue']>;

export type RecipeEditorMode = 'create' | 'active' | 'draft';

export interface RecipeEditorSubmission {
  recipeVersion: RecipeVersionWrite;
  action: 'publish' | 'draft';
}

@Component({
  selector: 'app-recipe-editor',
  providers: [ImageEditorState],
  imports: [
    ImageEditorComponent,
    FormsModule,
    ReactiveFormsModule,
    MatButtonModule,
    MatCardModule,
    MatDividerModule,
    MatIconModule,
    MatProgressSpinnerModule,
    SectionNavComponent,
    RecipeIngredientsFormComponent,
    RecipeMetaFormComponent,
    RecipePreparationFormComponent,
  ],
  templateUrl: './recipe-editor.component.html',
  styleUrl: './recipe-editor.component.scss',
})
export class RecipeEditorComponent implements OnInit, AfterViewInit {
  private readonly destroyRef = inject(DestroyRef);
  private readonly fb = inject(FormBuilder);
  private readonly recipeBackendService = inject(RecipeBackendService);
  readonly image = inject(ImageEditorState);
  private readonly snackBarService = inject(SnackBarService);
  private readonly renderer = inject(Renderer2);

  @ViewChild('sectionNav', { read: ElementRef })
  private sectionNav?: ElementRef<HTMLElement>;
  @ViewChildren('editorSection') private editorSections!: QueryList<
    ElementRef<HTMLElement>
  >;
  private scrollContainer?: HTMLElement;
  private removeScrollListener?: () => void;
  private removeTouchMoveListener?: () => void;
  private pendingNavigation: string | null = null;
  private navigationSettledTimer?: ReturnType<typeof setTimeout>;

  readonly recipeLineageId = input<string | null>(null);
  readonly recipeVersionId = input<string | null>(null);
  readonly mode = input<RecipeEditorMode>('create');
  readonly submitting = input(false);

  readonly submitted = output<RecipeEditorSubmission>();

  readonly uploadingChanged = output<boolean>();

  readonly imagePlaceholder = recipeImagePlaceholder;

  readonly state = signal<RecipeEditorState>({ status: 'loading' });
  readonly recipeVersion = signal<RecipeVersionOut | null>(null);
  readonly activeSection = signal('basics');

  readonly busy = this.image.busy;

  readonly sectionNavItems: readonly SectionNavItem[] = [
    { id: 'basics', label: 'Basisdaten' },
    { id: 'ingredients', label: 'Zutaten' },
    { id: 'preparation', label: 'Zubereitung' },
  ];

  readonly recipeForm = this.fb.group<RecipeFormControls>({
    metaFormGroup: this.fb.group({
      name: this.fb.control(
        '',
        textValidator(recipeNameLimits.min, recipeNameLimits.max, true),
      ),
    }),
    ingredientsFormGroup: this.fb.group<RecipeIngredientsFormControls>({
      servings: this.fb.nonNullable.control(2, (control) =>
        validServings(control.value) ? null : { invalidNumber: true },
      ),
      ingredients: this.fb.array<FormGroup<IngredientFormControls>>(
        [],
        ingredientsValidator(ingredientLimit),
      ),
    }),
    preparationFormGroup: this.fb.group({
      preptime: this.fb.control<number | null>(null, (control) =>
        validPreptime(control.value) ? null : { invalidNumber: true },
      ),
      steps: this.fb.array<FormGroup<StepFormControls>>([], (control) =>
        (control.getRawValue() as unknown[]).length > stepLimit
          ? { tooManySteps: true }
          : null,
      ),
    }),
  });

  constructor() {
    this.image.connect(
      inject(RecipeImageService),
      computed(() => this.recipeVersion()?.imageId ?? null),
      this.submitting,
    );
    this.image.preparingChanged
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe((busy) => this.uploadingChanged.emit(busy));
  }

  ngOnInit(): void {
    void this.loadInitialData();
  }

  ngAfterViewInit(): void {
    this.editorSections.changes
      .pipe(startWith(this.editorSections), takeUntilDestroyed(this.destroyRef))
      .subscribe(() => this.connectSectionTracking());
  }

  goToSection(section: string): void {
    const target = this.editorSections.find(
      (item) => item.nativeElement.id === section,
    )?.nativeElement;
    if (target) this.scrollToEditorTarget(target, section);
  }

  private scrollToEditorTarget(target: HTMLElement, section: string): void {
    const nav = this.sectionNav?.nativeElement;
    const container = this.scrollContainer;
    if (!nav || !container) return;

    const top =
      container.scrollTop +
      target.getBoundingClientRect().top -
      container.getBoundingClientRect().top -
      nav.offsetHeight -
      8;
    this.pendingNavigation = section;
    this.activeSection.set(section);
    container.scrollTo({ top, behavior: 'smooth' });
    this.scheduleNavigationSettled();
  }

  private connectSectionTracking(): void {
    if (this.editorSections.length === 0 || !this.sectionNav) return;
    const container =
      this.sectionNav.nativeElement.closest('mat-dialog-content');
    if (!(container instanceof HTMLElement)) return;

    this.removeScrollListener?.();
    this.removeTouchMoveListener?.();
    this.scrollContainer = container;
    this.removeTouchMoveListener = this.renderer.listen(
      container,
      'touchmove',
      () => {
        this.pendingNavigation = null;
        clearTimeout(this.navigationSettledTimer);
      },
    );
    this.removeScrollListener = this.renderer.listen(
      container,
      'scroll',
      () => {
        if (this.pendingNavigation !== null) {
          this.scheduleNavigationSettled();
        } else {
          this.updateActiveSection();
        }
      },
    );
    this.destroyRef.onDestroy(() => {
      this.removeScrollListener?.();
      this.removeTouchMoveListener?.();
      clearTimeout(this.navigationSettledTimer);
    });
    this.updateActiveSection();
  }

  private scheduleNavigationSettled(): void {
    clearTimeout(this.navigationSettledTimer);
    this.navigationSettledTimer = setTimeout(() => {
      this.pendingNavigation = null;
    }, 160);
  }

  private updateActiveSection(): void {
    const nav = this.sectionNav?.nativeElement;
    const container = this.scrollContainer;
    if (!nav || !container) return;

    const baseThreshold = nav.getBoundingClientRect().bottom + 8;
    const visibleHeight = Math.max(
      0,
      container.getBoundingClientRect().bottom - baseThreshold,
    );
    const remainingScroll = Math.max(
      0,
      container.scrollHeight - container.clientHeight - container.scrollTop,
    );
    const bottomAdjustment = Math.max(0, visibleHeight - remainingScroll - 8);
    const threshold =
      baseThreshold + bottomAdjustment * Math.min(1, container.scrollTop / 80);
    let visible = 'basics';
    for (const item of this.editorSections) {
      const section = item.nativeElement;
      if (section.getBoundingClientRect().top <= threshold) {
        visible = section.id;
      }
    }
    this.activeSection.set(visible);
  }

  async onSubmit(action: 'publish' | 'draft'): Promise<void> {
    if (this.busy()) return;
    if (this.image.invalidImageSelection()) {
      this.goToSection('basics');
      return;
    }
    if (this.recipeForm.invalid) {
      this.showFirstInvalidSection();
      return;
    }
    await this.submitValidForm(action);
  }

  private showFirstInvalidSection(): void {
    this.recipeForm.markAllAsTouched();
    const firstInvalidSection = this.sectionNavItems.find(
      (item, index) =>
        [
          this.recipeForm.controls.metaFormGroup,
          this.recipeForm.controls.ingredientsFormGroup,
          this.recipeForm.controls.preparationFormGroup,
        ][index].invalid,
    );
    if (firstInvalidSection) {
      const section = this.editorSections?.find(
        (item) => item.nativeElement.id === firstInvalidSection.id,
      )?.nativeElement;
      if (section) {
        const invalidField = section.querySelector<HTMLElement>(
          'input.ng-invalid, textarea.ng-invalid, mat-select.ng-invalid',
        );
        this.scrollToEditorTarget(
          invalidField?.closest<HTMLElement>('mat-form-field') ?? section,
          firstInvalidSection.id,
        );
      }
    }
  }

  private async submitValidForm(action: 'publish' | 'draft'): Promise<void> {
    const value = this.recipeForm.getRawValue();
    const { metaFormGroup, ingredientsFormGroup, preparationFormGroup } = value;

    if (!this.isSubmittable(value) || metaFormGroup.name === null) return;
    const name = trimApiWhitespace(metaFormGroup.name);
    const servings = ingredientsFormGroup.servings;
    await this.image.submit((imageIdChange) => {
      if (this.destroyRef.destroyed) return;
      const imageId = this.image.imageId();
      this.submitted.emit({
        action,
        recipeVersion: {
          ...(this.recipeVersion() === null && imageIdChange === undefined
            ? {}
            : { imageId }),
          name,
          servings,
          ingredients: ingredientsFormGroup.ingredients.map(
            (ingredient, index) => ({
              index: index + ingredientMinIndex,
              amount: ingredient.amount!,
              foodstuffId: ingredient.foodstuffId!,
            }),
          ),
          preptime: preparationFormGroup.preptime,
          steps: preparationFormGroup.steps.map((step, index) => ({
            index: index + stepMinIndex,
            description: trimApiWhitespace(step.description!),
          })),
        },
      });
    });
  }

  private isSubmittable(value: RecipeFormValue): boolean {
    const { metaFormGroup, ingredientsFormGroup, preparationFormGroup } = value;

    if (
      metaFormGroup.name === null ||
      ingredientsFormGroup.ingredients.some(
        (ingredient) =>
          ingredient.index === null ||
          ingredient.amount === null ||
          ingredient.foodstuffId === null,
      ) ||
      preparationFormGroup.steps.some((step) => step.description === null)
    ) {
      return false;
    }

    const ids = ingredientsFormGroup.ingredients.map(
      (item) => item.foodstuffId,
    );
    if (
      ingredientsFormGroup.ingredients.length > ingredientLimit ||
      preparationFormGroup.steps.length > stepLimit ||
      new Set(ids).size !== ids.length ||
      ids.some((id) => !validFoodstuffId(id))
    )
      return false;
    return true;
  }

  errorMessage(): string {
    return 'Rezept konnte nicht geladen werden.';
  }

  private async loadInitialData(): Promise<void> {
    const recipeLineageId = this.recipeLineageId();
    if (recipeLineageId === null) {
      this.state.set({ status: 'ready' });
      return;
    }

    try {
      const recipeVersionId = this.recipeVersionId();
      const recipeVersion =
        recipeVersionId === null
          ? await this.recipeBackendService.getActiveRecipeVersion(
              recipeLineageId,
            )
          : await this.recipeBackendService.getRecipeVersion(
              recipeLineageId,
              recipeVersionId,
            );
      if (this.destroyRef.destroyed) return;
      this.recipeVersion.set(recipeVersion);
      this.state.set({ status: 'ready' });
    } catch (error: unknown) {
      if (this.destroyRef.destroyed) return;
      console.error('failed to fetch recipe version: ', error);
      this.state.set({ status: 'error', source: 'recipeVersion' });
      this.snackBarService.open('Rezept konnte nicht geladen werden');
    }
  }
}
