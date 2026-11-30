# CoPilotoOCR

Prova de conceito independente para receber imagens sintéticas de documentos, reconhecer texto localmente e retornar JSON para revisão humana. O projeto não autentica documentos, não reconhece rostos, não consulta cadastros e não usa dados reais.

## Estado atual

A Etapa 02 fornece apenas a base FastAPI e o endpoint de saúde. O motor PaddleOCR ainda não é carregado e nenhum peso foi baixado. A ausência do motor aparece de forma explícita em `/health` sem impedir a inicialização do serviço.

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

O serviço deve permanecer limitado a `localhost` durante o desenvolvimento. Fixtures, uploads, pesos e resultados locais não devem ser versionados.
