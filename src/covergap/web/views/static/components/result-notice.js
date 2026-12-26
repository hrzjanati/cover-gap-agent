import {el} from '../helpers/dom.js';
import {t} from '../helpers/i18n.js';
import {button} from './button.js';

/** Shown when an analysis finishes while the user is reviewing another case. */
export const resultNotice = (company, onOpen) => el('div', {className: 'card notice'},
  el('p', {}, t('progress.ready', {name: company})), button(t('progress.show'), onOpen));
