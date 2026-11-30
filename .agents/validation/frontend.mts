import { createRequire } from "node:module";
import { readFile } from "node:fs/promises";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import {
  fingerprint as contentFingerprint,
  git,
  runCheck,
  type ValidationProfile,
  type ValidationPolicy,
  changedFiles,
  sourcePath,
  writeFormatting,
  type FormatResult,
  type PendingFormatting,
  type ValidationChecks,
  defaultChecks,
} from "./shared.mts";

const policy: ValidationPolicy = {
  label: "Frontend",
  formatter: "Prettier",
  success: "Selected frontend checks passed.",
  retry:
    "frontend validation: npm run lint, npm run test:tooling, npm run test -- --watch=false, and npm run test:browser from frontend",
};

export function fingerprint(root: string): Promise<string> {
  return contentFingerprint(
    root,
    ["frontend/", ".editorconfig", ".codex/", ".agents/validation/"],
    ["frontend/node_modules/.package-lock.json"],
  );
}

export function frontendProfile(
  root: string,
  checks: Readonly<ValidationChecks> = defaultChecks,
): ValidationProfile {
  return {
    scope: "frontend",
    policy,
    dependencies: (cache) => ({
      fingerprint: () => fingerprint(root),
      hasChanges: () =>
        git(root, [
          "status",
          "--porcelain",
          "-z",
          "--",
          "frontend/",
          ".codex/",
          ".agents/validation/",
        ]).length > 0,
      format: () => formatFrontend(root),
      lint: () => lintFrontend(root, cache),
      test: async () => {
        const { parseTestArguments, runTests } = await import("./test.mts");
        const args: string[] = [];
        if (checks.toolingTests)
          args.push("--group", "tooling-frontend", "--group", "tooling-e2e");
        if (checks.appTests)
          args.push("--group", "frontend-app", "--group", "frontend-browser");
        if (args.length) await runTests(root, parseTestArguments(args));
      },
    }),
  };
}

async function lintFrontend(root: string, cache: string): Promise<void> {
  const frontend = join(root, "frontend");
  await runCheck(
    frontend,
    "Frontend lint",
    [
      join(frontend, "node_modules/eslint/bin/eslint.js"),
      ".",
      "../.agents/validation",
      "../.codex",
      "--max-warnings=0",
    ],
    join(cache, "lint.log"),
    120_000,
  );
  await runCheck(
    frontend,
    "Frontend stylesheet lint",
    [
      join(frontend, "node_modules/stylelint/bin/stylelint.mjs"),
      "src/**/*.{css,scss}",
      "--max-warnings=0",
    ],
    join(cache, "stylelint.log"),
    120_000,
  );
}

export const frontendRequire = createRequire(
  new URL("../../frontend/package.json", import.meta.url),
);

async function prepareFormatting(
  root: string,
  candidates: string[],
): Promise<{ checked: string[]; pending: PendingFormatting[] }> {
  const frontend = join(root, "frontend");
  const prettier = frontendRequire("prettier") as typeof import("prettier");
  const checked: string[] = [];
  const pending: PendingFormatting[] = [];

  for (const name of candidates) {
    const path = await sourcePath(root, "frontend", name);
    if (!path) continue;
    const info = await prettier.getFileInfo(path, {
      ignorePath: [
        join(frontend, ".gitignore"),
        join(frontend, ".prettierignore"),
      ],
    });
    if (info.ignored || !info.inferredParser) {
      continue;
    }
    const options = await prettier.resolveConfig(path, { editorconfig: true });
    const original = await readFile(path, "utf8");
    const formatted = await prettier.format(original, {
      ...options,
      filepath: path,
    });
    checked.push(name);
    if (original !== formatted) {
      pending.push({ path, name, original, formatted });
    }
  }

  return { checked, pending };
}

export async function formatFrontend(root: string): Promise<FormatResult> {
  const candidates = changedFiles(root, "frontend/");
  if (candidates.length === 0) {
    return { checked: [], formatted: [] };
  }

  const { checked, pending } = await prepareFormatting(root, candidates);
  const formatted = await writeFormatting(pending);
  return { checked, formatted };
}

if (
  process.argv[1] &&
  resolve(process.argv[1]) === fileURLToPath(import.meta.url)
) {
  if (process.argv.length !== 3 || process.argv[2] !== "--format")
    throw new Error("Usage: node .agents/validation/frontend.mts --format");
  const root = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
  const result = await formatFrontend(root);
  process.stdout.write(
    `Checked ${result.checked.length} changed files; formatted ${result.formatted.length}.\n`,
  );
  for (const name of result.formatted) process.stdout.write(`${name}\n`);
}
