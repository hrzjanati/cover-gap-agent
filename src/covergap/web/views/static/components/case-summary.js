import {el} from '../helpers/dom.js';
import {t} from '../helpers/i18n.js';

const notice = key => el('p', {className: 'banner body-medium'}, t(key));

export function caseSummary({company, analysis, documents}) {
  const {findings, facts, rejected_facts: rejected, engine} = analysis;
  const done = findings.filter(f => f.decision !== 'pending').length;
  const numbers = [t('cases.findings', {count: findings.length}), t('case.facts', {count: facts.length}),
    t('case.rejected', {count: rejected.length}), t('case.engine', {name: engine})];
  return [
    el('div', {className: 'row between'},
      el('div', {}, el('h2', {className: 'headline-medium'}, company),
        el('p', {className: 'soft body-medium'}, numbers.join(' · '))),
      el('p', {className: 'body-medium num'}, t('case.reviewed', {done, total: findings.length}))),
    engine.startsWith('stub') ? notice('case.sampleNotice') : null,
    documents.some(d => d.source_url) ? notice('case.publicNotice') : null,
  ];
}
