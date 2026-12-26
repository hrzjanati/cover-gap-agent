import {el} from '../helpers/dom.js';

const GAP = 8;
const box = el('div', {id: 'tip', role: 'tooltip', hidden: true});

export function hideTooltip() {
  box.hidden = true;
}

export function withTooltip(target, text) {
  const show = () => {
    if (!box.isConnected) document.body.append(box);
    box.textContent = text;
    box.hidden = false;
    const at = target.getBoundingClientRect();
    const left = at.left + at.width / 2 - box.offsetWidth / 2;
    const above = at.top - box.offsetHeight - GAP;
    box.style.left = `${Math.max(GAP, Math.min(innerWidth - box.offsetWidth - GAP, left))}px`;
    box.style.top = `${above < GAP ? at.bottom + GAP : above}px`;
  };
  target.onmouseenter = target.onfocus = show;
  target.onmouseleave = target.onblur = hideTooltip;
  return target;
}
