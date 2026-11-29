# Controle de bois 2.2.1

Repositório: Phna-b/controle-de-bois. Código apenas; nunca envie dados reais.

## Publicação inicial
Na pasta extraída, com Git instalado:

```
git init -b main
git add .
git commit -m "Controle de bois 2.2.0"
git remote add origin https://github.com/Phna-b/controle-de-bois.git
git push -u origin main
git tag v2.2.0
git push origin v2.2.0
```

Em Actions acompanhe a compilação; em Releases baixe controle-de-bois-instalador.zip. Extraia e execute Instalar.cmd. Python 3 ainda é necessário. Carbon e SheetJS são baixados no workflow e incluídos no ZIP; depois funciona offline. Para publicar outra versão, altere version.json, faça commit, push e tag correspondente. O atualizador consulta Releases públicas e pede confirmação. O digest SHA-256 fornecido pelo GitHub é obrigatório; não há assinatura independente. Atualizador e scripts de instalação não são substituídos remotamente nesta versão. O rollback cobre erros de substituição de arquivos, não falhas de energia nem migrações de banco. Não introduza migrações incompatíveis sem atualizar o mecanismo. O banco permanece em %LOCALAPPDATA%/BoviMax/data.

## 2.2.1
Versão no cabeçalho e consulta manual em Configurações. O histórico registra consultas manuais e versões observadas ao iniciar o servidor, não todas as tentativas do atualizador legado. Para instalar uma atualização, encerre o servidor e reabra pelo atalho. Não há migração do banco.
