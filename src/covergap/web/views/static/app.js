/** Page state and actions. Components draw it, helpers convert it. */

import {caseList} from './components/case-list.js';
import {caseSummary} from './components/case-summary.js';
import {demoNotice} from './components/demo-notice.js';
import {detailLists} from './components/detail-lists.js';
import {findingCard} from './components/finding-card.js';
import {findingFilters} from './components/finding-filters.js';
import {header} from './components/header.js';
import {progressPanel} from './components/progress-panel.js';
import {resultNotice} from './components/result-notice.js';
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
const state = {currentCase: null, area: 'all', cell: null, opened: new Set(), cards: new Map(), source: null, analysing: false, ready: null};
const drafts = new Map();  // notes that are not saved yet, by case and finding
const failed = new Set();  // drafts whose saving failed: their error stays on the page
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
  if (!failed.size) showMessage('');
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
    onReport: () => inOrder(async () => {
      await saveDrafts(currentCase.id);
      if (state.currentCase.approved_at) await api.openReport(currentCase.id);
    }),
    onApprove: () => inOrder(async () => {
      await saveDrafts(currentCase.id);
      state.currentCase = await api.approve(currentCase.id);
      drawHeader();
      byId('report').focus();
    }),
  }));
}

function drawRisk() {
  const findings = allFindings();
  fill('summary', caseSummary(state.currentCase));
  fill('risk', riskOverview({risk: state.currentCase.risk, findings, selected: state.cell, onSelect: key => select('all', key)}));
  fill('top', topFindings({findings, onOpen: goToFinding}));
}

function shownFindings() {
  const {area, cell} = state;
  if (cell) return allFindings().filter(f => isLive(f) && `${f.severity}-${f.likelihood}` === cell);
  return allFindings().filter(f => area === 'all' || areaOf(f) === area);
}

function drawFindings() {
  const {id: caseId, analysis, documents} = state.currentCase;
  const facts = Object.fromEntries(analysis.facts.map(f => [f.id, f]));
  const onSource = fact => state.source.show(fact, documents.find(d => d.id === fact.doc_id));
  const actions = {
    opened: state.opened,
    onSource,
    onDraft: (findingId, note) => drafts.set(`${caseId}/${findingId}`, note),
    onReview: (findingId, change) => review(caseId, findingId, change),
  };
  const withDraft = f => ({...f, broker_note: drafts.get(`${caseId}/${f.id}`) ?? f.broker_note});
  const shown = shownFindings();
  state.cards = new Map(shown.map(f => [f.id, findingCard(withDraft(f), facts, actions)]));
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

/** Shows a finding, also when a filter was hiding it. */
async function goToFinding(id) {
  await select('all');
  byId(id).querySelector('summary').focus({preventScroll: true});
  byId(id).scrollIntoView();
}

const review = (...change) => inOrder(() => save(...change));

/** Saves the notes that are not saved yet, so that no signed report misses one. */
async function saveDrafts(caseId) {
  for (const [key, note] of [...drafts]) {
    const [draftCase, findingId] = key.split('/');
    if (draftCase === caseId) await save(caseId, findingId, {note});
  }
}

/**
 * Saves a decision, a note or both. Without a decision, the finding keeps the one it has. The case may
 * no longer be the open one: leaving a note field to open another case still saves the note.
 */
async function save(caseId, findingId, {decision, note}) {
  const key = `${caseId}/${findingId}`;
  const isOpen = () => state.currentCase?.id === caseId;
  const find = ({analysis}) => analysis.findings.find(f => f.id === findingId);
  const before = isOpen() ? state.currentCase : await api.getCase(caseId);
  let saved;
  try {
    saved = await api.decide(caseId, findingId, decision ?? find(before).decision, note);
  } catch (error) {
    failed.add(key);
    throw error;
  }
  failed.delete(key);
  if (drafts.get(key) === note) drafts.delete(key);
  if (!failed.size) showMessage('');
  if (!isOpen()) return;
  state.currentCase = saved;
  if (decision) {
    state.cards.get(findingId)?.show(find(saved));
    drawRisk();
  }
  if (decision || before.approved_at) drawHeader();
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
  leavePage();
  inOrder(() => saveDrafts(currentCase.id));  // tries again to save what failed before
}

/** Moves to a new screen: its top, for the eyes and for a screen reader. */
function leavePage() {
  failed.clear();
  drawNotice(null);
  scrollTo(0, 0);
  byId('screen').focus({preventScroll: true});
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
  setAnalysing(state.analysing);
  leavePage();
}

async function changeLanguage(code) {
  const {ready} = state;
  await loadLanguage(code);
  saveLanguage(code);
  if (state.currentCase) drawCase();
  else await openStart();
  drawNotice(ready);
  byId('language').focus();
}

/** Blocks a second upload. The form may be redrawn meanwhile, so the state is kept here. */
function setAnalysing(analysing) {
  state.analysing = analysing;
  const submit = document.querySelector('#upload [type=submit]');
  if (submit) submit.disabled = analysing;
}

/** Offers a finished analysis without taking the user away from what they are doing. */
function drawNotice(ready) {
  state.ready = ready;
  fill('notice', ready && resultNotice(ready.company, () => inOrder(async () => openCase(await api.getCase(ready.id)))));
}

async function analyse(button, form) {
  const job = {active: true};
  setAnalysing(true);
  showProgress(STARTING);
  watch(job);
  await act(async () => {
    try {
      const result = await api.createCase(form);
      await inOrder(() => (state.currentCase ? drawNotice(result) : openCase(result)));
    } finally {
      job.active = false;
      setAnalysing(false);
      showProgress(null);
    }
  }, button, t('upload.working'));
}

/** Follows the running analysis. Without a job, it picks up one that was running before a reload. */
async function watch(job = null) {
  if (watching) return;
  watching = true;
  let seen = false;
  try {
    while (!job || job.active) {
      const progress = await api.progress().catch(() => null);
      if (job && !job.active) break;
      if (progress?.running) {
        seen = true;
        showProgress(progress);
        setAnalysing(true);
      } else if (progress && !job) {
        setAnalysing(false);
        if (seen && progress.result) drawNotice(progress.result);
        if (seen && progress.error) showMessage(errorText({...progress.error, message: progress.error.detail}));
        break;
      }
      await new Promise(resolve => setTimeout(resolve, POLL_MS));
    }
  } finally {
    watching = false;
    if (!job) showProgress(null);
  }
}

new ResizeObserver(([entry]) =>
  document.documentElement.style.setProperty('--header-height', `${entry.target.offsetHeight}px`)).observe(byId('header'));
await act(() => loadLanguage(pickLanguage(savedLanguage(), navigator.languages)));
await act(openStart);
watch();
