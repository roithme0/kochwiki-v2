import { HttpErrorResponse } from '@angular/common/http';
import { MacroChartComponent } from '../../../core/components/macro-chart/macro-chart.component';
import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, convertToParamMap, Router } from '@angular/router';
import { MatDialog } from '@angular/material/dialog';
import { BehaviorSubject, Subject } from 'rxjs';
import { AuthNavigationService } from '../../../core/services/auth-navigation.service';
import { PageHeaderService } from '../../../core/services/page-header.service';
import { SnackBarService } from '../../../core/services/snack-bar.service';
import { foodstuffOut } from '../../../testing/foodstuff.fixtures';
import { FoodstuffBackendService } from '../../services/foodstuff-backend.service';
import { FoodstuffImageService } from '../../services/foodstuff-image.service';
import { FoodstuffDetailPageComponent } from './foodstuff-detail-page.component';
import type {
  FoodstuffDetailOut,
  FoodstuffOut,
} from '../../../core/api/generated';
import type { ConfirmationDialogData } from '../../../core/dialogs/confirmation-dialog/confirmation-dialog.component';

const item = (id: number, isOwner = true): FoodstuffDetailOut => ({
  ...foodstuffOut({ id, name: `Item ${id}` }),
  isOwner,
});

describe('FoodstuffDetailPageComponent', () => {
  const params = new BehaviorSubject(convertToParamMap({ id: '1' }));
  const backend = {
    getFoodstuffById: vi.fn<FoodstuffBackendService['getFoodstuffById']>(),
    deleteFoodstuff: vi.fn<FoodstuffBackendService['deleteFoodstuff']>(),
    notifyFoodstuffsChanged:
      vi.fn<FoodstuffBackendService['notifyFoodstuffsChanged']>(),
  };
  const dialog = { open: vi.fn() };
  const auth = { signIn: vi.fn<AuthNavigationService['signIn']>() };
  const snackBar = { open: vi.fn<SnackBarService['open']>() };
  const router = { navigate: vi.fn().mockResolvedValue(true) };
  beforeEach(() => {
    params.next(convertToParamMap({ id: '1' }));
    vi.clearAllMocks();
    TestBed.configureTestingModule({
      providers: [
        { provide: ActivatedRoute, useValue: { paramMap: params } },
        { provide: Router, useValue: router },
        { provide: FoodstuffBackendService, useValue: backend },
        { provide: MatDialog, useValue: dialog },
        { provide: AuthNavigationService, useValue: auth },
        { provide: FoodstuffImageService, useValue: { contentUrl: vi.fn() } },
        { provide: PageHeaderService, useValue: { updateHeader: vi.fn() } },
        { provide: SnackBarService, useValue: snackBar },
      ],
    });
    TestBed.overrideComponent(MacroChartComponent, { set: { template: '' } });
  });
  const create = () =>
    TestBed.runInInjectionContext(() => new FoodstuffDetailPageComponent());
  it('rejects invalid IDs without a request and distinguishes missing from retryable errors', async () => {
    params.next(convertToParamMap({ id: '0' }));
    const component = create();
    expect(component.status()).toBe('missing');
    expect(backend.getFoodstuffById).not.toHaveBeenCalled();
    backend.getFoodstuffById
      .mockRejectedValueOnce(new HttpErrorResponse({ status: 404 }))
      .mockRejectedValueOnce(new Error('network'))
      .mockResolvedValueOnce(item(1));
    params.next(convertToParamMap({ id: '001' }));
    await Promise.resolve();
    expect(component.status()).toBe('missing');
    await component.load();
    expect(component.status()).toBe('error');
    await component.load();
    expect(component.foodstuff()).toEqual(item(1));
    expect(backend.getFoodstuffById).toHaveBeenCalledWith(1);
  });
  it('ignores stale lookups and exposes actions only for owners', async () => {
    let resolve!: (value: FoodstuffDetailOut) => void;
    backend.getFoodstuffById
      .mockReturnValueOnce(
        new Promise<FoodstuffDetailOut>((r) => {
          resolve = r;
        }),
      )
      .mockResolvedValueOnce(item(2, false));
    const component = create();
    params.next(convertToParamMap({ id: '2' }));
    expect(component.foodstuff()).toBeNull();
    await Promise.resolve();
    resolve(item(1));
    await Promise.resolve();
    expect(component.foodstuff()).toEqual(item(2, false));
    expect(component.actions()).toEqual([]);
  });
  it('targets the current item for edit and ignores late results', async () => {
    backend.getFoodstuffById
      .mockResolvedValueOnce(item(1))
      .mockResolvedValueOnce(item(2));
    const closed = new Subject<FoodstuffOut | undefined>();
    dialog.open.mockReturnValue({ afterClosed: () => closed });
    const component = create();
    await Promise.resolve();
    component.activateAction('edit');
    expect(dialog.open.mock.calls[0][1] as { data: { id: number } }).toEqual(
      expect.objectContaining({ data: { id: 1 } }),
    );
    params.next(convertToParamMap({ id: '2' }));
    await Promise.resolve();
    closed.next(foodstuffOut({ id: 1, name: 'Late' }));
    expect(component.foodstuff()).toEqual(item(2));
  });
  it('disables deletion for references and only deletes on confirmation', async () => {
    backend.getFoodstuffById
      .mockResolvedValueOnce({ ...item(1), recipeVersionIds: ['ref'] })
      .mockResolvedValueOnce(item(1));
    const component = create();
    await Promise.resolve();
    expect(component.actions()[1].disabled).toBe(true);
    component.activateAction('delete');
    expect(dialog.open).not.toHaveBeenCalled();
    await component.load();
    component.activateAction('delete');
    expect(backend.deleteFoodstuff).not.toHaveBeenCalled();
    const { data } = dialog.open.mock.calls[0][1] as {
      data: ConfirmationDialogData;
    };
    backend.deleteFoodstuff
      .mockRejectedValueOnce(new Error('conflict'))
      .mockResolvedValueOnce(undefined);
    await expect(data.action()).rejects.toThrow('conflict');
    expect(backend.deleteFoodstuff).toHaveBeenCalledWith(1);
    expect(component.foodstuff()).toEqual(item(1));
    await data.action();
    expect(backend.notifyFoodstuffsChanged).toHaveBeenCalledOnce();
    expect(router.navigate).toHaveBeenCalledWith(['/foodstuffs']);
  });
  it('renders missing and retryable errors, then owner actions and saved content', async () => {
    params.next(convertToParamMap({ id: '0' }));
    const fixture = TestBed.createComponent(FoodstuffDetailPageComponent);
    fixture.detectChanges();
    const host = fixture.nativeElement as HTMLElement;
    expect(host.textContent).toContain('Lebensmittel wurde nicht gefunden');
    backend.getFoodstuffById
      .mockRejectedValueOnce(new Error('network'))
      .mockResolvedValueOnce(item(1));
    params.next(convertToParamMap({ id: '1' }));
    await fixture.whenStable();
    fixture.detectChanges();
    expect(host.textContent).toContain(
      'Lebensmittel konnte nicht geladen werden',
    );
    host.querySelector<HTMLButtonElement>('button')!.click();
    await fixture.whenStable();
    fixture.detectChanges();
    expect(
      host.querySelector('button[aria-label="Lebensmittel bearbeiten"]'),
    ).not.toBeNull();
    const closed = new Subject<FoodstuffOut | undefined>();
    dialog.open.mockReturnValue({ afterClosed: () => closed });
    host
      .querySelector<HTMLButtonElement>(
        'button[aria-label="Lebensmittel bearbeiten"]',
      )!
      .click();
    closed.next(foodstuffOut({ id: 1, name: 'Saved', carbs: 123 }));
    fixture.detectChanges();
    expect(fixture.componentInstance.foodstuff()?.name).toBe('Saved');
    expect(host.textContent).toContain('123');
  });
  it('renders nonowner content without mutation controls', async () => {
    backend.getFoodstuffById.mockResolvedValueOnce(item(1, false));
    const fixture = TestBed.createComponent(FoodstuffDetailPageComponent);
    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();
    const host = fixture.nativeElement as HTMLElement;
    expect(host.querySelector('app-foodstuff-presentation')).not.toBeNull();
    expect(
      host.querySelector('button[aria-label="Lebensmittel bearbeiten"]'),
    ).toBeNull();
    expect(
      host.querySelector('button[aria-label="Lebensmittel l\u00f6schen"]'),
    ).toBeNull();
  });
  it('does not navigate away from another item when a delete finishes late', async () => {
    backend.getFoodstuffById
      .mockResolvedValueOnce(item(1))
      .mockResolvedValueOnce(item(2));
    let finish!: () => void;
    backend.deleteFoodstuff.mockReturnValueOnce(
      new Promise<void>((resolve) => {
        finish = resolve;
      }),
    );
    const component = create();
    await Promise.resolve();
    component.activateAction('delete');
    const { data } = dialog.open.mock.calls[0][1] as {
      data: ConfirmationDialogData;
    };
    const deletion = data.action();
    params.next(convertToParamMap({ id: '2' }));
    await Promise.resolve();
    finish();
    await deletion;
    expect(component.foodstuff()).toEqual(item(2));
    expect(router.navigate).not.toHaveBeenCalled();
    expect(backend.notifyFoodstuffsChanged).toHaveBeenCalledOnce();
  });
  it('uses the sign-in flow for a current expired session', async () => {
    backend.getFoodstuffById.mockRejectedValueOnce(
      new HttpErrorResponse({ status: 401 }),
    );
    const fixture = TestBed.createComponent(FoodstuffDetailPageComponent);
    fixture.detectChanges();
    await fixture.whenStable();
    fixture.detectChanges();
    expect(auth.signIn).toHaveBeenCalledOnce();
    expect((fixture.nativeElement as HTMLElement).textContent).not.toContain(
      'Erneut versuchen',
    );
  });

  it('ignores an expired-session response from a superseded lookup', async () => {
    let reject!: (error: unknown) => void;
    backend.getFoodstuffById
      .mockReturnValueOnce(
        new Promise<FoodstuffDetailOut>((_, rejectPromise) => {
          reject = rejectPromise;
        }),
      )
      .mockResolvedValueOnce(item(2));
    const component = create();
    params.next(convertToParamMap({ id: '2' }));
    await Promise.resolve();
    reject(new HttpErrorResponse({ status: 401 }));
    await Promise.resolve();
    expect(auth.signIn).not.toHaveBeenCalled();
    expect(component.foodstuff()).toEqual(item(2));
  });
  it('keeps the presentation when edit is cancelled', async () => {
    backend.getFoodstuffById.mockResolvedValueOnce(item(1));
    const closed = new Subject<FoodstuffOut | undefined>();
    dialog.open.mockReturnValue({ afterClosed: () => closed });
    const component = create();
    await Promise.resolve();
    component.activateAction('edit');
    closed.next(undefined);
    expect(component.foodstuff()).toEqual(item(1));
  });

  it('does not show a stale deletion error after changing item', async () => {
    backend.getFoodstuffById
      .mockResolvedValueOnce(item(1))
      .mockResolvedValueOnce(item(2));
    let reject!: (error: unknown) => void;
    backend.deleteFoodstuff.mockReturnValueOnce(
      new Promise<void>((_, rejectPromise) => {
        reject = rejectPromise;
      }),
    );
    const component = create();
    await Promise.resolve();
    component.activateAction('delete');
    const { data } = dialog.open.mock.calls[0][1] as {
      data: ConfirmationDialogData;
    };
    const deletion = data.action();
    const rejection = expect(deletion).rejects.toThrow('conflict');
    params.next(convertToParamMap({ id: '2' }));
    await Promise.resolve();
    reject(new Error('conflict'));
    await rejection;
    expect(snackBar.open).not.toHaveBeenCalled();
  });
});
