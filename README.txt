Controle de bois V2.1 — Windows 10/11

1. Instale Python 3 (3.10 ou superior) de https://www.python.org/downloads/windows/ com o launcher py.
2. Extraia o ZIP. Execute Instalar.cmd. O instalador copia o aplicativo para %LOCALAPPDATA%\BoviMax\app e cria um atalho na área de trabalho.
3. Na primeira instalação, com internet, o preparador baixa Carbon Components oficial v10.58.15 e SheetJS 0.20.3, salvando tudo localmente. Caso falhe, execute Preparar_dependencias.cmd na pasta app quando houver internet. O sistema funciona com o CSS anterior e importação CSV/JSON mesmo sem essas dependências. Carbon v10 é legado; não se trata de componentes React v11.
4. Abra o atalho Controle de bois. O servidor abre http://127.0.0.1:8765. Mantenha a janela do servidor aberta enquanto usa. Para encerrar, Ctrl+C nessa janela. Não exponha a porta na rede.
5. Para migrar da V1.2, exporte JSON na versão antiga e use Importação e backup > Restaurar backup JSON na nova. Confira totais e campos. Não migra automaticamente o armazenamento do navegador.

DADOS: %LOCALAPPDATA%\BoviMax\data\bovimax.sqlite3
BACKUPS: %LOCALAPPDATA%\BoviMax\data\backups
Cópias SQLite consistentes antes de cada gravação; retenção das últimas 60, incluindo manuais. Restauração pela interface. Copie periodicamente a pasta data para outro disco; backup no mesmo disco não protege de falha física. O arquivo principal inclui a alteração mais recente; a cópia automática anterior não a inclui. Exportação JSON e CSV continua disponível.

Arquitetura: servidor Python padrão + SQLite, interface HTML/JS reaproveitada, classes Carbon oficiais aplicadas a tabelas, botões, campos, tiles e tags quando CSS instalado. Layout e diálogos próprios. Banco relacional com chaves estrangeiras e payload JSON para compatibilidade de campos; gravação transacional por snapshot, controle de revisão entre janelas. Uso individual local, não multiusuário nem autenticação corporativa. Sem dependências externas durante execução normal. Excel exige preparação inicial.

Testes: sintaxe Python/JS e persistência/regras básicas em ambiente Linux; instalação Windows e aparência com CSS oficial não verificadas neste ambiente. Base inicial vazia. Não inclui dados reais do rebanho. Não inclui Python nem bibliotecas baixadas, devido a bloqueio de rede no ambiente de geração.
