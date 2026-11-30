import { TestBed } from '@angular/core/testing';
import { MAT_DIALOG_DATA } from '@angular/material/dialog';
import { foodstuffOut } from '../../../testing/foodstuff.fixtures';
import { FoodstuffImageService } from '../../services/foodstuff-image.service';
import { FoodstuffPresentationDialogComponent } from './foodstuff-presentation-dialog.component';

describe('FoodstuffPresentationDialogComponent', () => {
  it('presents the selected foodstuff without mutation controls', () => {
    TestBed.configureTestingModule({
      imports: [FoodstuffPresentationDialogComponent],
      providers: [
        {
          provide: MAT_DIALOG_DATA,
          useValue: {
            foodstuff: foodstuffOut({
              name: 'Oats',
              details: 'fresh',
              brand: 'Mill',
            }),
          },
        },
        { provide: FoodstuffImageService, useValue: { contentUrl: vi.fn() } },
      ],
    });
    const fixture = TestBed.createComponent(
      FoodstuffPresentationDialogComponent,
    );
    fixture.detectChanges();
    const host = fixture.nativeElement as HTMLElement;
    expect(host.textContent).toContain('Oats, fresh');
    expect(host.textContent).toContain('Mill');
    expect(host.querySelector('app-foodstuff-presentation')).not.toBeNull();
    expect(host.querySelector('app-floating-actions')).toBeNull();
    expect(host.querySelector('app-dialog-header button')).not.toBeNull();
  });
});
