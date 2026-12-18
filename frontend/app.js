const API = '';
let incidents = [];
let selectedIncident = null;
let currentInvestigation = null;
const $ = (id) => document.getElementById(id);

async function api(path, options = {}) {
  const response = await fetch(`${API}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.detail || `Request failed (${response.status})`);
  return body;
}
function toast(message) {
  const node = $('toast'); node.textContent = message; node.classList.add('show');
  window.clearTimeout(toast.timer); toast.timer = window.setTimeout(() => node.classList.remove('show'), 3200);
}
function date(value) { return value ? new Date(value).toLocaleString() : '—'; }
function escapeHtml(value) { return String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])); }

async function loadHealth() {
  try {
    const health = await api('/api/v1/health');
    $('api-state').textContent = 'Online'; $('api-state').style.color = 'var(--green)';
    $('backend-status').textContent = 'Operational'; $('system-label').textContent = 'All API checks passed';
    $('system-description').textContent = `${health.application} · version ${health.version}`;
  } catch (error) {
    $('api-state').textContent = 'Offline'; $('api-state').style.color = 'var(--red)';
    $('backend-status').textContent = 'Unavailable'; $('system-label').textContent = 'API unavailable';
    $('system-description').textContent = error.message;
  }
}
async function loadIncidents() {
  try {
    incidents = await api('/api/v1/incidents/');
    const open = incidents.filter(i => !['RESOLVED','CLOSED'].includes(i.status));
    $('open-count').textContent = open.length;
    $('critical-count').textContent = incidents.filter(i => i.severity === 'P1' && !['RESOLVED','CLOSED'].includes(i.status)).length;
    $('investigation-count').textContent = incidents.length;
    $('incident-total').textContent = `${incidents.length} incident${incidents.length === 1 ? '' : 's'}`;
    $('incident-rows').innerHTML = incidents.length ? incidents.map(i => `
      <tr data-id="${i.id}" class="${selectedIncident?.id === i.id ? 'selected' : ''}">
        <td>${escapeHtml(i.title)}</td><td>${escapeHtml(i.service_name)}</td>
        <td><span class="severity ${i.severity}">${i.severity}</span></td><td><span class="state">${i.status}</span></td><td>${date(i.created_at)}</td>
      </tr>`).join('') : '<tr><td colspan="5" class="empty">No incidents yet. Create one to get started.</td></tr>';
    $('incident-rows').querySelectorAll('tr[data-id]').forEach(row => row.addEventListener('click', () => selectIncident(row.dataset.id)));
  } catch (error) { $('incident-rows').innerHTML = `<tr><td colspan="5" class="empty">${escapeHtml(error.message)}</td></tr>`; }
}
async function selectIncident(id) {
  selectedIncident = incidents.find(i => i.id === id); currentInvestigation = null;
  if (!selectedIncident) return;
  $('detail-title').textContent = selectedIncident.title;
  $('detail-subtitle').textContent = `${selectedIncident.service_name} · ${selectedIncident.severity} · ${selectedIncident.status} · ${selectedIncident.id}`;
  $('detail-placeholder').classList.remove('hidden'); $('analysis-results').classList.add('hidden'); $('remediation-results').classList.add('hidden');
  $('run-investigation').disabled = false; $('get-remediation').disabled = false;
  $('incident-rows').querySelectorAll('tr').forEach(row => row.classList.toggle('selected', row.dataset.id === id));
  await loadActionQueue();
  $('detail-placeholder').querySelector('p').textContent = 'Incident selected. Run an investigation to gather evidence and hypotheses.';
}
function renderInvestigation(data) {
  currentInvestigation = data;
  $('detail-placeholder').classList.add('hidden'); $('analysis-results').classList.remove('hidden');
  $('hypotheses').innerHTML = (data.root_cause_hypotheses || []).map(h => `
    <div class="hypothesis-card"><div class="hypothesis-title"><span>${escapeHtml(h.title)}</span><span class="confidence">${Math.round((h.confidence_score || 0) * 100)}% confidence</span></div>
    <p>${escapeHtml(h.description || h.evidence_evaluation?.evaluation_summary || 'Evidence-based hypothesis.')}</p>
    <ul class="evidence-list">${(h.evidence_evaluation?.supporting_evidence || h.supporting_evidence || []).slice(0,5).map(e => `<li>${escapeHtml(e)}</li>`).join('')}</ul></div>`).join('') || '<div class="empty">No hypotheses produced.</div>';
  const q = data.evidence_quality || {};
  $('evidence-quality').innerHTML = `<div class="quality-score">${Math.round((q.quality_score || 0) * 100)}<small>%</small></div><div class="quality-meta">Completeness ${Math.round((q.completeness_score || 0)*100)}% · Freshness ${Math.round((q.freshness_score || 0)*100)}% · Relevance ${Math.round((q.relevance_score || 0)*100)}%<br>${(q.limitations || []).map(escapeHtml).join('<br>')}</div>`;
  $('evaluation').innerHTML = '<div class="quality-meta">Evaluation checks traceability and evidence coverage. Run “Generate guidance” to see the evaluation endpoint.</div>';
  $('detail-subtitle').textContent = `${selectedIncident.service_name} · ${data.analysis_source || 'analysis'} · ${data.root_cause_hypotheses?.length || 0} hypotheses`;
}
async function runInvestigation() {
  if (!selectedIncident) return;
  $('run-investigation').disabled = true; $('run-investigation').textContent = 'Investigating…';
  try {
    const data = await api(`/api/v1/investigations/incident/${selectedIncident.id}/multi-agent-analysis`);
    renderInvestigation(data); toast('Investigation completed.');
  } catch (error) { toast(error.message); }
  finally { $('run-investigation').disabled = false; $('run-investigation').textContent = 'Run investigation'; }
}
async function generateRemediation() {
  if (!selectedIncident) return;
  $('get-remediation').disabled = true; $('get-remediation').textContent = 'Generating…';
  try {
    const report = await api(`/api/v1/investigations/incident/${selectedIncident.id}/complete-analysis`);
    const data = report.remediation;
    const evaluation = report.evaluation;
    renderInvestigation(report.investigation);
    $('remediation-results').classList.remove('hidden');
    $('recommendations').innerHTML = (data.recommendations || []).map((group, index) => group.recommendations.map(rec => `
      <div class="recommendation-card"><div><div class="hypothesis-title"><span>${escapeHtml(group.hypothesis_title)}</span><span class="priority">${rec.priority} PRIORITY</span></div><p>${escapeHtml(rec.action)}</p><p>${escapeHtml(rec.rationale)}</p><ul class="evidence-list">${(rec.supporting_evidence || []).slice(0,4).map(e=>`<li>${escapeHtml(e)}</li>`).join('')}</ul><p>${(rec.limitations || []).map(escapeHtml).join(' · ')}</p></div><button class="secondary record-button" data-rec="${index}">Record for approval</button></div>`)).join('') || '<div class="empty">No recommendations.</div>';
    $('recommendations').querySelectorAll('button[data-rec]').forEach(button => button.addEventListener('click', () => recordRecommendation(data.recommendations[Number(button.dataset.rec)])));
    $('evaluation').innerHTML = [
      ['Evidence coverage', evaluation.evidence_coverage], ['Grounding ratio', evaluation.grounding_ratio],
      ['Contradiction awareness', evaluation.contradiction_awareness], ['Average confidence', evaluation.average_confidence],
      ['High-confidence conflicts', evaluation.high_confidence_with_contradictions],
    ].map(([label,value]) => `<div class="eval-row"><span>${label}</span><b>${typeof value === 'number' && value <= 1 ? `${Math.round(value*100)}%` : value}</b></div>`).join('') + `<p class="quality-meta">${(evaluation.evaluation_notes || []).map(escapeHtml).join('<br>')}</p>`;
    toast('Remediation guidance generated.');
  } catch (error) { toast(error.message); }
  finally { $('get-remediation').disabled = false; $('get-remediation').textContent = 'Generate guidance'; }
}
async function recordRecommendation(group) {
  const rec = group.recommendations[0];
  try {
    await api('/api/v1/remediation-actions/', {method:'POST', body:JSON.stringify({
      incident_id:selectedIncident.id, hypothesis_title:group.hypothesis_title,
      action:rec.action, category:rec.category, priority:rec.priority,
      rationale:rec.rationale, supporting_evidence:rec.supporting_evidence,
      limitations:rec.limitations,
    })});
    toast('Recommendation added to pending approval queue.'); await loadActionQueue();
  } catch (error) { toast(error.message); }
}
async function loadActionQueue() {
  if (!selectedIncident) return;
  try {
    const actions = await api(`/api/v1/remediation-actions/incident/${selectedIncident.id}`);
    $('action-count').textContent = actions.filter(a => !['SUCCEEDED','FAILED','INCONCLUSIVE','REJECTED'].includes(a.status)).length;
    $('remediation-queue').innerHTML = actions.length ? actions.map(a => {
      let controls = '';
      if (a.status === 'PENDING_APPROVAL') controls = `<button class="quiet" data-action="${a.id}" data-next="REJECTED">Reject</button><button class="secondary" data-action="${a.id}" data-next="APPROVED">Approve</button>`;
      else if (a.status === 'APPROVED') controls = `<button class="secondary" data-action="${a.id}" data-next="IN_PROGRESS">Start</button>`;
      else if (a.status === 'IN_PROGRESS') controls = `<button class="secondary" data-action="${a.id}" data-next="SUCCEEDED">Complete</button><button class="quiet" data-action="${a.id}" data-next="FAILED">Fail</button><button class="quiet" data-action="${a.id}" data-next="INCONCLUSIVE">Inconclusive</button>`;
      return `<div class="queue-item"><div><b>${escapeHtml(a.action)}</b><small>${escapeHtml(a.hypothesis_title)} · ${date(a.created_at)}</small><div class="queue-controls">${controls}</div></div><span class="state">${a.status}</span></div>`;
    }).join('') : '<div class="empty">No actions recorded for this incident.</div>';
    $('remediation-queue').querySelectorAll('button[data-action]').forEach(button => button.addEventListener('click', () => transitionAction(button.dataset.action, button.dataset.next)));
  } catch (error) { $('remediation-queue').innerHTML = `<div class="empty">${escapeHtml(error.message)}</div>`; }
}
async function searchRunbooks(event) {
  event.preventDefault(); $('runbook-answer').textContent = 'Searching runbooks…';
  try {
    const result = await api('/api/v1/runbooks/search', {method:'POST', body:JSON.stringify({query:$('runbook-query').value, service_name:selectedIncident?.service_name || null, top_k:5, generate_answer:true})});
    $('runbook-answer').textContent = `${result.answer}\n\nRetrieval: ${result.retrieval_method}\n\nSources:\n${result.results.map(r=>`• ${r.title} · section ${r.chunk_index+1} · score ${r.score}`).join('\n') || 'No sources matched.'}`;
  } catch (error) { $('runbook-answer').textContent = error.message; }
}
async function createIncident(event) {
  event.preventDefault(); const form = new FormData(event.currentTarget); const payload = Object.fromEntries(form.entries());
  try {
    await api('/api/v1/incidents/', {method:'POST', body:JSON.stringify(payload)});
    $('incident-dialog').close(); event.currentTarget.reset(); toast('Incident created.'); await loadIncidents();
  } catch (error) { toast(error.message); }
}

$('refresh').addEventListener('click', async () => { await Promise.all([loadIncidents(), loadHealth()]); toast('Workspace refreshed.'); });
$('new-incident').addEventListener('click', () => $('incident-dialog').showModal());
$('incident-form').addEventListener('submit', createIncident);
$('run-investigation').addEventListener('click', runInvestigation);
$('get-remediation').addEventListener('click', generateRemediation);
$('runbook-search').addEventListener('submit', searchRunbooks);
loadHealth(); loadIncidents();

async function transitionAction(actionId, nextStatus) {
  const payload = { status: nextStatus };
  if (nextStatus === 'APPROVED') {
    payload.approved_by = window.prompt('Approver name:');
    if (!payload.approved_by) return;
  }
  if (['SUCCEEDED','FAILED','INCONCLUSIVE'].includes(nextStatus)) {
    payload.outcome = window.prompt('Record the observed outcome:');
    if (!payload.outcome) return;
    const before = window.prompt('Before metrics as JSON (optional):', '{}');
    const after = window.prompt('After metrics as JSON (optional):', '{}');
    try { payload.before_metrics = JSON.parse(before || '{}'); payload.after_metrics = JSON.parse(after || '{}'); }
    catch { toast('Metrics must be valid JSON.'); return; }
  }
  try { await api(`/api/v1/remediation-actions/${actionId}`, {method:'PATCH', body:JSON.stringify(payload)}); toast(`Action moved to ${nextStatus}.`); await loadActionQueue(); }
  catch (error) { toast(error.message); }
}
