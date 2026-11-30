# Etapa 09 — Integração do endpoint completo

**Projeto:** CoPilotoOCR

**Data:** 30/11/2026

**Status:** implementação técnica concluída; gate final autorizado

## Objetivo e conceitos

Integrar upload validado, orientação/CLAHE, detecção e reconhecimento PaddleOCR, parser e validação Pydantic em `POST /v1/documents/extract`. A resposta é uma proposta de extração com evidência e revisão humana obrigatória, inclusive quando campos estão ausentes.

## Implementação

- `app/ocr_engine.py`: inferência a partir de matriz NumPy, mantendo o caminho de arquivo para smokes anteriores.
- `app/main.py`: pipeline em memória, resultado `200`, tratamento sanitizado de indisponibilidade/ocupação/timeout/falha, trava por processo.
- `app/config.py`: timeout configurável, padrão 90 segundos.
- `tests/test_extract_endpoint.py`: sucesso parcial, EXIF, lado, concorrência após timeout e erro interno.
- `tests/test_image_processing.py`: caso de motor ausente atualizado para o contrato real.
- `scripts/smoke_endpoint.py`: chamada HTTP real com fixture sintética.
- `docs/decisoes/ADR-008-endpoint-ocr-local.md`: decisão e limites.

O `UploadFile` é fechado em `finally`. A matriz BGR vai diretamente ao motor, sem arquivo intermediário da aplicação. O framework pode fazer spool temporário de multipart grande, removido pelo fechamento. A trava permanece na thread enquanto o OCR nativo continua, mesmo se a resposta já tiver atingido timeout.

## Inferência real no endpoint

Comando:

```powershell
& .\.venv\Scripts\python.exe -m scripts.smoke_endpoint `
  --image tests\fixtures\synthetic\ajuste\doc-001.png
```

Resultado: HTTP `200`; nome `PESSOA FICTÍCIA ÁUREA 01`, CPF `900.000.001-75`, RG `FIC-000001`, nascimento `1990-05-15` e duas filiações; CNH `null`. `requires_human_review=true`; aviso `tipo_nao_confirmado`; imagem 1600×1000, transformação `clahe_l_channel`; `processing_ms=32.960,32` na execução. Esse tempo inclui preparação do motor nessa requisição e não é estatística de desempenho. O script imprime escapes Unicode para manter os acentos intactos em console Windows.

## Testes e falha corrigida

| Verificação | Resultado |
|---|---|
| `python -m pytest` | **60 passed** |
| `python -m ruff check .` | **All checks passed** |
| `python -m pip check` | **No broken requirements found** |
| `python -m compileall -q app scripts tests` | **passed** |
| smoke HTTP com OCR real | **200 e JSON com evidências e revisão obrigatória** |

O primeiro teste de concorrência executava duas chamadas com portais separados do `TestClient`; o fechamento do primeiro portal esperava a thread terminar e o segundo pedido atingia timeout, sem medir contenção. As duas chamadas passaram a usar o mesmo cliente ativo. O teste confirmou `504` para a primeira e `429` para a segunda enquanto a thread continuava ocupada. A suíte passou depois da correção.

## Limitações, riscos e privacidade

- A resposta não autentica documento, CPF, identidade ou filiação. O tipo `unknown` requer confirmação humana.
- A trava é por processo; usar múltiplos workers muda a concorrência total e o uso de memória.
- Timeout encerra a espera HTTP, mas não interrompe a inferência nativa já iniciada.
- Multipart pode usar spool temporário do framework; o upload é fechado. A aplicação não persiste a imagem nem resultados.
- Este endpoint não tem autenticação; mantenha bind em `127.0.0.1`.
- A avaliação científica em múltiplas condições, CER/WER e exact match pertence à Etapa 10.

## Critérios de aceite

- [x] Upload válido percorre OCR real até JSON Pydantic `200`.
- [x] Extração parcial é `200` com avisos e revisão obrigatória.
- [x] Entrada inválida preserva erros `400`/`413`/`415`.
- [x] Motor ausente `503`, ocupado `429`, timeout `504` e falha interna `500` sanitizados.
- [x] Nenhum arquivo intermediário é escrito pela aplicação durante inferência.
- [x] EXIF, dimensões, transformação e lado aparecem nas evidências.
- [x] Testes, lint, dependências, compilação e smoke real executados.
- [x] Atualizar `PROGRESSO.md`, revisar diff/segredos, commit e push após gate.

## Perguntas de banca

1. Por que o endpoint retorna `200` mesmo com campos ausentes?
2. O que acontece com a thread de OCR quando a requisição atinge timeout?
3. Por que uma trava por processo não limita a concorrência de vários workers?
4. Como as caixas do OCR permanecem vinculadas ao lado e à imagem processada?
5. Qual é a diferença entre spool temporário do multipart e retenção persistente da aplicação?

## Próxima etapa proposta

Etapa 10: medir CER/WER, exact match por campo, latência e falhas por condição no conjunto sintético separado de ajuste e avaliação.

## Status de aprovação

Etapa 09 concluída; gate final autorizado pelo responsável.
