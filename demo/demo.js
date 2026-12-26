// Stands in for the server on GitHub Pages, so the saved cases can be reviewed without installing
// anything. It has no model and no key. tests/test_demo.py checks it against the Python code.
(() => {
  const SCORE = {low: 1, medium: 2, high: 3};
  const GOODS = ['product_liability', 'stock_deterioration', 'marine_cargo'];
  const area = f => f.module === 'workforce' ? 'people' : GOODS.includes(f.cover) ? 'goods' : 'operations';
  const score = f => SCORE[f.severity] * SCORE[f.likelihood] || null;
  const cap = s => s.charAt(0).toUpperCase() + s.slice(1).toLowerCase();
  const label = s => cap(s.replaceAll('_', ' '));

  function gauge(name, findings) {
    const top = findings.map(score).filter(Boolean).sort((a, b) => b - a).slice(0, 3);
    const index = top.length ? Math.round(100 * top.reduce((a, b) => a + b, 0) / (9 * top.length)) : null;
    const caution = index === null ? 'not scored' : index >= 60 ? 'high caution' : index >= 30 ? 'extra care' : 'routine care';
    return {name, index, caution, findings: findings.length};
  }

  function profile(findings) {
    const kept = findings.filter(f => f.decision !== 'rejected'), groups = new Map();
    for (const f of kept.filter(f => area(f) === 'people')) {
      const name = cap((f.job_group || 'All workers').trim());
      groups.set(name, [...(groups.get(name) || []), f]);
    }
    return {
      overall: gauge('overall', kept),
      areas: ['people', 'goods', 'operations'].map(a => gauge(a, kept.filter(f => area(f) === a))),
      job_groups: [...groups].map(([n, fs]) => gauge(n, fs)).sort((a, b) => (b.index || 0) - (a.index || 0)),
      unscored: kept.filter(f => score(f) === null).length,
    };
  }

  function render(c) {
    const facts = Object.fromEntries(c.analysis.facts.map(f => [f.id, f]));
    const names = Object.fromEntries(c.documents.map(d => [d.id, d.name]));
    const day = new Date(c.approved_at).toLocaleDateString('en-GB', {day: '2-digit', month: 'long', year: 'numeric', timeZone: 'UTC'});
    const risk = profile(c.analysis.findings);
    const lines = [`# Cover review: ${c.company}`, '', `Approved by a broker on ${day}. Drafted with: ${c.analysis.engine}.`, '',
      'Possible gaps for discussion. This is not a quote or a statement of cover.', '',
      '## Risk index', '', '| Area | Index | Level |', '| --- | --- | --- |',
      ...[risk.overall, ...risk.areas].map(g => `| ${cap(g.name)} | ${g.index === null ? '-' : g.index + '/100'} | ${cap(g.caution)} |`), '',
      'Severity times likelihood for the three worst findings in each area. It ranks what to look at first. It is not the probability of an accident or a claim.', ''];
    for (const [module, heading] of [['workforce', 'Workforce and HSE'], ['operations', 'Assets and operations']]) {
      const chosen = c.analysis.findings.filter(f => f.module === module && f.decision === 'accepted');
      if (chosen.length) lines.push(`## ${heading}`, '');
      for (const f of chosen) {
        const status = f.cover_status === 'not_evidenced' ? 'not found in the documents' : f.cover_status;
        lines.push(`### ${f.title}`, '', `- Cover to review: ${label(f.cover)} (${status})`, `- Severity: ${f.severity}. Likelihood: ${f.likelihood}.`);
        if (f.job_group) lines.push(`- Job group: ${f.job_group}`);
        lines.push(`- Possible loss: ${f.potential_loss}`, `- Why: ${f.rationale}`);
        for (const [name, key] of [['Why raise it', 'broker_angle'], ['Note', 'note'], ['Ask the client', 'question'], ['Broker note', 'broker_note']])
          if (f[key]) lines.push(`- ${name}: ${f[key]}`);
        lines.push('', 'Evidence:', '', ...[...f.risk_fact_ids, ...f.control_fact_ids, ...f.cover_fact_ids]
          .map(id => `- "${facts[id].quote}" (${names[facts[id].doc_id]}, page ${facts[id].page})`), '');
      }
    }
    if (c.analysis.missing_information.length)
      lines.push('## Missing information', '', ...c.analysis.missing_information.map(i => `- ${i}`), '');
    return lines.join('\n');
  }

  if (typeof module !== 'undefined') { module.exports = {profile, render}; return; }

  const cases = new Map();
  const copy = c => { c.risk = profile(c.analysis.findings); return structuredClone(c); };
  async function open(file) {
    const reply = await fetch(file);
    if (!reply.ok) throw Error('The example could not be loaded');
    const c = await reply.json();
    c.id = crypto.randomUUID();
    cases.set(c.id, c);
    return copy(c);
  }
  window.demo = {
    report(id) { window.open(URL.createObjectURL(new Blob([render(cases.get(id))], {type: 'text/plain;charset=utf-8'})), '_blank'); },
    async api(path, {method = 'GET', body} = {}) {
      if (path === '/api/progress') return {running: false, error: null};
      if (path === '/api/sample/real') return open('cranswick.json');
      if (path === '/api/sample') return open('fictional.json');
      if (path === '/api/cases') return [...cases.values()].reverse().map(c => ({id: c.id, company: c.company, approved: !!c.approved_at, findings: c.analysis.findings.length}));
      const [, , , id, , finding] = path.split('/'), c = cases.get(id);
      if (method === 'DELETE') { cases.delete(id); return null; }
      if (method === 'PATCH') {
        const change = JSON.parse(body);
        Object.assign(c.analysis.findings.find(f => f.id === finding), {decision: change.decision, broker_note: change.broker_note.trim()});
        c.approved_at = null;
      }
      if (path.endsWith('/approve')) c.approved_at = new Date().toISOString();
      return copy(c);
    },
  };
  addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('upload'), repo = 'https://github.com/hrzjanati/cover-gap-agent';
    form.innerHTML = `<h3>Online demo</h3><p>You can review the saved cases, sign off and open the report here. Your decisions stay in this tab and disappear when you close it.</p>
      <p>Analysing your own PDFs needs the full app and a model key. Run it on <a href="${repo}/blob/main/docs/usage.md">your computer</a> or in <a href="https://codespaces.new/hrzjanati/cover-gap-agent">GitHub Codespaces</a>.</p>
      <p><a href="${repo}">Source code and documentation</a></p>`;
  });
})();
