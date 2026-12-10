import { TestBed } from '@angular/core/testing';
import { describe, expect, it } from 'vitest';
import { foodstuffOut } from '../../../testing/foodstuff.fixtures';
import { FoodstuffsListComponent } from './foodstuffs-list.component';

describe('foodstuff catalogue', () => {
  it('keeps categorized foodstuffs alphabetical without category labels', () => {
    const fixture = TestBed.createComponent(FoodstuffsListComponent);
    fixture.componentRef.setInput('foodstuffs', [
      foodstuffOut({ id: 1, name: 'Zucchini', category: 'FRUIT' }),
      foodstuffOut({ id: 2, name: 'Apple', category: 'FROZEN' }),
    ]);
    fixture.detectChanges();
    const host = fixture.nativeElement as HTMLElement;
    expect(
      Array.from(host.querySelectorAll('.foodstuff-name'), (name) =>
        name.textContent.trim(),
      ),
    ).toEqual(['Apple', 'Zucchini']);
    expect(host.textContent).not.toContain('Obst');
    expect(host.textContent).not.toContain('Tiefk\u00fchl');
    expect(host.querySelector('mat-select')).toBeNull();
  });
});
