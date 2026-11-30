import { HttpErrorResponse } from '@angular/common/http';
import { Component, DestroyRef, computed, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { ActivatedRoute, Router } from '@angular/router';
import { MatButtonModule } from '@angular/material/button';
import { MatDialog } from '@angular/material/dialog';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import type {
  FoodstuffDetailOut,
  FoodstuffOut,
} from '../../../core/api/generated';
import { ErrorHintComponent } from '../../../core/components/error-hint/error-hint.component';
import { FloatingActionsComponent } from '../../../core/components/floating-actions/floating-actions.component';
import type { FloatingAction } from '../../../core/components/floating-actions/floating-actions.component';
import { ConfirmationDialogComponent } from '../../../core/dialogs/confirmation-dialog/confirmation-dialog.component';
import type { ConfirmationDialogData } from '../../../core/dialogs/confirmation-dialog/confirmation-dialog.component';
import { AuthNavigationService } from '../../../core/services/auth-navigation.service';
import { PageHeaderService } from '../../../core/services/page-header.service';
import { SnackBarService } from '../../../core/services/snack-bar.service';
import { FoodstuffPresentationComponent } from '../../components/foodstuff-presentation/foodstuff-presentation.component';
import { FoodstuffPatchDialogComponent } from '../../dialogs/foodstuff-patch-dialog/foodstuff-patch-dialog.component';
import { foodstuffTitle } from '../../presentation/foodstuff-title';
import { FoodstuffBackendService } from '../../services/foodstuff-backend.service';

@Component({
  selector: 'app-foodstuff-detail-page',
  imports: [
    ErrorHintComponent,
    FloatingActionsComponent,
    FoodstuffPresentationComponent,
    MatButtonModule,
    MatProgressSpinnerModule,
  ],
  templateUrl: './foodstuff-detail-page.component.html',
  styleUrl: './foodstuff-detail-page.component.scss',
})
export class FoodstuffDetailPageComponent {
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly destroyRef = inject(DestroyRef);
  private readonly backend = inject(FoodstuffBackendService);
  private readonly header = inject(PageHeaderService);
  private readonly authNavigation = inject(AuthNavigationService);
  private readonly snackBar = inject(SnackBarService);
  private readonly dialog = inject(MatDialog);

  private lookup = 0;
  private foodstuffId: number | null = null;

  readonly foodstuff = signal<FoodstuffDetailOut | null>(null);
  readonly status = signal<'loading' | 'missing' | 'error' | 'success'>(
    'loading',
  );
  readonly actions = computed<FloatingAction[]>(() => {
    const item = this.foodstuff();
    if (!item?.isOwner) return [];
    return [
      { id: 'edit', label: 'Lebensmittel bearbeiten', icon: 'edit' },
      {
        id: 'delete',
        label: 'Lebensmittel löschen',
        icon: 'delete',
        disabled: !this.canDeleteFoodstuff(item),
      },
    ];
  });

  constructor() {
    this.watchRouteId();
  }

  private watchRouteId(): void {
    this.route.paramMap
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe((params) => {
        const rawFoodstuffId = params.get('id');
        const parsedFoodstuffId =
          rawFoodstuffId && /^[0-9]+$/.test(rawFoodstuffId)
            ? Number(rawFoodstuffId)
            : NaN;
        this.foodstuffId =
          Number.isSafeInteger(parsedFoodstuffId) && parsedFoodstuffId > 0
            ? parsedFoodstuffId
            : null;
        void this.load();
      });
  }

  async load(): Promise<void> {
    const lookup = ++this.lookup;
    const foodstuffId = this.foodstuffId;
    this.foodstuff.set(null);
    this.header.updateHeader(true, '', 'foodstuffs', true);
    if (foodstuffId === null) {
      this.status.set('missing');
      return;
    }
    this.status.set('loading');
    try {
      const item = await this.backend.getFoodstuffById(foodstuffId);
      if (!this.isCurrentLookup(lookup, foodstuffId)) return;
      this.foodstuff.set(item);
      this.header.updateHeader(
        true,
        foodstuffTitle(item),
        'foodstuffs',
        true,
        item.brand ?? '',
      );
      this.status.set('success');
    } catch (error: unknown) {
      if (!this.isCurrentLookup(lookup, foodstuffId)) return;
      if (error instanceof HttpErrorResponse && error.status === 401) {
        this.authNavigation.signIn();
        return;
      }
      this.status.set(
        error instanceof HttpErrorResponse && error.status === 404
          ? 'missing'
          : 'error',
      );
    }
  }

  activateAction(action: string): void {
    const item = this.foodstuff();
    if (!item?.isOwner) return;
    if (action === 'edit') {
      this.editFoodstuff(item);
    } else if (action === 'delete' && this.canDeleteFoodstuff(item)) {
      this.deleteFoodstuff(item);
    }
  }

  private editFoodstuff(item: FoodstuffDetailOut): void {
    const lookup = this.lookup;
    this.dialog
      .open<FoodstuffPatchDialogComponent, { id: number }, FoodstuffOut>(
        FoodstuffPatchDialogComponent,
        {
          data: { id: item.id },
          width: '100vw',
          maxWidth: 'min(var(--app-max-width), 100vw)',
          height: '100dvh',
          maxHeight: '100dvh',
          position: { top: '0' },
          autoFocus: 'first-tabbable',
          disableClose: true,
        },
      )
      .afterClosed()
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe((saved) => {
        if (saved && this.isCurrentLookup(lookup, item.id)) {
          this.foodstuff.set({ ...saved, isOwner: item.isOwner });
          this.header.updateHeader(
            true,
            foodstuffTitle(saved),
            'foodstuffs',
            true,
            saved.brand ?? '',
          );
        }
      });
  }

  private canDeleteFoodstuff(item: FoodstuffDetailOut): boolean {
    return item.recipeVersionIds.length === 0;
  }

  private deleteFoodstuff(item: FoodstuffDetailOut): void {
    const lookup = this.lookup;
    const data: ConfirmationDialogData = {
      title: 'Lebensmittel löschen?',
      confirmLabel: 'Löschen',
      cancelLabel: 'Abbrechen',
      action: async () => {
        try {
          await this.backend.deleteFoodstuff(item.id);
        } catch (error: unknown) {
          if (this.isCurrentLookup(lookup, item.id)) {
            this.snackBar.open('Zutat konnte nicht gelöscht werden');
          }
          throw error;
        }
        this.backend.notifyFoodstuffsChanged();
        if (this.isCurrentLookup(lookup, item.id)) {
          this.snackBar.open('Zutat gelöscht');
          await this.router.navigate(['/foodstuffs']);
        }
      },
    };
    this.dialog.open(ConfirmationDialogComponent, {
      data,
      maxWidth: 'min(var(--app-max-width), 100vw)',
      maxHeight: '100dvh',
      autoFocus: false,
    });
  }

  private isCurrentLookup(lookup: number, foodstuffId: number): boolean {
    return (
      !this.destroyRef.destroyed &&
      this.lookup === lookup &&
      this.foodstuffId === foodstuffId
    );
  }
}
