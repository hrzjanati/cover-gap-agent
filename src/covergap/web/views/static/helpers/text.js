/** Conversions from data to words. */

import {t} from './i18n.js';

export const capitalise = text => text.charAt(0).toUpperCase() + text.slice(1).toLowerCase();

/** 75 becomes '1:15'. */
export const clock = seconds => `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;

export function timeLeft(seconds) {
  if (seconds < 60) return t('progress.seconds', {count: Math.max(10, Math.ceil(seconds / 10) * 10)});
  return t('progress.minutes', {count: Math.ceil(seconds / 60)});
}

const LETTER = /\p{L}/u;
const DIGIT = /\d/;
const LINE_END = '(?:[^\\S\\n]*\\n\\s*)?';

/** One character of a quote as a pattern. */
function pattern(char) {
  if (/['\u2018\u2019]/.test(char)) return "['\u2018\u2019]";
  if (/["\u201c\u201d]/.test(char)) return '["\u201c\u201d]';
  if (/[-\u2010\u2013]/.test(char)) return `[-\u2010\u2013]${LINE_END}`;
  return char.replace(/[.*+?^${}()|[\]\\/]/g, '\\$&');
}

/** A word. Between two letters the page may have a hyphen, with or without a line break. */
const word = chars => [...chars].map((char, i, all) =>
  (i && LETTER.test(char) && LETTER.test(all[i - 1]) ? '(?:[-\u00ad\u2010\u2013]\\s*)?' : '') + pattern(char)).join('');

/** Finds a quote in page text, with the rules of the server: see contains() and normalise() in text.py. */
export function findQuote(text, quote) {
  const plain = quote.replaceAll('\u00ad', '').replace(/(?<=\p{L})[-\u2010\u2013]\s*(?=\p{L})/gu, '')
    .replaceAll('\u2014', ' - ').trim();
  const words = plain.split(/(\s+[-\u2010\u2013]\s+|\s+)/).map((part, i) => {
    if (i % 2 === 0) return word(part);
    return part.trim() ? '(?:\\s*\u2014\\s*|\\s+[-\u2010\u2013]\\s+)' : '\\s+';
  });
  const [first, last] = [plain[0], plain.at(-1)];
  let before = '';
  let after = '';
  if (DIGIT.test(first)) before = '(?<![\\p{L}\\p{N}_.,/]|\\d-)';
  else if (LETTER.test(first)) before = '(?<!\\p{L})';
  if (DIGIT.test(last)) after = '(?![\\p{L}\\p{N}_]|[.,/-]\\d|\\s?%)';
  else if (LETTER.test(last)) after = '(?!\\p{L})';
  else if (/\d[.,-]$/.test(plain)) after = '(?!\\d)';
  return text.match(new RegExp(before + words.join('') + after, 'iu'));
}

/** 'high caution' becomes 'high_caution', as in the translation keys. */
export const codeOf = words => words.replaceAll(' ', '_');
