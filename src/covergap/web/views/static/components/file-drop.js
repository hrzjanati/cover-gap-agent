import {el} from '../helpers/dom.js';
import {t} from '../helpers/i18n.js';
import {icon} from '../helpers/icons.js';
import {MAX_FILES, MAX_MB, fileProblem, fileSize} from '../helpers/files.js';
import {iconButton} from './button.js';

/** Dashed box with a plus. Choose files with a click, the keyboard, or drag and drop. */
export function fileDrop() {
  let files = [];
  const input = el('input', {
    id: 'files', type: 'file', accept: 'application/pdf', multiple: true, className: 'visually-hidden',
    'aria-describedby': 'files-help files-error',
  });
  const error = el('p', {id: 'files-error', className: 'field-error', role: 'alert'});
  const list = el('ul', {className: 'file-list', 'aria-label': t('upload.chosen')});
  const zone = el('label', {className: 'drop-zone', htmlFor: 'files'},
    el('span', {className: 'drop-icon'}, icon('add')),
    el('span', {className: 'title-medium'}, t('upload.add')),
    el('span', {id: 'files-help', className: 'body-medium soft'}, t('upload.help', {files: MAX_FILES, size: MAX_MB})));

  const showError = text => { error.textContent = text; };
  function draw() {
    list.replaceChildren(...files.map(file => el('li', {},
      icon('file'), el('span', {className: 'file-name'}, file.name),
      el('span', {className: 'body-small soft'}, fileSize(file.size)),
      iconButton('close', t('upload.remove', {name: file.name}), () => {
        files = files.filter(other => other !== file);
        showError('');
        draw();
        input.focus();
      }))));
  }
  function add(chosen) {
    const problems = [];
    for (const file of chosen) {
      const problem = fileProblem(file, files);
      if (problem) problems.push(problem);
      else files.push(file);
    }
    showError(problems.join(' '));
    draw();
  }
  const drag = active => event => {
    event.preventDefault();
    zone.classList.toggle('dragging', active);
  };
  zone.ondragover = drag(true);
  zone.ondragleave = drag(false);
  zone.ondrop = event => {
    drag(false)(event);
    add(event.dataTransfer.files);
  };
  input.onchange = () => {
    add(input.files);
    input.value = '';  // the same file can be chosen again after it was removed
  };
  return {
    element: el('div', {className: 'file-drop'}, input, zone, error, list),
    /** The chosen files, or null after telling the user that one is needed. */
    take() {
      if (files.length) return files;
      showError(t('upload.needed'));
      input.focus();
      return null;
    },
  };
}
