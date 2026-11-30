# Etapa 10 — Experimento sintético e métricas

**Projeto:** CoPilotoOCR

**Data:** 30/11/2026

**Status:** experimento técnico concluído; gate final autorizado

## Objetivo e protocolo

Comparar OCR original e OCR com CLAHE, mesmo motor PP-OCRv5 CPU e mesmas imagens, com medição de CER/WER, exact match por campo e por documento, latência, JSON válido e revisão obrigatória. Usaram-se 12 documentos limpos distintos (8 ajuste, 4 avaliação), cinco degradações de `doc-001` do ajuste e um controle negativo sem campos. São 18 casos de imagem e 36 inferências; nenhuma variante do mesmo documento entrou no split de avaliação.

Para CER/WER, a referência é cada valor do ground truth e a hipótese é o candidato bruto associado pelo parser, ou string vazia se ausente/ambíguo. A normalização é NFC, maiúsculas e espaços colapsados; acentos, pontuação e dígitos permanecem. Distância de Levenshtein soma edições e divide pelo total de caracteres ou palavras de referência. Exact match usa os valores validados no JSON. O campo CNH nulo e o controle negativo são avaliados como preenchimentos inventados, fora do denominador de CER/WER. Detalhes e limites: `docs/decisoes/ADR-009-protocolo-avaliacao-sintetica.md`.

## Implementação e execução

- `app/metrics.py`: normalização, distância, agregação e percentil interpolado.
- `scripts/evaluate_dataset.py`: verifica hashes, executa os dois modos, retoma checkpoint e exporta resumo agregado.
- `scripts/generate_negative_fixture.py`: controle sem rótulos de campo.
- `tests/test_metrics.py`: unidades da distância, normalização, percentil, separação e denominadores.
- `docs/resultados/ETAPA-10.json`: dados agregados versionáveis, sem imagem ou texto pessoal.

Comandos executados:

```powershell
& .\.venv\Scripts\python.exe -m scripts.generate_negative_fixture
& .\.venv\Scripts\python.exe -m scripts.evaluate_dataset
& .\.venv\Scripts\python.exe -m pytest
& .\.venv\Scripts\python.exe -m ruff check .
& .\.venv\Scripts\python.exe -m pip check
& .\.venv\Scripts\python.exe -m compileall -q app scripts tests
```

O checkpoint por imagem está em `results/etapa-10/runs.jsonl`, ignorado pelo Git. A segunda chamada do avaliador retomou as 34 medições já feitas e acrescentou as duas do controle negativo. Não houve falhas de inferência: **36/36**; JSON válido **36/36**; revisão obrigatória **36/36**; campos inventados no controle **0/2 execuções**. O carregamento inicial registrado foi 10.060,16 ms na primeira sessão e 11.338,33 ms na sessão retomada para o controle. Essas cargas não devem ser somadas às inferências aquecidas como se fossem replicações independentes.

## Resultado por split e condição

| Grupo | Original: campos / documento / CER / WER | CLAHE: campos / documento / CER / WER |
|---|---|---|
| Ajuste limpo (n=8) | 46/48; 6/8; 0,0039; 0,0288 | 47/48; 7/8; 0,0026; 0,0192 |
| Avaliação limpa (n=4) | 23/24; 3/4; 0,0026; 0,0385 | 23/24; 3/4; 0,0026; 0,0385 |
| Rotação 90° (n=1) | 3/6; 0/1; 0,6947; 0,6923 | 3/6; 0/1; 0,6947; 0,6923 |
| Sombra (n=1) | 6/6; 1/1; 0; 0 | 6/6; 1/1; 0; 0 |
| Desfoque (n=1) | 4/6; 0/1; 0,1158; 0,1538 | 3/6; 0/1; 0,2105; 0,3077 |
| Perspectiva (n=1) | 6/6; 1/1; 0; 0 | 6/6; 1/1; 0; 0 |
| JPEG qualidade 35 (n=1) | 6/6; 1/1; 0; 0 | 6/6; 1/1; 0; 0 |
| Controle negativo (n=1) | 0 campos inventados | 0 campos inventados |

No conjunto limpo de avaliação, CPF, nome, RG, data e primeira filiação foram **4/4** em ambos os modos; a segunda filiação foi **3/4**. A taxa de documentos totalmente corretos foi **75% (3/4)**, abaixo de 90% como meta de engenharia mencionada no plano, embora exact match individual dos campos tenha sido **23/24 (95,8%)**. O ajuste melhorou uma segunda filiação com CLAHE; isso não se repetiu na avaliação. Não há evidência de ganho geral de CLAHE.

## Falhas observadas

- `doc-005`, ajuste limpo: segunda filiação errada no original, correta com CLAHE.
- `doc-007`, ajuste limpo, e `doc-011`, avaliação limpa: segunda filiação errada nos dois modos.
- Rotação: nome incorreto, CPF e RG ausentes em ambos; data e duas filiações corretas. O pipeline não faz rotação automática de 90°.
- Desfoque: data ausente em ambos; original errou a segunda filiação e CLAHE errou nome e primeira filiação. CLAHE piorou esta amostra.
- Sombra, perspectiva e JPEG 35: seis campos corretos em ambos nesta única origem; não implica robustez geral.

## Latência

| Grupo | Original mediana / p95 total | CLAHE mediana / p95 total |
|---|---:|---:|
| Ajuste limpo (n=8) | 17.485,58 / 30.184,42 ms | 17.341,25 / 21.868,46 ms |
| Avaliação limpa (n=4) | 17.877,39 / 18.256,59 ms | 17.871,44 / 18.776,86 ms |

O p95 original do ajuste inclui a primeira carga do motor, registrada separadamente como 10.060,16 ms. A tabela de resultados contém mediana/p95 de inferência e total por grupo. Para n=1, p95 é igual à própria observação e não estima uma cauda. A ordem foi sempre original antes de CLAHE; o experimento não isola efeito causal no tempo.

## Testes, riscos e privacidade

Regressão final: **65 passed** em `python -m pytest`; **All checks passed** em Ruff; **No broken requirements found** em `pip check`; `compileall -q app scripts tests` concluiu sem erros. As imagens e dados de referência são inteiramente fictícios, com marca `SEM VALIDADE`; não houve envio a APIs externas. Pesos, checkpoint por imagem e resultados detalhados ficam fora do Git. O JSON agregado contém apenas contagens e métricas. Não há validação com fotos reais, GPU nem layouts oficiais.

## Critérios de aceite

- [x] 12 documentos distintos, split ajuste/avaliação e variantes sem vazamento.
- [x] Original e CLAHE comparados com o mesmo motor e mesmas imagens.
- [x] CER/WER definidos e medidos com dígitos/acentos preservados.
- [x] Exact match por campo/condição, ausências e falhas reportadas.
- [x] JSON válido, revisão e campos inventados medidos, com controle negativo.
- [x] Carregamento, inferência e latência total registrados, com mediana/p95 e limitação de n pequeno.
- [x] Regressão final, lint, dependências e compilação após documentação.
- [x] Atualizar `PROGRESSO.md`, revisar diff/segredos, commit e push após gate.

## Perguntas de banca

1. Por que CER/WER sobre candidatos brutos difere do exact match no JSON validado?
2. Por que preservar pontuação, acentos e zeros na normalização?
3. O que uma amostra de uma imagem por degradação permite concluir?
4. Por que p95 de n=1 não é uma estimativa de desempenho de cauda?
5. Por que 23/24 campos corretos ainda resulta em apenas 3/4 documentos inteiramente corretos?

## Próxima etapa proposta

Etapa 11: interface Angular Material é opcional pelo plano; decidir com o responsável se será implementada ou adiada. O Swagger e o endpoint já permitem demonstrar extração e revisão do JSON.

## Status de aprovação

Etapa 10 concluída; gate final autorizado pelo responsável.
