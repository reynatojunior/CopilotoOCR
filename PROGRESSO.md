# Progresso do CoPilotoOCR

## Etapa 01 — Diagnóstico do ambiente e escopo

- Status: concluída tecnicamente.
- Ambiente registrado: Python 3.13.0, CPU Intel Core i7-7700K com 8 processadores lógicos, GPU NVIDIA GTX 1060 6 GB, Git 2.47.0.
- Escopo independente confirmado: documentos sintéticos, sem dados reais, sem autenticação documental, sem reconhecimento facial e sem chamadas externas na inferência.
- Relatório: `docs/relatorios/ETAPA-01.md`.

## Etapa 02 — Estrutura Python, FastAPI e health

- Status: concluída, commitada e publicada.
- Ambiente: `.venv` próprio com Python 3.13.0.
- Dependências fixadas: FastAPI 0.165.0, Pydantic 2.14.4, Uvicorn 0.55.0, HTTPX 0.29.0, Pytest 9.2.0 e Ruff 0.17.6.
- Entrega: configuração, contrato Pydantic, `GET /health`, testes e documentação inicial.
- Resultados reais: 5 testes aprovados; Ruff aprovado; `pip check` aprovado; compilação Python aprovada; smoke HTTP 200 aprovado.
- Advertência: aviso de depreciação do `TestClient`/Starlette/httpx, sem falha funcional.
- Motor OCR: PaddleOCR/PaddlePaddle ainda não instalados; validação de inferência real fica para a Etapa 05.
- Relatório: `docs/relatorios/ETAPA-02.md`.
- Commit inicial: `a29b501ee4bf5abdafbbec63694c5c83ceffcf26`.
- Push: concluído em `origin/main`; hash remoto confirmado.

## Repositório

- Remote: `https://github.com/reynatojunior/CopilotoOCR.git`
- Branch: `main`.
- Estado Git: `main` alinhada com `origin/main`.
- Visibilidade: remoto criado pelo responsável; nenhuma credencial foi armazenada no projeto.

## Etapa 03 — Documentos sintéticos e ground truth

- Status: concluída tecnicamente e pronta para publicação.
- Entrega: gerador determinístico Pillow, layout `id-ficticio-v1`, ground truth JSON, transcrições e manifesto com hashes.
- Dataset: 12 documentos limpos; 8 em `ajuste` e 4 em `avaliacao`; 37 arquivos gerados.
- Segurança metodológica: somente dados inventados, marca `SEM VALIDADE`, sem imagens reais ou documentos oficiais.
- Resultados: 9 testes aprovados; Ruff, `pip check` e compilação aprovados; inspeção visual aprovada após correção do campo de data.
- Relatório: `docs/relatorios/ETAPA-03.md`.

## Próxima ação

## Etapa 04 — Upload e validação de imagem

- Status: concluída tecnicamente e pronta para publicação.
- Entrega: multipart, validação de JPEG/PNG, MIME contra assinatura, corrupção, limites de bytes/pixels, EXIF e `side`.
- Privacidade: upload mantido em memória e fechado após leitura; nenhuma imagem persistida.
- Resultados: 20 testes aprovados; Ruff, `pip check`, compilação e smoke HTTP aprovados.
- Advertência: `TestClient`/Starlette/httpx emite warning de depreciação sem falha funcional.
- Relatório: `docs/relatorios/ETAPA-04.md`.

## Próxima ação

## Etapa 05 — Motor PaddleOCR local

- Status: concluída tecnicamente e pronta para publicação.
- Runtime: PaddlePaddle 3.2.2 CPU, PaddleOCR 3.7.0, PaddleX 3.7.2, Python 3.13.0.
- Modelos: `PP-OCRv5_server_det` e `latin_PP-OCRv5_mobile_rec`, idioma `pt`.
- Smoke real: 17 detecções com texto, caixas e scores; carregamento de 10.007,22 ms e inferência de 22.318,73 ms.
- Resultados: 23 testes aprovados; Ruff, `pip check`, compilação e preparação de pesos aprovados.
- Nota corrigida na Etapa 08: o `�` visto no console era codificação da saída; a serialização Unicode preservou os acentos. GPU não foi presumida.
- Relatório: `docs/relatorios/ETAPA-05.md`.

## Próxima ação

## Etapa 06 — Pré-processamento OpenCV

- Status: concluída tecnicamente; gate final autorizado.
- Entrega: orientação EXIF, resize proporcional, CLAHE no canal L, perspectiva por quatro pontos e metadados de transformações.
- Variantes: rotação, sombra, desfoque, perspectiva e compressão JPEG, derivadas de fixture sintética do conjunto de ajuste.
- Comparação real: 17 detecções em original e CLAHE, transcrições iguais nessa amostra; scores médios 0,997985 e 0,997613.
- Resultados: 29 testes aprovados; Ruff, `pip check` e compilação aprovados.
- Limitação: comparação preliminar de uma imagem limpa; não demonstra ganho de qualidade geral.
- Relatório: `docs/relatorios/ETAPA-06.md`.

## Próxima ação

## Etapa 07 — Parser por rótulos e geometria

- Status: concluída tecnicamente; gate final autorizado.
- Entrega: associação determinística de NOME, CPF, RG, DATA DE NASCIMENTO e filiações às regiões OCR, com candidatos, evidências e ambiguidades.
- Smoke real: 17 detecções na fixture `doc-001`; seis valores associados, incluindo duas filiações, em 25.404,54 ms de inferência.
- Resultados: 36 testes aprovados; Ruff, `pip check` e compilação aprovados.
- Nota corrigida na Etapa 08: os acentos do smoke real foram preservados no Unicode; a renderização do console os mostrou como `�`.
- Relatório: `docs/relatorios/ETAPA-07.md`.

## Próxima ação

## Etapa 08 — Normalização, validação e schema Pydantic

- Status: concluída tecnicamente; gate final autorizado.
- Entrega: CPF com dígitos verificadores, datas reais e não futuras, campos nulos para candidatos inválidos/ambíguos, evidências e avisos no JSON Pydantic.
- Smoke real: 17 detecções, quatro campos simples e duas filiações no layout sintético; JSON `1.0`, zero avisos e revisão humana obrigatória.
- Resultados: 54 testes aprovados; Ruff, `pip check` e compilação aprovados.
- Correção de evidência: os acentos do OCR estavam íntegros em Unicode; o `�` observado anteriormente era da renderização do console.
- Relatório: `docs/relatorios/ETAPA-08.md`.

## Próxima ação

## Etapa 09 — Integração do endpoint completo

- Status: concluída tecnicamente; gate final autorizado.
- Entrega: upload JPEG/PNG validado até JSON `1.0` com PaddleOCR em matriz de memória, parser, evidências, avisos e revisão humana obrigatória.
- Smoke real: HTTP `200` na fixture sintética com quatro campos simples, duas filiações, `tipo_nao_confirmado` e `processing_ms=32.960,32` na execução.
- Controle: uma inferência por processo; `429` ocupado, `503` motor ausente, `504` timeout e `500` falha interna sanitizada.
- Resultados: 60 testes aprovados; Ruff, `pip check` e compilação aprovados.
- Limites: timeout não cancela inferência nativa; spool temporário do multipart pode ocorrer, sem retenção pela aplicação.
- Relatório: `docs/relatorios/ETAPA-09.md`.

## Próxima ação

## Etapa 10 — Experimento e métricas por condição

- Status: concluída tecnicamente; gate final autorizado.
- Amostra: 12 documentos limpos, cinco degradações de um documento do ajuste e um controle negativo; 36 inferências originais/CLAHE, todas concluídas.
- Avaliação limpa: ambos os modos tiveram 23/24 campos corretos e 3/4 documentos inteiramente corretos; a segunda filiação foi a falha recorrente.
- Degradações: rotação perdeu nome/CPF/RG; desfoque perdeu data e CLAHE piorou essa amostra; sombra, perspectiva e JPEG 35 foram 6/6 em uma única origem.
- Controle negativo: zero campos inventados em ambos os modos; JSON válido e revisão obrigatória em 36/36 execuções.
- Resultados: 65 testes aprovados; Ruff, `pip check` e compilação aprovados. Resumo em `docs/resultados/ETAPA-10.json`.
- Limites: amostras pequenas, ordem fixa original/CLAHE e nenhuma foto real; não há evidência de ganho geral com CLAHE.
- Relatório: `docs/relatorios/ETAPA-10.md`.

## Próxima ação

## Etapa 11 — Interface Angular Material e revisão manual

- Status: concluída tecnicamente; publicação autorizada pelo responsável.
- Entrega: interface Angular Material local com upload JPEG/PNG, prévia, seleção de lado, revisão/editoração dos campos, alertas, confirmação humana e download JSON.
- Fluxo de baixa confiança: erro de arquivo é distinguido de falha OCR; leitura incompleta, ambígua ou com score baixo oferece reenvio da foto ou preenchimento manual. Entrada manual registra `entry_mode` e `validation_status: not_validated`.
- Layouts adicionais: regras experimentais para CNH, carteira antiga de identidade e cartão de identidade/CIN. CPF inválido permanece candidato para revisão e não é corrigido automaticamente.
- Resultados: 68 testes Python aprovados; 7 testes unitários Angular aprovados; E2E de upload real, leitura incompleta, baixa confiança, reenvio, arquivo incompatível e viewport móvel aprovados; Ruff, compilação Python, build Angular e auditoria de produção npm aprovados.
- Validação local das duas imagens fornecidas: a carteira antiga retornou nome, CPF candidato e Registro Geral; o cartão retornou nome, RG, data e duas filiações, com CPF inválido sinalizado.
- Privacidade: imagens pessoais usadas somente em validação local; nenhuma foi adicionada ao repositório ou ao commit.
- Relatório: `docs/relatorios/ETAPA-11.md`.
- ADR: `docs/decisoes/ADR-010-interface-local-angular.md`.

## Próxima ação

Etapa 12 — documentação final, roteiro de demonstração offline e defesa do projeto.
