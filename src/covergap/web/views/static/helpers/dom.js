/** Small DOM helpers. Text always goes in as text, never as HTML. */

import {t} from './i18n.js';

export const byId = id => document.getElementById(id);

const present = children => children.flat().filter(child => child !== null && child !== undefined);

/** el('p', {className: 'soft'}, 'Hello'). Names with a dash, such as aria-label, become attributes. */
export function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(props)) {
    if (name.includes('-') || name === 'role') node.setAttribute(name, value);
    else node[name] = value;
  }
  node.append(...present(children));
  return node;
}

/** Replaces what is inside an element of the page. */
export const fill = (id, ...children) => byId(id).replaceChildren(...present(children));

export const link = (text, href) => el('a', {href, target: '_blank', rel: 'noopener'}, text);

export const labelled = (label, text) => el('p', {}, el('strong', {}, label, t('app.colon')), text);
