import { TestBed } from '@angular/core/testing';
import { MAT_DIALOG_DATA } from '@angular/material/dialog';
import { page } from 'vitest/browser';
import { foodstuffOut } from '../../../testing/foodstuff.fixtures';
import { FoodstuffImageService } from '../../services/foodstuff-image.service';
import { FoodstuffPresentationDialogComponent } from './foodstuff-presentation-dialog.component';

it('keeps the close control within the dialog at narrow width', async () => {
  await page.viewport(320, 600);
  TestBed.configureTestingModule({
    imports: [FoodstuffPresentationDialogComponent],
    providers: [
      {
        provide: MAT_DIALOG_DATA,
        useValue: {
          foodstuff: foodstuffOut({
            name: 'Long'.repeat(4),
            brand: 'Brand'.repeat(4),
          }),
        },
      },
      { provide: FoodstuffImageService, useValue: { contentUrl: vi.fn() } },
    ],
  });
  const fixture = TestBed.createComponent(FoodstuffPresentationDialogComponent);
  const host = fixture.nativeElement as HTMLElement;
  host.style.width = '320px';
  host.style.height = '400px';
  document.body.appendChild(host);
  fixture.detectChanges();
  await fixture.whenStable();
  const close = host.querySelector<HTMLButtonElement>(
    'app-dialog-header button',
  )!;
  expect(close.getBoundingClientRect().right).toBeLessThanOrEqual(
    host.getBoundingClientRect().right,
  );
  expect(host.querySelector('app-floating-actions')).toBeNull();
  fixture.destroy();
});
