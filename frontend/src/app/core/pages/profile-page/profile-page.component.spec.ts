import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { describe, expect, it, vi } from 'vitest';
import type { ProfileOut, UserOut } from '../../api/generated';
import contract from '../../api/generated/openapi.json';
import { ActiveUserService } from '../../services/active-user.service';
import { ProfileBackendService } from '../../services/profile-backend.service';
import { ProfilePageComponent } from './profile-page.component';

const user: UserOut = {
  id: 1,
  display_name: 'Mara',
  issuer: 'https://issuer.example',
  subject: 'first',
};

function deferredProfile() {
  let resolve!: (profile: ProfileOut) => void;
  const promise = new Promise<ProfileOut>((complete) => {
    resolve = complete;
  });
  return { promise, resolve };
}

function setup(initialNote: string | null) {
  const activeUser = signal<UserOut | null>(user);
  const getProfile = vi
    .fn<ProfileBackendService['getProfile']>()
    .mockResolvedValue({ agent_note: initialNote });
  const updateProfile = vi
    .fn<ProfileBackendService['updateProfile']>()
    .mockImplementation((_id, note) =>
      Promise.resolve({ agent_note: note || null }),
    );

  TestBed.configureTestingModule({
    providers: [
      { provide: ActiveUserService, useValue: { activeUser } },
      {
        provide: ProfileBackendService,
        useValue: { getProfile, updateProfile },
      },
    ],
  });

  function editor() {
    const fixture = TestBed.createComponent(ProfilePageComponent);
    fixture.detectChanges();
    const host = fixture.nativeElement as HTMLElement;
    const note = host.querySelector('textarea')!;
    const save = host.querySelector<HTMLButtonElement>(
      'button[mat-flat-button]',
    )!;

    function type(value: string): void {
      note.value = value;
      note.dispatchEvent(new Event('input'));
      fixture.detectChanges();
    }

    async function render(): Promise<void> {
      fixture.detectChanges();
      await fixture.whenStable();
      fixture.detectChanges();
    }

    return { fixture, host, note, save, type, render };
  }

  return { activeUser, getProfile, updateProfile, editor };
}

describe('ProfilePageComponent', () => {
  it('only enables Save for edits', async () => {
    const v = setup('Vegetarian');
    const editor = v.editor();
    await editor.render();
    expect(editor.note.value).toBe('Vegetarian');
    expect(editor.save.disabled).toBe(true);

    editor.type('Vegetarian and no mushrooms');
    expect(editor.save.disabled).toBe(false);
    editor.type('Vegetarian');
    expect(editor.save.disabled).toBe(true);
  });

  it('persists clearing a saved note', async () => {
    const v = setup('Vegetarian');
    const editor = v.editor();
    await editor.render();

    const clearing = deferredProfile();
    v.updateProfile.mockReturnValueOnce(clearing.promise);
    editor.type('');
    expect(editor.save.disabled).toBe(false);
    editor.save.click();
    editor.fixture.detectChanges();
    expect(v.updateProfile).toHaveBeenCalledExactlyOnceWith(user.id, '');
    expect(editor.save.disabled).toBe(true);

    clearing.resolve({ agent_note: null });
    await editor.render();
    expect(editor.note.value).toBe('');
    expect(editor.save.disabled).toBe(true);
    editor.fixture.destroy();

    v.getProfile.mockResolvedValueOnce(await clearing.promise);
    const reopened = v.editor();
    await reopened.render();
    expect(v.getProfile).toHaveBeenCalledTimes(2);
    expect(reopened.note.value).toBe('');
    expect(reopened.save.disabled).toBe(true);
  });

  it('enforces the OpenAPI note limit in code points and displays it', async () => {
    const v = setup(null);
    const editor = v.editor();
    await editor.render();
    const limit =
      contract.components.schemas.ProfileUpdate.properties.agent_note.maxLength;
    const note = ' <b>\n' + '🥕'.repeat(limit - 6) + ' ';

    editor.type(note + 'x');
    expect(editor.note.value).toBe(note + 'x');
    expect(editor.save.disabled).toBe(true);
    expect(editor.host.textContent).toContain(limit.toLocaleString('de-DE'));
    editor.save.click();
    expect(v.updateProfile).not.toHaveBeenCalled();

    editor.type(note);
    expect(editor.note.value).toBe(note);
    expect(editor.save.disabled).toBe(false);
    editor.save.click();
    await editor.render();
    expect(v.updateProfile).toHaveBeenCalledExactlyOnceWith(user.id, note);
    expect(editor.note.value).toBe(note);
    expect(editor.save.disabled).toBe(true);
  });

  it('shows a load failure and disables Save without a saved baseline', async () => {
    const v = setup(null);
    v.getProfile.mockRejectedValueOnce(new Error('Load failed'));
    const editor = v.editor();
    await editor.render();

    expect(editor.host.textContent).toContain(
      'Die Notiz konnte nicht geladen werden.',
    );
    expect(editor.note.disabled).toBe(true);
    expect(editor.save.disabled).toBe(true);
  });

  it('retains the draft and saved baseline across a failed write and retry', async () => {
    const v = setup('Vegetarian');
    v.updateProfile.mockRejectedValueOnce(new Error('Save failed'));
    const editor = v.editor();
    await editor.render();
    editor.type('No onions');
    editor.save.click();
    await editor.render();

    expect(editor.host.textContent).toContain(
      'Die Notiz konnte nicht gespeichert werden.',
    );
    expect(editor.note.value).toBe('No onions');
    expect(editor.save.disabled).toBe(false);
    editor.type('Vegetarian');
    expect(editor.save.disabled).toBe(true);
    editor.type('No onions');
    editor.save.click();
    await editor.render();
    expect(v.updateProfile.mock.calls).toEqual([
      [user.id, 'No onions'],
      [user.id, 'No onions'],
    ]);
    expect(editor.host.textContent).not.toContain(
      'Die Notiz konnte nicht gespeichert werden.',
    );
    expect(editor.note.value).toBe('No onions');
    expect(editor.save.disabled).toBe(true);
  });

  it('ignores a previous account’s profile response', async () => {
    const v = setup('Second account note');
    const oldProfile = deferredProfile();
    v.getProfile.mockReturnValueOnce(oldProfile.promise);
    const editor = v.editor();
    expect(v.getProfile).toHaveBeenCalledExactlyOnceWith(user.id);

    v.activeUser.set({ ...user, id: 2, subject: 'second' });
    await editor.render();
    expect(v.getProfile).toHaveBeenLastCalledWith(2);
    expect(editor.note.value).toBe('Second account note');

    oldProfile.resolve({ agent_note: 'First account note' });
    await editor.render();
    expect(editor.note.value).toBe('Second account note');
    expect(editor.save.disabled).toBe(true);
  });
});
