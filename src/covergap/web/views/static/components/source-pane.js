import {el, link} from '../helpers/dom.js';
import {t} from '../helpers/i18n.js';
import {findQuote} from '../helpers/text.js';

function pageText(fact, doc) {
  const text = doc.pages.find(p => p.number === fact.page)?.text.normalize('NFKC');
  if (text === undefined) {  // the saved public run leaves page text out
    return [el('mark', {}, fact.quote), '\n\n',
      link(t('source.open', {page: fact.page}), `${doc.source_url}#page=${fact.page}`)];
  }
  const hit = findQuote(text, fact.quote.normalize('NFKC'));
  if (!hit) return [text];
  return [text.slice(0, hit.index), el('mark', {}, hit[0]), text.slice(hit.index + hit[0].length)];
}

/** Stays on the page while findings change, so screen readers hear each new source. */
export function sourcePane() {
  const title = el('h2', {className: 'title-medium'}, t('source.title'));
  const body = el('div', {className: 'page soft'}, t('source.hint'));
  const pane = el('aside', {className: 'card source', 'aria-live': 'polite'}, title, body);
  function show(fact, doc) {
    title.textContent = t('source.page', {name: doc.name, page: fact.page});
    body.className = 'page';
    body.replaceChildren(...pageText(fact, doc));
    if (matchMedia('(max-width: 839px)').matches) pane.scrollIntoView();
    else pane.scrollTop = Math.max(0, (body.querySelector('mark')?.offsetTop ?? 0) - 80);
  }
  return {pane, show};
}
