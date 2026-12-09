import { provideHttpClient } from '@angular/common/http';
import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { MAT_DIALOG_DATA, MatDialogRef } from '@angular/material/dialog';
import { describe, expect, it, vi } from 'vitest';
import { foodstuffOut } from '../../../testing/foodstuff.fixtures';
import { FoodstuffCatalogueService } from '../../services/foodstuff-catalogue.service';
import { FoodstuffSelectionDialogComponent } from './foodstuff-selection-dialog.component';

describe('foodstuff multi-selection', () => {
  it('prevents existing rows and keeps one selection per ID', () => {
    const close = vi.fn();
    const items = [foodstuffOut({ id: 1 }), foodstuffOut({ id: 2 })];
    TestBed.configureTestingModule({
      providers: [
        provideHttpClient(),
        { provide: MAT_DIALOG_DATA, useValue: { existingFoodstuffIds: [1] } },
        { provide: MatDialogRef, useValue: { close } },
      ],
    });
    TestBed.overrideComponent(FoodstuffSelectionDialogComponent, {
      set: {
        template: '',
        providers: [
          {
            provide: FoodstuffCatalogueService,
            useValue: { foodstuffs: signal(items) },
          },
        ],
      },
    });
    const fixture = TestBed.createComponent(FoodstuffSelectionDialogComponent);
    fixture.detectChanges();
    const component = fixture.componentInstance;
    component.toggleFoodstuff(1);
    expect(component.selectedFoodstuffs()).toEqual([]);
    component.toggleFoodstuff(2);
    expect(component.selectedFoodstuffs()).toEqual([items[1]]);
    component.toggleFoodstuff(2);
    component.toggleFoodstuff(2);
    component.confirmSelection();
    expect(close).toHaveBeenCalledExactlyOnceWith([items[1]]);
  });
});
