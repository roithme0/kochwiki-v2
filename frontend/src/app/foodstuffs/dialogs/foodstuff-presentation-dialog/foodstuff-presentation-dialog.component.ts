import { Component, computed, inject } from '@angular/core';
import { MAT_DIALOG_DATA, MatDialogModule } from '@angular/material/dialog';
import type { FoodstuffSummaryOut } from '../../../core/api/generated';
import { DialogHeaderComponent } from '../../../core/components/dialog-header/dialog-header.component';
import { foodstuffTitle } from '../../presentation/foodstuff-title';
import { FoodstuffPresentationComponent } from '../../components/foodstuff-presentation/foodstuff-presentation.component';

export interface FoodstuffPresentationDialogData {
  foodstuff: FoodstuffSummaryOut;
}

@Component({
  selector: 'app-foodstuff-presentation-dialog',
  imports: [
    DialogHeaderComponent,
    FoodstuffPresentationComponent,
    MatDialogModule,
  ],
  templateUrl: './foodstuff-presentation-dialog.component.html',
  styleUrl: './foodstuff-presentation-dialog.component.scss',
})
export class FoodstuffPresentationDialogComponent {
  readonly data = inject<FoodstuffPresentationDialogData>(MAT_DIALOG_DATA);

  readonly title = computed(() => foodstuffTitle(this.data.foodstuff));
}
