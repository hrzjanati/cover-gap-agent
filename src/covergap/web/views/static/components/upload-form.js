import {el} from '../helpers/dom.js';
import {t} from '../helpers/i18n.js';
import {button} from './button.js';
import {fileDrop} from './file-drop.js';

export function uploadForm({onSubmit}) {
  const drop = fileDrop();
  const company = el('input', {id: 'company-name', name: 'company', required: true, maxLength: 200, pattern: '.*\\S.*', autocomplete: 'off'});
  const submit = event => {
    event.preventDefault();
    const files = drop.take();
    if (!files) return;
    const form = new FormData();
    form.append('company', company.value);
    for (const file of files) form.append('files', file);
    onSubmit(event.submitter, form);
  };
  return el('form', {id: 'upload', className: 'card', onsubmit: submit},
    el('h2', {className: 'title-large'}, t('upload.title')),
    el('div', {className: 'text-field'}, el('label', {htmlFor: company.id}, t('upload.company')), company),
    drop.element,
    el('p', {className: 'body-medium soft'}, t('upload.advice')),
    button(t('upload.submit'), null, {type: 'submit', variant: 'filled'}),
    el('p', {className: 'body-small soft'}, t('upload.privacy')));
}
