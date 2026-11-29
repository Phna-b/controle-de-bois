# Publicar sem criar tags manualmente

Copie apenas `.github/workflows/release.yml` e `package_release.py` para o repositório existente. Não substitua o version.json nem os demais arquivos com versões antigas.

1. Faça commit e Push origin na main pelo GitHub Desktop.
2. Para a próxima versão inédita, atualize version.json (por exemplo 2.3.4, se 2.3.3 já foi publicada), faça commit e push.
3. No GitHub, Actions > Publicar atualização > Run workflow > main > Run workflow.
4. Acompanhe o job e confira os três arquivos em Releases. A tag vX.Y.Z será criada automaticamente no commit compilado se ainda não existir.

O fluxo antigo por tag minúscula continua disponível. O fluxo rejeita versões inválidas, tags divergentes, tags existentes apontando para outro commit e releases existentes encontradas na consulta preliminar. A criação da release também não sobrescreve uma release existente. Não use novamente uma versão já publicada. Não há alterações no aplicativo, no SQLite ou nos backups.

Validação local: YAML parseado; empacotamento simulado com dependências vazias e validação de tag divergente. O ZIP simulado não é distribuído. Execução Windows e publicação real dependem do GitHub Actions.
