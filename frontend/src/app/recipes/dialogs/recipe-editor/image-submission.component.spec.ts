import { provideHttpClient } from '@angular/common/http';
import { TestBed } from '@angular/core/testing';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import {
  imageUploadHint,
  imageUploadPolicy,
} from '../../../core/constants/image-upload-policy';
import { NutritionDisplayComponent } from '../../../core/components/nutrition-display/nutrition-display.component';
import { FoodstuffFormComponent } from '../../../foodstuffs/components/foodstuff-form/foodstuff-form.component';
import { FoodstuffImageService } from '../../../foodstuffs/services/foodstuff-image.service';
import type { FoodstuffCreate } from '../../../core/api/generated';
import type { RecipeEditorSubmission } from './recipe-editor.component';
import { recipeVersionOut } from '../../../testing/recipe.fixtures';
import { mountRecipeEditor } from './recipe-editor.test-helpers';

beforeEach(() => {
  Object.defineProperty(URL, 'createObjectURL', {
    configurable: true,
    value: () => 'blob:test',
  });
  Object.defineProperty(URL, 'revokeObjectURL', {
    configurable: true,
    value: () => {},
  });
});

async function mount(kind: 'recipe' | 'foodstuff', editing = false) {
  const upload = vi
    .fn<(file: File) => Promise<{ id: string }>>()
    .mockResolvedValue({ id: 'new-image' });
  const client = { upload, contentUrl: () => '/image' };
  const submitted =
    vi.fn<(payload: FoodstuffCreate | RecipeEditorSubmission) => void>();
  if (kind === 'recipe') {
    const v = await mountRecipeEditor(
      editing ? recipeVersionOut({ imageId: 'original-image' }) : undefined,
      client,
    );
    v.editor.submitted.subscribe(submitted);
    return {
      fixture: v.fixture,
      host: v.host,
      image: v.editor.image,
      upload,
      submitted,
      invalidate: () =>
        v.editor.recipeForm.controls.metaFormGroup.controls.name.setValue(''),
      correct: () =>
        v.editor.recipeForm.controls.metaFormGroup.controls.name.setValue(
          'Soup',
        ),
      submit: () => v.editor.onSubmit('publish'),
    };
  }
  TestBed.configureTestingModule({
    providers: [
      provideHttpClient(),
      { provide: FoodstuffImageService, useValue: client },
    ],
  });
  TestBed.overrideComponent(NutritionDisplayComponent, {
    set: { template: '' },
  });
  const fixture = TestBed.createComponent(FoodstuffFormComponent);
  fixture.componentRef.setInput('submitLabel', 'Save');
  if (editing)
    fixture.componentRef.setInput('foodstuff', {
      name: 'Oats',
      unit: 'G',
      imageId: 'original-image',
    });
  else fixture.componentInstance.form.patchValue({ name: 'Oats', unit: 'G' });

  fixture.componentInstance.submitted.subscribe(submitted);
  fixture.detectChanges();
  return {
    fixture,
    host: fixture.nativeElement as HTMLElement,
    image: fixture.componentInstance.image,
    upload,
    submitted,
    invalidate: () => fixture.componentInstance.form.controls.name.setValue(''),
    correct: () =>
      fixture.componentInstance.form.controls.name.setValue('Oats'),
    submit: () => fixture.componentInstance.onSubmit(),
  };
}

function choose(host: HTMLElement, file: File): void {
  const input = host.querySelector<HTMLInputElement>('input[type=file]')!;
  Object.defineProperty(input, 'files', {
    configurable: true,
    value: { item: () => file },
  });
  input.dispatchEvent(new Event('change'));
}

const png = () => new File(['x'], 'image.png', { type: 'image/png' });

describe.each(['recipe', 'foodstuff'] as const)('%s image save', (kind) => {
  it('shows policy hint and rejects invalid selections until discarded', async () => {
    const v = await mount(kind);
    const input = v.host.querySelector<HTMLInputElement>('input[type=file]')!;
    expect(input.accept).toBe(
      `${imageUploadPolicy.contentType},${imageUploadPolicy.extension}`,
    );
    expect(input.title).toBe(imageUploadHint);
    choose(v.host, new File(['x'], 'image.png', { type: 'image/jpeg' }));
    v.fixture.detectChanges();
    expect(v.host.textContent).toContain(imageUploadHint);
    await v.submit();
    expect(v.upload).not.toHaveBeenCalled();
    expect(v.submitted).not.toHaveBeenCalled();
    (
      v.host.querySelector(
        'button[aria-label$="Auswahl verwerfen"]',
      ) as HTMLButtonElement
    ).click();
    await v.submit();
    expect(v.submitted).toHaveBeenCalledOnce();
  });

  it('does not upload until invalid form data is corrected', async () => {
    const v = await mount(kind);
    choose(v.host, png());
    v.invalidate();
    await v.submit();
    expect(v.upload).not.toHaveBeenCalled();
    expect(v.submitted).not.toHaveBeenCalled();
    v.correct();
    await v.submit();
    expect(v.upload).toHaveBeenCalledOnce();
    expect(v.submitted).toHaveBeenCalledOnce();
  });

  it('retries a failed upload and emits the validated image ID once', async () => {
    const v = await mount(kind);
    v.upload.mockRejectedValueOnce(new Error('failed'));
    choose(v.host, png());
    await v.submit();
    expect(v.submitted).not.toHaveBeenCalled();
    await v.submit();
    expect(v.upload).toHaveBeenCalledTimes(2);
    expect(v.submitted).toHaveBeenCalledOnce();
    const payload = v.submitted.mock.calls[0][0];
    expect(
      'recipeVersion' in payload
        ? payload.recipeVersion.imageId
        : payload.imageId,
    ).toBe('new-image');
  });

  it('omits imageId for an unchanged new selection and sends null after removal', async () => {
    const v = await mount(kind);
    await v.submit();
    const first = v.submitted.mock.calls[0][0];
    expect(
      'recipeVersion' in first ? first.recipeVersion : first,
    ).not.toHaveProperty('imageId');
    v.image.removeImage();
    await v.submit();
    const second = v.submitted.mock.calls[1][0];
    expect(
      'recipeVersion' in second ? second.recipeVersion.imageId : second.imageId,
    ).toBeNull();
  });
});

describe('image file selection boundaries', () => {
  it.each([
    {
      name: 'minimum size',
      size: imageUploadPolicy.minBytes,
      type: 'image/png',
      filename: 'a.png',
      valid: true,
    },
    {
      name: 'maximum size',
      size: imageUploadPolicy.maxBytes,
      type: 'image/png',
      filename: 'a.png',
      valid: true,
    },
    {
      name: 'below minimum',
      size: imageUploadPolicy.minBytes - 1,
      type: 'image/png',
      filename: 'a.png',
      valid: false,
    },
    {
      name: 'above maximum',
      size: imageUploadPolicy.maxBytes + 1,
      type: 'image/png',
      filename: 'a.png',
      valid: false,
    },
    {
      name: 'uppercase suffix without MIME',
      size: 1,
      type: '',
      filename: 'a.PNG',
      valid: true,
    },
    {
      name: 'wrong suffix without MIME',
      size: 1,
      type: '',
      filename: 'a.jpg',
      valid: false,
    },
    {
      name: 'disallowed MIME with PNG suffix',
      size: 1,
      type: 'image/jpeg',
      filename: 'a.png',
      valid: false,
    },
  ])('$name', async ({ size, type, filename, valid }) => {
    const v = await mount('foodstuff');
    choose(v.host, new File([new Uint8Array(size)], filename, { type }));
    expect(v.image.invalidImageSelection()).toBe(!valid);
    await v.submit();
    expect(v.upload).toHaveBeenCalledTimes(valid ? 1 : 0);
  });
});

describe.each(['recipe', 'foodstuff'] as const)('%s image edit', (kind) => {
  it('hydrates the existing image, preserves it on save, and removes it explicitly', async () => {
    const v = await mount(kind, true);
    expect(v.image.imageId()).toBe('original-image');
    await v.submit();
    const first = v.submitted.mock.calls[0][0];
    const firstWrite = 'recipeVersion' in first ? first.recipeVersion : first;
    if (kind === 'recipe') expect(firstWrite.imageId).toBe('original-image');
    else expect(firstWrite).not.toHaveProperty('imageId');
    v.fixture.detectChanges();
    (
      v.host.querySelector(
        'button[aria-label="Bild entfernen"]',
      ) as HTMLButtonElement
    ).click();
    await v.submit();
    const second = v.submitted.mock.calls[1][0];
    const secondWrite =
      'recipeVersion' in second ? second.recipeVersion : second;
    expect(secondWrite.imageId).toBeNull();
  });

  it('shows size feedback and makes no request', async () => {
    const v = await mount(kind);
    choose(v.host, new File([], 'empty.png', { type: 'image/png' }));
    v.fixture.detectChanges();
    expect(v.host.textContent).toContain(imageUploadHint);
    await v.submit();
    expect(v.upload).not.toHaveBeenCalled();
    expect(v.submitted).not.toHaveBeenCalled();
  });
});

it('submits explicit null for an unchanged hydrated recipe without an image', async () => {
  const v = await mountRecipeEditor(recipeVersionOut({ imageId: null }));
  await v.editor.onSubmit('publish');
  expect(v.submitted).toHaveBeenCalledOnce();
  expect(v.submitted.mock.calls[0][0].recipeVersion).toHaveProperty(
    'imageId',
    null,
  );
});
