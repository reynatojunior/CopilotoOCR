# Etapa 03 — Documentos sintéticos e ground truth

**Projeto:** CoPilotoOCR
**Data:** 30/11/2026
**Status:** implementação, validação visual, testes, commit e push concluídos

## Objetivo

Criar um gerador reproduzível de documentos fictícios para testar OCR sem usar fotografias reais. Cada documento tem imagem, ground truth JSON, transcrição de referência e registro de hashes. Os documentos de ajuste e avaliação são distintos e não compartilham variantes.

## Conceitos para defesa

- Uma fixture sintética é uma entrada controlada para testar comportamento, não evidência de desempenho em documentos reais.
- Ground truth é a referência esperada para medir reconhecimento e extração; não é uma resposta produzida pelo OCR.
- Uma seed fixa torna a geração auditável e permite comparar versões do pipeline.
- Separar ajuste e avaliação evita medir o sistema em variantes que já influenciaram decisões de desenvolvimento.
- `SEM VALIDADE` deixa explícito que o artefato não é documento oficial.

## Implementação

### Gerador

`scripts/generate_fixtures.py` usa Pillow e uma seed explícita para renderizar o layout `id-ficticio-v1` em PNG RGB de 1600×1000. O layout inclui:

- cabeçalho `DOCUMENTO DE IDENTIFICAÇÃO FICTÍCIO`;
- marca `SEM VALIDADE` em destaque;
- área abstrata `FOTO FICTÍCIA`, sem rosto;
- nome, CPF sintético, RG sintético, data de nascimento e dois itens de filiação;
- aviso `DADOS INVENTADOS • NÃO REPRODUZ DOCUMENTO OFICIAL`.

O CPF é calculado com dígitos verificadores apenas para permitir testar a regra matemática depois; isso não representa titularidade nem qualquer pessoa real.

### Artefatos gerados

Em `tests/fixtures/synthetic/`:

- `ajuste/`: 8 documentos-base;
- `avaliacao/`: 4 documentos-base;
- cada documento: `.png`, `.json` e `.txt`;
- `manifest.json`: seed, layout, contagem e SHA-256 dos PNGs e JSONs.

Total gerado: 37 arquivos — 12 PNGs, 12 JSONs, 12 transcrições e 1 manifesto.

## Reprodutibilidade

O teste gera dois diretórios com a mesma seed e compara a árvore completa de hashes. Outro teste confirma que seeds diferentes alteram a renderização. Os IDs `doc-001` a `doc-008` pertencem somente a `ajuste`; `doc-009` a `doc-012` pertencem somente a `avaliacao`.

## Comandos e resultados reais

| Comando | Resultado |
|---|---|
| `python -m pip install Pillow` | Pillow 13.0.0 instalado no venv |
| `python -m scripts.generate_fixtures --output tests/fixtures/synthetic --seed 20261130` | 12 documentos gerados |
| inspeção visual de `ajuste/doc-001.png` | aprovada após correção da coluna da data |
| `python -m pytest` | **9 passed**, 1 warning conhecido de `TestClient`/Starlette/httpx |
| `python -m ruff check .` | **All checks passed** |
| `python -m pip check` | **No broken requirements found** |
| `python -m compileall -q app scripts tests` | **passed** |
| leitura do manifesto | 12 documentos; 8 ajuste; 4 avaliação; seed 20261130; 37 arquivos |

Na primeira execução, o Pytest não conseguiu acessar o diretório temporário padrão do ambiente gerenciado. A configuração foi ajustada para `pytest-tmp/` na raiz do projeto, coberta pelo `.gitignore`; a execução subsequente passou integralmente.

## Alternativas e trade-offs

- Pillow foi escolhido por ser suficiente para desenho 2D local, leve e sem modelo de IA.
- Um layout único reduz a variabilidade e torna a Etapa 05 verificável; não deve ser confundido com suporte universal a RG/CNH/CIN.
- Os dados textuais são claramente sintéticos e incluem acentos para testar preservação de Unicode.
- As degradações serão geradas separadamente para não misturar a validação do gerador com a avaliação de pré-processamento.

## Privacidade, riscos e limitações

- Não há fotografias, rostos, titulares ou documentos oficiais.
- Os nomes e identificadores são marcados como fictícios; o CPF sintético serve apenas para teste de dígitos verificadores.
- A aparência é didática e não modela hologramas, fontes de segurança, microtexto ou qualquer mecanismo de autenticidade.
- A qualidade futura do OCR nesses PNGs não permite declarar desempenho operacional.

## Critérios de aceite

- [x] Gerador determinístico com seed registrada.
- [x] Pelo menos 10 documentos sintéticos distintos; foram gerados 12.
- [x] Marca `SEM VALIDADE` presente na arte e na transcrição.
- [x] Ground truth JSON e transcrição de referência para cada documento.
- [x] Splits separados: 8 ajuste e 4 avaliação.
- [x] Nenhum documento-base ou variante compartilhado entre os splits.
- [x] Testes de campos, dimensões, hashes, reprodutibilidade e seed diferente.
- [x] Inspeção visual corrigiu sobreposição do rótulo da data.
- [x] `PROGRESSO.md`, revisão final, commit e push executados após aprovação explícita.

## Perguntas para banca

1. Por que ground truth não é o mesmo que a saída do OCR?
2. Por que uma seed precisa ser registrada?
3. Por que uma variante degradada do mesmo documento não pode aparecer nos dois splits?
4. O que a marca `SEM VALIDADE` protege e o que ela não prova?
5. Por que bons resultados em 12 imagens sintéticas não demonstram adequação operacional?

## Próxima etapa proposta

Etapa 04: validar upload e imagem — assinatura/MIME real, JPEG/PNG, corrupção, limite de 10 MB, limite de 20 megapixels e orientação EXIF — sem ainda conectar inferência OCR real.

## Status de aprovação

**Etapa 03:** concluída, commitada e publicada.
**Próximo gate:** nova autorização humana para iniciar a Etapa 04.
