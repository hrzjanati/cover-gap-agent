/** Page state and actions. Components draw it, helpers convert it. */

import {caseList} from './components/case-list.js';
import {caseSummary} from './components/case-summary.js';
import {demoNotice} from './components/demo-notice.js';
import {detailLists} from './components/detail-lists.js';
import {findingCard} from './components/finding-card.js';
import {findingFilters} from './components/finding-filters.js';
import {header} from './components/header.js';
import {progressPanel} from './components/progress-panel.js';
import {riskOverview} from './components/risk-overview.js';
import {scoringNotes} from './components/scoring-notes.js';
import {sourcePane} from './components/source-pane.js';
import {topFindings} from './components/top-findings.js';
import {uploadForm} from './components/upload-form.js';
import {api} from './helpers/api.js';
import {byId, el, fill} from './helpers/dom.js';
import {errorText, loadLanguage, pickLanguage, t} from './helpers/i18n.js';
import {areaOf, isLive} from './helpers/risk.js';
import {savedLanguage, saveLanguage} from './helpers/settings.js';

const POLL_MS = 1000;
const STARTING = {percent: 0, elapsed: 0, total: 0};
const state = {currentCase: null, area: 'all', cell: null, opened: new Set(), cards: new Map(), source: null};
let watching = false;
let queue = Promise.resolve();

const showMessage = text => { byId('message').textContent = text; };
const showProgress = progress => fill('progress', progress ? progressPanel(progress) : null);
const allFindings = () => state.currentCase.analysis.findings;

/** Runs an action, disables its button meanwhile and shows any error. */
async function act(work, button = null, busyText = '') {
  const words = button?.querySelector('span');
  const text = words?.textContent;
  const setButton = (disabled, label) => {
    if (!button) return;
    button.disabled = disabled;
    words.textContent = label;
  };
  showMessage('');
  setButton(true, busyText);
  try {
    await work();
  } catch (error) {
    showMessage(errorText(error));
    scrollTo(0, 0);
  } finally {
    setButton(false, text);
  }
}

/** One change at a time, so a note is saved before the click that follows it is handled. */
function inOrder(work) {
  queue = queue.then(() => act(work));
  return queue;
}

function drawHeader() {
  const {currentCase} = state;
  fill('header', header({
    currentCase,
    onHome: () => inOrder(openStart),
    onLanguage: code => inOrder(() => changeLanguage(code)),
    onReport: () => inOrder(() => api.openReport(currentCase.id)),
    onApprove: () => inOrder(async () => {
      state.currentCase = await api.approve(currentCase.id);
      drawHeader();
    }),
  }));
}

function drawRisk() {
  const findings = allFindings();
  fill('summary', caseSummary(state.currentCase));
  fill('risk', riskOverview({risk: state.currentCase.risk, findings, selected: state.cell, onSelect: key => select('all', key)}));
  fill('top', topFindings({findings, onOpen: () => select('all')}));
}

function shownFindings() {
  const {area, cell} = state;
  if (cell) return allFindings().filter(f => isLive(f) && `${f.severity}-${f.likelihood}` === cell);
  return allFindings().filter(f => area === 'all' || areaOf(f) === area);
}

function drawFindings() {
  const {analysis, documents} = state.currentCase;
  const facts = Object.fromEntries(analysis.facts.map(f => [f.id, f]));
  const onSource = fact => state.source.show(fact, documents.find(d => d.id === fact.doc_id));
  const shown = shownFindings();
  state.cards = new Map(shown.map(f => [f.id, findingCard(f, facts, {opened: state.opened, onSource, onReview: review})]));
  fill('filters', findingFilters({findings: analysis.findings, selected: state.cell ? null : state.area, onSelect: key => select(key)}));
  fill('findings', shown.length ? [...state.cards.values()].map(card => card.element) : el('p', {className: 'body-medium soft'}, t('findings.none')),
    detailLists(state.currentCase));
}

function select(area, cell = null) {
  return inOrder(() => {
    const focused = document.activeElement.id;
    Object.assign(state, {area, cell});
    drawRisk();
    drawFindings();
    byId(focused)?.focus({preventScroll: true});
  });
}

/** Saves a decision, a note or both. Without a decision, the finding keeps the one it has. */
function review(findingId, {decision, note}) {
  const caseId = state.currentCase.id;
  return inOrder(async () => {
    const before = state.currentCase;
    const kept = before.analysis.findings.find(f => f.id === findingId).decision;
    const saved = await api.decide(caseId, findingId, decision ?? kept, note);
    state.currentCase = saved;
    if (decision) {
      state.cards.get(findingId)?.show(saved.analysis.findings.find(f => f.id === findingId));
      drawRisk();
    }
    if (decision || before.approved_at) drawHeader();
  });
}

function drawCase() {
  const heading = (key, id) => el('h2', {id, className: 'title-large section'}, t(key));
  state.source = sourcePane();
  drawHeader();
  fill('screen',
    el('div', {id: 'summary'}),
    heading('risk.title', 'risk-title'), el('div', {id: 'risk'}), scoringNotes(),
    el('div', {id: 'top'}),
    heading('findings.title', 'findings-title'), el('div', {id: 'filters'}),
    el('div', {className: 'cols'}, el('div', {id: 'findings'}), state.source.pane));
  drawRisk();
  drawFindings();
}

function openCase(currentCase) {
  Object.assign(state, {currentCase, area: 'all', cell: null, opened: new Set()});
  drawCase();
  scrollTo(0, 0);
}

async function openStart() {
  const cases = await api.listCases();
  state.currentCase = null;
  drawHeader();
  fill('screen', el('div', {className: 'start'},
    window.demo ? demoNotice() : uploadForm({onSubmit: analyse}),
    caseList({
      cases,
      onExample: (button, name) => act(async () => openCase(await api.openExample(name)), button, t('cases.opening')),
      onOpen: item => act(async () => openCase(await api.getCase(item.id))),
      onDelete: item => act(async () => {
        if (!confirm(t('cases.confirmDelete', {name: item.company}))) return;
        await api.deleteCase(item.id);
        await openStart();
      }),
    })));
}

async function changeLanguage(code) {
  await loadLanguage(code);
  saveLanguage(code);
  if (state.currentCase) drawCase();
  else await openStart();
  byId('language').focus();
}

async function analyse(button, form) {
  const job = {active: true};
  showProgress(STARTING);
  watch(job);
  await act(async () => {
    try {
      openCase(await api.createCase(form));
    } finally {
      job.active = false;
      showProgress(null);
    }
  }, button, t('upload.working'));
}

/** Follows the running analysis. Without a job, it picks up one that was running before a reload. */
async function watch(job = null) {
  if (watching) return;
  watching = true;
  let seen = false;
  const setSubmit = disabled => {
    const submit = document.querySelector('#upload [type=submit]');
    if (submit) submit.disabled = disabled;
  };
  try {
    while (!job || job.active) {
      const progress = await api.progress().catch(() => null);
      if (job && !job.active) break;
      if (progress?.running) {
        seen = true;
        showProgress(progress);
        setSubmit(true);
      } else if (progress && !job) {
        setSubmit(false);
        if (seen && !state.currentCase) await openStart();
        if (seen && progress.error) showMessage(errorText({...progress.error, message: progress.error.detail}));
        break;
      }
      await new Promise(resolve => setTimeout(resolve, POLL_MS));
    }
  } finally {
    watching = false;
    showProgress(null);
  }
}

await act(() => loadLanguage(pickLanguage(savedLanguage(), navigator.languages)));
await act(openStart);
watch();
