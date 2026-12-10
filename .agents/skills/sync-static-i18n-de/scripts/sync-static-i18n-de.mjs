#!/usr/bin/env node

import fs from 'node:fs';
import {
  averageLine,
  findDuplicateIds,
  findUnitsWithUnexpectedSourceCount,
  groupUnitsById,
  parseArgs,
  readXlf,
  rebuildXlf,
  replaceSource,
  summarizeContext,
} from './xlf-utils.mjs';

function printHelp() {
  console.log('Usage: node sync-static-i18n-de.mjs [--en <path>] [--de <path>] [--write]');
}

function summarizeSourceCountIssue(unit) {
  return `${unit.id} (${unit.sourceMatchCount} <source> nodes) | ${summarizeContext(unit)}`;
}

function rankByContext(englishUnit, candidates) {
  const englishSourceFiles = new Set(englishUnit.sourceFiles);
  const englishAverageLine = averageLine(englishUnit);
  return candidates
    .map((unit) => {
      const sharedFiles = unit.sourceFiles.filter((file) => englishSourceFiles.has(file)).length;
      const candidateAverageLine = averageLine(unit);
      const lineDistance =
        englishAverageLine === null || candidateAverageLine === null
          ? 99
          : Math.min(Math.abs(englishAverageLine - candidateAverageLine), 99);

      return { unit, score: sharedFiles * 100 - lineDistance };
    })
    .sort((left, right) => right.score - left.score);
}

function main() {
  const options = parseArgs(process.argv.slice(2));

  if (options.help) {
    printHelp();
    return;
  }

  if (options.write) {
    const englishFile = fs.statSync(options.en, { bigint: true });
    const germanFile = fs.statSync(options.de, { bigint: true });
    if (englishFile.dev === germanFile.dev && englishFile.ino === germanFile.ino) {
      throw new Error('English and German paths refer to the same file');
    }
  }

  const english = readXlf(options.en);
  const german = readXlf(options.de);
  const inputIssues = [
    ...findUnitsWithUnexpectedSourceCount(english.units).map((unit) => `English: ${summarizeSourceCountIssue(unit)}`),
    ...findUnitsWithUnexpectedSourceCount(german.units).map((unit) => `German: ${summarizeSourceCountIssue(unit)}`),
    ...findDuplicateIds(english.units).map(({ id }) => `English: duplicate ID ${id}`),
  ];

  if (inputIssues.length > 0) {
    console.log('Fix these catalog issues before syncing:');
    for (const issue of inputIssues) {
      console.log(`- ${issue}`);
    }
    process.exitCode = 1;
    return;
  }

  const germanById = groupUnitsById(german.units);
  const englishIdSet = new Set(english.units.map((unit) => unit.id));
  const staleGermanUnits = german.units.filter((unit) => !englishIdSet.has(unit.id));
  const duplicateGermanIds = [...germanById.entries()]
    .filter(([, groupedUnits]) => groupedUnits.length > 1)
    .map(([id, groupedUnits]) => ({ id, units: groupedUnits }));
  const duplicateReview = [];
  const translationQueue = [];

  const rebuiltBlocks = english.units.map((englishUnit) => {
    const germanMatches = germanById.get(englishUnit.id) ?? [];

    if (germanMatches.length === 1) {
      return replaceSource(englishUnit.block, germanMatches[0].sourceInner);
    }

    if (germanMatches.length > 1) {
      const [{ unit: chosenCandidate }] = rankByContext(englishUnit, germanMatches);

      duplicateReview.push({
        id: englishUnit.id,
        context: summarizeContext(englishUnit),
        chosenContext: summarizeContext(chosenCandidate),
        choiceCount: germanMatches.length,
      });

      return replaceSource(englishUnit.block, chosenCandidate.sourceInner);
    }

    translationQueue.push({
      id: englishUnit.id,
      englishSource: englishUnit.sourceInner,
      context: summarizeContext(englishUnit),
      reuseCandidates: rankByContext(englishUnit, staleGermanUnits)
        .filter(({ score }) => score > 0)
        .slice(0, 3)
        .map(({ unit }) => unit),
    });

    return englishUnit.block;
  });

  if (options.write) {
    const nextGermanContent = rebuildXlf(english, rebuiltBlocks);
    fs.writeFileSync(options.de, nextGermanContent, 'utf8');
  }

  console.log(`English units: ${english.units.length}`);
  console.log(`German units before sync: ${german.units.length}`);
  console.log(`Stale German units: ${staleGermanUnits.length}`);
  console.log(`Duplicate German IDs detected: ${duplicateGermanIds.length}`);
  console.log(`Units needing translation after sync: ${translationQueue.length}`);

  if (staleGermanUnits.length > 0 && !options.write) {
    console.log('\nStale German IDs to remove:');
    for (const unit of staleGermanUnits) {
      console.log(`- ${unit.id}`);
    }
  }

  if (duplicateReview.length > 0) {
    console.log('\nDuplicate IDs requiring review:');

    for (const item of duplicateReview) {
      console.log(
        `- ${item.id} | English context: ${item.context} | Chosen German context: ${item.chosenContext} | Matches: ${item.choiceCount}`,
      );
    }
  }

  if (translationQueue.length > 0) {
    console.log('\nUnits needing translation or reuse review:');

    for (const item of translationQueue) {
      console.log(`- ${item.id}`);
      console.log(`  Context: ${item.context}`);
      console.log(`  English: ${item.englishSource}`);

      if (item.reuseCandidates.length === 0) {
        console.log('  Reuse candidates: none');
        continue;
      }

      console.log('  Reuse candidates:');

      for (const candidate of item.reuseCandidates) {
        console.log(`    - ${candidate.id} | ${summarizeContext(candidate)} | ${candidate.sourceInner}`);
      }
    }
  }

  if (!options.write) {
    console.log('\nDry run only. Re-run with --write to update the German XLF.');
  }

  if (duplicateReview.length > 0 || translationQueue.length > 0) {
    console.log('\nReview required before the German catalog can be considered synced.');
    process.exitCode = 1;
  }
}

main();
