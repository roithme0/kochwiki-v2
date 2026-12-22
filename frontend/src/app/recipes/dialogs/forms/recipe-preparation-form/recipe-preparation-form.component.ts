import { textValidator } from '../../../../core/api/validation/api-text-validation';
import {
  preptimeMin,
  preptimeMax,
  stepLimit,
  stepDescriptionLimits,
} from '../../../../core/api/rules/recipe-write-rules';
import type { OnInit } from '@angular/core';
import type { RecipeVersionOut } from '../../../../core/api/generated';
import { Component, NgZone, ViewChild, inject, input } from '@angular/core';

import {
  FormArray,
  FormBuilder,
  FormControl,
  FormGroup,
  ReactiveFormsModule,
} from '@angular/forms';
import { CdkTextareaAutosize } from '@angular/cdk/text-field';
import { CdkDragDrop, DragDropModule } from '@angular/cdk/drag-drop';
import { take } from 'rxjs';
import { MatButtonModule } from '@angular/material/button';
import { MatInputModule } from '@angular/material/input';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatIconModule } from '@angular/material/icon';
import { IntegerStepperComponent } from '../../../../core/components/integer-stepper/integer-stepper.component';

export interface StepFormControls {
  description: FormControl<string | null>;
}

export interface RecipePreparationFormControls {
  preptime: FormControl<number | null>;
  steps: FormArray<FormGroup<StepFormControls>>;
}

@Component({
  selector: 'app-recipe-preparation-form',
  imports: [
    ReactiveFormsModule,
    MatButtonModule,
    MatInputModule,
    MatFormFieldModule,
    MatIconModule,
    DragDropModule,
    IntegerStepperComponent,
  ],
  templateUrl: './recipe-preparation-form.component.html',
  styleUrl: './recipe-preparation-form.component.scss',
})
export class RecipePreparationFormComponent implements OnInit {
  readonly preptimeMin = preptimeMin;
  readonly preptimeMax = preptimeMax;
  readonly stepLimit = stepLimit;

  readonly recipeVersion = input<RecipeVersionOut>();
  readonly preparationFormGroup =
    input.required<FormGroup<RecipePreparationFormControls>>();

  readonly fb = inject(FormBuilder);
  readonly ngZone = inject(NgZone);

  @ViewChild('autosize') readonly autosize!: CdkTextareaAutosize;

  ngOnInit(): void {
    const recipeVersion: RecipeVersionOut | undefined = this.recipeVersion();
    if (recipeVersion !== undefined) {
      this.initializeForm(recipeVersion);
    }
  }

  private initializeForm(recipeVersion: RecipeVersionOut): void {
    this.preparationFormGroup().controls.preptime.setValue(
      recipeVersion.preptime,
    );
    [...recipeVersion.steps]
      .sort((a, b) => a.index - b.index)
      .forEach((step) => this.insertStep(step.description));
  }

  get steps(): FormArray<FormGroup<StepFormControls>> {
    return this.preparationFormGroup().controls.steps;
  }

  setPrepTime(value: number | null): void {
    const control = this.preparationFormGroup().controls.preptime;
    control.markAsDirty();
    control.setValue(value);
  }

  addStep(): void {
    if (this.steps.length >= stepLimit) return;
    this.insertStep('');
  }

  private insertStep(description: string): void {
    this.steps.push(
      this.fb.group({
        description: [
          description,
          textValidator(
            stepDescriptionLimits.min,
            stepDescriptionLimits.max,
            true,
          ),
        ],
      }),
    );
  }

  removeStep(index: number): void {
    this.steps.removeAt(index);
  }

  dropStep(event: CdkDragDrop<FormGroup<StepFormControls>[]>): void {
    const previousIndex = event.previousIndex;
    const currentIndex = event.currentIndex;
    if (
      previousIndex === currentIndex ||
      previousIndex < 0 ||
      currentIndex < 0 ||
      previousIndex >= this.steps.length ||
      currentIndex >= this.steps.length
    ) {
      return;
    }

    const step = this.steps.at(previousIndex);
    this.steps.removeAt(previousIndex);
    this.steps.insert(currentIndex, step);
  }

  triggerTextareaResize(): void {
    this.ngZone.onStable
      .pipe(take(1))
      .subscribe(() => this.autosize.resizeToFitContent(true));
  }
}
