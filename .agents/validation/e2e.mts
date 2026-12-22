import { mkdir, mkdtemp, access, readFile, writeFile } from 'node:fs/promises';
import { dirname, join, resolve } from 'node:path';
import { setTimeout } from 'node:timers/promises';
import { fileURLToPath } from 'node:url';
import { git, runCheck } from './shared.mts';

const compose = [
  'compose',
  '--project-name',
  'kochwiki-e2e',
  '-f',
  'deployments/tests/docker-compose-e2e.yml',
];
const baseURL = 'http://localhost:9002';
const issuerURL =
  'http://localhost:8026/realms/services/.well-known/openid-configuration';

export async function identityProviderRepository(
  root: string,
  configuredRepository: string = process.env['IDENTITY_PROVIDER_REPOSITORY'] ??
    '../identity-provider',
): Promise<string> {
  const repository = resolve(root, configuredRepository);
  const revision = (
    await readFile(join(root, 'deployments/tests/identity-provider.ref'), 'utf8')
  ).trim();
  if (!/^[a-f0-9]{40}$/.test(revision))
    throw new Error('Invalid identity-provider revision pin.');
  try {
    if (git(repository, ['rev-parse', 'HEAD'])[0]?.trim() !== revision)
      throw new Error(`Expected revision ${revision}.`);
    if (
      git(repository, [
        'status',
        '--porcelain',
        '-z',
        '--',
        'config/',
        'scripts/apply-config.sh',
      ]).length
    )
      throw new Error(
        'Provider configuration or apply script has local changes.',
      );
    await access(join(repository, 'config/services-realm.json'));
    await access(join(repository, 'scripts/apply-config.sh'));
  } catch (error: unknown) {
    throw new Error(
      `Incomplete E2E validation: identity-provider checkout at ${repository} must contain clean configuration at ${revision}. Set IDENTITY_PROVIDER_REPOSITORY to a matching checkout.`,
      { cause: error },
    );
  }
  return repository;
}

export async function waitForServices(
  urls: string[],
  timeout = 120_000,
): Promise<void> {
  const deadline = Date.now() + timeout;
  let failure: string;
  do {
    try {
      for (const url of urls) {
        const response = await fetch(url, {
          signal: AbortSignal.timeout(3_000),
        });
        await response.body?.cancel();
        if (!response.ok) throw new Error(`${url}: HTTP ${response.status}`);
      }
      return;
    } catch (error: unknown) {
      failure = error instanceof Error ? error.message : String(error);
    }
    await setTimeout(500);
  } while (Date.now() < deadline);
  throw new Error(`E2E services did not become ready: ${failure}`);
}

export async function testE2E(
  root: string,
  artifactsRoot: string,
  run: typeof runCheck = runCheck,
  prebuiltImages = false,
  nativeArgs: readonly string[] = [],
): Promise<void> {
  await mkdir(artifactsRoot, { recursive: true });
  const cache = await mkdtemp(join(artifactsRoot, 'run-'));
  process.stdout.write(`E2E artifacts: ${cache}\n`);
  const frontend = join(root, 'frontend');
  const cli = join(frontend, 'node_modules/@playwright/test/cli.js');
  const prerequisites = [
    [cli, 'installed Playwright dependency (run npm ci in frontend)'],
  ];
  if (!prebuiltImages) {
    prerequisites.unshift([
      join(frontend, '.npm-token'),
      'private package token in frontend/.npm-token',
    ]);
  }
  for (const [path, description] of prerequisites) {
    await access(path).catch(() => {
      throw new Error(`Incomplete E2E validation: missing ${description}.`);
    });
  }
  const repository = await identityProviderRepository(root);
  const composeCommand = prebuiltImages
    ? [...compose, '-f', 'deployments/tests/docker-compose-e2e.override.yml']
    : compose;
  const composeEnv = {
    ...process.env,
    IDENTITY_PROVIDER_REPOSITORY: repository,
  };
  const runCompose = (
    label: string,
    args: string[],
    log: string,
    timeout: number,
  ) =>
    run(
      root,
      label,
      [...composeCommand, ...args],
      join(cache, log),
      timeout,
      'docker',
      undefined,
      composeEnv,
    );
  try {
    await run(
      root,
      'Docker availability',
      ['info', '--format', '{{.ServerVersion}}'],
      join(cache, 'docker-info.log'),
      30_000,
      'docker',
    );
    if (prebuiltImages) {
      await runCompose(
        'Infrastructure image pull',
        [
          'pull',
          'db',
          'identity-provider',
          'file-storage',
          'file-storage-init',
          'gateway',
        ],
        'infrastructure-pull.log',
        180_000,
      );
    }
    await runCompose(
      'Docker build and startup',
      [
        'up',
        '-d',
        ...(prebuiltImages ? ['--no-build', '--pull', 'never'] : ['--build']),
        '--wait',
        '--wait-timeout',
        '180',
        '--force-recreate',
      ],
      'docker.log',
      900_000,
    );
    await waitForServices([
      'http://localhost:8026/realms/master/.well-known/openid-configuration',
    ]);
    await runCompose(
      'Shared identity configuration and test account',
      ['exec', '-T', 'identity-provider', 'bash', '/opt/e2e/prepare.sh'],
      'identity-provider.log',
      180_000,
    );
    // Nginx must resolve upstream addresses again after container replacement.
    await runCompose(
      'Gateway restart',
      ['restart', 'gateway'],
      'gateway.log',
      60_000,
    );
    await waitForServices([baseURL, `${baseURL}/api/meta/version`, issuerURL]);
    await run(
      frontend,
      'Playwright (install Chromium with npx playwright install chromium if missing)',
      [cli, 'test', '--output', join(cache, 'test-results'), ...nativeArgs],
      join(cache, 'playwright.log'),
      180_000,
      process.execPath,
      undefined,
      {
        ...process.env,
        PLAYWRIGHT_BASE_URL: baseURL,
        PLAYWRIGHT_HTML_OUTPUT_DIR: join(cache, 'html-report'),
        PLAYWRIGHT_HTML_OPEN: 'never',
      },
    );
  } catch (error: unknown) {
    const diagnostics = {
      services: ['ps', '--all'],
      'services-logs': ['logs', '--no-color', '--tail', '2000'],
    };
    for (const [name, args] of Object.entries(diagnostics)) {
      try {
        await runCompose(
          'E2E failure diagnostics',
          args,
          `${name}.log`,
          30_000,
        );
      } catch (diagnosticError: unknown) {
        await writeFile(
          join(cache, `${name}-error.log`),
          String(diagnosticError),
        ).catch(() => {});
      }
    }
    throw error;
  }
}

if (
  process.argv[1] &&
  resolve(process.argv[1]) === fileURLToPath(import.meta.url)
) {
  const args = process.argv.slice(2);
  if (args.length > 1 || (args.length === 1 && args[0] !== '--prebuilt-images'))
    throw new Error(
      'Usage: node .agents/validation/e2e.mts [--prebuilt-images]',
    );
  const root = resolve(dirname(fileURLToPath(import.meta.url)), '../..');
  await testE2E(
    root,
    join(root, '.codex-validation/e2e/manual'),
    runCheck,
    args[0] === '--prebuilt-images',
  );
  process.stdout.write('Isolated Docker preparation and Playwright passed.\n');
}
