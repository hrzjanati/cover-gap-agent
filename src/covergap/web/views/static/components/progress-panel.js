import {el} from '../helpers/dom.js';
import {percent, t} from '../helpers/i18n.js';
import {clock, timeLeft} from '../helpers/text.js';

function left(progress) {
  if (!progress.total) return t('progress.estimating');
  const time = progress.late ? t('progress.late') : timeLeft(progress.remaining);
  return t('progress.left', {percent: percent(100 - progress.percent), time});
}

export function progressPanel(progress) {
  const stage = progress.total ? progress.stage : 'opening';
  return el('section', {className: 'card progress'},
    el('div', {className: 'row between'},
      el('h2', {id: 'stage', className: 'title-medium'}, t(`progress.${stage}`, progress)),
      el('span', {className: 'num headline-medium'}, percent(progress.percent))),
    el('progress', {max: 100, value: progress.percent, 'aria-labelledby': 'stage'}),
    el('div', {className: 'row body-medium soft between num'},
      el('span', {}, left(progress)), el('span', {}, t('progress.elapsed', {time: clock(progress.elapsed)}))),
    el('p', {className: 'body-small soft'}, t('progress.keepsRunning')));
}
