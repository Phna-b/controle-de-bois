# V2.5.8 — Carbon V11

Base: ZIP V2.5.7 enviado pelo usuário. A biblioteca oficial @carbon/styles 1.75.0 pertence à geração Carbon V11. A preparação online baixa o CSS e incorpora seus recursos em data URLs; o instalador e atualizador continuam usando vendor/carbon.css e a lista existente de arquivos. Não há dependência de React nem mudanças no banco ou no backend.

As classes bx-- foram substituídas por cds--; preferências claro/escuro/automático mantidas, com identificação g10/g100 e adaptação dos tokens para os componentes personalizados. Controles nativos e layout do Dashboard preservados. O workflow valida o CSS efetivamente baixado antes de empacotar.

Validação local: testes backend e estáticos; download oficial bloqueado por ausência de acesso à rede no ambiente de execução. O teste da biblioteca real é executado após prepare.py no workflow de publicação. Homologação visual e instalação Windows pendentes. Não confundir os testes estáticos com testes visuais.
