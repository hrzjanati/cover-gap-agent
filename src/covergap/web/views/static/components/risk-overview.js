import {el} from '../helpers/dom.js';
import {percent, t} from '../helpers/i18n.js';
import {codeOf} from '../helpers/text.js';
import {gauge} from './gauge.js';
import {riskMatrix} from './risk-matrix.js';

const GROUPS_SHOWN = 6;

const indexCard = ({overall, areas}) => el('div', {className: 'card'},
  el('h3', {className: 'title-medium'}, t('risk.index')),
  el('div', {className: 'row'},
    el('span', {className: 'display num'}, overall.index === null ? '-' : percent(overall.index)),
    el('span', {className: 'body-medium'}, t('risk.overall', {level: t(`caution.${codeOf(overall.caution)}`)}))),
  areas.map(area => gauge(t(`risk.${area.name}`), area)),
  el('p', {className: 'body-small soft'}, t('risk.aid')));

const groupCard = ({job_groups: groups}) => el('div', {className: 'card groups'},
  el('h3', {className: 'title-medium'}, t('risk.groups')),
  groups.length ? groups.slice(0, GROUPS_SHOWN).map(group => gauge(group.name, group))
    : el('p', {className: 'body-medium soft'}, t('risk.noGroups')),
  groups.length > GROUPS_SHOWN
    ? el('p', {className: 'body-small soft'}, t('risk.moreGroups', {count: groups.length - GROUPS_SHOWN})) : null);

export const riskOverview = ({risk, ...matrix}) => el('div', {className: 'risk'},
  indexCard(risk), riskMatrix({...matrix, unscored: risk.unscored}), groupCard(risk));
