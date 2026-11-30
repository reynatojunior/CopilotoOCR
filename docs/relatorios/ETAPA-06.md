# Etapa 06 — Pré-processamento OpenCV e comparação preliminar

**Projeto:** CoPilotoOCR

**Data:** 30/11/2026
**Status:** implementação técnica concluída; gate final autorizado

## Objetivo

Implementar orientação, redimensionamento, CLAHE e perspectiva de forma explícita e rastreável; gerar variantes degradadas sintéticas; e comparar OCR original e pré-processado usando o mesmo motor, a mesma imagem e a mesma instância de `PaddleOCREngine`.

## Conceitos

OpenCV executa transformações clássicas sobre a matriz de pixels; não é treinamento de IA. A orientação EXIF corrige a interpretação espacial antes da conversão. O redimensionamento proporcional evita deformar a geometria. O CLAHE redistribui contraste local no canal de luminosidade. O warp de perspectiva usa quatro pontos fornecidos, sem inferir uma geometria não observada. Nenhuma dessas transformações autentica o documento.

## Implementação

- `app/image_preprocessing.py`: decodificação com `ImageOps.exif_transpose`, pipeline BGR, metadados e codificação PNG.
- `scripts/generate_degraded_variants.py`: rotação de 90 graus, sombra central, desfoque gaussiano, perspectiva e JPEG qualidade 35.
- `scripts/evaluate_preprocessing.py`: executa original e pré-processado e imprime contagem, score médio, textos e latência.
- `tests/test_preprocessing.py`: orientação EXIF, dimensões/CLAHE, perspectiva, redimensionamento e saída PNG.
- `docs/decisoes/ADR-005-pre-processamento-opencv.md`: decisão e trade-offs.
- `requirements.txt` e `pyproject.toml`: OpenCV contrib fixado em `4.10.0.84`.

## Falha encontrada e correção

A primeira execução da comparação não chegou ao OCR porque `pytest-tmp` estava sob ACL de outro contexto do ambiente gerenciado e a criação de `pytest-tmp/preprocess-smoke` falhou com `PermissionError`. O script foi ajustado para gravar em `results/preprocess-smoke/`, diretório ignorado pelo Git. A execução seguinte iniciou o PaddleOCR local e terminou com sucesso; nenhum arquivo existente foi removido ou teve permissões alteradas.

## Variantes sintéticas

O conjunto base continua separado em `ajuste` e `avaliacao`, com 12 documentos distintos. As cinco variantes desta etapa derivam somente de `tests/fixtures/synthetic/ajuste/doc-001.png` e ficam em `tests/fixtures/synthetic/variantes`, fora dos dois splits:

| Condição | Arquivo | Transformação |
|---|---|---|
| rotação | `doc-001-rotacao-90.png` | 90 graus no sentido horário |
| sombra | `doc-001-sombra.png` | faixa vertical com multiplicação de luminosidade |
| desfoque | `doc-001-desfoque.png` | Gaussian blur 11×11, sigma 3 |
| perspectiva | `doc-001-perspectiva.png` | warp com quadrilátero deslocado |
| compressão | `doc-001-compressao.jpg` | JPEG qualidade 35 |

O `manifest.json` registra a fonte e a condição de cada arquivo. Todos os dados continuam sintéticos e exibem `SEM VALIDADE`.

## Comparação real preliminar

Comando executado:

```powershell
& .\.venv\Scripts\python.exe -m scripts.evaluate_preprocessing `
  --image tests\fixtures\synthetic\ajuste\doc-001.png
```

O comando usou o cache local de modelos e salvou a variante em `results/preprocess-smoke/`. Resultado real sanitizado:

| Medida | Original | CLAHE no canal L |
|---|---:|---:|
| dimensões | 1600×1000 | 1600×1000 |
| transformações | — | `clahe_l_channel` |
| detecções | 17 | 17 |
| score médio | 0,997985 | 0,997613 |
| inferência | 23.322,35 ms | 21.702,77 ms |

As 17 transcrições foram iguais nesta execução. Correção apurada na Etapa 08: o `�` visto no console decorreu de codificação da saída; escapes Unicode confirmaram os acentos nos dados. A diferença de latência é uma amostra única e não é uma conclusão de desempenho.

## Testes e verificações reais

| Verificação | Resultado |
|---|---|
| `python -m pytest` | **29 passed** |
| `python -m ruff check .` | **All checks passed** |
| `python -m pip check` | **No broken requirements found** |
| `python -m compileall -q app scripts tests` | **passed** |
| geração de variantes | **5 variantes + manifest.json** |
| comparação PaddleOCR real | **17 vs. 17 detecções; textos iguais nesta amostra** |

## Limitações, riscos e privacidade

- A comparação usa uma fixture limpa e uma transformação CLAHE; não demonstra melhoria universal.
- As variantes degradadas foram geradas, mas a avaliação científica por condição, CER/WER e exact match pertence à Etapa 10.
- Score do OCR não é probabilidade calibrada de correção.
- Os pontos de perspectiva são parâmetros explícitos; o sistema ainda não os estima automaticamente.
- Imagens, pesos e resultados locais ficam fora do Git; não há envio a API externa.
- O pipeline não extrai campos, valida CPF, autentica documentos nem reconhece pessoas.

## Critérios de aceite

- [x] Orientação EXIF aplicada antes do processamento e coberta por teste.
- [x] Dimensões e proporção preservadas no redimensionamento.
- [x] Transformações e dimensões registradas em metadados.
- [x] CLAHE disponível sem binarização automática.
- [x] Perspectiva parametrizada por quatro pontos.
- [x] Variantes de rotação, sombra, desfoque, perspectiva e compressão geradas.
- [x] Comparação preliminar com o mesmo motor e a mesma imagem executada.
- [x] Testes, lint, dependências e compilação executados.
- [x] `PROGRESSO.md`, revisão final e verificação de segredos após aprovação do gate.
- [x] Commit e push; confirmar hashes local e remoto.

## Perguntas para banca

1. Por que aplicar EXIF antes da conversão para BGR?
2. Por que CLAHE no canal L pode ser preferível a equalizar cada canal RGB?
3. Por que a igualdade de 17 detecções não prova melhoria de qualidade?
4. Que evidência seria necessária para escolher automaticamente original ou pré-processado?
5. Por que não se deve inventar pontos de perspectiva?

## Próxima etapa proposta

Etapa 07: parser por rótulos e geometria, usando o texto e as caixas do OCR, com campos ausentes, ordem variável, acentos, zeros e ambiguidades cobertos por fixtures.

## Status de aprovação

**Etapa 06:** implementação, testes e comparação preliminar concluídos; gate final autorizado pelo responsável.
