# ADR-001 — Base FastAPI e ambiente independente

## Contexto

O CoPilotoOCR deve evoluir separado do CoPiloto PMERJ, executar localmente e começar sem banco, LLM ou chamadas externas durante a inferência. A primeira entrega precisa validar o contrato de saúde antes do OCR real.

## Decisão

Usar Python em venv próprio, FastAPI para a interface HTTP inicial, Pydantic para o contrato e Uvicorn para execução local. O endpoint `GET /health` retorna a disponibilidade dos pacotes do motor planejado sem carregar modelo, baixar pesos ou expor dados pessoais.

O bind padrão é `127.0.0.1`. Limites de imagem já ficam centralizados na configuração para serem aplicados na etapa de upload.

## Alternativas

- Flask: menor abstração, mas sem o contrato OpenAPI e a validação integrada que ajudam nesta prova de conceito.
- Django: escopo maior que o necessário para um serviço sem banco nesta fase.
- Instalação do PaddleOCR já nesta etapa: aumentaria o risco de compatibilidade e misturaria a fundação HTTP com a validação do motor, que pertence à Etapa 05.

## Consequências

- O serviço pode iniciar e ser testado mesmo com OCR indisponível.
- A Etapa 05 deverá validar PaddlePaddle/PaddleOCR em ambiente limpo e registrar suas versões reais.
- `/health` informa disponibilidade de pacotes, não comprova inferência nem qualidade de OCR.
