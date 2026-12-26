import {el} from '../helpers/dom.js';
import {t} from '../helpers/i18n.js';
import {SCORE, isLive} from '../helpers/risk.js';
import {capitalise} from '../helpers/text.js';
import {hideTooltip, withTooltip} from './tooltip.js';

const LEVELS = Object.keys(SCORE);
const SHOWN = 5;
const levelName = level => capitalise(t(`level.${level}`));

function titles(findings) {
  const more = findings.length - SHOWN;
  return findings.slice(0, SHOWN).map(f => f.title).join('; ') + (more > 0 ? `; ${t('risk.more', {count: more})}` : '');
}

function cell(severity, likelihood, {findings, selected, onSelect}) {
  const here = findings.filter(f => isLive(f) && f.severity === severity && f.likelihood === likelihood);
  const box = el('td', {className: `c${SCORE[severity] * SCORE[likelihood]}`});
  if (!here.length) return box;
  const key = `${severity}-${likelihood}`;
  const choose = () => {
    hideTooltip();
    onSelect(selected === key ? null : key);
  };
  box.append(withTooltip(el('button', {
    type: 'button',
    onclick: choose,
    id: `cell-${key}`,
    'aria-pressed': selected === key,
    'aria-label': t('risk.cell', {
      findings: t('cases.findings', {count: here.length}),
      severity: t(`level.${severity}`),
      likelihood: t(`level.${likelihood}`),
    }),
  }, here.length), titles(here)));
  return box;
}

export function riskMatrix({unscored, ...props}) {
  return el('div', {className: 'card'},
    el('h3', {className: 'title-medium'}, t('risk.matrix')),
    el('table', {className: 'matrix'},
      el('thead', {}, el('tr', {}, el('th', {scope: 'col'}, t('risk.severity')),
        LEVELS.map(level => el('th', {scope: 'col'}, levelName(level))))),
      el('tbody', {}, LEVELS.toReversed().map(severity => el('tr', {},
        el('th', {scope: 'row'}, levelName(severity)),
        LEVELS.map(likelihood => cell(severity, likelihood, props)))))),
    el('p', {className: 'body-small soft centred'}, t('risk.matrixHelp')),
    unscored ? el('p', {className: 'body-small soft'}, t('risk.unscored', {count: unscored})) : null);
}
