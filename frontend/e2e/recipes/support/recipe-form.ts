import { expect, type Locator } from '@playwright/test';

export interface RecipeFormValues {
  readonly name: string;
  readonly servings: number;
  readonly prepTime?: number | null;
}

export class RecipeForm {
  readonly nameInput: Locator;
  readonly servingsInput: Locator;
  readonly incrementServingsButton: Locator;
  readonly prepTimeInput: Locator;
  readonly incrementPrepTimeButton: Locator;

  constructor(container: Locator) {
    this.nameInput = container.getByRole('textbox', {
      name: 'Name',
      exact: true,
    });
    this.servingsInput = container.getByRole('spinbutton', {
      name: 'Portionen',
      exact: true,
    });
    this.incrementServingsButton = container.getByRole('button', {
      name: 'Portionen erhöhen',
      exact: true,
    });
    this.prepTimeInput = container.getByRole('spinbutton', {
      name: 'Zubereitungszeit',
      exact: true,
    });
    this.incrementPrepTimeButton = container.getByRole('button', {
      name: 'Zubereitungszeit erhöhen',
      exact: true,
    });
  }

  async fill(values: Partial<RecipeFormValues>): Promise<void> {
    if (values.name !== undefined) await this.nameInput.fill(values.name);
    if (values.servings !== undefined) {
      await this.servingsInput.fill(String(values.servings));
    }
    if (values.prepTime !== undefined) {
      await this.prepTimeInput.fill(String(values.prepTime ?? ''));
    }
  }

  async expectValues(values: Partial<RecipeFormValues>): Promise<void> {
    if (values.name !== undefined)
      await expect(this.nameInput).toHaveValue(values.name);
    if (values.servings !== undefined) {
      await expect(this.servingsInput).toHaveValue(String(values.servings));
    }
    if (values.prepTime !== undefined) {
      await expect(this.prepTimeInput).toHaveValue(
        String(values.prepTime ?? ''),
      );
    }
  }
}
