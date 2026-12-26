/** Translations. Every text on the page comes from locale/*.json. */

export const LANGUAGES = {en: 'English', es: 'Español', fr: 'Français', 'de-AT': 'Deutsch (Österreich)'};

let catalog = {};
let current = 'en';

export const language = () => current;

/** The saved language, else the first one that the browser asks for and we have, else English. */
export function pickLanguage(saved, wanted) {
  if (saved in LANGUAGES) return saved;
  const base = code => code.split('-')[0].toLowerCase();
  for (const code of wanted) {
    const match = Object.keys(LANGUAGES).find(known => base(known) === base(code));
    if (match) return match;
  }
  return 'en';
}

export function setCatalog(code, texts) {
  current = code;
  catalog = texts;
}

export async function loadLanguage(code) {
  const reply = await fetch(new URL(`../locale/${code}.json`, import.meta.url));
  if (!reply.ok) throw Error(`The language ${code} could not be loaded`);
  setCatalog(code, await reply.json());
  document.documentElement.lang = code;
}

/** t('cases.findings', {count: 2}). A text with one and other forms is chosen by count. */
export function t(key, params = {}) {
  let text = catalog[key] ?? key;
  if (typeof text === 'object') text = text[new Intl.PluralRules(current).select(params.count)] ?? text.other;
  return text.replace(/\{(\w+)\}/g, (_, name) => params[name]);
}

export const percent = value => new Intl.NumberFormat(current, {style: 'percent'}).format(value / 100);

/** The translation of a server error, or its English message when the code is new to the page. */
export function errorText({code, params, message}) {
  const key = `error.${code}`;
  return key in catalog ? t(key, params) : message;
}
