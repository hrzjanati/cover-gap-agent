import {el, link} from '../helpers/dom.js';
import {t} from '../helpers/i18n.js';

const REPO = 'https://github.com/hrzjanati/cover-gap-agent';

/** Takes the place of the upload form in the online demo. */
export const demoNotice = () => el('div', {className: 'card'},
  el('h2', {className: 'title-large'}, t('demo.title')),
  el('p', {}, t('demo.review')),
  el('p', {}, t('demo.own')),
  el('ul', {},
    el('li', {}, link(t('demo.computer'), `${REPO}/blob/main/docs/usage.md`)),
    el('li', {}, link(t('demo.codespaces'), 'https://codespaces.new/hrzjanati/cover-gap-agent')),
    el('li', {}, link(t('demo.source'), REPO))));
