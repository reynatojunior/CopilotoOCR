# ADR-010 — Interface local para revisão do OCR

**Data:** 30/11/2026
**Status:** implementada na Etapa 11, pendente de gate final

## Contexto

O endpoint da Etapa 09 recebia multipart e retornava JSON, mas a demonstração do upload dependia do Swagger. O plano propõe uma interface Angular Material com prévia, edição, alertas, confirmação humana e responsividade. A aplicação principal CoPiloto PMERJ deve permanecer separada.

## Decisão

Criar `frontend/` como aplicação Angular standalone, servida apenas em `127.0.0.1:4301` no desenvolvimento. O proxy do servidor Angular encaminha `/api` ao FastAPI em `127.0.0.1:8101`, removendo o prefixo `/api`; não é necessário abrir CORS. Usar o seletor de arquivo nativo com aceitação JPEG/PNG, prévia por URL temporária e limite de 10 MB no cliente. O backend continua sendo a autoridade para validar bytes, assinatura, pixels e integridade.

Após o OCR, a tela apresenta campos editáveis, candidatos brutos, contagem de regiões de evidência e alertas. Qualquer edição desmarca a revisão. Uma confirmação explícita permite baixar JSON com os valores revisados e data da confirmação. O navegador não envia os valores alterados para um cadastro, e o servidor não persiste resultado. Para a etapa atual, a demonstração usa somente imagens sintéticas.

Quando a API falha, falta algum dos campos esperados do layout fictício (nome, CPF, RG, data ou ao menos uma filiação), ou há aviso de score baixo, valor inválido ou ambiguidade, a interface apresenta uma escolha: reenviar a foto ou completar manualmente. Esses sinais são regras explícitas de fluxo, não um classificador confiável de nitidez. A entrada manual exige ao menos um campo e confirmação humana. O arquivo manual usa um formato próprio de revisão com `entry_mode` e `validation_status: not_validated`; se houve OCR parcial, guarda o resultado original em `ocr_result`. Não se apresenta esse arquivo como resposta válida do contrato de extração da API.

O timeout padrão do backend passou de 90 para 180 segundos porque a primeira execução E2E com carregamento dos modelos em CPU atingiu 504 após 90 segundos. Esse valor não representa meta de desempenho; o usuário pode ajustar `COPILOTO_OCR_TIMEOUT_SECONDS`.

Uma imagem pode aparecer na prévia do navegador mesmo quando o formato real diverge do MIME declarado. Quando a API responde com erro de validação do arquivo, a interface marca **Arquivo recusado**, impede reenviar o mesmo arquivo e orienta a exportar uma cópia JPEG/PNG válida; não classifica o erro como ilegibilidade do OCR. A validação de assinatura no backend permanece intacta.

## Alternativas e consequências

Swagger continuaria funcional, porém não demonstra revisão de campos pela interface. Integrar diretamente ao CoPiloto PMERJ exigiria autorização e um contrato de mapeamento/cadastro ainda não aprovado. O proxy local mantém o serviço restrito a localhost. O download JSON cria um arquivo local sob controle do usuário; deve ser usado apenas com dados fictícios nesta fase. A aplicação depende de Node/npm para desenvolvimento e de pesos locais para inferência.
