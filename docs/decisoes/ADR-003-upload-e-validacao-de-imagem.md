# ADR-003 — Upload multipart e validação de imagem

## Contexto

O endpoint deve rejeitar entradas inválidas antes de processamento caro, sem confiar no nome do arquivo ou em um MIME declarado incorreto. O projeto também precisa corrigir orientação EXIF sem persistir a imagem.

## Decisão

Usar `UploadFile`/multipart do FastAPI e Pillow para verificar assinatura e decodificação real. Aceitar somente JPEG e PNG, comparar o formato detectado com o MIME declarado, limitar o upload a 10 MB e a 20 megapixels e aplicar `ImageOps.exif_transpose` em memória. Erros retornam códigos HTTP controlados sem stack trace.

O endpoint recebe `side` limitado a `front`, `back` ou `unknown`. Após uma imagem válida, a Etapa 04 retorna `503` porque o OCR ainda não foi conectado; a resposta inclui apenas metadados técnicos da imagem, sem texto ou recortes.

## Alternativas

- Confiar na extensão: rejeitado porque o nome pode ser falsificado.
- Confiar somente no `Content-Type`: rejeitado porque o cliente controla o cabeçalho.
- Decodificar com OpenCV já nesta etapa: adiado para a etapa de pré-processamento; Pillow é suficiente para validação e EXIF.
- Salvar upload em disco: rejeitado por retenção desnecessária antes da política de armazenamento estar definida.

## Consequências

- Arquivos inválidos falham antes do OCR.
- A imagem permanece em memória e o objeto multipart é fechado após a leitura.
- A validação não autentica documento e não garante qualidade de reconhecimento.
