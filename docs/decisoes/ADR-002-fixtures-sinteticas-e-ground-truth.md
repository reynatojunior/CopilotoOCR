# ADR-002 — Fixtures sintéticas e ground truth rastreável

## Contexto

O experimento de OCR precisa de imagens controladas, campos conhecidos e separação entre ajuste e avaliação. Não é permitido usar documentos reais, dados pessoais ou variantes do mesmo documento nos dois splits.

## Decisão

Usar Pillow para renderizar um layout único `id-ficticio-v1`, com marca visual `SEM VALIDADE`, área de foto abstrata e campos de nome, CPF sintético, RG sintético, data de nascimento e filiação. O gerador recebe uma seed explícita, grava PNG, ground truth JSON, transcrição `.txt` e um `manifest.json` com hashes SHA-256.

O conjunto inicial contém 12 documentos-base distintos: 8 no split `ajuste` e 4 no split `avaliacao`. Ambos recebem apenas a variante `clean`; rotação, sombra, desfoque, perspectiva e compressão ficam para a etapa de pré-processamento/avaliação.

## Alternativas

- Dados reais anonimizados: rejeitados por risco de privacidade, consentimento e dificuldade de provar a sanitização.
- Imagens desenhadas manualmente: rejeitadas por menor reprodutibilidade.
- Um único split: rejeitado porque impede avaliação independente.
- Gerar variantes agora: rejeitado para não contaminar a separação experimental antes de definir o protocolo.

## Consequências

- O ground truth pode ser regenerado e auditado por hash.
- A imagem limpa é deliberadamente simplificada e não representa a variabilidade de documentos reais.
- Os resultados futuros devem declarar que as metas se referem somente ao layout sintético suportado.
