# Etapa 07 — Parser por rótulos e geometria

**Projeto:** CoPilotoOCR

**Data:** 30/11/2026

**Status:** implementação técnica concluída; gate final autorizado

## Objetivo e conceitos

Associar regiões de texto detectadas pelo OCR aos campos do layout sintético inicial. Detecção encontra caixas, reconhecimento produz texto e score; o parser usa rótulos e posição para formar candidatos. Isso não é NER nem autenticação. Score alto não garante valor correto.

## Implementação

- `app/field_parser.py`: rótulos conhecidos, geometria de polígonos, candidatos brutos, ambiguidade, evidência e filiações múltiplas.
- `scripts/smoke_parser.py`: inferência real local seguida da associação de campos.
- `tests/test_field_parser.py`: ordem variável, acentos, zeros, ausências, conflitos, múltiplas filiações e polígonos inválidos.
- `docs/decisoes/ADR-006-parser-rotulos-geometria.md`: regras e limites.

Exemplo: `NOME:` em `(100,30)` e `PESSOA FICTÍCIA ÁUREA 01` em `(300,30)` formam um candidato com as duas detecções como evidência. Dois CPFs diferentes sob rótulos CPF produzem `value=None`, `ambiguous=True` e ambos os candidatos preservados.

## Inferência real na fixture sintética

Comando:

```powershell
& .\.venv\Scripts\python.exe -m scripts.smoke_parser `
  --image tests\fixtures\synthetic\ajuste\doc-001.png
```

PaddleOCR local retornou 17 detecções em 25.404,54 ms. O parser associou NOME, CPF `900.000.001-75`, RG `FIC-000001`, data `1990-05-15` e duas filiações; cada campo teve duas detecções de evidência (rótulo e valor), sem rótulos não resolvidos. O nome e as filiações conservaram `�` em alguns acentos, exatamente como retornados pelo OCR. Não foram autocorrigidos. Isso ainda não é exact match do ground truth nem mede a taxa de acerto do dataset.

## Testes e verificações

Regressão executada após a implementação e o smoke real:

| Verificação | Resultado |
|---|---|
| `python -m pytest` | **36 passed** |
| `python -m ruff check .` | **All checks passed** |
| `python -m pip check` | **No broken requirements found** |
| `python -m compileall -q app scripts tests` | **passed** |

## Limitações e privacidade

As regras cobrem somente o layout fictício inicial e podem falhar em linhas tortas ou fotos mais degradadas. O valor bruto pode estar errado mesmo quando associado ao rótulo correto. Ausência e conflito não são completados por suposição. A inferência ocorreu localmente em dados sintéticos; não há armazenamento de imagem pelo parser nem envio a serviços externos.

## Critérios de aceite

- [x] Campos ausentes permanecem sem valor.
- [x] Duplicatas conflitantes ficam ambíguas, com candidatos preservados.
- [x] Filiações múltiplas, numeradas e não numeradas, preservadas.
- [x] Rótulos com acentos ou substituições observadas no OCR real reconhecidos.
- [x] Ordem da lista OCR não determina a associação; coordenadas são usadas.
- [x] Zeros à esquerda e texto original preservados.
- [x] Smoke com OCR real em fixture limpa executado.
- [x] Regressão, lint, dependências e compilação finais.
- [x] Atualizar `PROGRESSO.md`, revisar diff/segredos, commit e push após gate.

## Perguntas de banca

1. Qual é a diferença entre reconhecer texto e associá-lo a um campo?
2. Por que não basta procurar CPF com regex no texto inteiro?
3. Como o parser trata dois candidatos conflitantes?
4. Por que manter o caractere `�` no valor bruto?
5. Por que um score de OCR alto não valida o CPF nem a identidade?

## Próxima etapa proposta

Etapa 08: normalização, validação determinística e schema Pydantic, com CPF, datas, campos nulos e evidências consistentes.

## Status de aprovação

Etapa 07 concluída; gate final autorizado pelo responsável.
