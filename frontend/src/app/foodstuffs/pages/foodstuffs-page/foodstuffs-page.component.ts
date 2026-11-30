import { ErrorHintComponent } from '../../../core/components/error-hint/error-hint.component';
import type { OnInit } from '@angular/core';
import {
  Component,
  DestroyRef,
  afterNextRender,
  effect,
  inject,
  signal,
  viewChild,
  Injector,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { MatIconModule } from '@angular/material/icon';
import { MatButtonModule } from '@angular/material/button';
import { MatDialog } from '@angular/material/dialog';
import { MatProgressSpinnerModule } from '@angular/material/progress-spinner';
import { RecipeBackendService } from '../../../recipes/services/recipe-backend.service';
import { PageHeaderService } from '../../../core/services/page-header.service';
import { SnackBarService } from '../../../core/services/snack-bar.service';
import { FoodstuffCatalogueService } from '../../services/foodstuff-catalogue.service';
import { FoodstuffsSearchComponent } from '../../components/foodstuffs-search/foodstuffs-search.component';
import { FoodstuffsPageStateService } from '../../services/foodstuffs-page-state.service';
import { Router } from '@angular/router';
import { FoodstuffsListComponent } from '../../components/foodstuffs-list/foodstuffs-list.component';
import type { FoodstuffOut } from '../../../core/api/generated';
import { FoodstuffCreateDialogComponent } from '../../dialogs/foodstuff-create-dialog/foodstuff-create-dialog.component';

@Component({
  selector: 'app-foodstuffs-page',
  providers: [FoodstuffCatalogueService],
  imports: [
    ErrorHintComponent,
    FoodstuffsListComponent,
    MatButtonModule,
    MatProgressSpinnerModule,
    MatIconModule,
    FoodstuffsSearchComponent,
  ],
  templateUrl: './foodstuffs-page.component.html',
  styleUrl: './foodstuffs-page.component.scss',
})
export class FoodstuffsPageComponent implements OnInit {
  private readonly destroyRef = inject(DestroyRef);
  readonly catalogue = inject(FoodstuffCatalogueService);
  private readonly recipeBackendService = inject(RecipeBackendService);
  private readonly snackBarService = inject(SnackBarService);
  readonly pageHeaderService = inject(PageHeaderService);
  readonly dialog = inject(MatDialog);
  readonly foodstuffsPageState = inject(FoodstuffsPageStateService);
  private readonly router = inject(Router);
  private readonly injector = inject(Injector);

  private readonly list = viewChild(FoodstuffsListComponent);

  readonly hasLoaded = signal(false);

  constructor() {
    this.trackCatalogueLoading();
  }

  ngOnInit(): void {
    this.pageHeaderService.updateHeader(true, 'Lebensmittel', '', true);
    this.catalogue.loadFailed$
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe(() =>
        this.snackBarService.open('Zutaten konnten nicht geladen werden'),
      );
    this.recipeBackendService.recipesChanged$
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe(() => void this.catalogue.refresh());
  }

  openFoodstuff(foodstuff: FoodstuffOut): void {
    this.foodstuffsPageState.scrollTop = this.list()?.scrollTop ?? 0;
    this.foodstuffsPageState.restoreScroll = true;
    void this.router.navigate(['/foodstuffs', foodstuff.id]);
  }

  openCreateFoodstuffDialog(): void {
    this.dialog.open(FoodstuffCreateDialogComponent, {
      width: '100vw',
      maxWidth: 'min(var(--app-max-width), 100vw)',
      height: '100dvh',
      maxHeight: '100dvh',
      position: { top: '0' },
      autoFocus: false,
      disableClose: true,
    });
  }

  private trackCatalogueLoading(): void {
    effect(() => {
      if (this.catalogue.state().status === 'success') {
        this.hasLoaded.set(true);
        this.restoreScrollAfterRender();
      }
    });
  }

  private restoreScrollAfterRender(): void {
    if (this.foodstuffsPageState.restoreScroll) {
      afterNextRender(
        () => {
          const list = this.list();
          if (list && this.foodstuffsPageState.restoreScroll) {
            list.scrollTop = this.foodstuffsPageState.scrollTop;
            this.foodstuffsPageState.restoreScroll = false;
          }
        },
        { injector: this.injector },
      );
    }
  }
}
