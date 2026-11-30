# Etapa 05 — Motor PaddleOCR local

**Projeto:** CoPilotoOCR
**Data:** 30/11/2026
**Status:** implementação, smoke real, testes, commit e push concluídos

## Objetivo

Validar um motor OCR pré-treinado local em fixture limpa, registrando versão, idioma, device, regiões detectadas, textos, scores e tempos de carregamento/inferência. Não houve treinamento, LLM, consulta cadastral ou envio da imagem a API externa.

## Ambiente efetivamente validado

- Python 3.13.0 em venv próprio.
- PaddlePaddle 3.2.2; `paddle.is_compiled_with_cuda()` = `False`.
- PaddleOCR 3.7.0.
- PaddleX 3.7.2.
- NumPy 2.3.5.
- OpenCV contrib 4.10.0.84, trazido pelo núcleo OCR/PaddleX.
- Device: `cpu`.
- Modelo de detecção: `PP-OCRv5_server_det`.
- Modelo de reconhecimento: `latin_PP-OCRv5_mobile_rec`.
- Idioma solicitado: `pt`.
- Módulos de orientação documental, unwarping e orientação de linha: desabilitados.

## Inferência real

Comando executado:

```powershell
& .\.venv\Scripts\python.exe -m scripts.smoke_ocr `
  --image tests\fixtures\synthetic\ajuste\doc-001.png
```

Resultado real final:

- carregamento do pipeline: **10.007,22 ms**;
- inferência: **22.318,73 ms**;
- detecções: **17**;
- cada detecção retornou texto, score e polígono em coordenadas da imagem;
- scores observados no smoke: aproximadamente 0,990 a 1,000;
- CPF, RG, data e rótulos foram detectados;
- correção apurada na Etapa 08: os acentos estavam corretos nos dados; o console renderizou `�`. A serialização ASCII com escapes Unicode confirmou os caracteres originais.

O pipeline também demonstrou cache: em execuções posteriores os modelos foram reutilizados de `.paddlex/official_models`, sem novo download. Esse diretório não é versionado.

## Falhas e correções registradas

1. O wheel PaddlePaddle 3.3.1 instalou no Python 3.13, mas a inferência falhou em Windows CPU com `NotImplementedError: ConvertPirAttribute2RuntimeAttribute ... onednn`.
2. O erro persistiu com PP-OCRv6 e PP-OCRv5 usando o runtime 3.3.1.
3. O runtime 3.2.2 foi testado com os mesmos pesos e a inferência passou.
4. O host BOS apresentou erro de certificado CA no downloader Python; o PaddleOCR usou fallback oficial HuggingFace para obter os pesos. A inferência posterior foi local, sem chamada externa.
5. O cache padrão `C:\Users\root\.cache\paddle` foi bloqueado pelo ambiente gerenciado; o adaptador redireciona o perfil de cache do processo para a pasta do projeto, ignorada pelo Git.

## Implementação

- `app/ocr_engine.py`: adaptador lazy, cache local, verificação de pesos, normalização de resultados e tempos.
- `scripts/download_ocr_models.py`: preparação explícita dos pesos oficiais.
- `scripts/smoke_ocr.py`: smoke real sanitizado.
- `tests/test_ocr_engine.py`: contrato de normalização e caminho de pesos ausentes.
- `requirements.txt`/`pyproject.toml`: versões do runtime fixadas após o smoke.
- `docs/decisoes/ADR-004-paddleocr-local.md`: decisão e alternativas.

## Testes e resultados reais

| Verificação | Resultado |
|---|---|
| `python -m pytest` | **23 passed** |
| `python -m ruff check .` | **All checks passed** |
| `python -m pip check` | **No broken requirements found** |
| `python -m compileall -q app scripts tests` | **passed** |
| normalização de payload sintético | textos, scores e polígonos preservados |
| pesos ausentes | `OCREngineUnavailable` controlado |
| smoke PaddleOCR real | 17 detecções, caixas, scores e latência reais |

## Limitações e privacidade

- O resultado é OCR, não extração de campos, validação de CPF ou autenticação.
- Score do OCR não é probabilidade calibrada de correção.
- O modelo pré-treinado não foi ensinado no curso; a versão/documentação efetivamente usada deve ser citada.
- A fixture é limpa e sintética; não representa fotos reais, sombras, desfoque ou perspectiva.
- Pesos e caches ficam fora do Git; a imagem permanece local e não é enviada a API externa durante a inferência.

## Critérios de aceite

- [x] Runtime PaddlePaddle/PaddleOCR compatível validado no Windows/Python 3.13.
- [x] Inferência real em fixture limpa.
- [x] Textos, caixas e scores reais capturados.
- [x] Modelo, idioma, versão e device registrados.
- [x] Carregamento e inferência medidos separadamente.
- [x] Caminho controlado para pesos ausentes.
- [x] CPU validada; GPU não presumida.
- [x] Testes, lint, dependências e compilação executados.
- [x] `PROGRESSO.md`, revisão final, commit e push executados após aprovação explícita.

## Perguntas para banca

1. Por que `PP-OCRv5` foi escolhido após testar `PP-OCRv6`?
2. Por que trocar 3.3.1 por 3.2.2 é uma decisão baseada em evidência e não em preferência?
3. O que representa cada caixa e score retornado pelo motor?
4. Como distinguir erro de reconhecimento de uma falha de codificação do terminal?
5. Por que o score médio alto não prova exact match nem autenticidade?

## Próxima etapa proposta

Etapa 06: pré-processamento OpenCV e comparação controlada entre imagem original e variante, com orientação, dimensão, transformação e condições degradadas.

## Status de aprovação

**Etapa 05:** concluída, commitada e publicada.
**Próximo gate:** nova autorização humana para iniciar a Etapa 06.
