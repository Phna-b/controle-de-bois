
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
function applyAppTheme(){document.documentElement.dataset.theme=themePreference==='dark'||(themePreference==='auto'&&themeMedia.matches)?'dark':'light';themeSelect.value=themePreference;}
themeSelect.addEventListener('change',()=>{themePreference=themeSelect.value;try{localStorage.setItem(themePreferenceKey,themePreference)}catch(e){}applyAppTheme()});
themeMedia.addEventListener('change',()=>{if(themePreference==='auto')applyAppTheme()});applyAppTheme();
