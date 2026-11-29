# Controle de bois 2.3.1

Repositório: Phna-b/controle-de-bois. Nunca publique dados reais.

## Publicação
Copie o conteúdo deste projeto para o repositório, incluindo `.github`, substituindo arquivos anteriores. Commit, push e tag `v2.3.1`. A release será criada pelo GitHub Actions após gerar os recursos Carbon V10/SheetJS, ZIPs e instalador Windows EXE com Python/Tkinter incorporados (PyInstaller + Inno Setup). Não crie a release manualmente antes do workflow.

## Migração da V2.2.2
Encerre o servidor e a janela anterior, exporte um JSON por precaução e execute `controle-de-bois-setup.exe` da release. A instalação é por usuário, sem exigir Python ou administrador. O atualizador antigo rejeita o novo formato de ZIP: esta instalação manual é necessária uma vez. O banco existente em `%LOCALAPPDATA%\BoviMax\data` não é substituído. O ZIP alternativo ainda exige Python instalado e não é recomendado para a migração definitiva. A desinstalação pelo EXE não exclui o diretório de dados.

## Uso
O atalho inicia a janela gráfica. A consulta à release estável acontece na inicialização; se offline, continua normalmente. Configurações > Buscar atualizações consulta a disponibilidade; Instalar atualização / reiniciar solicita reinício ao inicializador, que fecha o servidor e faz nova consulta. Salve alterações antes do reinício. Por padrão pede confirmação; habilite instalação automática se desejar. O servidor fica acessível somente em 127.0.0.1:8765.

## Backup
Configurações > Preferências locais: informe uma pasta absoluta existente, fora do diretório de instalação (ex. E:\Backups). É criada a subpasta Controle-de-bois-backups. A cópia externa é gerada ao iniciar, antes das alterações e, quando configurada, após gravações de cadastro. Se o destino estiver indisponível, a cópia local continua; consulte o estado da última cópia. O destino externo não tem exclusão automática; monitore espaço livre. Local: últimas 60 versões. Não é uma sincronização do banco em tempo real.

## Atualizações futuras
O runtime EXE permanece estável; o ZIP atualiza os scripts, inclusive updater.py e local_settings.py. A nova lógica do atualizador é carregada na próxima abertura. Mantenha a lista FILES e as dependências do runtime compatíveis. Mudanças no runtime Python/PyInstaller ou na lista de arquivos exigem novo instalador ou mecanismo de compatibilidade específico. O SHA-256 do GitHub é obrigatório; não há assinatura independente. Há cópia prévia do SQLite e rollback de arquivos com journal persistente (não equivale a garantia contra falhas de disco/energia). O teste antes da instalação usa base temporária; não há migrações de schema nesta versão. Não publique mudanças incompatíveis de banco.

## Homologação
Testar instalação EXE em Windows sem Python, recuperação do banco anterior, update de 2.3.0 para 2.3.1, modo offline, backup externo com unidade conectada/desconectada. A compilação EXE ocorre no GitHub; não foi executada neste ambiente Linux.

## V2.3.1
Cabeçalho mostra somente versão; ações ao lado do Ferro. Falhas na instalação mostram motivo, versão mantida, opção de repetir, continuar e abrir log. Falha de consulta inicial à rede permite uso offline. Instalações 2.2.x precisam migrar pelo EXE.
