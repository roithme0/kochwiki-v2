import { createRequire } from "node:module";
import { readFile } from "node:fs/promises";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { changedFiles, formatSources, type FormatResult } from "./shared.mts";

export const frontendRequire = createRequire(
  new URL("../../frontend/package.json", import.meta.url),
);

export async function formatFrontend(root: string): Promise<FormatResult> {
  const candidates = changedFiles(root, "frontend/");
  if (candidates.length === 0) {
    return { checked: [], formatted: [] };
  }

  const frontend = join(root, "frontend");
  const prettier = frontendRequire("prettier") as typeof import("prettier");
  const ignorePath = [
    join(frontend, ".gitignore"),
    join(frontend, ".prettierignore"),
  ];

  return formatSources(root, "frontend", candidates, async (path) => {
    const info = await prettier.getFileInfo(path, { ignorePath });
    if (info.ignored || !info.inferredParser) {
      return null;
    }
    const options = await prettier.resolveConfig(path, { editorconfig: true });
    const original = await readFile(path, "utf8");
    const formatted = await prettier.format(original, {
      ...options,
      filepath: path,
    });
    return { original, formatted };
  });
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
