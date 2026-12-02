import { Injectable, inject } from '@angular/core';
import type { ImageOut } from '../../core/api/generated';
import { zImageOut, zImageUploadOut } from '../../core/api/generated/zod.gen';
import { backendUrl } from '../../core/constants/api';
import { ImageTransferService } from '../../core/services/image-transfer.service';

@Injectable({ providedIn: 'root' })
export class FoodstuffImageService {
  private readonly transfers = inject(ImageTransferService);

  contentUrl(imageId: string): string {
    return `${backendUrl}/foodstuff-images/${encodeURIComponent(imageId)}/content`;
  }

  upload(file: File): Promise<ImageOut> {
    return this.transfers.upload(
      file,
      backendUrl + '/foodstuff-image-uploads',
      zImageUploadOut,
      zImageOut,
    );
  }
}
