# Interface local do CoPilotoOCR

Interface Angular Material da Etapa 11 para enviar uma imagem **sintética** JPEG/PNG, conferir a prévia, analisar pelo OCR local, editar os campos e confirmar a revisão antes de baixar o JSON. Quando a análise falha ou deixa campos vazios, a tela oferece **reenviar a foto** ou **preencher manualmente**. A interface não grava os campos em cadastro nem envia a imagem a um serviço externo.

## Preparação

Na raiz do projeto, crie o ambiente Python e prepare os pesos conforme o [README principal](../README.md). Use Node.js 22.12 ou superior e npm. No PowerShell, em outro terminal:

```powershell
cd frontend
npm ci
npm run start
```

Abra `http://127.0.0.1:4301`. O servidor de desenvolvimento encaminha `/api` para o backend local em `http://127.0.0.1:8101`; ele precisa estar iniciado:

```powershell
& .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8101
```

Execute o comando acima na raiz do repositório. A primeira inferência em CPU pode levar mais tempo, pois carrega os modelos. Use `tests/fixtures/synthetic/ajuste/doc-001.png` para a demonstração. O limite do arquivo é 10 MB; o backend valida também assinatura, integridade e dimensões.

## Verificação

```powershell
cd frontend
npm run build
npm run test:ci
npm run test:e2e
npm audit --omit=dev --audit-level=high
```

O E2E inicia sozinho backend em `8101` e frontend em `4301`, usa Chrome local e faz uma extração real da fixture fictícia. As capturas e relatórios de teste ficam ignorados pelo Git. Se o npm apresentar erro de certificado em um ambiente corporativo com CA no Windows, é possível executar a sessão com `$env:NODE_OPTIONS='--use-system-ca'`; não desative a verificação TLS.

Se os dois servidores já estiverem rodando para teste manual, execute os testes de navegador com `$env:COPILOTO_E2E_REUSE_SERVERS='1'; npm run test:e2e`. Esse modo reutiliza `4301/8101` sem encerrá-los; o padrão continua iniciando servidores isolados.

## Foto sem leitura suficiente

Se nenhum campo for reconhecido, se algum campo esperado faltar ou se houver aviso de baixa confiança, valor inválido ou ambiguidade, a interface pausa a revisão e pede uma escolha. **Reenviar foto** abre novamente o seletor sem apagar os dados anteriores caso a escolha seja cancelada. **Preencher manualmente** abre o formulário, preservando os campos que o OCR já havia lido quando há resultado parcial. A mesma opção aparece se a requisição falhar. É preciso ter pelo menos um campo preenchido e marcar a conferência humana para baixar o arquivo.

O JSON de preenchimento manual usa `review_schema_version: "1.0"`, `entry_mode: "manual"` ou `"manual_completion"` e `validation_status: "not_validated"`. Quando houve OCR parcial, o resultado original aparece em `ocr_result`. Esse arquivo de revisão manual **não é** uma resposta do contrato `schema_version: "1.0"` da API; nenhuma validação automática dos valores digitados é alegada. O JSON de revisão normal do OCR usa `entry_mode: "ocr_reviewed"`.

Se a prévia abrir, mas o servidor disser **Arquivo recusado**, o conteúdo pode estar em formato diferente daquele declarado pelo nome/MIME. Abra a imagem num editor e **exporte uma nova cópia** JPEG ou PNG antes de reenviar; mudar apenas `.webp` ou `.png` para `.jpg` não converte o arquivo. O backend continua exigindo coincidência entre o formato real e o declarado. Uma rejeição de arquivo é distinguida de uma falha de leitura OCR na tela.

## Dados e limites

O JSON baixado contém os campos editados e `human_review` com data de confirmação. Ele é um artefato local de demonstração. A prévia usa URL temporária do navegador e é revogada ao trocar de arquivo; o backend não persiste resultados, embora o framework possa descarregar o multipart temporariamente no disco. O OCR não autentica documentos ou pessoas. Nesta fase, use apenas imagens fictícias/sintéticas.
