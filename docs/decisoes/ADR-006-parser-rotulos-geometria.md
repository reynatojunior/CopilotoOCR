# ADR-006 — Parser determinístico por rótulo e geometria

## Contexto

O PaddleOCR devolve texto, score e polígono por região. O layout fictício tem rótulos separados dos valores em muitas linhas; a ordem da lista de detecções não é uma fonte segura para associá-los.

## Decisão

Reconhecer somente os rótulos previstos para o layout inicial: NOME, CPF, RG, DATA DE NASCIMENTO e FILIAÇÃO, com números opcionais 1/2. A comparação de rótulos ignora acentos e tolera duas substituições no trecho final de FILIAÇÃO como cenário de degradação simulado em teste. Os valores preservam a transcrição original, inclusive zeros e acentos. Na Etapa 08, a serialização com escapes Unicode confirmou que o `�` visto no console do smoke real não estava nos dados.

Um valor na mesma região do rótulo tem prioridade. Caso contrário, usar a região mais próxima à direita na mesma linha; em seguida, uma região próxima abaixo, sem atravessar outro rótulo. Guardar as detecções que sustentam cada candidato. Se houver candidatos distintos para o mesmo campo, deixar o valor resolvido como `None` e marcar ambiguidade. Filiações sem numeração permanecem entradas separadas, sem inferir parentesco.

## Alternativas e limites

- Regex sobre o texto inteiro perderia as caixas e poderia ligar valores de linhas diferentes.
- Um modelo NER seria desproporcional para o layout único e não daria a mesma rastreabilidade determinística.
- Os limites geométricos atuais são heurísticos para a fixture fictícia. Fotos inclinadas, múltiplas colunas e layouts novos exigem avaliação e regras próprias.
- A Etapa 08 cuidará da validação de CPF/data e do schema. O parser não corrige dígitos nem converte valores inválidos em dados confiáveis.
