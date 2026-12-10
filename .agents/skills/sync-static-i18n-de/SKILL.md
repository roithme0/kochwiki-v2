---
name: sync-static-i18n-de
description: Sync Angular static German XLIFF 1.2 catalogs that store translations in source elements. Excludes dynamic ngx-translate catalogs.
---

# Sync Static i18n DE

## Confirm the catalog format

Use these helpers for flat Angular XLIFF 1.2 catalogs whose single body contains only `trans-unit` elements and whitespace. The German catalog stores translated text in `<source>`. English supplies unit IDs, order, and metadata.

Run from the target Angular app root with Node.js, installed app dependencies, and the app's `extract-i18n` npm script. The default inputs are `src/locales/static-content/messages.xlf` and `src/locales/static-content/messages.de.xlf`. Both helpers support `--en <path>` and `--de <path>` for alternate paths. Resolve the scripts relative to this skill.

## Workflow

1. Keep the pre-extraction English and German catalogs available for comparison. Run `npm run extract-i18n` and inspect the English diff, including source changes that retain an existing ID.
2. Preview with `node "<skill-directory>/scripts/sync-static-i18n-de.mjs"`. Check proposed removals, duplicate choices, and reuse candidates. Read any nonzero exit's report to distinguish input errors from pending translation or duplicate review. Resolve input errors before rerunning with `--write`.
3. Translate new or changed English text and confirm the duplicate selections. Treat reuse candidates as suggestions based on source location. Reuse earlier German when meaning, placeholders, and tone still fit. Use natural German and preserve product names, code tokens, tags, entities, placeholders, ICU selectors and branches, and significant whitespace.
4. Run `node "<skill-directory>/scripts/check-static-i18n-de.mjs"`. Resolve failures and review identical-text warnings for intentional matches. Check changed translations and XML/ICU syntax directly because the helper checks selected structures and patterns.
5. Report translations and reuse, validation results, and any units that need human review.
