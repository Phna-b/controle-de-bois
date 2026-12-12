
// The same visual component is applied to each searchable table after its handlers are bound.
// Existing nodes are moved, never cloned: event listeners and filter state remain intact.
function standardActionBar(bar){
 if(!bar||bar.classList.contains('action-bar'))return;
 const nodes=[...bar.children];
 const groups={};
 for(const key of ['search','filter','view','output','primary']){const g=document.createElement('div');g.className='action-group action-'+key;groups[key]=g;}
 for(const node of nodes){const label=node.textContent.trim();let group='primary';
  if(node.matches('input[type=search],input#animalSearch'))group='search';
  else if(/^(Busca detalhada|Limpar filtros)/.test(label))group='filter';
  else if(/^(Consultas salvas|Colunas)$/.test(label))group='view';
  else if(/^(Exportar|Relatórios)/.test(label))group='output';
  groups[group].append(node);
 }
 bar.classList.add('action-bar');bar.setAttribute('role','group');bar.setAttribute('aria-label','Ações da tabela');
 const ranks={filter:['Busca detalhada','Limpar filtros'],view:['Consultas salvas','Colunas'],output:['Exportar resultados CSV','Exportar base CSV','Relatórios']};
 for(const [key,g] of Object.entries(groups)){
  if(!g.childElementCount)continue;
  if(ranks[key]){const rank=n=>{let i=ranks[key].findIndex(label=>n.textContent.trim().startsWith(label));return i<0?99:i};for(const n of [...g.children].sort((a,b)=>rank(a)-rank(b)))g.append(n);}
  bar.append(g);
 }
 for(const btn of groups.output.querySelectorAll('button'))if(btn.textContent.trim()==='Exportar resultados CSV'){btn.title='Exportar resultados filtrados em CSV';btn.textContent='Exportar CSV';}
}
function normalizeActions(){
 const root=$('body');if(!root||page==='domains')return;
 // Combine adjacent creation actions with the associated table toolbar, including inside a boi.
 root.querySelectorAll('.shared-search').forEach(bar=>{
  const previous=bar.previousElementSibling;
  if(previous?.classList.contains('toolbar')&&!previous.matches('.shared-search,.pager-bar,.batch-bar,.boi-actions,.action-bar')){
   for(const node of [...previous.children])bar.append(node);previous.remove();
  }
  standardActionBar(bar);
 });
 if(page==='animals'&&!selected)standardActionBar($('animalSearch')?.parentElement);
}
const contentBeforeLayout=content;
content=function(){contentBeforeLayout();normalizeActions();};
const menuToggle=$('navToggle'),menuPreference='controle-de-bois.nav-collapsed';
let storedMenu=null;try{storedMenu=localStorage.getItem(menuPreference)}catch(e){}
let menuCollapsed=storedMenu===null?matchMedia('(max-width:520px)').matches:storedMenu==='true';
function setMenuCollapsed(value,persist=false){menuCollapsed=value;document.body.classList.toggle('nav-collapsed',value);$('nav').hidden=value;menuToggle.setAttribute('aria-expanded',String(!value));let label=value?'Mostrar menu lateral':'Recolher menu lateral';menuToggle.setAttribute('aria-label',label);menuToggle.title=label;if(persist)try{localStorage.setItem(menuPreference,String(value))}catch(e){}}
menuToggle.addEventListener('click',()=>setMenuCollapsed(!menuCollapsed,true));
$('nav').addEventListener('click',e=>{if(matchMedia('(max-width:520px)').matches&&e.target.closest('button'))setMenuCollapsed(true);});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!$('modal').open&&!menuCollapsed&&matchMedia('(max-width:520px)').matches){setMenuCollapsed(true);menuToggle.focus();}});
setMenuCollapsed(menuCollapsed);


// Local theme only: no changes to SQLite or application state.
const themePreferenceKey='controle-de-bois.theme',themeSelect=$('themeMode'),themeMedia=matchMedia('(prefers-color-scheme: dark)');
let themePreference='light';try{let v=localStorage.getItem(themePreferenceKey);if(['light','dark','auto'].includes(v))themePreference=v}catch(e){}
function applyAppTheme(){document.documentElement.dataset.theme=themePreference==='dark'||(themePreference==='auto'&&themeMedia.matches)?'dark':'light';document.documentElement.dataset.carbonTheme=document.documentElement.dataset.theme==='dark'?'g100':'g10';themeSelect.value=themePreference;}
themeSelect.addEventListener('change',()=>{themePreference=themeSelect.value;try{localStorage.setItem(themePreferenceKey,themePreference)}catch(e){}applyAppTheme()});
themeMedia.addEventListener('change',()=>{if(themePreference==='auto')applyAppTheme()});applyAppTheme();

// Read-only drill-downs: never change filters or persist data.
function infoDialog(title,headers,rows){const m=$('modal');m.innerHTML=`<div class="modalhead"><h2>${esc(title)}</h2><button class="ghost" onclick="$('modal').close()" aria-label="Fechar">✕</button></div><div class="info-content">${table(headers.map(esc),rows.map(r=>r.map(esc)))}</div><div class="foot"><button class="secondary" onclick="$('modal').close()">Fechar</button></div>`;m.showModal()}
function addInfoLink(el,fn){if(el.querySelector('.info-link'))return;let a=document.createElement('a');a.href='#';a.className='info-link';a.textContent='Ver detalhes →';a.onclick=e=>{e.preventDefault();fn()};el.append(a)}
function decorateInfoBlocks(root){let a=page==='animals'&&selected?db.animals.find(x=>x.id===selected):null;for(let el of root.querySelectorAll('.tile')){let name=el.querySelector('small')?.textContent||'',value=el.querySelector('strong')?.textContent||'';addInfoLink(el,()=>{if(!a)return;let w=aw(a.ferro),moves=sorted(db.moves.filter(x=>x.ferro===a.ferro)).reverse(),f=financial(a);if(['Peso inicial','Peso atual','Ganho total','GMD'].includes(name)){let items=name==='Peso inicial'?w.slice(0,1):name==='Peso atual'?w.slice(-1):w;infoDialog(name,['Ferro','Data','Peso (kg)'],items.map(x=>[x.ferro,date(x.date),fmt(num(x.weight))]))}else if(name==='Movimentações'||name==='Última movimentação'){infoDialog(name,['Data','Tipo','Origem','Destino','Motivo'],(name==='Última movimentação'?moves.slice(0,1):moves).map(x=>[date(x.date),x.type,x.origin,x.destination,x.reason]))}else if(name==='Fazenda atual'||name==='Pasto / lote'){let records=name==='Fazenda atual'?configExt().farmRecords.filter(x=>x.name===a.farm):configExt().locationRecords.filter(x=>x.name===a.pasture&&x.farm===(a.farm||''));infoDialog(name,['Campo','Valor'],records.length?Object.entries(records[0]).map(([k,v])=>[({name:'Nome',farm:'Fazenda',code:'Código',active:'Ativo',owner:'Proprietário',municipality:'Município',area:'Área',capacity:'Capacidade'})[k]||k,String(v??'')]):[['Localização',value]])}else{let rows=[['Indicador',value],['Aquisição',f.known?money(f.purchase):'Não informado'],['Custos',money(f.total)],['Receita',f.sales.length?money(f.revenue):'Não registrada'],['Peso atual',val(stats(a).last)],['Preço estimado/kg',a.estimateKgPrice==null?'Não informado':money(a.estimateKgPrice)],...f.costs.map(c=>['Custo · '+date(c.date)+' · '+c.type,money(c.cents/100)]),...f.sales.map(s=>['Receita · '+date(s.date),money(num(s.value))])];infoDialog(name,['Campo','Valor'],rows)}})}
for(let el of root.querySelectorAll('.admin-stat')){let name=el.querySelector('span')?.textContent||'',value=el.querySelector('strong')?.textContent||'';addInfoLink(el,()=>{if(page==='config'){let info=api('/api/update-info');if(name==='Versão instalada')infoDialog(name,['Data','Versão','Evento'],info.history.map(r=>[r.date,r.version,r.message]));else if(name==='Atualização automática')infoDialog(name,['Campo','Valor'],[['Atualização automática',info.settings.auto_update?'Ativada':'Desativada'],['Versão instalada',info.version]]);else infoDialog(name,['Campo','Valor'],[[name,value],['Diretório externo',info.settings.external_backup||'Não configurado'],['Último backup externo',info.external_status.message||'Não registrado']])}else{let info=api('/api/backups');infoDialog(name,['Campo','Valor'],[[name,value],['Diretório',info.path],...info.files.map(f=>['Backup',f])])}})}
if(a)for(let panel of root.querySelectorAll('.panel')){let title=panel.querySelector('h2')?.textContent||'';if(title==='Evolução de peso'){for(let point of panel.querySelectorAll('.weight-point'))attachTip(point,point.dataset.date,'Peso: '+point.dataset.weight);continue}if(title==='Histórico de pesagens')addInfoLink(panel,()=>infoDialog(title,['Data','Peso (kg)','Fazenda','Responsável','Observações'],aw(a.ferro).map(w=>[date(w.date),fmt(num(w.weight)),w.farm,w.responsible,w.notes])));else if(title==='Histórico de movimentações')addInfoLink(panel,()=>infoDialog(title,['Data','Tipo','Origem','Destino','Motivo'],sorted(db.moves.filter(x=>x.ferro===a.ferro)).reverse().map(x=>[date(x.date),x.type,x.origin,x.destination,x.reason])));else if(title==='Receitas vinculadas')addInfoLink(panel,()=>infoDialog(title,['Data','Lote','Tipo','Valor'],financial(a).sales.map(x=>[date(x.date),x.lot,x.type,money(num(x.value))])));else if(title==='Dados do boi')addInfoLink(panel,()=>infoDialog(title,['Campo','Valor'],[['Ferro',a.ferro],['Status',a.status],...schemas.animals.filter(x=>!['ferro','status'].includes(x[0])).map(([k,l,t])=>[l,t==='date'?date(a[k]):a[k]||'—'])]))}
for(let panel of root.querySelectorAll('.domain-panel')){let name=panel.querySelector('h2').textContent;addInfoLink(panel,()=>infoDialog(name,['Valor','Situação'],(configExt().domains[name]||[]).map(r=>[r.value,r.active?'Ativo':'Inativo'])))}
if(page==='config')for(let card of root.querySelectorAll('.admin-card')){let title=card.querySelector('h2')?.textContent;if(title==='Histórico de atualizações')addInfoLink(card,()=>infoDialog(title,['Data','Versão','Evento'],api('/api/update-info').history.map(r=>[r.date,r.version,r.message])))}
if(page==='data')for(let card of root.querySelectorAll('.admin-card')){if(card.querySelector('h2')?.textContent==='Backups físicos do SQLite')addInfoLink(card,()=>infoDialog('Backups físicos',['Arquivo'],api('/api/backups').files.map(f=>[f])))} }
function catalogAnimalDetails(kind,id){let r=configExt()[kind].find(x=>x.id===id);if(!r)return;let rows=db.animals.filter(a=>a.status==='Vivo'&&(kind==='farmRecords'?a.farm===r.name:(a.farm||'')===(r.farm||'')&&a.pasture===r.name));infoDialog('Bois vivos · '+r.name,['Ferro','Fazenda','Pasto / lote','Último peso (kg)'],rows.map(a=>[a.ferro,a.farm,a.pasture,val(stats(a).last)]))}
