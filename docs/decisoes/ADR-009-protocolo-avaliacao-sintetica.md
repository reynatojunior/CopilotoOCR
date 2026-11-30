# ADR-009 — Protocolo de avaliação sintética por campo

## Contexto

O objetivo é comparar a extração original com CLAHE nas mesmas imagens sem confundir score do OCR com acerto. Há 12 documentos limpos distintos, cinco degradações derivadas somente de `doc-001` do ajuste e um controle negativo sem campos.

## Decisão

Medir seis valores esperados por documento positivo: nome, CPF, RG, nascimento e duas filiações. Exact match usa valores do JSON validado. CER/WER usam candidatos brutos associados aos rótulos; ausências/ambiguidades são hipótese vazia, penalizando caracteres/palavras perdidos. Normalização antes da distância: Unicode NFC, letras maiúsculas e espaços colapsados, preservando acentos, pontuação e cada dígito. As taxas agregam numeradores e denominadores, sem média ingênua de percentuais por campo. Campo esperado nulo fica fora de CER/WER e entra na contagem de preenchimento inventado.

Aplicar original e CLAHE em sequência para cada imagem, com a mesma instância do motor e pesos locais. Registrar tempo total, tempo de inferência e carregamento inicial separadamente. Calcular mediana e p95 por grupo, identificando explicitamente grupos de uma imagem. Guardar medições por imagem em checkpoint local ignorado pelo Git e exportar resumo agregado versionável em `docs/resultados/ETAPA-10.json`. Validar hashes do manifesto das 12 imagens limpas e do ground truth antes de processar. As variantes nunca entram no split de avaliação.

## Limites

- Os dois modos têm ordem fixa; aquecimento, cache e flutuação de CPU podem influenciar latência. Não atribuir diferença de tempo causalmente ao CLAHE.
- Cada degradação tem somente uma imagem de origem e não estima desempenho geral.
- O controle negativo testa preenchimento inventado nessa imagem, não em todos os fundos possíveis.
- CER/WER são dos valores brutos associados aos campos, não da transcrição completa do documento. Exact match mede o contrato validado.
- O script não testa GPU, documentos reais ou layouts oficiais.
