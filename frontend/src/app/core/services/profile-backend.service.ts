import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import type { ProfileOut } from '../api/generated';
import { zProfileOut } from '../api/generated/zod.gen';
import { requestApiResponse } from '../api/request-api-response';
import { backendUrl } from '../constants/api';

@Injectable({ providedIn: 'root' })
export class ProfileBackendService {
  private readonly http = inject(HttpClient);

  getProfile(userId: number): Promise<ProfileOut> {
    return requestApiResponse(
      this.http,
      'GET',
      `${backendUrl}/profile`,
      zProfileOut,
      { headers: { 'X-KochWiki-Profile-User-Id': String(userId) } },
    );
  }

  updateProfile(userId: number, note: string): Promise<ProfileOut> {
    return requestApiResponse(
      this.http,
      'PUT',
      `${backendUrl}/profile`,
      zProfileOut,
      {
        body: { agent_note: note },
        headers: { 'X-KochWiki-Profile-User-Id': String(userId) },
      },
    );
  }
}
