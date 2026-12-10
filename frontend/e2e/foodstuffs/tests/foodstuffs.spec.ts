import { randomUUID } from 'node:crypto';
import { resolve } from 'node:path';
import { expect, test } from '@playwright/test';
import { expectUploadedImage } from '../../shared/support/uploaded-image';
import { FoodstuffCreateDialog } from '../support/foodstuff-create-dialog';
import { FoodstuffEditDialog } from '../support/foodstuff-edit-dialog';
import { seedFoodstuff } from '../support/foodstuff-seed';
import { FoodstuffsPage } from '../support/foodstuffs-page';

test.describe('Foodstuffs', () => {
  test('authenticated visitor creates a foodstuff and finds it after reload', async ({
    page,
  }) => {
    const name = `E2E Foodstuff ${randomUUID()}`;
    const foodstuffsPage = new FoodstuffsPage(page);
    const createDialog = new FoodstuffCreateDialog(page);

    await foodstuffsPage.goto();
    await foodstuffsPage.expectLoaded();
    await foodstuffsPage.addButton.click();
    await createDialog.create(name, 'Stück');

    await foodstuffsPage.search(name, [name]);

    await page.reload();
    await foodstuffsPage.expectLoaded();
    await foodstuffsPage.search(name, [name]);
  });

  test('authenticated visitor uploads a foodstuff image and sees it after reload', async ({
    page,
    baseURL,
  }) => {
    const name = `E2E image ${randomUUID()}`;
    await seedFoodstuff(page, baseURL, name);
    const foodstuffsPage = new FoodstuffsPage(page);
    const editDialog = new FoodstuffEditDialog(page);
    const imageInput = editDialog.imageInput;

    const scrollKey = randomUUID();
    const scrollNames = Array.from(
      { length: 30 },
      (_, index) => `Scroll ${scrollKey} ${String(index).padStart(2, '0')}`,
    );
    await Promise.all(
      scrollNames.map((scrollName) => seedFoodstuff(page, baseURL, scrollName)),
    );
    await foodstuffsPage.goto();
    await foodstuffsPage.expectLoaded();
    await foodstuffsPage.search(`Scroll ${scrollKey}`, scrollNames);
    const viewport = page.locator('app-foodstuffs-list');
    await viewport.evaluate((element) => {
      element.scrollTop = element.scrollHeight;
    });
    const savedOffset = await viewport.evaluate((element) => element.scrollTop);
    expect(savedOffset).toBeGreaterThan(0);
    await foodstuffsPage.row(scrollNames[29]).click();
    await expect(page).toHaveURL(/\/foodstuffs\/\d+$/);
    await page.goBack();
    await foodstuffsPage.expectLoaded();
    await expect(foodstuffsPage.searchInput).toHaveValue(`Scroll ${scrollKey}`);
    await expect
      .poll(() => viewport.evaluate((element) => element.scrollTop))
      .toBe(savedOffset);
    await foodstuffsPage.search(name, [name]);
    await foodstuffsPage.row(name).click();
    await expect(page).toHaveURL(/\/foodstuffs\/\d+$/);
    const detailUrl = page.url();
    await page.reload();
    await expect(page).toHaveURL(detailUrl);
    await expect(page.getByRole('heading', { name })).toBeVisible();
    const presentation = page.locator('app-foodstuff-detail-page');
    await expect(
      presentation.getByRole('button', { name: 'Lebensmittel bearbeiten' }),
    ).toBeVisible();
    await presentation
      .getByRole('button', { name: 'Lebensmittel bearbeiten' })
      .click();
    await editDialog.expectLoaded({ name }, 'empty');

    await imageInput.chooseFile(
      resolve(__dirname, '../../shared/fixtures/upload.png'),
      {
        width: 13,
        height: 7,
      },
    );
    await editDialog.save();
    await expectUploadedImage(
      presentation.locator(
        'app-foodstuff-presentation img[src^="/api/foodstuff-images/"]',
      ),
      13,
      7,
    );
    await page.getByRole('button', { name: 'Zur\u00fcck' }).click();
    await expectUploadedImage(foodstuffsPage.image(name), 13, 7);

    await page.reload();
    await foodstuffsPage.expectLoaded();
    await foodstuffsPage.search(name, [name]);
    await expectUploadedImage(foodstuffsPage.image(name), 13, 7);
    await foodstuffsPage.row(name).click();
    await presentation
      .getByRole('button', { name: 'Lebensmittel bearbeiten' })
      .click();
    await editDialog.expectLoaded({ name }, 'image');
    await expectUploadedImage(imageInput.preview, 13, 7);
  });

  test('authenticated visitor edits a foodstuff and sees saved values after reload', async ({
    page,
    baseURL,
  }) => {
    const name = `E2E ${randomUUID()}`;
    const updatedName = `${name} updated`;
    const updatedValues = {
      name: updatedName,
      brand: 'Updated brand',
      unit: 'Gramm',
      kcal: 123,
      fiber: 8.5,
    };
    await seedFoodstuff(page, baseURL, name);
    const foodstuffsPage = new FoodstuffsPage(page);
    const editDialog = new FoodstuffEditDialog(page);

    await foodstuffsPage.goto();
    await foodstuffsPage.expectLoaded();
    await foodstuffsPage.search(name, [name]);
    await foodstuffsPage.row(name).click();
    const presentation = page.locator('app-foodstuff-detail-page');
    await presentation
      .getByRole('button', { name: 'Lebensmittel bearbeiten' })
      .click();
    await editDialog.expectLoaded(
      { name, brand: 'Seed brand', unit: 'Stück', kcal: 42 },
      'empty',
    );

    await editDialog.form.fill(updatedValues);
    await editDialog.expectLoaded(updatedValues, 'empty');
    await page.route(
      '**/api/foodstuffs/*',
      async (route) => {
        if (route.request().method() === 'PATCH') {
          await route.fulfill({
            status: 409,
            contentType: 'application/json',
            body: '{"detail":"conflict"}',
          });
        } else {
          await route.continue();
        }
      },
      { times: 1 },
    );
    await editDialog.saveButton.click();
    await expect(
      page.getByText('Zutat konnte nicht aktualisiert werden'),
    ).toBeVisible();
    await editDialog.expectLoaded(updatedValues, 'empty');
    await expect(page.locator('app-page-header h1')).toHaveText(name);
    await editDialog.save();
    await expect(
      page.getByRole('heading', { name: updatedName }),
    ).toBeVisible();
    await expect(page.locator('app-page-header')).toContainText(
      'Updated brand',
    );
    await expect(presentation).toContainText('123');
    await expect(
      presentation
        .locator('app-chart-legend-element')
        .filter({ hasText: 'Ballaststoffe' })
        .locator('.value-absolute'),
    ).toHaveText('8.5 g');
    await page.getByRole('button', { name: 'Zur\u00fcck' }).click();

    await foodstuffsPage.search(updatedName, [updatedName]);
    await foodstuffsPage.search(name, [updatedName]);

    await page.reload();
    await foodstuffsPage.expectLoaded();
    await foodstuffsPage.search(updatedName, [updatedName]);
    await foodstuffsPage.row(updatedName).click();
    await presentation
      .getByRole('button', { name: 'Lebensmittel bearbeiten' })
      .click();
    await editDialog.expectLoaded(updatedValues, 'empty');
  });
});
