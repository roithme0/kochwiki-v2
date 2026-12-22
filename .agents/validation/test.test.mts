import assert from "node:assert/strict";
import { mkdtemp } from "node:fs/promises";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import {
  assertToolingMembership,
  parseTestArguments,
  runTests,
} from "./test.mts";

void test("default selects every non-E2E group and aliases compose without duplicates", () => {
  const defaults = parseTestArguments([]).groups;
  assert.ok(defaults.includes("backend"));
  assert.ok(defaults.includes("frontend-browser"));
  assert.ok(!defaults.includes("e2e"));
  assert.deepEqual(
    parseTestArguments(["--group", "non-e2e", "--group", "backend"]).groups,
    defaults,
  );
  assert.ok(parseTestArguments(["--group", "all"]).groups.includes("e2e"));
});
void test("invalid and ambiguous selections fail", () => {
  assert.throws(
    () => parseTestArguments(["--group", "missing"]),
    /Unknown test group/,
  );
  assert.throws(
    () => parseTestArguments(["--group", "constructor"]),
    /Unknown test group/,
  );
  assert.throws(
    () => parseTestArguments(["--prebuilt-images"]),
    /requires selecting e2e/,
  );
  assert.throws(
    () => parseTestArguments(["--", "--test-name-pattern=foo"]),
    /exactly one/,
  );
});
void test("registry covers designated tooling test files", async () => {
  await assertToolingMembership(
    resolve(dirname(fileURLToPath(import.meta.url)), "../.."),
  );
});
void test("selected groups dispatch their registered files and propagate failures", async () => {
  const root = await mkdtemp(join(tmpdir(), "test-dispatch-"));
  const commands: { label: string; args: string[] }[] = [];
  const run: typeof import("./shared.mts").runCheck = (_cwd, label, args) => {
    commands.push({ label, args });
    return Promise.resolve("");
  };
  await runTests(
    root,
    parseTestArguments([
      "--group",
      "tooling-frontend",
      "--group",
      "frontend-browser",
    ]),
    run,
  );
  assert.deepEqual(
    commands.map(({ label }) => label),
    ["tooling-frontend", "frontend-browser"],
  );
  assert.deepEqual(commands[0].args, [
    "--test",
    ".agents/validation/frontend.test.mts",
    "frontend/eslint-rules/index.test.mts",
  ]);
  assert.deepEqual(commands[1].args, [
    "scripts/test.mts",
    "--configuration",
    "browser",
    "--watch=false",
  ]);
  const fail: typeof run = () => Promise.reject(new Error("runner failed"));
  await assert.rejects(
    runTests(root, parseTestArguments(["--group", "tooling-frontend"]), fail),
    /runner failed/,
  );
});

void test("backend native arguments reach pytest", async () => {
  const root = await mkdtemp(join(tmpdir(), "test-pytest-args-"));
  const calls: Parameters<typeof import("./shared.mts").runCheck>[] = [];
  const run: typeof import("./shared.mts").runCheck = (...args) => {
    calls.push(args);
    return Promise.resolve("");
  };
  await runTests(
    root,
    parseTestArguments(["--group", "backend", "--", "-k", "example"]),
    run,
  );
  assert.equal(calls[0][1], "Backend pytest");
  assert.deepEqual(calls[0][2].slice(-2), ["-k", "example"]);
});
