/** Risk vocabulary shared by the page and the online demo. Mirrors cases/models/risk.py. */

export const SCORE = {low: 1, medium: 2, high: 3};
export const AREAS = ['people', 'goods', 'operations'];
const GOODS = ['product_liability', 'stock_deterioration', 'marine_cargo'];

export function areaOf(finding) {
  if (finding.module === 'workforce') return 'people';
  return GOODS.includes(finding.cover) ? 'goods' : 'operations';
}

export const isLive = finding => finding.decision !== 'rejected';
