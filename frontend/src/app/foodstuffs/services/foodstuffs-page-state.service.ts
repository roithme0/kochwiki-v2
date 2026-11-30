import { Injectable, Signal, WritableSignal, signal } from '@angular/core';

export const DEFAULT_SEARCH_BY: string = '';

@Injectable({
  providedIn: 'root',
})
export class FoodstuffsPageStateService {
  private _searchBy: WritableSignal<string> = signal(DEFAULT_SEARCH_BY);

  scrollTop = 0;
  restoreScroll = false;

  set searchBy(value: string) {
    if (value !== this._searchBy()) {
      this.scrollTop = 0;
      this.restoreScroll = false;
    }
    this._searchBy.set(value);
  }

  get searchBy(): Signal<string> {
    return this._searchBy;
  }

  clearSearch(): void {
    this.searchBy = '';
  }
}
