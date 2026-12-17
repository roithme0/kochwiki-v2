import { signal } from '@angular/core';
import { MacroChartComponent } from '../../../core/components/macro-chart/macro-chart.component';
import { TestBed } from '@angular/core/testing';
import { By } from '@angular/platform-browser';
import {
  ActivatedRoute,
  convertToParamMap,
  provideRouter,
} from '@angular/router';
import { MatSnackBar } from '@angular/material/snack-bar';
import {
  HttpSessionTransport,
  SessionHttpError,
  type SessionEvent,
} from '@roithme0/chat-ui/conversation';
import { ChatUiComponent } from '@roithme0/chat-ui/ui';
import { of } from 'rxjs';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ActiveUserService } from '../../../core/services/active-user.service';
import { PageHeaderService } from '../../../core/services/page-header.service';
import { ProfileBackendService } from '../../../core/services/profile-backend.service';
import { SnackBarService } from '../../../core/services/snack-bar.service';
import {
  conversationProposal,
  conversationRecipe,
  conversationUsage,
  proposalId,
} from '../../../testing/conversation.fixtures';
import type { RecipeSessionArtifact } from '../../conversation/recipe-conversation-contract';
import { RecipeBackendService } from '../../services/recipe-backend.service';
import { RecipeConversationPageComponent } from './recipe-conversation-page.component';

afterEach(() => vi.restoreAllMocks());

function event(artifact: RecipeSessionArtifact): SessionEvent {
  return {
    kind: 'snapshot',
    snapshot: {
      session_id: 'session',
      expires_at: '2099-01-01T00:00:00Z',
      model: null,
      usage: conversationUsage(),
      history: [
        {
          part_kind: 'turn',
          lifecycle: {
            run_id: 'turn-1',
            status: 'completed',
            started_at: '2026-01-01T00:00:00Z',
            finished_at: '2026-01-01T00:00:01Z',
          },
          parts: [{ part_kind: 'artifact', artifact }],
          usage: conversationUsage(),
        },
      ],
    },
  };
}

function configureTestModule(
  source: ReturnType<typeof conversationRecipe>,
  backend: Pick<
    RecipeBackendService,
    'getRecipeVersion' | 'saveRecipeProposal' | 'notifyRecipesChanged'
  >,
  profile: Pick<ProfileBackendService, 'getProfile' | 'updateProfile'>,
): void {
  TestBed.configureTestingModule({
    providers: [
      provideRouter([]),
      {
        provide: ActivatedRoute,
        useValue: {
          paramMap: of(
            convertToParamMap({
              lineageId: source.recipeLineageId,
              recipeVersionId: source.recipeVersionId,
            }),
          ),
        },
      },
      {
        provide: RecipeBackendService,
        useValue: backend,
      },
      {
        provide: ActiveUserService,
        useValue: {
          activeUser: signal({ id: 1, issuer: 'issuer', subject: 'subject' }),
        },
      },
      { provide: PageHeaderService, useValue: { updateHeader: vi.fn() } },
      {
        provide: ProfileBackendService,
        useValue: profile,
      },
      {
        provide: SnackBarService,
        useValue: { open: vi.fn().mockReturnValue({ dismiss: vi.fn() }) },
      },
      { provide: MatSnackBar, useValue: { open: vi.fn() } },
    ],
  });
  TestBed.overrideComponent(MacroChartComponent, { set: { template: '' } });
}

function mountConversation(source = conversationRecipe()) {
  let deliver: ((event: SessionEvent | undefined) => void) | undefined;
  const pending: SessionEvent[] = [];

  async function* observe(
    _sessionId: string,
    signal: AbortSignal,
  ): AsyncIterable<SessionEvent> {
    const abort = () => deliver?.(undefined);
    signal.addEventListener('abort', abort, { once: true });
    try {
      while (!signal.aborted) {
        const value = await new Promise<SessionEvent | undefined>((resolve) => {
          const next = pending.shift();
          if (next) resolve(next);
          else deliver = resolve;
        });
        if (!value) return;
        yield value;
      }
    } finally {
      signal.removeEventListener('abort', abort);
      deliver = undefined;
    }
  }

  const push = (value: SessionEvent) => {
    if (deliver) {
      const resolve = deliver;
      deliver = undefined;
      resolve(value);
    } else pending.push(value);
  };
  const create = vi
    .spyOn(HttpSessionTransport.prototype, 'createSession')
    .mockResolvedValue({
      session_id: 'session',
      expires_at: '2099-01-01T00:00:00Z',
    });
  const stream = vi
    .spyOn(HttpSessionTransport.prototype, 'observeSession')
    .mockImplementation(observe);
  const read = vi.spyOn(HttpSessionTransport.prototype, 'readSession');
  const submit = vi.spyOn(HttpSessionTransport.prototype, 'submitPrompt');
  const save = vi.fn().mockResolvedValue(source);
  const get = vi.fn().mockResolvedValue(source);
  const notify = vi.fn();
  const getProfile = vi
    .fn<ProfileBackendService['getProfile']>()
    .mockResolvedValue({ agent_note: null });
  const updateProfile = vi.fn<ProfileBackendService['updateProfile']>();
  configureTestModule(
    source,
    {
      getRecipeVersion: get,
      saveRecipeProposal: save,
      notifyRecipesChanged: notify,
    },
    { getProfile, updateProfile },
  );
  const fixture = TestBed.createComponent(RecipeConversationPageComponent);
  const host = fixture.nativeElement as HTMLElement;

  async function settle(condition: () => boolean): Promise<void> {
    await vi.waitFor(() => {
      fixture.detectChanges();
      expect(condition()).toBe(true);
    });
  }

  const chat = (): ChatUiComponent =>
    fixture.debugElement.query(By.directive(ChatUiComponent))
      .componentInstance as ChatUiComponent;

  return {
    fixture,
    host,
    chat,
    push,
    settle,
    source,
    save,
    get,
    notify,
    create,
    stream,
    read,
    submit,
    getProfile,
    updateProfile,
  };
}

async function setup(proposalData = conversationProposal()) {
  const mounted = mountConversation();
  await mounted.settle(() => mounted.stream.mock.calls.length === 1);
  mounted.push(event(proposalData));
  await mounted.settle(() => cards(mounted.host).length === 2);
  return { ...mounted, proposalData };
}

function cards(host: HTMLElement): HTMLElement[] {
  return Array.from(host.querySelectorAll('app-recipe-presentation'));
}

function field(card: HTMLElement): HTMLInputElement {
  return card.querySelector('input')!;
}

function amount(card: HTMLElement): string {
  return card.querySelector('.amount')!.textContent.trim().replace(/\s+/g, ' ');
}

function adjust(card: HTMLElement, detect: () => void): void {
  card
    .querySelector<HTMLButtonElement>(
      'button[aria-label="Portionen erh\u00f6hen"]',
    )!
    .click();
  detect();
  const input = field(card);
  input.value = '0';
  input.dispatchEvent(new Event('input'));
  detect();
}

function updated(
  artifactId: string,
  servings: number,
  ingredientAmount: number,
): RecipeSessionArtifact {
  const proposal = conversationProposal();
  const payload = structuredClone(proposal.content.payload) as {
    servings: number;
    ingredients: { amount: number }[];
  };
  payload.servings = servings;
  payload.ingredients[0].amount = ingredientAmount;
  return {
    ...proposal,
    artifact_id: artifactId,
    content: { ...proposal.content, payload },
  };
}

describe('conversation recipe snapshots', () => {
  it('orders a received artifact using its snapshot categories including null values', async () => {
    const artifact = conversationProposal();
    const payload = structuredClone(artifact.content.payload) as {
      ingredients: {
        index: number;
        amount: number;
        foodstuff: { name: string; category: string | null };
      }[];
    };
    const base = payload.ingredients[0];
    const ingredient = (
      index: number,
      name: string,
      category: string | null,
    ): typeof base => ({
      ...base,
      index,
      foodstuff: { ...base.foodstuff, name, category },
    });
    payload.ingredients = [
      ingredient(1, 'Anchovy', null),
      ingredient(2, 'Zucchini', 'VEGETABLES'),
      ingredient(3, 'Banana', 'FRUIT'),
      ingredient(4, 'Fish', null),
    ];
    const v = await setup({
      ...artifact,
      content: { ...artifact.content, payload },
    });
    const proposal = cards(v.host)[1];
    expect(
      Array.from(proposal.querySelectorAll('.foodstuff-name'), (name) =>
        name.textContent.trim(),
      ),
    ).toEqual(['Banana', 'Zucchini', 'Anchovy', 'Fish']);
  });

  it('initializes original and proposal cards from their own authored counts', async () => {
    const v = await setup(updated('proposal-1', 4, 100));
    const [original, proposal] = cards(v.host);
    expect(field(original).value).toBe('2');
    expect(field(proposal).value).toBe('4');
  });

  it('retains the selection and draft for the same artifact snapshot', async () => {
    const v = await setup();
    const proposal = cards(v.host)[1];
    adjust(proposal, () => v.fixture.detectChanges());
    const replacement = updated('proposal-1', 2, 100);
    replacement.content.title = 'Refreshed snapshot';
    v.push(event(replacement));
    await v.settle(() => v.host.textContent.includes('Refreshed snapshot'));
    const retained = cards(v.host)[1];
    expect(retained).toBe(proposal);
    expect(field(retained).value).toBe('0');
    field(retained).dispatchEvent(
      new KeyboardEvent('keydown', { key: 'Escape' }),
    );
    v.fixture.detectChanges();
    expect(field(retained).value).toBe('3');
  });

  it('recalculates the same artifact from replacement ingredients', async () => {
    const v = await setup();
    const proposal = cards(v.host)[1];
    adjust(proposal, () => v.fixture.detectChanges());
    v.push(event(updated('proposal-1', 2, 200)));
    await v.settle(() => amount(cards(v.host)[1]) === '300 g');
    expect(cards(v.host)[1]).toBe(proposal);
    expect(amount(proposal)).toBe('300 g');
  });

  it('resets the preview on changed artifact identity', async () => {
    const v = await setup();
    adjust(cards(v.host)[1], () => v.fixture.detectChanges());
    v.push(event(updated('proposal-2', 2, 200)));
    await v.settle(() => amount(cards(v.host)[1]) === '200 g');
    expect(field(cards(v.host)[1]).value).toBe('2');
  });

  it('resets the retained preview on changed authored count', async () => {
    const v = await setup();
    const proposal = cards(v.host)[1];
    adjust(proposal, () => v.fixture.detectChanges());
    v.push(event(updated('proposal-1', 4, 200)));
    await v.settle(() => amount(cards(v.host)[1]) === '200 g');
    expect(cards(v.host)[1]).toBe(proposal);
    expect(field(proposal).value).toBe('4');
  });

  it('saves only the authored proposal ID after scaling', async () => {
    const v = await setup();
    const original = structuredClone(v.source);
    const unchanged = structuredClone(v.proposalData);
    const proposal = cards(v.host)[1];
    proposal
      .querySelector<HTMLButtonElement>(
        'button[aria-label="Portionen erh\u00f6hen"]',
      )!
      .click();
    v.fixture.detectChanges();
    expect(field(proposal).value).toBe('3');
    expect(amount(proposal)).toBe('150 g');
    v.host.querySelector<HTMLButtonElement>('button.proposal-save')!.click();
    await v.settle(() => v.save.mock.calls.length === 1);
    expect(v.save).toHaveBeenCalledExactlyOnceWith(proposalId);
    expect(v.source).toEqual(original);
    expect(v.proposalData).toEqual(unchanged);
  });

  it('changes the proposal display without requests or save activity', async () => {
    const v = await setup();
    const proposal = cards(v.host)[1];
    expect(v.create).toHaveBeenCalledTimes(1);
    expect(v.get).toHaveBeenCalledTimes(1);
    expect(v.stream).toHaveBeenCalledTimes(1);
    proposal
      .querySelector<HTMLButtonElement>(
        'button[aria-label="Portionen erh\u00f6hen"]',
      )!
      .click();
    v.fixture.detectChanges();
    expect(field(proposal).value).toBe('3');
    expect(amount(proposal)).toBe('150 g');
    expect(v.read).not.toHaveBeenCalled();
    expect(v.submit).not.toHaveBeenCalled();
    expect(v.stream).toHaveBeenCalledTimes(1);
    expect(v.save).not.toHaveBeenCalled();
    expect(v.notify).not.toHaveBeenCalled();
    expect(
      v.host.querySelector<HTMLButtonElement>('button.proposal-save')!.disabled,
    ).toBe(false);
    expect(v.create).toHaveBeenCalledTimes(1);
    expect(v.get).toHaveBeenCalledTimes(1);
  });
});

describe('saved profile preferences in recipe conversations', () => {
  it('reads the saved note for each new chat and keeps existing turns in their session', async () => {
    const v = mountConversation();
    const original = structuredClone(v.source);
    const initialNote = 'Vegetarisch\nPilze sind okay.';
    const updatedNote = 'Keine Pilze.';
    v.getProfile.mockResolvedValue({ agent_note: initialNote });
    v.submit.mockResolvedValue({ kind: 'accepted' });
    v.create
      .mockResolvedValueOnce({
        session_id: 'session',
        expires_at: '2099-01-01T00:00:00Z',
      })
      .mockResolvedValueOnce({
        session_id: 'session-2',
        expires_at: '2099-01-01T00:00:00Z',
      })
      .mockResolvedValueOnce({
        session_id: 'session-3',
        expires_at: '2099-01-01T00:00:00Z',
      });

    await v.settle(() => v.stream.mock.calls.length === 1);
    v.push(event(conversationProposal()));
    await v.settle(() => !v.chat().composerDisabled());
    expect(v.getProfile).toHaveBeenCalledExactlyOnceWith(1);
    const first = v.create.mock.calls[0][0];
    expect(first?.initial_context).toEqual({
      source: original,
      profile_preference: initialNote,
    });
    expect(first?.artifact_capabilities?.map(({ type }) => type)).toEqual([
      'json',
      'kochwiki-foodstuff',
      'kochwiki-recipe',
      'kochwiki-nutrition',
    ]);

    v.getProfile.mockResolvedValue({ agent_note: updatedNote });
    const acknowledge = vi.fn();
    v.chat().messageSubmitted.emit({
      text: 'Mach eine Variante mit Hähnchen.',
      acknowledge,
    });
    await v.settle(() => acknowledge.mock.calls.length === 1);
    expect(v.submit).toHaveBeenCalledExactlyOnceWith(
      'session',
      'Mach eine Variante mit Hähnchen.',
    );
    expect(v.create).toHaveBeenCalledTimes(1);
    expect(v.getProfile).toHaveBeenCalledTimes(1);

    v.push({ kind: 'error', reason: 'unknown' });
    await v.settle(
      () =>
        v.chat().conversationStatus()?.action?.label ===
        'Neue Unterhaltung starten',
    );
    const confirm = vi
      .spyOn(window, 'confirm')
      .mockReturnValueOnce(false)
      .mockReturnValue(true);
    v.chat().statusActionTriggered.emit('new-session');
    expect(confirm).toHaveBeenCalledOnce();
    expect(v.create).toHaveBeenCalledTimes(1);
    expect(v.getProfile).toHaveBeenCalledTimes(1);
    v.chat().statusActionTriggered.emit('new-session');
    await v.settle(() => v.stream.mock.calls.length === 2);
    expect(confirm).toHaveBeenCalledTimes(2);
    expect(v.getProfile.mock.calls).toEqual([[1], [1]]);
    expect(v.create.mock.calls[1][0]).toEqual({
      artifact_capabilities: first?.artifact_capabilities,
      initial_context: { source: original, profile_preference: updatedNote },
    });

    v.getProfile.mockResolvedValue({ agent_note: null });
    v.push({ kind: 'error', reason: 'unknown' });
    await v.settle(
      () => v.chat().conversationStatus()?.action?.id === 'new-session',
    );
    v.chat().statusActionTriggered.emit('new-session');
    await v.settle(() => v.stream.mock.calls.length === 3);
    expect(v.getProfile.mock.calls).toEqual([[1], [1], [1]]);
    expect(v.create.mock.calls[2][0]?.initial_context).toEqual({
      source: original,
    });
    expect(v.updateProfile).not.toHaveBeenCalled();
    expect(v.source).toEqual(original);
  });

  it('offers retry on a failed profile read without creating a session', async () => {
    const v = mountConversation();
    v.getProfile.mockRejectedValueOnce(new Error('Profile unavailable'));

    await v.settle(() =>
      v.host.textContent.includes(
        'Die Unterhaltung konnte nicht gestartet werden.',
      ),
    );
    expect(v.getProfile).toHaveBeenCalledExactlyOnceWith(1);
    expect(v.create).not.toHaveBeenCalled();
    expect(v.chat().conversationStatus()?.action).toEqual({
      id: 'new-session',
      label: 'Erneut versuchen',
    });

    v.getProfile.mockResolvedValue({ agent_note: 'Aktuelle Notiz' });
    v.chat().statusActionTriggered.emit('new-session');
    await v.settle(() => v.stream.mock.calls.length === 1);
    expect(v.getProfile.mock.calls).toEqual([[1], [1]]);
    expect(v.create.mock.calls[0][0]?.initial_context).toEqual({
      source: v.source,
      profile_preference: 'Aktuelle Notiz',
    });
  });

  it('reports the existing chat-start error when the full context is rejected', async () => {
    const source = conversationRecipe();
    const ingredient = source.ingredients[0];
    const step = source.steps[0];
    source.ingredients = Array.from({ length: 99 }, (_, offset) => ({
      ...ingredient,
      id: offset + 1,
      index: offset + 1,
      foodstuff: {
        ...ingredient.foodstuff,
        id: offset + 1,
        details: 'D'.repeat(250),
        brand: 'M'.repeat(100),
      },
    }));
    while (JSON.stringify({ source }).length < 63_000) {
      const index = source.steps.length + 1;
      source.steps.push({
        ...step,
        id: index,
        index,
        description: 'S'.repeat(200),
      });
    }
    const original = structuredClone(source);
    const note = 'V'.repeat(2_000);
    expect(JSON.stringify({ source }).length).toBeLessThan(64_000);
    expect(
      JSON.stringify({ source, profile_preference: note }).length,
    ).toBeGreaterThan(64_000);
    const v = mountConversation(source);
    v.getProfile.mockResolvedValue({ agent_note: note });
    v.create.mockRejectedValue(new SessionHttpError(400, 'invalid_input'));

    await v.settle(() =>
      v.host.textContent.includes(
        'Die Unterhaltung konnte nicht gestartet werden.',
      ),
    );
    expect(v.create.mock.calls[0][0]?.initial_context).toEqual({
      source: original,
      profile_preference: note,
    });
    expect(v.chat().conversationStatus()?.action).toEqual({
      id: 'new-session',
      label: 'Erneut versuchen',
    });
    v.chat().statusActionTriggered.emit('new-session');
    await v.settle(() => v.create.mock.calls.length === 2);
    expect(v.create.mock.calls[1][0]?.initial_context).toEqual(
      v.create.mock.calls[0][0]?.initial_context,
    );
    expect(v.stream).not.toHaveBeenCalled();
    expect(v.updateProfile).not.toHaveBeenCalled();
    expect(v.save).not.toHaveBeenCalled();
    expect(v.notify).not.toHaveBeenCalled();
    expect(source).toEqual(original);
  });
});
