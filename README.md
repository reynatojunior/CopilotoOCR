# CoPilotoOCR

Prova de conceito independente para receber imagens sintéticas de documentos, reconhecer texto localmente e retornar JSON para revisão humana. O projeto não autentica documentos, não reconhece rostos, não consulta cadastros e não usa dados reais.

## Estado atual

A Etapa 03 fornece o gerador determinístico de documentos fictícios, ground truth e referências textuais. A base FastAPI da Etapa 02 permanece disponível. O motor PaddleOCR ainda não é carregado e nenhum peso foi baixado; a ausência do motor aparece de forma explícita em `/health` sem impedir a inicialização do serviço.

## Execução local

No Windows PowerShell:

```powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
& .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Abra `http://127.0.0.1:8000/docs` para o Swagger ou consulte:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

## Testes e lint

```powershell
& .\.venv\Scripts\python.exe -m pytest
& .\.venv\Scripts\python.exe -m ruff check .
```

## Fixtures sintéticas

Gere novamente o conjunto limpo, com seed fixa e splits separados:

```powershell
& .\.venv\Scripts\python.exe -m scripts.generate_fixtures `
  --output tests\fixtures\synthetic `
  --seed 20261130
```

O conjunto versionado contém 12 documentos fictícios (`8 ajuste` e `4 avaliacao`), cada um com PNG, ground truth JSON e transcrição de referência. Todos exibem `SEM VALIDADE` e não reproduzem documento oficial.

O serviço deve permanecer limitado a `localhost` durante o desenvolvimento. Fixtures, uploads, pesos e resultados locais não devem ser versionados.

## PaddleOCR local

Na Etapa 05, o runtime validado é PaddlePaddle 3.2.2 CPU com PaddleOCR 3.7.0/PaddleX 3.7.2, modelo PP-OCRv5 e reconhecimento `pt`. Prepare os pesos oficiais uma vez e depois execute o smoke local:

```powershell
& .\.venv\Scripts\python.exe -m scripts.download_ocr_models
& .\.venv\Scripts\python.exe -m scripts.smoke_ocr `
  --image tests\fixtures\synthetic\ajuste\doc-001.png
```

Os pesos ficam em `.paddlex/official_models` e são ignorados pelo Git. A inferência normal do adaptador exige esses pesos locais e não baixa modelos automaticamente.

## Upload na Etapa 04

`POST /v1/documents/extract` recebe `image` via multipart e `side` opcional (`front`, `back` ou `unknown`). Antes de qualquer OCR, valida tamanho, MIME declarado contra assinatura real, corrupção, formato JPEG/PNG, pixels e orientação EXIF. O arquivo permanece em memória e é fechado ao fim da requisição.

Enquanto o motor OCR não estiver disponível, um upload válido retorna `503` controlado com o resumo técnico da imagem; arquivos inválidos retornam `400`, `415` ou `413` conforme a causa.
