import {el} from '../helpers/dom.js';
import {t} from '../helpers/i18n.js';
import {button, iconButton} from './button.js';

function row(item, {onOpen, onDelete}) {
  const findings = t('cases.findings', {count: item.findings});
  return el('li', {className: 'case-row'},
    el('button', {type: 'button', className: 'list-item', onclick: () => onOpen(item)},
      el('span', {className: 'body-large'}, item.company),
      el('span', {className: 'body-medium soft'}, item.approved ? t('cases.signedOff', {findings}) : findings)),
    iconButton('delete', t('cases.delete', {name: item.company}), () => onDelete(item)));
}

export function caseList({cases, onExample, ...actions}) {
  const example = (text, name) => button(text, event => onExample(event.currentTarget, name), {id: `example-${name}`});
  return el('div', {className: 'card'},
    el('h2', {className: 'title-large'}, t('cases.example')),
    el('p', {className: 'body-medium soft'}, t('cases.exampleHelp')),
    el('div', {className: 'row'}, example('Cranswick 2026', 'real'), example(t('cases.fictional'), 'fictional')),
    cases.length ? [el('h2', {className: 'title-large spaced'}, t('cases.yours')),
      el('ul', {className: 'plain-list'}, cases.map(item => row(item, actions)))] : null);
}
