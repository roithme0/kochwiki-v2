import { mkdir, mkdtemp, readFile } from "node:fs/promises";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import {
  changedFiles,
  formatSources,
  git,
  runCheck,
  sourcePath,
  type FormatResult,
} from "./shared.mts";

export function backendPython(root: string): string {
  return join(
    root,
    "backend/.venv",
    process.platform === "win32" ? "Scripts/python.exe" : "bin/python",
  );
}

export async function formatBackend(
  root: string,
  cache: string,
  python: string = backendPython(root),
): Promise<FormatResult> {
  await mkdir(cache, { recursive: true });
  const candidates = changedFiles(root, "backend/").filter(
    (name) =>
      /\.pyi?$/.test(name) &&
      !/\/(?:\.venv|\.codex-validation|__pycache__|\.pytest_cache[^/]*|\.pytest_tmp[^/]*)\//.test(
        name,
      ),
  );
  return formatSources(root, "backend", candidates, async (path) => {
    const original = await readFile(path, "utf8");
    const output = await runCheck(
      join(root, "backend"),
      "Backend Black formatting",
      [
        "-X",
        "utf8",
        "-m",
        "black",
        "--config",
        join(root, "backend/pyproject.toml"),
        "--quiet",
        "--stdin-filename",
        path,
        "-",
      ],
      join(cache, "format.log"),
      120_000,
      python,
      original,
    );
    const newline = original.match(/\r?\n/)?.[0] ?? "\n";
    return { original, formatted: output.replace(/\r?\n/g, newline) };
  });
}

export async function runBackendPytest(
  root: string,
  cache: string,
  python: string = backendPython(root),
  run: typeof runCheck = runCheck,
  nativeArgs: readonly string[] = [],
): Promise<void> {
  await mkdir(cache, { recursive: true });
  const artifacts = await mkdtemp(join(cache, "pytest-"));
  await run(
    join(root, "backend"),
    "Backend pytest",
    [
      "-m",
      "pytest",
      `--basetemp=${join(artifacts, "tmp")}`,
      "-o",
      `cache_dir=${join(artifacts, "cache")}`,
      ...nativeArgs,
    ],
    join(cache, "pytest.log"),
    300_000,
    python,
  );
}

async function lintBackendAst(
  root: string,
  cache: string,
  python: string,
): Promise<void> {
  const files = git(root, [
    "ls-files",
    "--cached",
    "--others",
    "--exclude-standard",
    "--deduplicate",
    "-z",
    "--",
    "backend/",
  ])
    .filter((name) => name.endsWith(".py"))
    .sort();
  const sources = await Promise.all(
    files.map((name) => sourcePath(root, "backend", name)),
  );
  await runCheck(
    root,
    "Backend AST lint",
    ["-B", "-X", "utf8", "backend/scripts/lint_ast.py"],
    join(cache, "lint.log"),
    120_000,
    python,
    files.filter((_, index) => sources[index] !== null).join("\0"),
  );
}

export async function lintBackend(
  root: string,
  cache: string,
  python: string = backendPython(root),
): Promise<void> {
  await mkdir(cache, { recursive: true });
  const results = await Promise.allSettled([
    runCheck(
      root,
      "Backend Ruff lint",
      [
        "-m",
        "ruff",
        "check",
        "--no-fix",
        "--no-cache",
        "--output-format",
        "concise",
        "backend",
      ],
      join(cache, "ruff.log"),
      120_000,
      python,
    ),
    lintBackendAst(root, cache, python),
  ]);
  const failures: string[] = [];
  for (const result of results) {
    if (result.status === "rejected") {
      const error: unknown = result.reason;
      failures.push(error instanceof Error ? error.message : String(error));
    }
  }
  if (failures.length) throw new Error(failures.join("\n\n"));
}

if (
  process.argv[1] &&
  resolve(process.argv[1]) === fileURLToPath(import.meta.url)
) {
  const command = process.argv[2];
  if (
    process.argv.length !== 3 ||
    (command !== "--format" && command !== "--lint")
  )
    throw new Error(
      "Usage: node .agents/validation/backend.mts --format|--lint",
    );
  const root = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
  const cache = join(root, ".codex-validation/backend/manual");
  if (command === "--lint") {
    try {
      await lintBackend(root, cache);
      process.stdout.write("Backend lint passed.\n");
    } catch (error: unknown) {
      process.stderr.write(
        `${error instanceof Error ? error.message : String(error)}\n`,
      );
      process.exitCode = 1;
    }
  } else {
    const result = await formatBackend(root, cache);
    process.stdout.write(
      `Checked ${result.checked.length} changed Python files; formatted ${result.formatted.length}.\n`,
    );
    for (const name of result.formatted) process.stdout.write(`${name}\n`);
  }
}
