# CoPilotoOCR

Prova de conceito independente para receber imagens sintéticas de documentos, reconhecer texto localmente e retornar JSON para revisão humana. O projeto não autentica documentos, não reconhece rostos, não consulta cadastros e não usa dados reais.

## Estado atual

A Etapa 11 acrescenta uma interface Angular Material local para enviar imagens sintéticas, ver a prévia e revisar/confirmar os campos antes de baixar um JSON. O experimento reproduzível da Etapa 10 e o endpoint de extração continuam disponíveis.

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

## Upload da foto na interface

Prepare os pesos OCR conforme a seção abaixo. Para usar a interface, inicie o backend local em `8101` e, em outro terminal, o Angular em `4301`:

```powershell
& .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8101
```

```powershell
cd frontend
npm ci
npm run start
```

Abra `http://127.0.0.1:4301`, escolha uma imagem JPEG/PNG fictícia (por exemplo, `tests/fixtures/synthetic/ajuste/doc-001.png`), selecione o lado e clique em **Analisar imagem**. Revise/edite os campos e confirme a revisão para baixar o JSON. Se a leitura falhar ou vier incompleta, escolha **Reenviar foto** ou **Preencher manualmente**. O [guia do frontend](frontend/README.md) contém os testes e limites. O projeto permanece independente do CoPiloto PMERJ; não há envio automático para o cadastro.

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

O parser também possui regras experimentais para dois layouts de identidade: carteira antiga com `REGISTRO GERAL`/`REGISTRO CIVIL` e cartão com campos `NOME`, `RG/UF`, CPF, data e filiação. O suporte é parcial e mantém revisão obrigatória; CPF inválido fica como candidato/aviso e não é corrigido por adivinhação. Imagens pessoais usadas em testes locais não fazem parte do repositório.

## PaddleOCR local

Na Etapa 05, o runtime validado é PaddlePaddle 3.2.2 CPU com PaddleOCR 3.7.0/PaddleX 3.7.2, modelo PP-OCRv5 e reconhecimento `pt`. Prepare os pesos oficiais uma vez e depois execute o smoke local:

```powershell
& .\.venv\Scripts\python.exe -m scripts.download_ocr_models
& .\.venv\Scripts\python.exe -m scripts.smoke_ocr `
  --image tests\fixtures\synthetic\ajuste\doc-001.png
```

Os pesos ficam em `.paddlex/official_models` e são ignorados pelo Git. A inferência normal do adaptador exige esses pesos locais e não baixa modelos automaticamente.

## Pré-processamento OpenCV

O pipeline mantém a imagem original em memória e oferece transformações explícitas: correção de orientação EXIF, redimensionamento proporcional, CLAHE no canal de luminosidade LAB e correção de perspectiva por quatro pontos. Não há binarização automática. Cada saída retorna metadados com dimensões, flags e lista de transformações.

Gere variantes degradadas sintéticas e execute a comparação preliminar:

```powershell
& .\.venv\Scripts\python.exe -m scripts.generate_degraded_variants `
  --source tests\fixtures\synthetic\ajuste\doc-001.png `
  --output tests\fixtures\synthetic\variantes

& .\.venv\Scripts\python.exe -m scripts.evaluate_preprocessing `
  --image tests\fixtures\synthetic\ajuste\doc-001.png
```

As variantes ficam separadas do conjunto de ajuste/avaliação e são descritas por `manifest.json`. O resultado da comparação é gravado em `results/preprocess-smoke/`, ignorado pelo Git.

## Parser de campos na Etapa 07

O parser associa texto e caixas do OCR a NOME, CPF, RG, DATA DE NASCIMENTO e filiações. Ele preserva a transcrição bruta, evidencia as regiões utilizadas e marca candidatos conflitantes como ambíguos. Execute o smoke com a fixture sintética e os pesos locais já preparados:

```powershell
& .\.venv\Scripts\python.exe -m scripts.smoke_parser `
  --image tests\fixtures\synthetic\ajuste\doc-001.png
```

## Validação e contrato JSON na Etapa 08

O contrato separa campos validados de candidatos brutos, inclui evidências (texto, score, caixa e lado), avisos e metadados da imagem. A revisão humana é sempre obrigatória. Execute o smoke local sobre uma fixture sintética:

```powershell
& .\.venv\Scripts\python.exe -m scripts.smoke_contract `
  --image tests\fixtures\synthetic\ajuste\doc-001.png
```

O JSON do script usa escapes Unicode para preservar acentos mesmo em consoles Windows com codificação incompatível.

## Experimento sintético na Etapa 10

O conjunto tem 12 documentos limpos (8 de ajuste e 4 de avaliação), cinco variantes degradadas derivadas apenas do ajuste e um controle negativo. Execute a avaliação original/CLAHE depois de preparar os pesos locais:

```powershell
& .\.venv\Scripts\python.exe -m scripts.generate_negative_fixture
& .\.venv\Scripts\python.exe -m scripts.evaluate_dataset
```

O checkpoint detalhado fica em `results/etapa-10/runs.jsonl` (ignorado pelo Git); a execução retoma medições concluídas. O resumo agregado está em [docs/resultados/ETAPA-10.json](docs/resultados/ETAPA-10.json) e a interpretação em [docs/relatorios/ETAPA-10.md](docs/relatorios/ETAPA-10.md). Os dois modos têm ordem fixa e cada degradação tem uma única imagem de origem, portanto as diferenças não provam ganho geral de qualidade.

## Endpoint completo na Etapa 09

`POST /v1/documents/extract` recebe `image` via multipart e `side` opcional (`front`, `back` ou `unknown`). Antes do OCR, valida tamanho, MIME declarado contra assinatura real, corrupção, formato JPEG/PNG e pixels. Em seguida aplica EXIF/CLAHE, faz OCR local na matriz em memória e retorna JSON conforme o schema `1.0`, inclusive quando a extração é parcial. O tipo fica `unknown` até ser confirmado e a revisão humana é obrigatória.

O limite de inferência é uma por processo. Motor ocupado retorna `429`; pesos/motor indisponíveis, `503`; timeout, `504`; falha interna, `500` sem stack trace. O timeout padrão é 180 segundos (`COPILOTO_OCR_TIMEOUT_SECONDS`). O arquivo multipart pode ser temporariamente descarregado em disco pelo framework para uploads maiores e é fechado ao fim da requisição; a aplicação não grava imagem nem resultados. Execute o smoke real:

```powershell
& .\.venv\Scripts\python.exe -m scripts.smoke_endpoint `
  --image tests\fixtures\synthetic\ajuste\doc-001.png
```
