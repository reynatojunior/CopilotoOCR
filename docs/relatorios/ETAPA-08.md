# Etapa 08 — Normalização, validação e schema Pydantic

**Projeto:** CoPilotoOCR

**Data:** 30/11/2026

**Status:** implementação técnica concluída; gate final autorizado

## Objetivo e conceitos

Transformar candidatos do parser em campos validados e JSON auditável. O dígito verificador do CPF verifica consistência, não titularidade. Data válida é uma data existente e não futura. Evidência associa o texto e o polígono realmente detectados ao campo; score do OCR não é probabilidade de correção. Toda resposta exige revisão humana.

## Implementação

- `app/validators.py`: CPF, data, nomes e RG; preservação de zeros e acentos.
- `app/schemas.py`: `ExtractedFields`, `FieldEvidence`, `ProcessedImageInfo` e `ExtractionResponse`, com limites Pydantic e `requires_human_review=true`.
- `app/extraction_contract.py`: promove apenas candidatos únicos e válidos, preserva candidatos brutos e evidências, produz avisos.
- `scripts/smoke_contract.py`: OCR local, parser e resposta JSON na fixture sintética.
- `tests/test_extraction_contract.py`: positivos, negativos, limites, ambiguidades e contrato direto.
- `docs/decisoes/ADR-007-validacao-e-contrato-json.md`: decisão e alternativas.

Exemplo: `90000000175` vira `900.000.001-75` após verificar os dois dígitos. `900.000.001-76` produz `cpf=null`, candidato bruto preservado e aviso. `31/04/1990` não vira data válida. CPF ausente não é inferido de outra região.

## Smoke real e correção de evidência anterior

Comando executado:

```powershell
& .\.venv\Scripts\python.exe -m scripts.smoke_contract `
  --image tests\fixtures\synthetic\ajuste\doc-001.png
```

Resultado final: 17 detecções; quatro campos simples (nome, CPF, RG e data) e duas filiações preenchidos; `numero_registro_cnh=null`; zero avisos; schema `1.0`; `requires_human_review=true`. O tempo ponta a ponta da execução final, incluindo carregamento do motor, foi 38.655,82 ms. As evidências contêm texto, score, caixa e lado `front`; a imagem processada foi 1600×1000 sem transformações nessa execução. É uma única fixture limpa, sem inferência sobre desempenho geral.

Uma investigação desta etapa corrigiu a leitura dos smokes anteriores: a saída do console mostrava `�` em acentos, mas o JSON serializado com escapes ASCII revelou `\u00cd`, `\u00c1` e `\u00c3` correspondentes a Í, Á e Ã. Os dados internos e o JSON mantinham os acentos; os relatórios 05–07, ADRs 004/006 e `PROGRESSO.md` receberam correção factual. Um teste separado com `�` real confirma que esse candidato não é validado automaticamente.

## Comandos e resultados reais

| Verificação | Resultado |
|---|---|
| `python -m pytest` | **54 passed** |
| `python -m ruff check .` | **All checks passed** |
| `python -m pip check` | **No broken requirements found** |
| `python -m compileall -q app scripts tests` | **passed** |
| Smoke PaddleOCR + parser + contrato | **17 detecções; 4 campos e 2 filiações; JSON válido** |

## Limitações, riscos e privacidade

- O tipo `id_ficticio_v1` foi informado no script por se tratar de fixture conhecida; classificação de tipo a partir de imagem não foi implementada.
- O contrato ainda não é resposta do endpoint HTTP; integração pertence à Etapa 09.
- RG não tem verificação nacional universal; sua preservação não equivale a autenticação.
- Os limiares de score são hipóteses e exigem calibração; zero avisos não dispensa revisão humana.
- Os dados usados são sintéticos. Nenhuma imagem foi enviada a API externa nem gravada pelo construtor do contrato.

## Critérios de aceite

- [x] CPF válido/inválido, sequência repetida e zeros cobertos.
- [x] Datas impossíveis, futuras e formato brasileiro normalizado para ISO.
- [x] Campo ausente/ambíguo fica `null`, com candidato e evidência preservados.
- [x] Filiações múltiplas e número CNH `null` no layout inicial.
- [x] JSON Pydantic com evidências, avisos, dimensões, transformações e revisão obrigatória.
- [x] Inferência real em fixture sintética e regressão executadas.
- [x] Atualizar status da Etapa 08 em `PROGRESSO.md`, revisar diff/segredos, commit e push após gate.

## Perguntas de banca

1. Por que um CPF matematicamente válido não identifica seu titular?
2. Por que a saída guarda candidatos inválidos como evidência, mas retorna campo `null`?
3. Como o schema impede uma resposta sem revisão humana?
4. Como distinguir erro real de OCR de problema de codificação do terminal?
5. Por que o tipo do documento não deve ser presumido automaticamente?

## Próxima etapa proposta

Etapa 09: conectar upload, pré-processamento, OCR, parser e contrato ao endpoint, com erros controlados, limites de concorrência e sem retenção por padrão.

## Status de aprovação

Etapa 08 concluída; gate final autorizado pelo responsável.
