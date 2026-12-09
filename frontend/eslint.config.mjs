import eslint from '@eslint/js';
import stylistic from '@stylistic/eslint-plugin';
import { defineConfig, globalIgnores } from 'eslint/config';
import angular from 'angular-eslint';
import globals from 'globals';
import tseslint from 'typescript-eslint';
import { dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import kochwiki from './eslint-rules/index.mts';

export default defineConfig(
  globalIgnores([
    '**/node_modules/**',
    '**/.angular/**',
    '**/.codex-validation/**',
    'dist/**',
    'out-tsc/**',
    'coverage/**',
    'e2e/test-results/**',
    'test-results/**',
    'playwright-report/**',
    'src/app/core/api/generated/**',
    'src/version.ts',
  ]),
  { plugins: { kochwiki, '@stylistic': stylistic } },
  {
    files: ['**/*.{js,cjs,mjs}'],
    extends: [eslint.configs.recommended],
    languageOptions: { globals: globals.node },
  },
  {
    files: ['**/*.{ts,mts,cts}'],
    extends: [
      eslint.configs.recommended,
      tseslint.configs.recommendedTypeChecked,
      angular.configs.tsRecommended,
    ],
    languageOptions: {
      parserOptions: {
        project: './tsconfig.eslint.json',
        tsconfigRootDir: dirname(fileURLToPath(import.meta.url)),
      },
    },
    processor: angular.processInlineTemplates,
    rules: {
      '@stylistic/padding-line-between-statements': [
        'error',
        { blankLine: 'always', prev: 'function', next: '*' },
        { blankLine: 'always', prev: '*', next: 'function' },
        {
          blankLine: 'always',
          prev: {
            selector:
              "ExportNamedDeclaration[declaration.type='FunctionDeclaration'], ExportDefaultDeclaration[declaration.type='FunctionDeclaration']",
          },
          next: '*',
        },
        {
          blankLine: 'always',
          prev: '*',
          next: {
            selector:
              "ExportNamedDeclaration[declaration.type='FunctionDeclaration'], ExportDefaultDeclaration[declaration.type='FunctionDeclaration']",
          },
        },
        {
          blankLine: 'always',
          prev: {
            selector:
              "ExpressionStatement[expression.callee.name='it'], ExpressionStatement[expression.callee.callee.object.name='it']",
          },
          next: {
            selector:
              "ExpressionStatement[expression.callee.name='it'], ExpressionStatement[expression.callee.callee.object.name='it']",
          },
        },
      ],
      'kochwiki/angular-field-groups': 'error',
      '@typescript-eslint/member-ordering': [
        'error',
        {
          default: [
            'field',
            'constructor',
            ['accessor', 'get', 'set', 'method'],
          ],
          interfaces: 'never',
          typeLiterals: 'never',
        },
      ],
    },
  },
  {
    files: ['**/*.html'],
    extends: [
      angular.configs.templateRecommended,
      angular.configs.templateAccessibility,
    ],
    rules: {
      '@angular-eslint/template/attributes-order': 'error',
    },
  },
);
