/* Administrative screens: presentation only; existing persistence and backup APIs. */
function adminCard(title,description,body,extra=''){
 return `<section class="admin-card ${extra}"><div class="admin-card-head"><h2>${esc(title)}</h2><p>${esc(description)}</p></div><div class="admin-card-body">${body}</div></section>`;
}
function adminStat(label,value){return `<div class="admin-stat"><span>${esc(label)}</span><strong>${esc(value)}</strong></div>`}
function renderSettings(b){
 const info=api('/api/update-info'), last=info.history.find(r=>r.kind==='check'), st=info.settings, ext=info.external_status;
 const stamp=v=>v?new Date(v).toLocaleString('pt-BR'):'Não registrado';
 b.innerHTML=`<div class="admin-page"><p class="admin-intro">Gerencie os parâmetros do rebanho, as atualizações e as preferências deste computador.</p>
 <div class="admin-stats">${adminStat('Versão instalada','V'+info.version)}${adminStat('Atualização automática',st.auto_update?'Ativada':'Desativada')}${adminStat('Backup externo',st.external_backup?'Configurado':'Não configurado')}</div>
 <div class="admin-grid">
 ${adminCard('Parâmetros do rebanho','Defina os valores de referência usados no acompanhamento dos animais.',`<form onsubmit="event.preventDefault();Object.assign(db.config,Object.fromEntries(new FormData(this)));save();toast('Configurações salvas')"><div class="admin-fields">${field(['days','Prazo de pesagem (dias)','number'],db.config)}${field(['target','Peso de referência (kg)','number'],db.config)}</div><p class="admin-hint">Fazendas, pastos e raças são mantidos nos cadastros auxiliares.</p><div class="admin-actions"><button>Salvar configurações</button></div></form>`)}
 ${adminCard('Atualizações do aplicativo','Consulte novas versões e instale-as quando desejar.',`<dl class="admin-details"><dt>Última consulta manual</dt><dd>${esc(stamp(last?.date))}</dd></dl><p id="updateResult" class="admin-message" role="status">${esc(last?.message||'Nenhuma consulta registrada.')}</p><div class="admin-actions"><button id="checkUpdate" onclick="manualUpdate()">Buscar atualizações</button><button class="secondary" onclick="installUpdate()">Instalar / reiniciar</button></div>`)}
 ${adminCard('Preferências locais','Controle o comportamento da inicialização e a cópia de segurança externa.',`<form onsubmit="event.preventDefault();saveLocalSettings()"><label class="admin-check"><input type="checkbox" id="autoUpdate" ${st.auto_update?'checked':''}> Instalar automaticamente versões estáveis ao iniciar</label><div class="admin-fields"><label>Diretório externo de backup<input id="externalBackup" value="${esc(st.external_backup)}" placeholder="E:\\Backups"></label></div><p class="admin-hint">Escolha uma pasta existente fora da instalação, como uma unidade USB. As cópias externas não são excluídas automaticamente.</p><p class="admin-message" role="status">${esc(ext.message||'Nenhuma cópia externa registrada.')} ${esc(ext.date?stamp(ext.date):'')}</p><div class="admin-actions"><button>Salvar preferências locais</button></div></form>`,'admin-wide')}
 ${adminCard('Histórico de atualizações','Últimos 20 eventos registrados neste computador.',table(['Data','Versão','Evento'],info.history.slice(0,20).map(r=>[esc(stamp(r.date)),esc(r.version),esc(r.message)])),'admin-wide')}
 </div></div>`;
}
function renderBackupPage(b){
 const info=api('/api/backups');
 b.innerHTML=`<div class="admin-page"><p class="admin-intro">Proteja os dados do rebanho, transfira a base entre computadores e recupere versões anteriores.</p>
 <div class="admin-stats">${adminStat('Armazenamento','SQLite local')}${adminStat('Cópias locais',String(info.files.length))}${adminStat('Retenção local','60 versões')}</div>
 <div class="admin-grid">
 ${adminCard('Backup e portabilidade','Exporte uma cópia completa ou restaure uma base JSON.',`<p>O JSON contém os registros e configurações do rebanho e pode ser importado em outro computador.</p><div class="admin-actions"><button onclick="backup()">Exportar backup JSON</button><button class="secondary" onclick="pick('json')">Restaurar backup JSON</button></div>`)}
 ${adminCard('Importação de dados','Carregue arquivos de planilhas ou tabelas CSV.',`<p>Excel: abas Cadastro, Pesagens, Movimentações e Vendas_Abates. O Ferro é tratado como texto. CSV: selecione o módulo a substituir.</p><div class="admin-actions"><button onclick="pick('xlsx')">Importar planilha Excel</button><button class="secondary" onclick="pick('csv')">Importar CSV</button></div>`)}
 <div class="note admin-wide"><strong>Atenção à importação</strong><p>A importação substitui os dados correspondentes após validação e confirmação. Exporte um backup antes de continuar.</p></div>
 ${adminCard('Backups físicos do SQLite','Crie uma cópia manual ou restaure uma versão já existente.',`<dl class="admin-details"><dt>Diretório de armazenamento</dt><dd class="admin-path">${esc(info.path)}</dd><dt>Carbon oficial</dt><dd>${info.carbon?'Instalado':'Pendente — execute Preparar_dependencias.cmd'}</dd></dl><div class="admin-actions"><button onclick="physicalBackup()">Criar backup físico</button></div><div class="admin-fields"><label>Buscar backup<input type="search" id="backupFilter" placeholder="Nome ou data"></label><label>Versão para restaurar<select id="backupselect"><option value="">Selecione uma versão</option>${info.files.map(f=>`<option>${esc(f)}</option>`).join('')}</select></label></div><div class="admin-actions"><button class="secondary" id="restoreBackupBtn" onclick="restorePhysical()" disabled>Restaurar versão</button></div><p class="admin-hint">Uma cópia é criada antes de cada alteração. Limpar o navegador não apaga o banco.</p>`,'admin-wide')}
 ${adminCard('Zona de risco','Ações destrutivas sobre a base local.',`<p>Apagar todos os registros locais. Exporte uma cópia antes de executar esta ação.</p><div class="admin-actions"><button class="danger" onclick="if(confirm('Apagar todos os registros locais?')){db=fresh();save(true);render()}">Limpar base local</button></div>`,'admin-wide admin-danger')}
 </div></div>`;
 // Existing generic backup filter also runs; use its input instead of creating a duplicate.
 const sel=$('backupselect'), btn=$('restoreBackupBtn'), filter=$('backupFilter');
 const options=[...sel.options].map(o=>({value:o.value,text:o.textContent}));
 const sync=()=>btn.disabled=!sel.value; sel.addEventListener('change',sync);
 filter.addEventListener('input',()=>{let value=sel.value;sel.replaceChildren(...options.filter((o,i)=>!i||sharedSearchText(o.text).includes(sharedSearchText(filter.value))).map(o=>new Option(o.text,o.value)));sel.value=value;if(sel.selectedIndex<0)sel.selectedIndex=0;sync()});
}
