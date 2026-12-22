import { provideHttpClient } from '@angular/common/http';
import {
  HttpTestingController,
  provideHttpClientTesting,
} from '@angular/common/http/testing';
import { Component, signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { MATERIAL_ANIMATIONS } from '@angular/material/core';
import { MatIconTestingModule } from '@angular/material/icon/testing';
import { provideRouter, Router, RouterOutlet } from '@angular/router';
import { expect, it, vi } from 'vitest';
import { page, userEvent } from 'vitest/browser';
import { routes } from '../../../app.routes';
import type { UserOut } from '../../api/generated';
import { PageHeaderComponent } from '../../components/page-header/page-header.component';
import { ActiveUserService } from '../../services/active-user.service';
import { BackendMetaService } from '../../services/backend-meta.service';
import { ProfileBackendService } from '../../services/profile-backend.service';

@Component({
  imports: [PageHeaderComponent, RouterOutlet],
  template: '<app-page-header /><router-outlet />',
})
class ProfileNavigationHost {}

const user: UserOut = {
  id: 21,
  display_name: 'Mara Beispiel',
  issuer: 'https://issuer.example',
  subject: 'mara',
};

function setup() {
  const ensureSession = vi.fn().mockResolvedValue(undefined);
  TestBed.configureTestingModule({
    imports: [MatIconTestingModule],
    providers: [
      provideRouter(routes),
      provideHttpClient(),
      provideHttpClientTesting(),
      { provide: MATERIAL_ANIMATIONS, useValue: { animationsDisabled: true } },
      {
        provide: ActiveUserService,
        useValue: {
          activeUser: signal(user),
          logoutPending: signal(false),
          ensureSession,
        },
      },
      { provide: BackendMetaService, useValue: {} },
    ],
  });
  const fixture = TestBed.createComponent(ProfileNavigationHost);
  const router = TestBed.inject(Router);
  const http = TestBed.inject(HttpTestingController);
  fixture.detectChanges();
  return { fixture, router, http, ensureSession };
}

it('shows the signed-in user’s account menu actions', async () => {
  const { fixture, http } = setup();
  await page.getByRole('button', { name: 'Benutzeroptionen öffnen' }).click();
  fixture.detectChanges();
  const menu = page.getByRole('menu');
  await expect
    .element(menu.getByRole('menuitem', { name: 'Helles Design' }))
    .toBeVisible();
  await expect
    .element(menu.getByRole('menuitem', { name: 'Abmelden' }))
    .toBeEnabled();
  await userEvent.keyboard('{Escape}');
  await expect.element(menu).not.toBeInTheDocument();
  http.verify();
});

it('opens the signed-in user’s profile from their account menu item', async () => {
  const { fixture, router, http, ensureSession } = setup();
  const getProfile = vi.spyOn(
    TestBed.inject(ProfileBackendService),
    'getProfile',
  );

  await page.getByRole('button', { name: 'Benutzeroptionen öffnen' }).click();
  fixture.detectChanges();
  const menu = page.getByRole('menu');
  await menu.getByRole('menuitem', { name: user.display_name }).click();
  await vi.waitFor(() => {
    fixture.detectChanges();
    expect(router.url).toBe('/profile');
  });
  expect(ensureSession).toHaveBeenCalledOnce();
  const request = http.expectOne({ method: 'GET', url: '/api/profile' });
  expect(request.request.headers.get('X-KochWiki-Profile-User-Id')).toBe('21');
  request.flush({ agent_note: 'Vegetarisch' });
  await getProfile.mock.results[0].value;
  await fixture.whenStable();
  fixture.detectChanges();

  await expect
    .element(page.getByRole('heading', { name: user.display_name, level: 1 }))
    .toBeVisible();
  const main = page.getByRole('main');
  await expect
    .element(main.getByRole('textbox', { name: 'Notiz für den Assistenten' }))
    .toHaveValue('Vegetarisch');
  await expect
    .element(main.getByRole('button', { name: 'Speichern' }))
    .toBeDisabled();
  http.verify();
});
