import {el} from '../helpers/dom.js';
import {t} from '../helpers/i18n.js';
import {disclosure} from './disclosure.js';

const list = (key, items) => items.length
  ? disclosure(t(key, {count: items.length}), el('ul', {}, items.map(item => el('li', {}, item))))
  : null;

/** What the agent could not use, so the broker can see what is missing. */
export function detailLists({analysis, documents}) {
  const unused = analysis.facts.filter(f => analysis.unused_workforce_fact_ids.includes(f.id));
  return [
    list('details.missing', analysis.missing_information),
    list('details.unused', unused.map(f => t('source.page', {name: f.statement, page: f.page}))),
    list('details.rejected',
      [...analysis.rejected_facts.map(r => `"${r.fact.quote}": ${r.reason}`), ...analysis.dropped_findings]),
    list('details.unreadable',
      documents.flatMap(d => d.unreadable_pages.map(page => t('source.page', {name: d.name, page})))),
  ];
}
