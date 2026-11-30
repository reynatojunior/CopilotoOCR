# ADR-007 — Validação determinística e contrato JSON

## Contexto

O parser da Etapa 07 fornece candidatos brutos e detecções de origem. O contrato precisa separar valores aceitos de candidatos ausentes, ambíguos ou inválidos, sem inferir dados ou transformar score do OCR em certeza.

## Decisão

Usar validações determinísticas em `app/validators.py` e modelos Pydantic em `app/schemas.py`. CPF exige formato conhecido, rejeita sequências repetidas e verifica os dois dígitos; a saída usa pontuação canônica e preserva zeros. Data de nascimento aceita ISO ou `DD/MM/AAAA`, rejeita datas impossíveis/futuras e retorna ISO. RG é texto observado, sem regra universal de validade. Nomes e filiações preservam acentos; um caractere de substituição real impede a promoção do candidato.

O construtor `build_extraction_response` produz `fields`, `raw_candidates`, `evidence`, `warnings`, dimensões e transformações da imagem, tempo e `requires_human_review=true`. Valores ambíguos/inválidos ficam `null`, mas candidatos e evidências permanecem. Filiações têm listas de valores e evidências. A revisão humana é obrigatória no schema. O tipo de documento só é marcado como `id_ficticio_v1` quando o chamador conhece a fixture; o padrão é `unknown` com aviso. Número de registro CNH permanece `null` nesse layout.

## Alternativas e limites

- Não usar score como probabilidade calibrada de validade.
- Não consultar cadastro nem associar CPF a titularidade; dígitos verificadores testam apenas consistência matemática.
- Não preencher valores ausentes por regex solta, LLM ou suposição.
- O contrato ainda não foi conectado ao endpoint HTTP; a integração com upload, timeout e limites de concorrência pertence à Etapa 09.
- O valor de `processing_ms` é informado pelo chamador, permitindo a medição do pipeline completo quando ele for integrado.
