import {el} from '../helpers/dom.js';
import {icon} from '../helpers/icons.js';

/** Material 3 button. One 'filled' button per screen: the main action. */
export function button(text, onclick, {variant = 'outlined', leading = null, ...props} = {}) {
  return el('button', {type: 'button', className: `button ${variant}`, onclick, ...props},
    leading ? icon(leading) : null, el('span', {}, text));
}

export const iconButton = (name, label, onclick, props = {}) =>
  el('button', {type: 'button', className: 'icon-button', onclick, 'aria-label': label, title: label, ...props}, icon(name));

/** Filter chip. A selected chip shows a check mark, so colour is not the only signal. */
export const chip = (text, onclick, props = {}) =>
  el('button', {type: 'button', className: 'chip', onclick, ...props}, icon('check'), el('span', {}, text));
