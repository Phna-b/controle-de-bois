# V2.5.7 — Testes, migrações e auditoria

## Instalação
Extraia na raiz do repositório existente. Não substitua a pasta de dados. O atualizador mantém a lista de arquivos da V2.5.6; não há novos arquivos necessários em tempo de execução. Os testes e workflows são arquivos de desenvolvimento.

## Banco
`PRAGMA user_version`: 0 = legado, 1 = estrutura original e índices, 2 = diário `audit_events`. A migração é transacional e idempotente; um backup físico é criado antes de migrar um banco existente. Versões futuras são recusadas. A migração não inventa eventos antigos.

## Auditoria
Administração > Auditoria: consulta paginada, filtros por aplicação/operação, pesquisa e detalhes anterior/novo. O servidor compara os estados persistidos e grava o diário na mesma transação da revisão. Eventos de importação e restauração lógica são identificados pela origem. O diário geral preserva exclusões e não é editável pela API. O histórico anterior por boi continua disponível. Preferências do navegador, arquivos de configuração local e operações de leitura não fazem parte do diário SQLite. Não há autenticação individual nem proteção contra edição direta do arquivo SQLite. O JSON de portabilidade continua no formato anterior, sem o diário geral; backups físicos contêm o diário. A restauração pela aplicação mantém o diário da instalação de destino e registra as diferenças, sem mesclar o diário do backup de origem.

## Testes
`python -m unittest discover -s tests -v` e `node --check` em cada JS. Workflow de CI para push/PR em Linux e Windows. Workflow de publicação exige os testes antes de criar a release. A execução remota do GitHub Actions e a homologação visual no Windows não foram realizadas neste ambiente.
