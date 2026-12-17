import {
  Component,
  DestroyRef,
  computed,
  effect,
  inject,
  signal,
  untracked,
} from '@angular/core';
import { MatButtonModule } from '@angular/material/button';
import { MatFormFieldModule } from '@angular/material/form-field';
import { MatInputModule } from '@angular/material/input';
import { noteLimit } from '../../api/rules/profile-write-rules';
import { ErrorHintComponent } from '../../components/error-hint/error-hint.component';
import { ActiveUserService } from '../../services/active-user.service';
import { PageHeaderService } from '../../services/page-header.service';
import { ProfileBackendService } from '../../services/profile-backend.service';

function textareaValue(note: string | null): string {
  return (note ?? '').replace(/\r\n?/g, '\n');
}

@Component({
  selector: 'app-profile-page',
  imports: [
    ErrorHintComponent,
    MatButtonModule,
    MatFormFieldModule,
    MatInputModule,
  ],
  templateUrl: './profile-page.component.html',
  styleUrl: './profile-page.component.scss',
})
export class ProfilePageComponent {
  readonly noteLimit = noteLimit.toLocaleString('de-DE');

  private readonly activeUser = inject(ActiveUserService);
  private readonly backend = inject(ProfileBackendService);
  private readonly destroyRef = inject(DestroyRef);
  private readonly header = inject(PageHeaderService);

  private readonly userId = computed(() => this.activeUser.activeUser()?.id);
  private readonly baseline = signal<{ userId: number; text: string } | null>(
    null,
  );
  readonly draft = signal('');
  readonly saving = signal(false);
  readonly error = signal<'load' | 'save' | null>(null);
  readonly loaded = computed(() => {
    const baseline = this.baseline();
    return baseline !== null && baseline.userId === this.userId();
  });
  readonly invalid = computed(() => {
    const text = this.draft();
    return [...text].length > noteLimit || text.includes('\0');
  });
  readonly canSave = computed(
    () =>
      this.loaded() &&
      !this.saving() &&
      !this.invalid() &&
      this.draft() !== this.baseline()?.text,
  );

  private loadEpoch = 0;

  constructor() {
    this.watchHeader();
    this.watchUser();
  }

  private watchHeader(): void {
    effect(() =>
      this.header.updateHeader(
        true,
        this.activeUser.activeUser()?.display_name ?? '',
        '/',
        false,
      ),
    );
  }

  private watchUser(): void {
    effect(() => {
      this.userId();
      untracked(() => void this.load());
    });
  }

  async load(): Promise<void> {
    const epoch = ++this.loadEpoch;
    const userId = this.userId();
    this.baseline.set(null);
    this.draft.set('');
    this.saving.set(false);
    this.error.set(null);
    if (userId === undefined) return;
    try {
      const profile = await this.backend.getProfile(userId);
      if (!this.isCurrent(epoch, userId)) return;
      const text = textareaValue(profile.agent_note);
      this.baseline.set({ userId, text });
      this.draft.set(text);
    } catch {
      if (this.isCurrent(epoch, userId)) this.error.set('load');
    }
  }

  async save(): Promise<void> {
    const baseline = this.baseline();
    if (!baseline || !this.canSave()) return;
    const epoch = this.loadEpoch;
    const { userId } = baseline;
    this.saving.set(true);
    this.error.set(null);
    try {
      const profile = await this.backend.updateProfile(userId, this.draft());
      if (!this.isCurrent(epoch, userId)) return;
      const text = textareaValue(profile.agent_note);
      this.baseline.set({ userId, text });
      this.draft.set(text);
    } catch {
      if (this.isCurrent(epoch, userId)) this.error.set('save');
    } finally {
      if (this.isCurrent(epoch, userId)) this.saving.set(false);
    }
  }

  private isCurrent(epoch: number, userId: number): boolean {
    return (
      !this.destroyRef.destroyed &&
      epoch === this.loadEpoch &&
      userId === this.userId()
    );
  }
}
