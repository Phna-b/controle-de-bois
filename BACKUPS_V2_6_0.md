# V2.6.0 — Backups
Pacote incremental: extrair sobre o repositório V2.5.9 publicado. Não substituir updater.py; a chave pública já configurada e o workflow de assinatura permanecem intactos. Não gerar novas chaves.

Configurações > Preferências locais: retenção externa de 0 (ilimitada, padrão anterior) a 10000. Usar diretório exclusivo desta instalação; a política abrange arquivos válidos com o nome padrão no subdiretório Controle-de-bois-backups, inclusive cópias anteriores. Não exclui arquivos inválidos ou outros nomes. Retenção local continua 60 cópias válidas. A retenção não é um agendamento; o mecanismo de snapshots existente foi preservado.

Validação SQLite estrutural, referencial e metadados mínimos na origem, cópia e restauração; cópia externa também comparada por SHA-256. Não é uma assinatura criptográfica dos backups nem validação exaustiva do conteúdo lógico. Arquivos temporários são publicados atomicamente após validação. Falha da cópia externa não elimina o backup local. Verificação manual disponível em Importação e backup. Restauração conserva a política anterior de auditoria. JSON e schema inalterados.

Testes locais: suíte de backend, assinatura simulada, duplicidades e backups; biblioteca Carbon não disponível localmente. Homologar Windows, UI e primeira atualização assinada pelo workflow real. Acesso ao código publicado via navegador; download do ZIP bloqueado no ambiente, portanto patch incremental sobre a base local V2.5.9, com local_settings.py conferido contra a tag publicada.
