# Controle de bois 2.4.0

Atualização sobre a V2.3.8. Copie index.html, server.py e version.json para a raiz do repositório. Não altere o workflow já existente. Commit, Push origin e Run workflow na branch main.

## Recursos
- Duplicação de cadastro com novo Ferro, status inicial Vivo e sem históricos; navegação anterior/próximo respeitando consulta; seleção por página ou todos os resultados; pesagem, movimentação e status coletivos.
- Observações, auditoria cadastral e de registros relacionados a partir da atualização.
- Paginação, consultas salvas/padrão, colunas configuráveis e relatórios nas tabelas.
- Fazendas, localizações hierárquicas e domínios com validação no backend; localizações antigas sem fazenda permanecem não atribuídas até associação explícita.
- Aba Financeiro: aquisição, custos, rateios iguais ou proporcionais ao peso, receitas individuais e rateios explícitos de vendas por lote, resultado estimado e realizado.
- Painel histórico e indicadores de mortalidade, permanência, peso, desempenho por fazenda/fornecedor e resultado por lote com cobertura.
- Exportação CSV, XLSX e PDF offline.

## Compatibilidade
A estrutura SQLite anterior permanece: novos campos usam os payloads existentes e meta/config. Não há substituição do banco, não há inclusão de dados reais neste ZIP e não são adicionadas dependências. A auditoria não inventa alterações anteriores à atualização. Receitas antigas por lote só são atribuídas a bois mediante rateio explícito.

## Validação
- Python compilado e JavaScript verificado com Node.
- Chromium com API simulada, usando cópia dos 296 bois: navegação, duplicação, seleção, 2 pesagens e 2 movimentações coletivas, 2 alterações de status, cadastro de fazenda/localização/domínio, rateio de custo e receita em centavos, consulta padrão, colunas e paginação.
- As 16 gravações capturadas foram reproduzidas no backend SQLite real em banco isolado; registros originais preservados.
- Testes adicionais de integridade SQLite, backup, auditoria e rejeição de custo órfão e domínio inválido.
- XLSX aberto com openpyxl; PDF inspecionado com pdfinfo/pdftotext.
- Pendências: homologação do instalador, atualização GitHub real e renderização com Carbon oficial no Windows. O ambiente de teste bloqueia a conexão do Chromium ao localhost, portanto a interface e o backend foram validados separadamente com replay das transações.
