import {el} from '../helpers/dom.js';
import {icon} from '../helpers/icons.js';

export const disclosure = (title, children, props = {}) =>
  el('details', {className: 'disclosure', ...props}, el('summary', {}, el('span', {}, title), icon('expand')), children);
