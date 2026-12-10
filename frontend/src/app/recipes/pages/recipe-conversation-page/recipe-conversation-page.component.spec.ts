import { signal } from '@angular/core';
import { MacroChartComponent } from '../../../core/components/macro-chart/macro-chart.component';
import { TestBed } from '@angular/core/testing';
import {
  ActivatedRoute,
  convertToParamMap,
  provideRouter,
} from '@angular/router';
import { MatSnackBar } from '@angular/material/snack-bar';
import {
  HttpSessionTransport,
  type SessionEvent,
} from '@roithme0/chat-ui/conversation';
import { of } from 'rxjs';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ActiveUserService } from '../../../core/services/active-user.service';
import { PageHeaderService } from '../../../core/services/page-header.service';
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
        provide: SnackBarService,
        useValue: { open: vi.fn().mockReturnValue({ dismiss: vi.fn() }) },
      },
      { provide: MatSnackBar, useValue: { open: vi.fn() } },
    ],
  });
  TestBed.overrideComponent(MacroChartComponent, { set: { template: '' } });
}

async function setup(proposalData = conversationProposal()) {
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
  const source = conversationRecipe();
  const save = vi.fn().mockResolvedValue(source);
  const get = vi.fn().mockResolvedValue(source);
  const notify = vi.fn();
  configureTestModule(source, {
    getRecipeVersion: get,
    saveRecipeProposal: save,
    notifyRecipesChanged: notify,
  });
  const fixture = TestBed.createComponent(RecipeConversationPageComponent);
  const host = fixture.nativeElement as HTMLElement;

  async function settle(condition: () => boolean): Promise<void> {
    await vi.waitFor(() => {
      fixture.detectChanges();
      expect(condition()).toBe(true);
    });
  }

  await settle(() => stream.mock.calls.length === 1);
  push(event(proposalData));
  await settle(() => cards(host).length === 2);
  return {
    fixture,
    host,
    proposalData,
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
  };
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
