# ADR-008 — Endpoint local com matriz em memória e concorrência unitária

## Contexto

O adaptador PaddleOCR usava caminho de arquivo no smoke, mas a API não deve persistir uploads. O runtime CPU leva dezenas de segundos na primeira inferência e não havia garantia de acesso concorrente seguro a uma mesma instância.

## Decisão

Adicionar `PaddleOCREngine.predict_image(np.ndarray)` para passar a imagem BGR diretamente ao PaddleOCR. O endpoint valida o multipart, fecha `UploadFile`, corrige EXIF, aplica CLAHE, chama OCR, parser e contrato Pydantic, retornando `200` também para extração parcial. O documento permanece `unknown` até confirmação; não se deduz tipo apenas por campos presentes.

Usar uma instância lazy do motor e `threading.BoundedSemaphore(1)` por processo. A execução pesada roda em thread para não bloquear o loop assíncrono. O timeout padrão de 90 segundos retorna `504`; a thread pode concluir depois da resposta, mantendo a trava até terminar. Uma nova solicitação durante esse intervalo recebe `429`. Pesos ausentes retornam `503`; erros inesperados retornam `500` sanitizado.

## Limites e alternativas

- A trava é por processo: iniciar vários workers cria várias instâncias e altera o limite real de concorrência. A configuração de demonstração usa um worker em localhost.
- `asyncio.wait_for` não cancela a inferência nativa já iniciada; o teste confirma que a trava permanece ocupada após timeout.
- O parser multipart do framework pode usar arquivo temporário de spool para upload maior; o `UploadFile` é fechado em `finally`. Não há retenção pela aplicação após a requisição nem arquivo de resultado.
- Não expor o serviço a uma rede externa sem decisão própria. Sem autenticação, o endpoint é apenas para demonstração local.
