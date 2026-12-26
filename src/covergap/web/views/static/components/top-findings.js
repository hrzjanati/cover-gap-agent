import {el} from '../helpers/dom.js';
import {t} from '../helpers/i18n.js';
import {isLive} from '../helpers/risk.js';

/** The first three findings to raise with the client. */
export function topFindings({findings, onOpen}) {
  const top = findings.filter(f => f.broker_angle && isLive(f)).slice(0, 3);
  if (!top.length) return null;
  return [
    el('h2', {className: 'title-large section'}, t('findings.top')),
    el('ol', {className: 'card'}, top.map(f => el('li', {},
      el('a', {href: `#${f.id}`, onclick: event => {
        event.preventDefault();
        onOpen(f.id);
      }}, f.title),
      el('div', {className: 'body-medium soft'}, f.broker_angle)))),
  ];
}
