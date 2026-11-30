# Etapa 02 — Estrutura Python, FastAPI e health

**Projeto:** CoPilotoOCR
**Data:** 30/11/2026
**Status:** implementação e testes concluídos; aprovação para commit/push pendente

## Objetivo

Criar a fundação executável do projeto independente: venv próprio, dependências reproduzíveis, configuração local, contrato Pydantic, endpoint FastAPI de saúde e testes automatizados. O motor OCR não foi instalado nesta etapa; sua instalação e inferência real pertencem à Etapa 05.

## Conceitos para defesa

- FastAPI expõe uma interface HTTP e gera OpenAPI/Swagger para o contrato futuro.
- Pydantic valida o formato da resposta; isso não valida a autenticidade de um documento.
- O endpoint de saúde verifica a disponibilidade dos pacotes planejados, mas não carrega modelo, não baixa peso e não processa imagem.
- A execução padrão usa `127.0.0.1`, reduzindo exposição acidental da API na rede.
- A ausência do motor é uma condição controlada: serviço saudável não significa OCR pronto.

## Arquivos implementados

- `app/main.py`: aplicação FastAPI e `GET /health`.
- `app/schemas.py`: modelos Pydantic `HealthResponse` e `OCREngineStatus`.
- `app/config.py`: bind local, porta e limites de imagem para etapas futuras.
- `app/__init__.py`: pacote Python.
- `tests/test_health.py`: testes positivos, negativos e de método não permitido.
- `requirements.txt`: dependências com versões efetivamente instaladas.
- `pyproject.toml`: metadados, configuração do pytest e Ruff.
- `.gitignore`: venv, caches, pesos, uploads, logs e resultados locais.
- `README.md`: instalação e execução local.
- `docs/decisoes/ADR-001-base-fastapi-e-ambiente.md`: decisão arquitetural.

## Como funciona

`GET /health` chama `detect_ocr_engine()`, que consulta apenas a presença dos módulos `paddle` e `paddleocr` com `importlib.util.find_spec`. A resposta preserva o mesmo formato mesmo quando os módulos não existem:

```json
{
  "status": "ok",
  "service": "copiloto-ocr",
  "schema_version": "1.0",
  "ocr_engine": {
    "name": "paddleocr",
    "available": false,
    "reason": "paddle_e_paddleocr_nao_instalados"
  }
}
```

Esse resultado é um status operacional, não uma inferência de OCR e não contém texto, imagem, CPF ou evidência documental.

## Dependências e ambiente

- Python 3.13.0, em `CopilotoOCR/.venv`.
- FastAPI 0.165.0.
- Pydantic 2.14.4.
- Uvicorn 0.55.0.
- HTTPX 0.29.0.
- Pytest 9.2.0.
- Ruff 0.17.6.

O ambiente foi criado sem reutilizar `backend/ai-service/.venv`. Nenhum peso OCR foi baixado. O PaddleOCR/PaddlePaddle será validado isoladamente na Etapa 05, depois da base HTTP e do contrato estarem estáveis.

## Comandos e resultados reais

| Comando | Resultado |
|---|---|
| `python -m venv CopilotoOCR/.venv` | aprovado |
| `CopilotoOCR/.venv/Scripts/python.exe -m pip install -r requirements.txt` | aprovado; dependências instaladas |
| `python -m pytest` | **5 passed**, 1 warning de depreciação `TestClient`/Starlette/httpx |
| `python -m ruff check .` | **All checks passed** |
| `python -m pip check` | **No broken requirements found** |
| `python -m compileall -q app tests` | **passed** |
| Uvicorn em `127.0.0.1:8765` + `GET /health` | HTTP 200; schema e status esperados |

O aviso do `TestClient` não causou falha e será reavaliado quando o ecossistema disponibilizar a alternativa indicada pelo próprio aviso. Não foi instalado um pacote não previsto apenas para silenciar o warning.

## Alternativas e trade-offs

- **FastAPI vs. Flask:** FastAPI oferece contrato OpenAPI e validação integrada com menor código para o endpoint futuro multipart.
- **Uvicorn vs. servidor embutido:** Uvicorn é adequado para a execução ASGI local e simples da prova de conceito.
- **Detecção por `find_spec` vs. importação do modelo:** a checagem não falha por ausência do OCR e não dispara carregamento ou download; a limitação é não comprovar que o modelo funciona.
- **PaddleOCR apenas na Etapa 05:** reduz o acoplamento entre fundação HTTP e compatibilidade do motor. EasyOCR continua alternativa se o smoke test do PaddleOCR falhar.

## Privacidade e riscos

- O serviço não recebe upload nesta etapa e não retorna conteúdo pessoal.
- O bind padrão é local; não expor à rede sem nova autorização.
- O `.gitignore` cobre pesos, uploads, logs e resultados, mas cada etapa que criar arquivos deverá verificar o escopo antes de persistir dados.
- Versões atuais funcionaram no Python 3.13 para a camada HTTP, mas isso não prova compatibilidade do PaddlePaddle no Windows.

## Critérios de aceite

- [x] Estrutura Python mínima criada.
- [x] Venv próprio criado e dependências instaladas.
- [x] Versões fixadas após instalação e smoke test.
- [x] `GET /health` responde 200 com contrato Pydantic.
- [x] Motor ausente é reportado sem derrubar o serviço.
- [x] Testes positivo, negativo, limite/método e rota desconhecida executados.
- [x] Lint, verificação de dependências e compilação executados.
- [x] Swagger disponível via FastAPI em `/docs` durante a execução local.
- [x] Nenhum dado real, peso OCR ou chamada externa de inferência utilizado.
- [ ] `PROGRESSO.md` atualizado após aprovação explícita.
- [ ] Commit e push do primeiro estado executados após autorização explícita.

## Perguntas para banca

1. Por que o health pode retornar 200 enquanto o motor OCR está indisponível?
2. O que o Pydantic garante e o que ele não garante sobre um documento?
3. Por que a API começa limitada a `localhost`?
4. Por que a instalação do OCR foi separada da fundação FastAPI?
5. O que será necessário provar na Etapa 05 para dizer que há inferência real?

## Próxima etapa proposta

Etapa 03: gerar documentos sintéticos e ground truth reproduzíveis, com marca `SEM VALIDADE`, separação entre ajuste e avaliação e seed fixada. A Etapa 03 deve começar somente após aprovação deste relatório e dos testes da Etapa 02.

## Status de aprovação

**Etapa 02:** tecnicamente concluída, sem commit/push.
**Aguardando:** aprovação humana para atualizar `PROGRESSO.md`, revisar o diff, fazer verificações finais e criar o primeiro commit/push no remoto privado.
