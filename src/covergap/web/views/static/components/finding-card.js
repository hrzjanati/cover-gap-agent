import {el, labelled} from '../helpers/dom.js';
import {t} from '../helpers/i18n.js';
import {chip} from './button.js';
import {disclosure} from './disclosure.js';

const MARK = {accepted: 'done', rejected: 'no', pending: ''};

const tag = (text, status = '') => el('span', {className: `tag ${status}`.trim()}, text);
const small = text => el('p', {className: 'body-medium soft'}, text);

/** Quotes behind a finding. The same quote is shown once for each role. */
function quotes(finding, facts, onSource) {
  const roles = {risk: finding.risk_fact_ids, control: finding.control_fact_ids, policy: finding.cover_fact_ids};
  return Object.entries(roles).flatMap(([role, ids]) => {
    const unique = new Map(ids.map(id => [`${facts[id].page} ${facts[id].quote}`, facts[id]]));
    return [...unique.values()].map(fact => el('button', {type: 'button', className: 'cite', onclick: () => onSource(fact)},
      el('span', {}, t(`finding.${role}`, {page: fact.page})), fact.quote));
  });
}

function evidence(finding, facts, {opened, onSource}) {
  const items = quotes(finding, facts, onSource);
  const remember = event => event.target.open ? opened.add(finding.id) : opened.delete(finding.id);
  return disclosure(t('finding.evidence', {count: items.length}), items,
    {open: opened.has(finding.id), ontoggle: remember});
}

/** Accept, Reject and the note. Returns the elements, and how to show a new decision in place. */
function review({id, broker_note: savedNote}, {onReview, onDraft}) {
  const note = el('textarea', {id: `${id}-note`, value: savedNote, maxLength: 2000, rows: 2});
  note.oninput = () => onDraft(id, note.value);
  note.onchange = () => onReview(id, {note: note.value});
  const buttons = Object.entries({accepted: 'finding.accept', rejected: 'finding.reject'}).map(([decision, key]) =>
    chip(t(key), () => onReview(id, {decision, note: note.value}), {id: `${id}-${decision}`, value: decision}));
  const element = el('div', {className: 'actions'}, el('div', {className: 'row'}, buttons),
    el('div', {className: 'text-field'}, el('label', {htmlFor: note.id}, t('finding.note')), note));
  return {element, show: decision => buttons.forEach(b => b.setAttribute('aria-pressed', b.value === decision))};
}

/**
 * One finding. `show` marks a new decision without replacing the card: a card replaced while the
 * mouse is down loses the click, the focus and any note that is being written.
 */
export function findingCard(finding, facts, actions) {
  const {element: controls, show: showDecision} = review(finding, actions);
  const element = el('article', {id: finding.id},
    el('h3', {className: 'title-medium'}, finding.title),
    el('div', {className: 'tags'},
      tag(t(`cover.${finding.cover}`) + t('app.colon') + t(`status.${finding.cover_status}`), finding.cover_status),
      tag(t('finding.levels', {severity: t(`level.${finding.severity}`), likelihood: t(`level.${finding.likelihood}`)})),
      finding.job_group ? tag(finding.job_group) : null),
    el('p', {}, finding.rationale),
    labelled(t('finding.loss'), finding.potential_loss),
    finding.broker_angle ? labelled(t('finding.angle'), finding.broker_angle) : null,
    finding.question ? el('div', {className: 'ask'}, labelled(t('finding.ask'), finding.question)) : null,
    finding.note ? small(finding.note) : null,
    finding.warnings.map(warning => small(t('finding.check') + t('app.colon') + warning)),
    evidence(finding, facts, actions), controls);
  const show = ({decision}) => {
    element.className = `card finding ${MARK[decision]}`.trim();
    showDecision(decision);
  };
  show(finding);
  return {element, show};
}
