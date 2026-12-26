import {el} from '../helpers/dom.js';
import {LANGUAGES, language, t} from '../helpers/i18n.js';
import {isDark, toggleTheme} from '../helpers/settings.js';
import {button, iconButton} from './button.js';

function languageMenu(onLanguage) {
  const options = Object.entries(LANGUAGES).map(([code, name]) =>
    el('option', {value: code, lang: code, selected: code === language()}, name));
  return el('select', {id: 'language', 'aria-label': t('app.language'), onchange: event => onLanguage(event.target.value)}, options);
}

function themeButton() {
  const draw = () => iconButton(isDark() ? 'light' : 'dark', t(isDark() ? 'app.light' : 'app.dark'), event => {
    toggleTheme();
    const next = draw();
    event.currentTarget.replaceWith(next);
    next.focus();
  }, {id: 'theme'});
  return draw();
}

function caseAction({analysis, approved_at: approved}, {onReport, onApprove}) {
  if (approved) return button(t('app.report'), onReport, {id: 'report', variant: 'filled'});
  const pending = analysis.findings.filter(f => f.decision === 'pending').length;
  return button(pending ? t('app.leftToReview', {count: pending}) : t('app.signOff'), onApprove,
    {id: 'approve', variant: 'filled', disabled: pending > 0});
}

/** Material 3 top app bar. */
export function header({currentCase, onHome, onLanguage, ...actions}) {
  return el('div', {className: 'app-bar'},
    currentCase ? iconButton('back', t('app.home'), onHome, {id: 'home'}) : null,
    el('div', {className: 'app-title'}, el('h1', {className: 'title-large'}, 'Cover gap agent'),
      el('p', {className: 'body-medium soft tagline'}, t('app.tagline'))),
    themeButton(), languageMenu(onLanguage),
    currentCase ? caseAction(currentCase, actions) : null);
}
