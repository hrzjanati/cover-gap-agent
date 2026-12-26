import {el} from '../helpers/dom.js';
import {t} from '../helpers/i18n.js';
import {AREAS, areaOf} from '../helpers/risk.js';
import {chip} from './button.js';

export function findingFilters({findings, selected, onSelect}) {
  const option = (key, name, number) =>
    chip(`${name} (${number})`, () => onSelect(key), {id: `filter-${key}`, 'aria-pressed': selected === key});
  return el('div', {className: 'row filters', role: 'group', 'aria-label': t('findings.filter')},
    option('all', t('findings.all'), findings.length),
    AREAS.map(key => option(key, t(`risk.${key}`), findings.filter(f => areaOf(f) === key).length)));
}
