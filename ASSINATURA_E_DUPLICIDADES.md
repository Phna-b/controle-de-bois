# V2.5.9 — assinatura e duplicidades

## Configuração única antes do commit

Na raiz do repositório, com Python instalado:

```powershell
python -m pip install cryptography==46.0.4
python tools/setup_signing.py
```

O script gera uma chave RSA de 3072 bits em `$HOME/.controle-de-bois-signing.pem` (fora do repositório), ou reutiliza a existente, e grava somente o módulo público em updater.py. Guarde uma cópia privada protegida fora do computador; a perda da chave impede publicar atualizações reconhecidas pelos clientes. O PEM não é cifrado; proteja o acesso à pasta e à cópia. Nunca envie a chave privada por chat, e-mail ou commit. No GitHub: Settings > Secrets and variables > Actions > New repository secret. Nome `UPDATE_SIGNING_KEY`, valor: conteúdo integral do PEM, incluindo BEGIN/END. A chave pública deve permanecer a mesma em todas as próximas versões. Se já tiver configurado, não gere outra. O ZIP de desenvolvimento contém marcador público propositalmente não configurado; não substitua um updater.py com chave já fixada sem preservar a chave.

Faça commit na main, push, Publicar atualização > Run workflow. O workflow falha se a chave estiver ausente/incorreta. Assina os bytes exatos do manifesto com RSA PKCS#1 v1.5 / SHA-256; o manifesto vincula repositório, versão e hashes dos quatro pacotes. Publica manifesto e assinatura destacada. O aplicativo verifica assinatura com chave pública local antes de confiar nos metadados, e SHA-256 antes de extrair ou executar o pacote. Sem fallback para manifesto não assinado. Não é assinatura Authenticode do Windows.

## Primeira instalação confiável

A V2.5.8 não verifica assinatura digital. Para estabelecer a confiança inicial, após publicar baixe o `controle-de-bois-setup.exe` da release v2.5.9 (mantenha o nome) e execute, na raiz do repositório já configurado:

```powershell
python tools/verify_download.py v2.5.9 "$HOME/Downloads/controle-de-bois-setup.exe"
```

Somente após confirmar assinatura e hash, feche o aplicativo e instale sobre a instalação atual. Faça backup dos dados antes. O instalador mantém a pasta data. As atualizações subsequentes serão verificadas automaticamente, sem dependência de cryptography no cliente para a verificação. Se uma assinatura falhar, não aceite a atualização; continue com a versão instalada. Não há rotação automática de chave: planeje transição assinada pela chave antiga ou reinstalação confiável.

## Duplicidade

Validação no backend, antes de backup e transação de escrita. Chaves: Ferro (normalização Unicode NFC, espaços externos, caixa); pesagem (Ferro, data, peso numérico, sem arredondamento); movimentação (Ferro, data, tipo, origem, destino, pasto). Observações, responsável, altura e IDs distintos não tornam esses eventos únicos. Pesos distintos na mesma data são permitidos. Não reduz ou remove dados antigos; contagem de duplicados por chave não pode crescer. Importações JSON/planilha passam pela mesma regra; restauração física SQLite validada mantém o histórico do backup, inclusive duplicidades antigas. Vendas e dados financeiros desativados mantêm regras anteriores; cadastros auxiliares mantêm validações anteriores. Não há alteração de schema nem índices UNIQUE novos, para preservar bases legadas. Alterações diretas no SQLite não passam pela proteção do backend.

## Validação

Testes locais: assinatura válida/adulterada, leitura de manifesto assinado, ausência de chave, chaves de negócio, persistência/revisão/auditoria após rejeição, importação, regressões anteriores. O teste da biblioteca Carbon baixada é executado no workflow; localmente sem vendor é ignorado. Publicação real e instalação Windows ainda não homologadas.
