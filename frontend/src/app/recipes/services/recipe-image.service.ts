import { Injectable, inject } from '@angular/core';
import type { ImageOut } from '../../core/api/generated';
import { zImageOut, zImageUploadOut } from '../../core/api/generated/zod.gen';
import { ImageTransferService } from '../../core/services/image-transfer.service';
import { backendUrl } from '../../core/constants/api';

@Injectable({ providedIn: 'root' })
export class RecipeImageService {
  private readonly transfers = inject(ImageTransferService);

  contentUrl(imageId: string): string {
    return `${backendUrl}/recipe-images/${encodeURIComponent(imageId)}/content`;
  }

  upload(file: File): Promise<ImageOut> {
    return this.transfers.upload(
      file,
      backendUrl + '/recipe-image-uploads',
      zImageUploadOut,
      zImageOut,
    );
  }
}
