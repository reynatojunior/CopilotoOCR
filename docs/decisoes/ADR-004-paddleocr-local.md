# ADR-004 — PaddleOCR local em CPU e pesos pré-treinados

## Contexto

A prova de conceito precisa demonstrar detecção e reconhecimento reais, em português/latino, sem treinamento local, LLM ou envio de imagens a APIs externas. O Windows possui uma GPU NVIDIA, mas a primeira medição deve ser CPU-first.

## Decisão

Usar PaddlePaddle 3.2.2 CPU, PaddleOCR 3.7.0 e PaddleX 3.7.2 com `PP-OCRv5_server_det` para detecção e `latin_PP-OCRv5_mobile_rec` para reconhecimento `pt`. Desabilitar módulos de orientação documental, unwarping e orientação de linha nesta etapa para isolar detecção/reconhecimento. Os pesos são baixados previamente e o adaptador exige diretórios locais no uso normal.

O adaptador normaliza `rec_texts`, `rec_scores` e `dt_polys` reais para um contrato interno com texto, score e caixa. Ele carrega o pipeline de forma lazy e reutiliza a instância durante sua vida útil.

## Alternativas e trade-offs

- PaddlePaddle 3.3.1: rejeitado após falha real no Windows CPU com `ConvertPirAttribute2RuntimeAttribute` em OneDNN.
- PP-OCRv6 medium: rejeitado para esta máquina pelo mesmo erro do runtime.
- PP-OCRv5 com detector server e reconhecimento mobile: escolhido após smoke real bem-sucedido; equilibra qualidade de detecção e custo do reconhecimento.
- GPU GTX 1060: adiada; o runtime instalado é CPU e não há medição comparável nem validação CUDA/PaddleGPU.
- EasyOCR/Tesseract: mantidos como alternativas, sem instalação paralela.

## Consequências

- Existe uma dependência de pesos locais fora do Git e uma etapa explícita de preparação offline.
- O cache é redirecionado para dentro do projeto por causa da política de permissões do Windows gerenciado e permanece ignorado.
- Correção apurada na Etapa 08: o `�` observado na saída do console veio da codificação do terminal. Serialização ASCII com escapes Unicode confirmou os acentos corretos nos valores do smoke real. Isso não substitui a avaliação de qualidade em outras imagens.
