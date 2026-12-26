/** Requests to the server. The online demo has no server, so window.demo answers instead. */

function failed({code = 'request_failed', params, detail}) {
  throw Object.assign(Error(detail), {code, params});
}

async function request(path, options = {}) {
  if (window.demo) return window.demo.api(path, options);
  const reply = await fetch(path, options).catch(() => failed({}));
  if (!reply.ok) failed(await reply.json().catch(() => ({})));
  return reply.status === 204 ? null : reply.json();
}

export const api = {
  progress: () => request('/api/progress'),
  listCases: () => request('/api/cases'),
  getCase: id => request(`/api/cases/${id}`),
  createCase: form => request('/api/cases', {method: 'POST', body: form}),
  deleteCase: id => request(`/api/cases/${id}`, {method: 'DELETE'}),
  openExample: name => request(name === 'real' ? '/api/sample/real' : '/api/sample', {method: 'POST'}),
  approve: id => request(`/api/cases/${id}/approve`, {method: 'POST'}),
  decide: (id, findingId, decision, note) => request(`/api/cases/${id}/findings/${findingId}`, {
    method: 'PATCH',
    headers: {'content-type': 'application/json'},
    body: JSON.stringify({decision, broker_note: note}),
  }),
  openReport(id) {
    if (window.demo) window.demo.openReport(id);
    else window.open(`/api/cases/${id}/report.md`, '_blank', 'noopener');
  },
};
