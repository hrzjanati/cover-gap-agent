// Run by test_helpers.py. The helpers are copied next to this file as ./helpers.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {test} from 'node:test';

import {fileProblem, fileSize} from './helpers/files.js';
import {errorText, percent, pickLanguage, setCatalog, t} from './helpers/i18n.js';
import {areaOf} from './helpers/risk.js';
import {clock, findQuote, timeLeft} from './helpers/text.js';

const use = code => setCatalog(code, JSON.parse(readFileSync(new URL(`./locale/${code}.json`, import.meta.url))));

test('picks the saved language, then the browser, then English', () => {
  assert.equal(pickLanguage('fr', ['es']), 'fr');
  assert.equal(pickLanguage(null, ['de-DE', 'en']), 'de-AT');
  assert.equal(pickLanguage('xx', ['fa', 'es-MX']), 'es');
  assert.equal(pickLanguage(null, ['fa']), 'en');
});

test('chooses the right plural form', () => {
  use('en');
  assert.equal(t('cases.findings', {count: 1}), '1 finding');
  assert.equal(t('cases.findings', {count: 0}), '0 findings');
  use('fr');
  assert.equal(t('cases.findings', {count: 0}), '0 constat');
  assert.equal(t('cases.findings', {count: 1000000}), '1000000 constats');
});

test('formats numbers for the language', () => {
  use('fr');
  assert.match(percent(78), /^78\s%$/u);
  assert.match(fileSize(1.5 * 1024 * 1024), /^1,5\sMo$/u);
  use('en');
  assert.equal(percent(78), '78%');
  assert.equal(fileSize(10), '1 kB');
});

test('falls back to the message of an error it does not know', () => {
  use('en');
  assert.equal(errorText({code: 'not_a_pdf', params: {name: 'a.txt'}}), 'a.txt is not a PDF.');
  assert.equal(errorText({code: 'new_one', message: 'Plain message'}), 'Plain message');
  assert.equal(errorText(Error('Plain message')), 'Plain message');
});

test('shows time in words', () => {
  use('en');
  assert.equal(clock(75), '1:15');
  assert.equal(timeLeft(3), 'About 10 seconds left');
  assert.equal(timeLeft(60), 'About 1 minute left');
  assert.equal(timeLeft(61), 'About 2 minutes left');
});

test('finds a quote across line breaks, and treats it as text', () => {
  assert.equal(findQuote('The worker\u2019s\nroute (A) is', "worker's route (a)")[0], 'worker\u2019s\nroute (A)');
  assert.equal(findQuote('at high-\nrisk \u201csites\u201d', 'high-risk "sites"')[0], 'high-\nrisk \u201csites\u201d');
  assert.equal(findQuote('is un-\nmarked', 'unmarked')[0], 'un-\nmarked');
  assert.equal(findQuote('abc', 'a.c'), null);
});

test('marks whole words and whole numbers only, like the server', () => {
  const at = (text, quote) => findQuote(text, quote)?.index ?? null;
  assert.equal(at('In 2024, 15 injuries. In 2025, 5 injuries.', '5 injuries'), 31);
  assert.equal(at('uninsured against flood, insured against flood', 'insured against flood'), 25);
  assert.equal(at('a rate of 0.45', 'a rate of 0.'), null);
  assert.equal(at('it fell to 5%', 'it fell to 5'), null);
  assert.equal(at('our operations1 grew', 'our operations'), 0);
});

test('accepts the dashes and hyphens that the server accepts', () => {
  for (const [text, quote] of [['a\u2014b', 'a - b'], ['a \u2013 b', 'a\u2014b'], ['high-risk', 'highrisk'],
    ['highrisk', 'high-risk'], ['un\u00admarked', 'unmarked'], ['5-\n10 staff', '5-10 staff']]) {
    assert.equal(findQuote(text, quote)?.[0], text, quote);
  }
});

test('stays fast on pages with long gaps', () => {
  const started = performance.now();
  findQuote(`a${' '.repeat(5000)}b - c${' '.repeat(5000)}`.repeat(3), 'a - b - c - d');
  assert.ok(performance.now() - started < 1000);
});

test('refuses files that the server would refuse', () => {
  use('en');
  const pdf = (name, size = 1) => ({name, size});
  assert.equal(fileProblem(pdf('A.PDF'), []), null);
  assert.match(fileProblem(pdf('a.txt'), []), /not a PDF/);
  assert.match(fileProblem(pdf('a.pdf', 26 * 1024 * 1024), []), /larger than 25 MB/);
  assert.match(fileProblem(pdf('a.pdf'), [pdf('a.pdf')]), /already/);
  assert.match(fileProblem(pdf('g.pdf'), [...'abcdef'].map(n => pdf(n))), /up to 6/);
});

test('sorts findings into areas', () => {
  assert.equal(areaOf({module: 'workforce', cover: 'marine_cargo'}), 'people');
  assert.equal(areaOf({module: 'operations', cover: 'marine_cargo'}), 'goods');
  assert.equal(areaOf({module: 'operations', cover: 'cyber'}), 'operations');
});
