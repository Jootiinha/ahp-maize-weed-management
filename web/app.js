'use strict';

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const clone = value => structuredClone(value);
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const num = (value, digits = 2) => Number(value).toLocaleString('pt-BR', {maximumFractionDigits:digits, minimumFractionDigits:digits});
const pct = value => `${num(value * 100)}%`;
const colors = ['#267453', '#4b85b2', '#cc8538', '#986ca5', '#498e93', '#ad675c', '#768f3b', '#7776ab', '#8a7760', '#687f92'];
const titles = {inicio:'Visão geral', coleta:'Coleta de dados', questionarios:'Questionários', simulacao:'Simulação', resultados:'Resultados', versoes:'Versões e arquivos'};
const state = {bootstrap:null, snapshot:null, edit:null, dirty:false, unsaved:false, participant:0, group:'', criterion:0, indicator:'', reference:null, comparison:null, sourceAlternative:0, error:''};
let noticeTimer;

async function api(path, body, multipart = false) {
  const options = body === undefined ? {} : {method:'POST', headers:{'X-AHP-Client':'web'}};
  if (body !== undefined) {
    if (multipart) options.body = body;
    else { options.headers['Content-Type'] = 'application/json'; options.body = JSON.stringify(body); }
  }
  const response = await fetch(`/api/${path}`, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || `Falha HTTP ${response.status}`);
  return data;
}
async function action(work) {
  $('#busy').hidden = false;
  state.error = '';
  try { await work(); }
  catch (error) {state.error = error.message; render(); notify(error.message, true);}
  finally {$('#busy').hidden = true;}
}
function notify(message, error = false) {
  const node = $('#notice'); clearTimeout(noticeTimer);
  node.textContent = message; node.className = error ? 'error' : ''; node.hidden = false;
  noticeTimer = setTimeout(() => {node.hidden = true;}, error ? 12000 : 5000);
}
function load(snapshot, resetReference = true, saved = false) {
  state.snapshot = snapshot;
  const doc = snapshot.document;
  state.edit = {questions:clone(snapshot.questions), performance:clone(doc.data.performance), answers:clone(doc.data.collection_answers || {}), weights:clone(doc.weights), limits:clone(snapshot.config.eligibility), mode:doc.mode, name:doc.name, reason:'', provenance:Object.fromEntries((snapshot.sources||[]).map(r=>[r.key,Object.fromEntries(['classification','source','notes','reference_date','evidence'].map(f=>[f,r[f]||'']))])), documentary_reviews:clone(doc.data.documentary_reviews||{})};
  state.dirty = false; state.unsaved = !saved; state.participant = 0; state.group = ''; state.criterion = 0; state.indicator = ''; state.sourceAlternative=0; state.error = '';
  if (resetReference) {state.reference = snapshot; state.comparison = null;}
  render();
}
function payload() { return {document:state.snapshot.document, ...clone(state.edit), dirty:state.dirty}; }
function dirty() {state.dirty = true; state.error = ''; updateStatus();}
function updateStatus() {
  const node = $('#status');
  node.textContent = !state.snapshot ? 'Nenhum estudo aberto' : state.dirty ? 'Alterações não calculadas' : state.snapshot.document.draft ? (state.unsaved ? 'Coleta em rascunho · não salva' : 'Rascunho salvo') : (state.unsaved ? 'Cálculo disponível · não salvo' : 'Versão salva');
  node.className = `badge ${state.dirty || state.unsaved ? 'amber' : 'green'}`;
}
function page() {return titles[location.hash.slice(1)] ? location.hash.slice(1) : 'inicio';}
function go(target) { if (page() === target) render(); else location.hash = target; }
function heading(title, description, actions = '') {return `<div class="page-head"><div><div class="eyebrow">${state.snapshot ? esc(state.snapshot.config.definition.title) : 'Análise multicritério'}</div><h1>${title}</h1><p class="muted">${description}</p></div>${actions ? `<div class="actions">${actions}</div>` : ''}</div>`;}
function button(label, actionName, primary = false, extra = '') {return `<button ${primary ? 'class="primary"' : ''} data-action="${actionName}" ${extra}>${label}</button>`;}
function card(title, content, extra = '') {return `<section class="card"><div class="card-head"><h2>${title}</h2>${extra}</div>${content}</section>`;}
function table(headers, rows) {return `<div class="table-wrap"><table><thead><tr>${headers.map(h => `<th>${esc(h)}</th>`).join('')}</tr></thead><tbody>${rows.map(row => `<tr>${row.map(cell => `<td>${cell}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;}
function metric(label, value, detail) {return `<div class="metric"><span>${label}</span><strong>${value}</strong><small>${detail}</small></div>`;}
function warnings(items) {return items.length ? `<details class="alert"><summary>${items.length} aviso(s) de dados e metodologia</summary><ul>${items.map(w => `<li>${esc(w)}</li>`).join('')}</ul></details>` : '';}
function needStudy() {return `<section class="card empty"><h2>Abra um estudo para continuar</h2><p>Importe seus dados ou comece uma coleta a partir do YAML.</p>${button('Ir para visão geral', 'home', true)}</section>`;}
function uploadBox() {return `<div class="upload-card"><h3>Importar um arquivo</h3><p class="hint spaced">Planilha Excel, cenário JSON ou definição YAML.</p><label for="upload" class="hint">Arquivo do estudo</label><input class="file-input" id="upload" type="file" accept=".xlsx,.xlsm,.json,.yaml,.yml"><p class="hint">Até 32 MB · O arquivo original é preservado.</p></div>`;}
function library() {
  const saved = state.bootstrap?.saved || [];
  return saved.length ? saved.map(doc => `<div class="version"><div><strong>${esc(doc.name)}</strong><small>${new Date(doc.created_utc).toLocaleString('pt-BR')} · ${doc.draft ? 'Rascunho' : doc.mode === 'computed' ? 'Indicadores recalculados' : 'Julgamentos registrados'}</small></div>${button('Abrir', 'open', false, `data-id="${esc(doc.id)}"`)}</div>`).join('') : '<p class="muted hint">Nenhuma versão salva neste computador. Suas versões aparecerão aqui.</p>';
}
function overview() {
  let content = heading('Estudos e cenários', 'Colete dados, compare alternativas e acompanhe suas versões.');
  if (!state.snapshot) {
    content += `<section class="hero"><div><h2>Começar um estudo</h2><p>Use a estrutura do seu estudo no YAML ou traga os dados que você já coletou.</p></div><div class="actions">${button('Novo estudo pelo YAML', 'new', true)}${state.bootstrap?.workbook_available ? button('Importar planilha do projeto','project') : ''}</div></section>`;
    content += `<div class="grid two">${card('Seus arquivos', uploadBox())}${card('Como funciona', `<ol class="flow-list">${[['Defina o estudo','Participantes, alternativas e critérios no YAML.'],['Registre a coleta','Indicadores, escolhas e justificativas.'],['Explore cenários','Mude premissas e confira o ranking.'],['Salve uma versão','Exporte o cenário e reproduza pela CLI.']].map((x,i) => `<li><span class="flow-num">0${i+1}</span><div>${x[0]}<small>${x[1]}</small></div></li>`).join('')}</ol>`)}</div>`;
  } else {
    const {config:c, document:d, result:r} = state.snapshot;
    content = heading('Visão geral do estudo', esc(d.name), `${button('Coletar dados','collect')}${button('Explorar cenários','simulate',true)}`);
    content += `<div class="grid four spaced">${metric('Participantes', c.participants.length, 'Pesos configuráveis')}${metric('Alternativas',c.alternatives.length,'Tecnologias em comparação')}${metric('Critérios',c.criteria.length,`${c.indicators.length} indicadores de desempenho`)}${metric('Comparações por participante',c.question_specs.length,'Todas disponíveis no questionário')}</div>`;
    content += `<div class="grid two">${card('Estrutura da decisão', `<div class="hierarchy">${c.definition.criteria.map(k => `<div class="hierarchy-row"><strong>${esc(k.label)}</strong><small>${k.indicators.map(s=>esc(s.label)).join(' · ')}</small></div>`).join('')}</div>`)}${card('Resultado da última versão calculada', r ? bars(r.results.at(-1).priorities,c.alternatives) : '<p class="muted">A coleta ainda não foi concluída. Nenhum ranking é apresentado para dados incompletos.</p>', r ? '<a href="#resultados">Ver resultados →</a>' : '<a href="#coleta">Continuar coleta →</a>')}</div>`;
    content += warnings(r ? r.warnings : d.data.warnings || []);
    content += card('Abrir outro estudo', `<div class="actions spaced">${button('Novo estudo pelo YAML','new')}${state.bootstrap?.workbook_available ? button('Importar planilha do projeto','project') : ''}</div>${uploadBox()}`);
  }
  return content + card('Versões locais',library()) + warnings(state.bootstrap?.warnings || []);
}
function performance(editable) {
  const c = state.snapshot.config;
  return table(['Indicador / unidade', ...c.alternatives], c.indicators.map((s,i) => [`<strong>${esc(s.name)}</strong><small>${esc(s.unit)} · ${s.benefit ? 'Maior é melhor' : 'Menor é melhor'}</small>`, ...c.alternatives.map((a,j) => editable ? `<input type="number" step="any" min="0" ${s.unit==='%' ? 'max="100"' : ''} aria-label="${esc(s.name)} — ${esc(a)}" data-perf="${i},${j}" value="${esc(state.edit.performance[i][j])}">` : (state.edit.performance[i][j] == null ? '<span class="muted">Pendente</span>' : num(state.edit.performance[i][j],4)))]));
}
function provenanceForm() {
  const {config:c, sources=[]} = state.snapshot;
  const fields=[['classification','Classificação'],['source','Fonte e data de obtenção'],['notes','Premissas, método e limitações'],['reference_date','Data-base / referência temporal'],['evidence','Arquivo, documento ou registro de evidência']];
  return card('Origem dos indicadores', `<p class="hint spaced">${c.provenance?.required ? 'Classificação, fonte e premissas são obrigatórias para concluir a coleta.' : 'Registre como cada valor foi obtido.'} Os registros importados permanecem preservados; alterações ficam nesta versão.</p><label for="source-alternative">Alternativa</label><select id="source-alternative">${c.alternatives.map((a,i)=>`<option value="${i}" ${i===state.sourceAlternative?'selected':''}>${esc(a)}</option>`).join('')}</select><div class="source-editor">${sources.filter(r=>r.alternative===state.sourceAlternative).map(r=>`<details class="source-record"><summary>${esc(c.indicators.find(i=>i.id===r.indicator)?.name || r.indicator)} · ${r.value_status==='scenario'?'Valor simulado · ':''}${esc(state.edit.provenance[r.key]?.classification||'Origem pendente')}</summary>${r.value_status==='scenario'?`<p class="alert info">Valor alterado no cenário. O valor da fonte (${esc(r.original_value)}) e sua classificação permanecem preservados nos registros originais.</p>`:''}${fields.map(([field,label])=>{const value=state.edit.provenance[r.key]?.[field]||'';const attrs=`data-sourcekey="${esc(r.key)}" data-sourcefield="${field}" aria-label="${esc(label)} · ${esc(r.key)}"`;return `<div class="field"><label>${esc(label)}</label>${field==='classification'&&c.provenance?.classifications?.length?`<select ${attrs}><option value="">Selecione…</option>${c.provenance.classifications.map(v=>`<option ${value===v?'selected':''}>${esc(v)}</option>`).join('')}</select>`:`<textarea ${attrs} rows="2">${esc(value)}</textarea>`}</div>`;}).join('')}</details>`).join('')}</div>`);
}
function documentaryForm() {
  const rows=state.snapshot.documentary_reviews||[];
  if(!rows.length)return '';
  return card('Reconciliação documental', `<p class="hint spaced">As declarações abaixo divergem entre a fonte e o relato do pesquisador. Registrar uma reconciliação não comprova validade experimental nem altera a planilha.</p>${rows.map(r=>{const review=state.edit.documentary_reviews[r.id]||{};return `<details class="source-record"><summary>${esc(r.topic)} · ${review.status==='documented'?'Reconciliação registrada':'Pendente'}</summary><p class="hint">Fonte (${esc(r.source_location)}): ${esc(r.source_statement)}</p><p class="hint spaced">Relato do pesquisador: ${esc(r.researcher_statement)}</p><div class="field"><label>Estado</label><select data-reviewkey="${esc(r.id)}" data-reviewfield="status" aria-label="Estado · ${esc(r.topic)}"><option value="pending">Pendente</option><option value="documented" ${review.status==='documented'?'selected':''}>Reconciliação documentada (declaração do responsável)</option></select></div>${[['decision','Decisão e classificação adotada'],['reviewer','Responsável pela reconciliação'],['date','Data (AAAA-MM-DD)'],['evidence','Documento ou evidência que fundamenta a decisão'],['notes','Ressalvas e limitações']].map(([field,label])=>`<div class="field"><label>${label}</label><${field==='date'?'input type="date"':'textarea rows="2"'} data-reviewkey="${esc(r.id)}" data-reviewfield="${field}" aria-label="${esc(label)} · ${esc(r.topic)}" ${field==='date'?`value="${esc(review[field])}">`:`>${esc(review[field])}</textarea>`}</div>`).join('')}</details>`;}).join('')}`);
}
function eligibilityFields() {
  return Object.entries(state.edit.limits).map(([k,v])=>`<div class="field"><label for="limit-${esc(k)}">${esc(k==='min_control'?'Controle mínimo (%)':k==='max_damage'?'Dano máximo à cultura (%)':k)}</label><input id="limit-${esc(k)}" data-limit="${esc(k)}" type="number" min="0" max="100" step="any" value="${esc(v)}"></div>`).join('') || '<p class="hint">Sem filtro agronômico configurado. A elegibilidade não será avaliada.</p>';
}
function collect() {
  const {config:c,document:d} = state.snapshot;
  const answers = state.edit.answers;
  const fields = (c.definition.questions || []).map(q => {
    let input;
    const attrs = `id="answer-${esc(q.id)}" data-answer="${esc(q.id)}" ${q.required ? 'aria-required="true"' : ''}`;
    if (q.type === 'select' || q.type === 'boolean') {
      const options = q.type === 'boolean' ? [[true,'Sim'],[false,'Não']] : q.options.map(v => [v,v]);
      input = `<select ${attrs}><option value="">Selecione…</option>${options.map(([v,label]) => `<option value="${esc(v)}" ${answers[q.id] === v ? 'selected' : ''}>${esc(label)}</option>`).join('')}</select>`;
    } else if (q.type === 'number') input = `<input ${attrs} type="number" step="any" ${q.min != null ? `min="${q.min}"` : ''} ${q.max != null ? `max="${q.max}"` : ''} value="${esc(answers[q.id])}">`;
    else input = `<textarea ${attrs} rows="2">${esc(answers[q.id])}</textarea>`;
    return `<div class="field"><label for="answer-${esc(q.id)}">${esc(q.label)} ${q.unit ? `<span class="optional">(${esc(q.unit)})</span>` : ''}${q.required ? ' *' : ''}</label>${input}</div>`;
  }).join('');
  return heading('Coleta de dados', 'Preencha os dados do estudo e confira os indicadores. As alterações são mantidas ao navegar entre as telas.', button('Ir para questionários','questions',true))
    + card('Definição da coleta', '<details><summary>Atualizar perguntas e regras pelo YAML</summary><p class="hint spaced">Cria uma nova versão, mantendo as respostas existentes. Adota perguntas, exigências de fonte e limites iniciais quando ausentes. Hierarquia e participantes são preservados.</p><label for="collection-reason">Motivo</label><input id="collection-reason" placeholder="Ex.: completar a coleta do estudo original"><div class="actions spaced"></div>'+button('Aplicar definição de coleta','collection')+'</details>')
    + card('Perguntas de caracterização', fields || '<p class="muted">Este YAML não define perguntas de caracterização.</p>')
    + card('Indicadores de desempenho', performance(d.draft || state.edit.mode === 'computed'), `<span class="badge">${d.draft ? 'Coleta inicial' : state.edit.mode === 'computed' ? 'Editável no cenário' : 'Fonte de referência'}</span>`)
    + (!d.draft && state.edit.mode === 'recorded' ? '<p class="hint spaced">Para simular mudanças nos indicadores, selecione “Recalcular pelos indicadores” na tela de simulação.</p>' : '')
    + card('Regras agronômicas', eligibilityFields())
    + provenanceForm() + documentaryForm()
    + card('Participantes do estudo', table(['ID estável','Participante','Peso'], c.participant_ids.map((id,i) => [esc(id),esc(c.participants[i]),num(state.edit.weights[i])])) + '<details class="spaced"><summary>Atualizar participantes pelo questionario.yaml</summary><p class="hint spaced">As respostas existentes são associadas pelo ID. Novos participantes começam sem respostas; remoções são preservadas no histórico.</p><label for="roster-reason">Motivo da mudança</label><input id="roster-reason" placeholder="Ex.: inclusão de uma nova participante"><div class="actions spaced"></div>' + button('Aplicar participantes do YAML','roster') + '</details>')
    + (d.data.farm?.length ? card('Caracterização importada', table(['Campo','Valor','Origem'],d.data.farm.map(r=>[esc(r.campo),esc(r.valor),esc(r.cell)]))) : '')
    + (d.data.sources?.length ? card('Fontes e premissas dos indicadores', `<details><summary>Consultar ${d.data.sources.length} registros de origem</summary>${table(['Alternativa','Indicador','Classificação','Fonte / observação'],d.data.sources.map(r=>[esc(c.alternatives[r.alternative]),esc(r.indicator),esc(r.classification),`${esc(r.source)}<small>${esc(r.notes)}</small>`]))}</details>`) : '');
}
function questionnaires() {
  const c = state.snapshot.config;
  const rows = state.edit.questions[state.participant];
  const groups = [...new Set(rows.map(r => r.Grupo))];
  const visible = rows.map((r,i)=>[r,i]).filter(([r])=>!state.group || r.Grupo === state.group);
  const answered = rows.filter(r=>r.Escolha != null && r.Intensidade != null).length;
  let previousGroup;
  return `<section class="questionnaire-page">
    <header class="questionnaire-heading"><h1>Questionários</h1><a href="#simulacao">Simulação →</a></header>
    <div class="toolbar"><div class="participant-tabs" role="group" aria-label="Participantes">${c.participants.map((p,i) => `<button data-action="participant" data-index="${i}" ${i===state.participant ? 'class="active" aria-pressed="true"' : 'aria-pressed="false"'}>${esc(p)}</button>`).join('')}</div><select id="question-group" aria-label="Filtrar grupo de questões"><option value="">Todos os grupos</option>${groups.map(g=>`<option ${g===state.group ? 'selected' : ''}>${esc(g)}</option>`).join('')}</select></div>
    <div class="questionnaire-meta"><span><span id="answered">${answered}</span> de ${rows.length} respondidas${state.group ? ` · ${visible.length} questões neste grupo` : ''}</span><span>1 = igualdade · 2–9 = preferência crescente</span></div>
    ${state.edit.mode === 'computed' ? `<p class="alert info">Recálculo por indicadores: apenas as ${c.preference_count} comparações de critérios e subcritérios são editáveis. As demais mostram o registro original.</p>` : ''}
    <div id="question-list">${visible.map(([r,i]) => {
      const locked = state.edit.mode === 'computed' && c.question_specs[i].kind === 'alternatives';
      const groupHeading = previousGroup !== r.Grupo;
      previousGroup = r.Grupo;
      return `${groupHeading ? `<div class="question-group-heading"><h2>${esc(r.Grupo)}</h2><span>Preferência</span><span>Intensidade</span></div>` : ''}
        <article class="question compact-question">
          <div class="question-line">
            <span class="question-id">${esc(r.Questão)}</span>
            <div class="question-pair"><span><small>A</small>${esc(r['Opção A'])}</span><span><small>B</small>${esc(r['Opção B'])}</span></div>
            <label class="question-choice"><span>Preferência</span><select id="choice-${i}" aria-label="${esc(r.Questão)}: elemento preferido" data-question="${i}" data-qfield="Escolha" ${locked?'disabled':''}><option value="">Pendente</option>${[['A','A'],['Igual','Igual'],['B','B']].map(([v,label])=>`<option value="${v}" ${r.Escolha===v?'selected':''}>${label}</option>`).join('')}</select></label>
            <label class="question-intensity"><span>Intensidade</span><select id="intensity-${i}" aria-label="${esc(r.Questão)}: intensidade de Saaty" data-question="${i}" data-qfield="Intensidade" ${locked || r.Escolha==='Igual' ? 'disabled':''}><option value="">—</option>${Array.from({length:9},(_,k)=>k+1).map(k=>`<option value="${k}" ${r.Intensidade===k?'selected':''}>${k}</option>`).join('')}</select></label>
          </div>
          <details class="question-note"><summary><span class="note-preview">${esc(r.Justificativa || 'Adicionar justificativa')}</span><span class="note-open-label">Justificativa</span><span class="note-action">${r.Justificativa ? 'Editar' : ''}</span></summary><textarea id="reason-${i}" aria-label="Justificativa de ${esc(c.participants[state.participant])}, ${esc(r.Questão)}" data-question="${i}" data-qfield="Justificativa" rows="2">${esc(r.Justificativa)}</textarea></details>
          ${locked ? '<span class="readonly question-locked">Registro preservado · comparação recalculada no cenário</span>' : ''}
        </article>`;
    }).join('')}</div>
  </section>`;
}
function simulation() {
  const e = state.edit, c = state.snapshot.config;
  return heading('Simule uma nova decisão', 'Mude uma premissa por vez, registre o motivo e compare com a referência aberta.',button('Calcular cenário','calculate',true))
    + card('Como calcular as comparações', `<label for="mode">Base do cálculo</label><select id="mode"><option value="recorded" ${e.mode==='recorded'?'selected':''}>Manter julgamentos registrados</option><option value="computed" ${e.mode==='computed'?'selected':''}>Recalcular pelos indicadores</option></select><p class="hint">${e.mode==='computed' ? 'Mantém as preferências dos critérios e subcritérios; recalcula as alternativas com a regra do estudo. Julgamentos originais são preservados.' : 'Usa as escolhas registradas no questionário. Indicadores completos são necessários para validação e elegibilidade.'}</p>`)
    + card('Indicadores do cenário', performance(state.snapshot.document.draft || e.mode === 'computed'))
    + `<div class="grid two">${card('Pesos dos participantes', c.participants.map((p,i)=>`<div class="field"><label for="weight-${i}">${esc(p)}</label><input id="weight-${i}" data-weight="${i}" type="number" min="0" step="0.1" value="${esc(e.weights[i])}"></div>`).join('')+'<p class="hint">Os pesos são normalizados no cálculo. Peso zero exclui a contribuição do participante.</p>')}${card('Identificação do cenário', `<div class="field"><label for="scenario-name">Nome</label><input id="scenario-name" data-edit="name" value="${esc(e.name)}"></div><div class="field"><label for="scenario-reason">Motivo e premissas</label><textarea id="scenario-reason" data-edit="reason" placeholder="Descreva o que deseja avaliar…">${esc(e.reason)}</textarea></div>${eligibilityFields()}`)}</div>`
    + `<div class="actions">${button('Calcular cenário','calculate',true)}${button('Salvar como rascunho','draft')}</div><p class="hint">Simulações não representam novas medições nem validações dos participantes. O cálculo não modifica o artigo científico.</p>`;
}
function bars(values, labels) {
  const max = Math.max(...values, 0.01);
  return values.map((v,i)=>[v,i]).sort((a,b)=>b[0]-a[0]).map(([v,i])=>`<div class="bar-row"><span>${esc(labels[i])}</span><span class="bar-track"><svg viewBox="0 0 100 20" preserveAspectRatio="none" aria-hidden="true"><rect width="${v/max*100}" height="20" fill="${colors[i%colors.length]}"></rect></svg></span><strong>${pct(v)}</strong></div>`).join('');
}
function curve(xs, series, labels, xlabel='Peso do critério (%)') {
  const minX = Math.min(...xs), maxX = Math.max(...xs), maxY = Math.max(...series.flat(),0.01)*1.1;
  const px = x => 48+(x-minX)/(maxX-minX || 1)*540, py = y => 230-y/maxY*205;
  const svg = `<svg class="chart" viewBox="0 0 620 280" role="img" aria-label="Curvas de sensibilidade"><title>Prioridade das alternativas em função de ${esc(xlabel)}</title>${[0,.25,.5,.75,1].map(f=>`<line class="axis" x1="48" x2="588" y1="${py(f*maxY)}" y2="${py(f*maxY)}"/><text x="7" y="${py(f*maxY)+4}">${num(f*maxY*100,0)}%</text><text text-anchor="middle" x="${48+540*f}" y="251">${num(minX+(maxX-minX)*f,1)}</text>`).join('')}${labels.map((_,i)=>`<polyline class="line" stroke="${colors[i%colors.length]}" points="${xs.map((x,j)=>`${px(x)},${py(series[j][i])}`).join(' ')}"/>`).join('')}<text text-anchor="middle" x="318" y="274">${esc(xlabel)}</text></svg>`;
  return svg + `<div class="legend">${labels.map((label,i)=>`<span><svg width="9" height="9" aria-hidden="true"><rect width="8" height="8" fill="${colors[i%colors.length]}"/></svg> ${esc(label)}</span>`).join('')}</div>`;
}
function results() {
  const {config:c, result:r} = state.snapshot;
  if (!r) return heading('Resultados', 'Conclua a coleta e calcule um cenário para visualizar o ranking.') + card('Coleta em andamento','<p class="muted">Nenhum resultado é apresentado para uma versão em rascunho.</p>'+button('Continuar coleta','collect',true));
  const collective = r.results.at(-1), baseline = state.comparison || state.reference;
  const previous = baseline?.result?.results.at(-1)?.priorities;
  const sorted = collective.priorities.map((p,i)=>[p,i]).sort((a,b)=>b[0]-a[0]);
  const maxCR = Math.max(...r.results.flatMap(p=>p.matrices.map(m=>m.cr)));
  let html = heading('Resultados e sensibilidade','Prioridades relativas do AHP, calculadas com os dados desta versão.',button('Salvar versão','save',true));
  html += `<div class="grid three spaced">${metric('Maior prioridade',esc(c.alternatives[sorted[0][1]]),pct(sorted[0][0]))}${metric('Maior razão de consistência',pct(maxCR),maxCR<=c.consistency_limit?'Dentro do limite configurado':'Revisão dos julgamentos necessária')}${metric('Elegibilidade',Object.keys(c.eligibility).length?`${r.eligible.filter(Boolean).length} / ${c.alternatives.length}`:'Não avaliada',Object.keys(c.eligibility).length?'Verificação dos limites da versão':'Sem filtro configurado')}</div>`;
  html += warnings(r.warnings);
  html += `<div class="grid two">${card('Ranking coletivo',bars(collective.priorities,c.alternatives))}${card('Comparação com a referência',table(['Alternativa','Atual','Referência','Diferença'], sorted.map(([p,i])=>[esc(c.alternatives[i]),pct(p),previous&&baseline.config.alternatives.join('|')===c.alternatives.join('|')?pct(previous[i]):'—',previous&&baseline.config.alternatives.join('|')===c.alternatives.join('|')?`${p-previous[i]>=0?'+':''}${num((p-previous[i])*100)} p.p.`:'—']))+`<p class="hint">${esc(baseline?.document?.name || 'Sem referência')}</p><label for="compare-version" class="hint">Comparar com versão salva</label><select id="compare-version"><option value="">Referência aberta ao iniciar</option>${(state.bootstrap?.saved||[]).filter(d=>!d.draft).map(d=>`<option value="${esc(d.id)}" ${state.comparison?.document.id===d.id?'selected':''}>${esc(d.name)} · ${new Date(d.created_utc).toLocaleString('pt-BR')}</option>`).join('')}</select>`)}</div>`;
  html += card('Rankings individuais e elegibilidade',table(['Alternativa',...c.participants,'Coletivo','Elegível'],sorted.map(([p,i])=>[esc(c.alternatives[i]),...r.results.slice(0,-1).map(x=>pct(x.priorities[i])),pct(p),!Object.keys(c.eligibility).length?'Sem filtro':r.eligible[i]?'<span class="check">Sim</span>':'<span class="fail">Não</span>'])));
  html += `<div class="grid two">${card('Pesos dos critérios', bars(collective.criteria,c.criteria))}${card('Pesos globais dos subcritérios',bars(collective.global,c.indicators.map(s=>s.name)))}</div>`;
  const sensitivity = r.sensitivity.criteria[state.criterion];
  if (sensitivity) {
    const indexes = sensitivity.weights.map((_,i)=>i).filter(i=>i%10===0 || i===sensitivity.weights.length-1);
    html += card('Sensibilidade aos critérios', `<label for="criterion">Critério em variação</label><select id="criterion">${c.criteria.map((k,i)=>`<option value="${i}" ${i===state.criterion?'selected':''}>${esc(k)}</option>`).join('')}</select><p class="hint spaced">Os demais pesos são redistribuídos proporcionalmente. Extremos: 0% a 100%.</p>${curve(indexes.map(i=>sensitivity.weights[i]*100),indexes.map(i=>sensitivity.priorities[i]),c.alternatives)}${table(['Intervalo do peso','Alternativa líder'],sensitivity.leadership.map(s=>[`${pct(s.start)} a ${pct(s.end)}`,esc(c.alternatives[s.leader])]))}<details><summary>Pontos de cruzamento entre alternativas</summary>${table(['Peso','Alternativas'],sensitivity.crossings.map(s=>[pct(s.weight),s.pair.map(i=>esc(c.alternatives[i])).join(' / ')]))}</details><details><summary>Variações relativas de ±10% e ±20%</summary>${table(['Variação','Peso',...c.alternatives],sensitivity.relative.map(s=>[`${num((s.factor-1)*100,0)}%`,pct(s.weight),...s.priorities.map(pct)]))}</details>`);
  }
  const indicatorGroups = [...new Set(r.sensitivity.indicators.map(s=>`${s.indicator}|${s.alternative}`))];
  if (indicatorGroups.length) {
    const selected = indicatorGroups.includes(state.indicator) ? state.indicator : indicatorGroups[0];
    const scenarios = r.sensitivity.indicators.filter(s=>`${s.indicator}|${s.alternative}`===selected).sort((a,b)=>a.value-b.value);
    const spec = c.indicators.find(s=>s.id===scenarios[0].indicator);
    html += card('Sensibilidade aos indicadores',`<label for="indicator-sensitivity">Indicador e alternativa</label><select id="indicator-sensitivity">${indicatorGroups.map(key=>{const [id,a]=key.split('|');const s=c.indicators.find(s=>s.id===id);return `<option value="${esc(key)}" ${key===selected?'selected':''}>${esc(s?.name || (id==='maintenance'?'Manutenção':id==='depreciation'?'Depreciação':id))} · ${esc(c.alternatives[a])}</option>`;}).join('')}</select><p class="hint spaced">Análise complementar: recalcula a matriz afetada pelos indicadores, inclusive quando a referência usa julgamentos registrados.</p>${curve(scenarios.map(s=>s.value),scenarios.map(s=>s.priorities),c.alternatives,`Valor (${spec?.unit || 'BRL/ha'})`)}${table(['Valor',...c.alternatives,'Inelegíveis'],scenarios.map(s=>[num(s.value,4),...s.priorities.map(pct),s.eligible.map((ok,i)=>ok?null:esc(c.alternatives[i])).filter(Boolean).join(', ') || 'Nenhuma']))}`);
  }
  html += card('Influência dos participantes',`<details><summary>Exclusão individual e variação dos pesos</summary>${table(['Cenário',...c.alternatives],r.sensitivity.participants.map(s=>[esc(s.scenario.replace('exclude ','Sem ')),...s.priorities.map(pct)]))}</details>`);
  html += card('Consistência das matrizes',`<details><summary>Consultar razões de consistência por participante e grupo</summary>${table(['Perfil','Matriz','RC','Situação'],r.results.flatMap((p,i)=>p.matrices.map((m,j)=>[esc(c.participants[i]||'Coletivo'),esc(c.question_specs.find(q=>q.matrix===c.matrix_layout[j]?.id)?.group || j+1),pct(m.cr),m.by_construction?'Por construção':m.cr<=c.consistency_limit?'Dentro do limite':'Revisar julgamentos'])))}</details>`);
  return html;
}
function versions() {
  const d = state.snapshot.document;
  return heading('Versões e arquivos','Salve a coleta parcial ou uma versão calculada. Cada gravação preserva as versões anteriores.')
    + card('Versão em trabalho',`<h3>${esc(d.name)}</h3><p class="hint spaced">${d.draft?'Coleta parcial':d.mode==='computed'?'Alternativas recalculadas pelos indicadores':'Julgamentos registrados'} · ${new Date(d.created_utc).toLocaleString('pt-BR')}</p><div class="actions">${state.dirty || d.draft ? button('Salvar rascunho','draft',true) : button('Salvar versão local','save',true)}${button('Baixar JSON da versão','json')}${state.snapshot.result?button('Baixar ranking CSV','csv'):''}${button('Usar como referência de comparação','reference')}</div><p class="hint">Downloads representam a versão ${d.id.slice(0,8)}. ${state.dirty?'Salve um rascunho ou recalcule para incluir as alterações da tela.':'O JSON pode ser reaberto e processado pela CLI.'}</p>`)
    + card('Biblioteca local',library())
    + card('Origem e rastreabilidade',`<p><strong>${esc(d.source.filename)}</strong></p><p class="source-hash">SHA-256: ${esc(d.source.sha256)}</p><p class="source-hash">Versão: ${esc(d.id)}<br>Versão anterior: ${esc(d.parent_id || 'Nenhuma')}</p><details><summary>Definição YAML congelada nesta versão</summary><pre class="source-hash">${esc(JSON.stringify(d.data.definition,null,2))}</pre></details>`)
    + card('Histórico de alterações',`<div class="history">${[...d.history,d].reverse().map(v=>`<details><summary>${esc(v.name)} · ${new Date(v.created_utc).toLocaleString('pt-BR')}</summary><p>${esc(v.reason)}</p><pre>${esc(JSON.stringify(v.changes,null,2))}</pre></details>`).join('')}</div>`)
    + (d.retired_participants?.length ? card('Participantes arquivados',table(['ID','Nome','Arquivado em'],d.retired_participants.map(p=>[esc(p.id),esc(p.label),esc(new Date(p.retired_utc).toLocaleString('pt-BR'))]))) : '');
}
function render() {
  const current = page();
  $$('nav a').forEach(link=>{link.classList.toggle('active',link.dataset.page===current); if(link.dataset.page===current)link.setAttribute('aria-current','page');else link.removeAttribute('aria-current');});
  $('#breadcrumb').textContent = titles[current]; updateStatus();
  const view = current==='inicio' ? overview() : !state.snapshot ? needStudy() : ({coleta:collect,questionarios:questionnaires,simulacao:simulation,resultados:results,versoes:versions}[current])();
  $('#main').innerHTML = (state.error?`<div role="alert" class="alert error">${esc(state.error)}</div>`:'')+(state.dirty&&current!=='inicio'?'<div class="alert info">Há alterações em andamento. Recalcule para atualizar os resultados ou salve um rascunho para continuar depois.</div>':'')+view;
}
function allowReplacement() {
  if (!state.dirty && !state.unsaved) return Promise.resolve(true);
  const dialog = $('#discard-dialog'); dialog.returnValue=''; dialog.showModal();
  return new Promise(resolve=>{
    $('#cancel-discard').onclick=()=>dialog.close('cancel');
    $('#confirm-discard').onclick=()=>dialog.close('open');
    dialog.onclose=()=>resolve(dialog.returnValue==='open');
  });
}
function download(filename, content, type) {
  const url = URL.createObjectURL(new Blob([content],{type}));
  const link = document.createElement('a');link.href=url;link.download=filename;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
async function refreshLibrary() {state.bootstrap=await api('bootstrap');}
$('#main').addEventListener('click', async event => {
  const btn = event.target.closest('[data-action]'); if (!btn) return;
  const name = btn.dataset.action;
  const navigation = {home:'inicio',collect:'coleta',questions:'questionarios',simulate:'simulacao'};
  if(navigation[name]){go(navigation[name]);return;}
  if(name==='participant'){state.participant=Number(btn.dataset.index);render();return;}
  if(['new','project','open'].includes(name) && !await allowReplacement()) return;
  await action(async()=>{
    if(name==='new'){load(await api('new',{}));go('coleta');}
    if(name==='project'){load(await api('import',{project:true}));go('inicio');notify('Planilha importada. Os dados originais foram preservados.');}
    if(name==='open'){load(await api(`scenarios/${btn.dataset.id}`),true,true);go('inicio');}
    if(name==='calculate'){load(await api('calculate',payload()),false);go('resultados');notify('Cenário calculado. Salve a versão para manter o resultado.');}
    if(name==='draft'){load(await api('draft',payload()),false,true);await refreshLibrary();render();notify('Rascunho salvo com as alterações da tela.');}
    if(name==='save'){
      if(state.dirty) throw new Error('Recalcule o cenário ou salve um rascunho para incluir as alterações.');
      await api('save',{document:state.snapshot.document});state.unsaved=false;await refreshLibrary();render();notify('Versão salva na biblioteca local.');
    }
    if(name==='collection'){
      const reason=$('#collection-reason').value;
      load(await api('collection-definition',{...payload(),collection_reason:reason}),false,true);await refreshLibrary();render();notify('Definição atualizada. Confira os campos pendentes e as regras agronômicas.');
    }
    if(name==='roster'){
      const reason = $('#roster-reason').value;
      load(await api('participants',{...payload(),roster_reason:reason}),false,true);await refreshLibrary();render();notify('Participantes atualizados. Novos questionários estão disponíveis.');
    }
    if(name==='reference'){if(state.dirty)throw new Error('Calcule ou salve o rascunho antes de trocar a referência.');state.reference=clone(state.snapshot);state.comparison=null;notify('Esta versão é a nova referência de comparação.');}
    if(name==='json') {if(state.dirty)throw new Error('Salve o rascunho ou recalcule antes de baixar o JSON atualizado.');download(`${state.snapshot.document.id}.json`,JSON.stringify(state.snapshot.document,null,2),'application/json');}
    if(name==='csv') {
      if(state.dirty)throw new Error('Recalcule para exportar o ranking atualizado.');
      const p=state.snapshot.result.results.at(-1).priorities;
      const quote=value=>`"${String(value).replaceAll('"','""')}"`;
      const csv=[['Alternativa','Prioridade (%)'],...p.map((v,i)=>[state.snapshot.config.alternatives[i],num(v*100,6)])].map(row=>row.map(quote).join(';')).join('\r\n');
      download('ranking.csv','\ufeff'+csv,'text/csv;charset=utf-8');
    }
  });
});
$('#main').addEventListener('input', event => {
  const el=event.target;
  if(el.dataset.sourcekey){state.edit.provenance[el.dataset.sourcekey][el.dataset.sourcefield]=el.value;dirty();}
  if(el.dataset.reviewkey){const review=state.edit.documentary_reviews[el.dataset.reviewkey] ||= {};review[el.dataset.reviewfield]=el.value;dirty();}
  if(el.dataset.edit){state.edit[el.dataset.edit]=el.value;dirty();}
  if(el.dataset.weight!==undefined){state.edit.weights[+el.dataset.weight]=el.value===''?null:Number(el.value);dirty();}
  if(el.dataset.limit){state.edit.limits[el.dataset.limit]=el.value===''?null:Number(el.value);dirty();}
  if(el.dataset.perf){const [i,j]=el.dataset.perf.split(',').map(Number);state.edit.performance[i][j]=el.value===''?null:Number(el.value);dirty();}
  if(el.dataset.answer){const q=state.snapshot.config.definition.questions.find(q=>q.id===el.dataset.answer);state.edit.answers[q.id]=el.value===''?null:q.type==='number'?Number(el.value):q.type==='boolean'?el.value==='true':el.value;dirty();}
  if(el.dataset.question!==undefined){
    const row=state.edit.questions[state.participant][+el.dataset.question];
    row[el.dataset.qfield]=el.value===''?null:el.dataset.qfield==='Intensidade'?Number(el.value):el.value;
    if(el.dataset.qfield==='Justificativa'){
      const note=el.closest('.question-note');
      if(note){$('.note-preview',note).textContent=row.Justificativa || 'Adicionar justificativa';$('.note-action',note).textContent=row.Justificativa ? 'Editar' : '';}
    }
    if(el.dataset.qfield==='Escolha'){
      const intensity=$(`#intensity-${el.dataset.question}`);
      if(el.value==='Igual'){row.Intensidade=1;intensity.value='1';intensity.disabled=true;}
      else{intensity.disabled=false;if(row.Intensidade===1){row.Intensidade=null;intensity.value='';}}
    }
    const count=$('#answered'); if(count) count.textContent=state.edit.questions[state.participant].filter(r=>r.Escolha!=null&&r.Intensidade!=null).length;
    dirty();
  }
});
$('#main').addEventListener('change', async event=>{
  const el=event.target;
  if(el.id==='source-alternative'){state.sourceAlternative=Number(el.value);render();}
  if(el.id==='mode'){state.edit.mode=el.value;dirty();render();}
  if(el.id==='question-group'){state.group=el.value;render();}
  if(el.id==='criterion'){state.criterion=Number(el.value);render();}
  if(el.id==='indicator-sensitivity'){state.indicator=el.value;render();}
  if(el.id==='compare-version'){await action(async()=>{state.comparison=el.value?await api(`scenarios/${el.value}`):null;render();});}
  if(el.id==='upload'&&el.files.length){
    const file=el.files[0];if(!await allowReplacement()){el.value='';return;}
    const form=new FormData();form.append('file',file);
    await action(async()=>{load(await api('import',form,true));go('inicio');notify('Arquivo importado com sucesso.');});
  }
});
window.addEventListener('hashchange',()=>{render();window.scrollTo(0,0);});
window.addEventListener('beforeunload',event=>{if(state.dirty||state.unsaved){event.preventDefault();event.returnValue='';}});
action(async()=>{await refreshLibrary();render();});
