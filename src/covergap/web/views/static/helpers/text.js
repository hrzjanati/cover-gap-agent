/** Conversions from data to words. */

import {t} from './i18n.js';

export const capitalise = text => text.charAt(0).toUpperCase() + text.slice(1).toLowerCase();

/** 75 becomes '1:15'. */
export const clock = seconds => `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;

export function timeLeft(seconds) {
  if (seconds < 60) return t('progress.seconds', {count: Math.max(10, Math.ceil(seconds / 10) * 10)});
  return t('progress.minutes', {count: Math.ceil(seconds / 60)});
}

/** Finds a quote in page text. Allows what the server allows: line breaks, hyphens and quote marks. */
export function findQuote(text, quote) {
  const letter = char => {
    if (/['\u2018\u2019]/.test(char)) return "['\u2018\u2019]";
    if (/["\u201c\u201d]/.test(char)) return '["\u201c\u201d]';
    if (/[-\u2010-\u2014]/.test(char)) return '[-\u2010-\u2014]?\\s*';
    return char.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  };
  const word = part => [...part].map(letter).join('(?:[-\u00ad\u2010]\\s*\\n\\s*)?');
  return text.match(new RegExp(quote.trim().split(/\s+/).map(word).join('\\s+'), 'i'));
}

/** 'high caution' becomes 'high_caution', as in the translation keys. */
export const codeOf = words => words.replaceAll(' ', '_');
