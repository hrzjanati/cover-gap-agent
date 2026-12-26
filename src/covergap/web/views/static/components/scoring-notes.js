import {el, link} from '../helpers/dom.js';
import {t} from '../helpers/i18n.js';
import {disclosure} from './disclosure.js';

const STANDARDS = {
  hswa: ['Health and Safety at Work etc. Act 1974, section 2', 'https://www.legislation.gov.uk/ukpga/1974/37/section/2'],
  mhswr: ['Management of Health and Safety at Work Regulations 1999, regulation 3', 'https://www.legislation.gov.uk/uksi/1999/3242/regulation/3'],
  hse: ['HSE, managing risks at work', 'https://www.hse.gov.uk/simple-health-safety/risk/steps-needed-to-manage-risk.htm'],
  riddor: ['RIDDOR', 'https://www.hse.gov.uk/riddor/types-of-reportable-incidents.htm'],
  iso: ['ISO 45001', 'https://www.iso.org/insights/iso-45001-explained'],
  ilo: ['ILO Conventions 155 and 187', 'https://www.ilo.org/topics-and-sectors/safety-and-health-work/safe-and-healthy-working-environment-fundamental-principle-and-right-work'],
};

export const scoringNotes = () => disclosure(t('scoring.title'), [
  el('p', {}, t('scoring.method')),
  el('p', {}, el('strong', {}, t('scoring.warning'))),
  el('ul', {}, Object.entries(STANDARDS).map(([code, [name, url]]) =>
    el('li', {}, link(name, url), t('app.colon'), t(`standard.${code}`)))),
  el('p', {}, t('scoring.limits')),
]);
