/** Conversions from data to words. */

import {t} from './i18n.js';

export const capitalise = text => text.charAt(0).toUpperCase() + text.slice(1).toLowerCase();

/** 75 becomes '1:15'. */
export const clock = seconds => `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`;

export function timeLeft(seconds) {
  if (seconds < 60) return t('progress.seconds', {count: Math.max(10, Math.ceil(seconds / 10) * 10)});
  return t('progress.minutes', {count: Math.ceil(seconds / 60)});
}

/** Finds a quote in page text, allowing for line breaks and curly apostrophes. */
export function findQuote(text, quote) {
  const word = part => part.replace(/[.*+?^${}()|[\]\\]/g, '\\$&').replace(/['\u2018\u2019]/g, "['\u2018\u2019]");
  return text.match(new RegExp(quote.trim().split(/\s+/).map(word).join('\\s+'), 'i'));
}

/** 'high caution' becomes 'high_caution', as in the translation keys. */
export const codeOf = words => words.replaceAll(' ', '_');
