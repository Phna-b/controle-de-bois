# V2.4.9 — Interface administrativa e modularização

## Arquivos
- `index.html`: estrutura da interface e ordem de carregamento.
- `assets/app.css`, `assets/admin.css`: estilos gerais e administrativos.
- `assets/theme-init.js`: tema antes da renderização.
- `assets/core.js`: estado, API e utilitários centrais.
- `assets/animal-list.js`: listagem e filtros dos bois.
- `assets/records.js`: rotas, detalhes, formulários, importação e exportação básica.
- `assets/table-search.js`: pesquisa e ordenação compartilhadas.
- `assets/operations.js`: operações coletivas, consultas salvas, domínios e cadastros.
- `assets/finance-reports.js`: funções financeiras e exportação de relatórios.
- `assets/dashboard.js`: indicadores e relatórios do painel.
- `assets/table-layout.js`: paginação, consultas e composição das telas.
- `assets/shell.js`: menu, tema e barras de ações.
- `assets/admin.js`: configurações e importação/backup.
- `assets/main.js`: inicialização.

Os scripts são arquivos JavaScript clássicos carregados com `defer` na ordem indicada; `theme-init.js` é síncrono. Mantêm o escopo compartilhado e os manipuladores HTML existentes para evitar uma reescrita arriscada. A migração para ES Modules com import/export e remoção de handlers/estilos inline remanescentes não faz parte desta versão.

## Distribuição
Copie todo o conteúdo do ZIP para a raiz do repositório, inclusive `assets/` e `.github/workflows/release.yml`. Execute o workflow de release na branch main. Não copie arquivos de teste ou bases de dados para o repositório.

A release gera `controle-de-bois-update.zip` com a lista fixa esperada por instaladores anteriores (inclui os recursos de interface como fallback dentro do servidor); `controle-de-bois-modular-update.zip` distribui os arquivos separados e é usado pelo novo atualizador. O instalador novo inclui `assets/`. Ambos os formatos servem os mesmos recursos por URLs locais, sem acesso à internet durante o uso. Na primeira atualização de um instalador antigo, os recursos são servidos pela cópia incorporada; na próxima atualização modular, são arquivos físicos independentes. Para obter a estrutura física imediatamente, use o instalador novo com o aplicativo fechado. A base SQLite permanece no diretório de dados.

## Validação local
- Sintaxe de todos os arquivos JS (Node) e Python.
- Recursos estáticos recuperados do servidor HTTP local, com lista permitida.
- Chromium: scripts separados carregados em ordem por reprodução em documento de teste, API XHR simulada por restrição de acesso do navegador ao localhost; estilos locais, sem Carbon oficial. Navegação nas nove aplicações e sete abas internas de Bois; temas claro/escuro, parâmetros, preferências, exportação JSON, busca e seleção de backups, criação de backup e consulta salva.
- Reproduzidas quatro operações HTTP de gravação no servidor real usando uma cópia SQLite: parâmetros, preferências, backup e consulta. Preservados 296 bois, 1459 pesagens, 324 movimentações e 33 vendas/abates.
- Testadas as duas rotas de atualização com download simulado e SHA-256 real, execução do autoteste do servidor, instalação e verificação SQLite. O build de teste usou placeholders para as dependências de terceiros, não distribuídos neste ZIP.
- Pendente: execução do GitHub Actions, compilação Inno Setup/Windows, homologação com Carbon oficial, importação/restauração efetivas e teste ponta a ponta via navegador conectado ao servidor real.
