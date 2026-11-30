import { FoodstuffImageService } from '../../services/foodstuff-image.service';
import { foodstuffImagePlaceholder } from '../../../core/constants/image-assets';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { FoodstuffCreateDialogComponent } from '../foodstuff-create-dialog/foodstuff-create-dialog.component';
import { Component, DestroyRef, computed, inject, signal } from '@angular/core';
import {
  MAT_DIALOG_DATA,
  MatDialog,
  MatDialogModule,
  MatDialogRef,
} from '@angular/material/dialog';
import {
  FoodstuffsListComponent,
  FoodstuffListStatusDirective,
} from '../../components/foodstuffs-list/foodstuffs-list.component';
import { MatButtonModule } from '@angular/material/button';
import { MatIconModule } from '@angular/material/icon';
import type { FoodstuffOut } from '../../../core/api/generated';
import { DialogHeaderComponent } from '../../../core/components/dialog-header/dialog-header.component';
import { FoodstuffCatalogueService } from '../../services/foodstuff-catalogue.service';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { FoodstuffsSearchComponent } from '../../components/foodstuffs-search/foodstuffs-search.component';
import { DisplayImageComponent } from '../../../core/components/display-image/display-image.component';

export interface FoodstuffSelectionDialogData {
  existingFoodstuffIds: number[];
}

@Component({
  selector: 'app-foodstuff-selection-dialog',
  providers: [FoodstuffCatalogueService],
  imports: [
    DialogHeaderComponent,
    FoodstuffsSearchComponent,
    DisplayImageComponent,
    FoodstuffsListComponent,
    FoodstuffListStatusDirective,
    MatDialogModule,
    MatButtonModule,
    MatIconModule,
    MatProgressSpinnerModule,
  ],
  templateUrl: './foodstuff-selection-dialog.component.html',
  styleUrl: './foodstuff-selection-dialog.component.scss',
})
export class FoodstuffSelectionDialogComponent {
  readonly images = inject(FoodstuffImageService);
  readonly data = inject<FoodstuffSelectionDialogData>(MAT_DIALOG_DATA);
  private readonly dialogRef =
    inject<MatDialogRef<FoodstuffSelectionDialogComponent, FoodstuffOut[]>>(
      MatDialogRef,
    );
  private readonly dialog = inject(MatDialog);
  private readonly destroyRef = inject(DestroyRef);
  readonly catalogue = inject(FoodstuffCatalogueService);

  readonly placeholder = foodstuffImagePlaceholder;
  readonly existingFoodstuffIds = new Set(this.data.existingFoodstuffIds);

  readonly searchValue = signal('');
  private readonly pendingFoodstuffs = signal<
    ReadonlyMap<number, FoodstuffOut>
  >(new Map());
  readonly selectedFoodstuffIds = computed(
    () => new Set(this.pendingFoodstuffs().keys()),
  );
  readonly selectedFoodstuffs = computed(() => [
    ...this.pendingFoodstuffs().values(),
  ]);

  openCreateFoodstuffDialog(): void {
    this.dialog
      .open<FoodstuffCreateDialogComponent, undefined, FoodstuffOut>(
        FoodstuffCreateDialogComponent,
        {
          width: '100vw',
          maxWidth: 'min(var(--app-max-width), 100vw)',
          height: '100dvh',
          maxHeight: '100dvh',
          position: { top: '0' },
          autoFocus: false,
          disableClose: true,
        },
      )
      .afterClosed()
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe((created) => {
        if (!created) return;
        this.catalogue.upsert(created);
        this.pendingFoodstuffs.update((pending) =>
          new Map(pending).set(created.id, created),
        );
      });
  }

  confirmSelection(): void {
    if (this.selectedFoodstuffIds().size === 0) return;
    this.dialogRef.close(this.selectedFoodstuffs());
  }

  toggleFoodstuff(id: number): void {
    if (this.existingFoodstuffIds.has(id)) return;

    const foodstuff = this.catalogue
      .foodstuffs()
      .find((item) => item.id === id);
    this.pendingFoodstuffs.update((pending) => {
      const next = new Map(pending);
      if (next.has(id)) next.delete(id);
      else if (foodstuff) next.set(id, foodstuff);
      return next;
    });
  }
}
