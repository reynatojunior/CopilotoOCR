# Etapa 04 — Upload e validação de imagem

**Projeto:** CoPilotoOCR
**Data:** 30/11/2026
**Status:** implementação, testes, smoke HTTP, commit e push concluídos

## Objetivo

Validar entradas JPEG/PNG antes de qualquer OCR, rejeitando arquivos vazios, corrompidos, incompatíveis, grandes ou com dimensões excessivas. Corrigir orientação EXIF em memória, aceitar frente/verso separadamente e não reter imagens.

## Implementação

`app/image_processing.py` faz a validação em camadas:

1. rejeita arquivo vazio e bytes acima de 10 MB;
2. exige MIME declarado `image/jpeg` ou `image/png`;
3. usa Pillow para verificar assinatura, decodificação e corrupção;
4. compara o formato real com o MIME declarado;
5. corrige orientação EXIF com `ImageOps.exif_transpose`;
6. rejeita mais de 20 megapixels;
7. devolve somente metadados técnicos.

`POST /v1/documents/extract` lê o multipart em memória, fecha o upload em `finally` e retorna:

- `400` para vazio/corrompido;
- `415` para MIME/formato incompatível;
- `413` para tamanho ou pixels excedentes;
- `422` para multipart sem imagem ou `side` inválido;
- `503` para imagem válida enquanto o OCR ainda não está disponível.

## Testes

Foram cobertos PNG e JPEG válidos, EXIF orientação 6, MIME falso, corrupção, MIME não permitido, limite de bytes, limite de pixels, upload válido, ausência de arquivo e `side` inválido.

## Comandos e resultados reais

| Comando | Resultado |
|---|---|
| `python -m pip install python-multipart` | versão 0.0.34 instalada |
| `python -m pytest` após a primeira implementação | 15 passed, 5 falhas; Pillow perdeu `format` após `copy()` |
| correção de preservação de `image.format` | aplicada em `app/image_processing.py` |
| `python -m pytest` final | **20 passed**, 1 warning conhecido de `TestClient`/Starlette/httpx |
| `python -m ruff check .` | **All checks passed** |
| `python -m pip check` | **No broken requirements found** |
| `python -m compileall -q app scripts tests` | **passed** |
| Uvicorn + `curl.exe -F` com `doc-001.png` | HTTP **503** controlado; PNG 1600×1000, 1.600.000 pixels, `side=front` |

O `503` no smoke é esperado: a imagem passou pela validação e o motor OCR ainda pertence à Etapa 05.

## Privacidade e riscos

- Nenhuma imagem é gravada em disco pelo endpoint.
- O nome de arquivo não participa da decisão de formato.
- Metadados de dimensões e EXIF podem aparecer no erro controlado, mas texto e imagem não são retornados.
- Limites de bytes e pixels reduzem risco de processamento excessivo, mas timeout e concorrência ainda serão refinados nas etapas seguintes.

## Critérios de aceite

- [x] JPEG/PNG válidos aceitos pelo validador.
- [x] Assinatura real comparada ao MIME declarado.
- [x] Arquivos corrompidos e formatos não permitidos rejeitados.
- [x] Limite de 10 MB implementado.
- [x] Limite de 20 megapixels implementado.
- [x] Orientação EXIF normalizada em memória.
- [x] `side` limitado a `front`, `back` e `unknown`.
- [x] Nenhuma retenção de upload no endpoint.
- [x] Testes unitários, negativos, limites, lint, dependências e smoke HTTP executados.
- [x] `PROGRESSO.md`, revisão final, commit e push executados após aprovação explícita.

## Perguntas para banca

1. Por que validar MIME e assinatura real?
2. Por que o nome do arquivo não é confiável?
3. O que a correção EXIF altera e por que ela deve ser registrada no pipeline?
4. Por que uma imagem válida ainda pode retornar `503`?
5. Como o limite de pixels protege o processamento?

## Próxima etapa proposta

Etapa 05: instalar e validar PaddleOCR/PaddlePaddle localmente, executar inferência real em fixture limpa, registrar modelo/idioma/versões, preservar caixas/textos/escores e medir carregamento inicial versus inferência aquecida.

## Status de aprovação

**Etapa 04:** concluída, commitada e publicada.
**Próximo gate:** nova autorização humana para iniciar a Etapa 05.
