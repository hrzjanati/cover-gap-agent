import {el} from '../helpers/dom.js';
import {percent, t} from '../helpers/i18n.js';
import {codeOf} from '../helpers/text.js';

/** A name, a bar and a percentage. */
export function gauge(name, {index, caution, findings}) {
  const fill = el('div', {className: 'fill'});
  fill.style.width = `${index ?? 0}%`;
  const level = findings ? t(`caution.${codeOf(caution)}`) : t('risk.none');
  return el('div', {},
    el('div', {className: 'row between body-medium'}, el('span', {}, name),
      el('span', {className: 'num'}, index === null ? level : [el('strong', {}, percent(index)), ` ${level}`])),
    el('div', {className: 'track'}, fill));
}
