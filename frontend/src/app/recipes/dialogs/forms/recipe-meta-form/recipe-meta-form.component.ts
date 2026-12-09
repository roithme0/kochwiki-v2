import type { OnInit } from '@angular/core';
import type { RecipeVersionOut } from '../../../../core/api/generated';
import { Component, input } from '@angular/core';

import {
  type FormControl,
  type FormGroup,
  ReactiveFormsModule,
} from '@angular/forms';
import { MatInputModule } from '@angular/material/input';
import { MatFormFieldModule } from '@angular/material/form-field';

export interface RecipeMetaFormControls {
  name: FormControl<string | null>;
}

@Component({
  selector: 'app-recipe-meta-form',
  imports: [ReactiveFormsModule, MatInputModule, MatFormFieldModule],
  templateUrl: './recipe-meta-form.component.html',
  styleUrl: './recipe-meta-form.component.scss',
})
export class RecipeMetaFormComponent implements OnInit {
  recipeVersion = input<RecipeVersionOut>();

  readonly metaFormGroup = input.required<FormGroup<RecipeMetaFormControls>>();

  ngOnInit() {
    const recipeVersion: RecipeVersionOut | undefined = this.recipeVersion();
    if (recipeVersion !== undefined) {
      this.metaFormGroup().setValue({
        name: recipeVersion.name,
      });
    }
  }
}
