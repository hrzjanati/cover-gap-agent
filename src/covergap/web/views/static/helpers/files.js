/** Checks before an upload. The server checks again. */

import {language, t} from './i18n.js';

export const MAX_FILES = 6;
export const MAX_MB = 25;

/** 1.4 MB, or 1,4 Mo in French. */
export function fileSize(bytes) {
  const megabytes = bytes / 1024 / 1024;
  const [value, unit] = megabytes < 1 ? [Math.max(1, bytes / 1024), 'kilobyte'] : [megabytes, 'megabyte'];
  return new Intl.NumberFormat(language(), {style: 'unit', unit, maximumFractionDigits: megabytes < 1 ? 0 : 1}).format(value);
}

/** Why a file cannot be added, or null when it can. */
export function fileProblem(file, chosen) {
  if (!file.name.toLowerCase().endsWith('.pdf')) return t('error.not_a_pdf', {name: file.name});
  if (file.size > MAX_MB * 1024 * 1024) return t('error.file_too_large', {name: file.name, limit: MAX_MB});
  if (chosen.some(f => f.name === file.name && f.size === file.size)) return t('upload.duplicate', {name: file.name});
  if (chosen.length >= MAX_FILES) return t('error.too_many_files', {limit: MAX_FILES});
  return null;
}
