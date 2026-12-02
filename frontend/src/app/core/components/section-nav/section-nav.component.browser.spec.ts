import { TestBed } from '@angular/core/testing';
import { describe, expect, it } from 'vitest';
import { SectionNavComponent } from './section-nav.component';

describe('SectionNavComponent', () => {
  it('renders a usable button with the active section marked', () => {
    const fixture = TestBed.createComponent(SectionNavComponent);
    fixture.componentRef.setInput('items', [
      { id: 'details', label: 'Details' },
    ]);
    fixture.componentRef.setInput('activeId', 'details');
    fixture.componentRef.setInput('label', 'Sections');
    fixture.detectChanges();

    const host = fixture.nativeElement as HTMLElement;
    const button = host.querySelector('button');

    expect(button).not.toBeNull();
    expect(button?.getAttribute('aria-current')).toBe('location');
    expect(button?.getBoundingClientRect().height).toBeGreaterThanOrEqual(36);
  });
});
