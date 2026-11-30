# CoPiloto PMERJ --- Projeto independente de visão computacional

**Plano mestre v1.0 \| CIASEG / PUC-Rio \| 30/11/2026**

## 1. Objetivo e escopo

Construir uma prova de conceito independente que receba uma fotografia de documento fictício, detecte e reconheça texto, extraia campos e devolva JSON validado para revisão humana. Não integrar ao CoPiloto PMERJ nesta fase. Não alterar seu repositório. Nome de pasta sugerido: `CopilotoOCR`; nome do remoto a decidir no primeiro commit. Não autenticar documentos, reconhecer rostos, consultar cadastros, inferir identidade ou usar dados reais. Não enviar imagens a APIs externas. Sem Docker, sem banco de dados e sem LLM no núcleo inicial. Usar somente modelos pré-treinados; não afirmar que foram ensinados no curso sem consultar o material da disciplina.

## 2. Instruções obrigatórias ao Codex

Atue como engenheiro sênior e professor de visão computacional. Leia este documento integralmente. Inspecione ambiente, Git e PROGRESSO.md. Apresente exclusivamente o plano da próxima etapa, arquivos, alternativas, dependências, riscos e critérios de aceite. Aguarde autorização explícita. Implemente apenas a etapa autorizada. Crie e execute testes automatizados positivos, negativos e de limites, regressões, lint, tipos e build quando aplicável. Registre comandos, resultados reais e falhas. Corrija e reteste; se bloqueado, pare e explique. Não invente métricas nem confunda mocks com inferência real. Explique didaticamente o que fez, como funciona, por que escolheu a abordagem, alternativas e conceitos do curso. Gere `docs/relatorios/ETAPA-NN.md` com evidências e perguntas de banca. Aguarde aprovação explícita antes de atualizar PROGRESSO.md, revisar diff, verificar segredos e dados, fazer commit e push. No primeiro commit, solicite autorização para criar remoto privado e confirme proprietário, nome e visibilidade. Verifique hash, branch e push. Pare e aguarde autorização para próxima etapa. Não use force-push nem altere outro projeto. Qualquer mudança após aprovação exige novos testes e aprovação. Não solicite chaves em chat.

## 3. Arquitetura proposta

Python 3 em venv, versão compatível com PaddlePaddle/PaddleOCR a verificar no Windows; FastAPI, Pydantic, OpenCV (headless quando adequado), PaddleOCR com modelos leves de detecção e reconhecimento latino/português, pytest, Ruff. Fixar versões após smoke test; não presumir GPU compatível. CPU primeiro; GPU opcional após medição. Pesos pré-treinados baixados previamente, cache local fora do Git. EasyOCR é alternativa caso instalação ou qualidade inviabilize PaddleOCR; Tesseract como baseline opcional. Não instalar múltiplos motores sem necessidade. Interface mínima FastAPI Swagger inicialmente; Angular + Material independente opcional após núcleo, sem NestJS adicional nesta fase.

``` mermaid
flowchart TD
 A[Foto sintética] --> B[Validação e decodificação]
 B --> C[OpenCV: orientação e pré-processamento]
 C --> D[PaddleOCR: detecção de texto]
 D --> E[Reconhecimento de caracteres]
 E --> F[Texto, caixas e confiança]
 F --> G[Parser de campos por rótulo e posição]
 G --> H[Pydantic e validações determinísticas]
 H --> I[JSON com evidências e alertas]
 I --> J[Revisão humana]
```

### Conceitos para defesa

Imagem digital é uma matriz de pixels; resolução, iluminação, perspectiva e ruído influenciam a leitura. OpenCV executa transformações clássicas, não necessariamente IA. Detecção localiza regiões textuais; reconhecimento converte recortes em sequências de caracteres. Redes convolucionais e mecanismos de atenção/Transformers podem participar conforme arquitetura efetivamente selecionada; registrar modelo, versão e documentação, sem atribuir arquitetura não verificada. OCR não é NER: o parser associa texto a campos por regras e geometria. Confiança do OCR não é probabilidade calibrada de correção do campo. Inferência usa pesos já treinados, sem treinamento local. JSON é representação estruturada, não prova de autenticidade.

## 4. Requisitos

RF01 receber JPEG/PNG por upload multipart; RF02 validar bytes, formato, tamanho e dimensões; RF03 orientar imagem e testar pré-processamento; RF04 detectar e reconhecer texto com caixas e escores; RF05 extrair campos; RF06 normalizar datas e documentos sem inventar; RF07 retornar JSON com alertas e evidência por campo; RF08 permitir revisão e correção (Swagger/JSON inicialmente, interface opcional); RF09 medir desempenho e exportar resultados sintéticos; RF10 aceitar frente e verso separadamente quando necessário, sem mesclar documentos diferentes automaticamente.

RNF: execução local, bind em localhost por padrão, sem retenção de imagens por padrão, sem logs de texto pessoal, limite inicial 10 MB e 20 megapixels por imagem (ajustável após teste), timeout e concorrência limitada, erro claro em arquivo inválido, sem chamadas externas na inferência após baixar pesos, dependências reproduzíveis, testes e relatórios. Se câmera móvel for implementada, acesso via contexto seguro HTTPS ou localhost; não expor API à rede sem autorização. Upload de foto funciona sem acesso direto à câmera. Usar imagens claramente marcadas SEM VALIDADE, layouts simplificados e dados inventados, sem reproduzir elementos de segurança oficiais.

## 5. Pipeline detalhado

1.  Receber bytes, validar MIME real e assinatura, limitar tamanho e pixels antes de processamento caro; rejeitar arquivos corrompidos e formatos não aceitos. Não confiar em nome de arquivo. Corrigir orientação EXIF.
2.  Manter original em memória; comparar imagem original com variante redimensionada, contraste/CLAHE ou correção de perspectiva quando necessária. Não aplicar binarização indiscriminadamente: pode apagar caracteres. Documentar transformações e coordenadas.
3.  PaddleOCR retorna regiões, textos e escores de reconhecimento. Adaptar a API à versão instalada; carregar modelo uma vez. Registrar modelo e idioma reais. Ordenar regiões por linhas/posição; preservar caixas e lado do documento.
4.  Parser determinístico: normalizar rótulos para comparação (NOME, CPF, RG, DATA DE NASCIMENTO, FILIAÇÃO), usar valor na mesma linha ou região próxima, respeitar limites de campos e layout. Regex para candidatos de CPF/data, nunca para inferir nome. Layout inicial único fictício inspirado em documento de identificação; segundo layout CNH/CIN fictício somente após validação do primeiro. Tipo desconhecido deve sinalizar revisão. Não confundir número de registro da CNH com RG/CPF. CIN usa CPF como identificador; não inventar RG separado. Filiação pode ter mais de um nome; não presumir ordem ou parentesco sem rótulo.
5.  Validar CPF por dígitos verificadores (não confirma titularidade); RG como string sem regra universal; datas ISO válidas e não futuras para nascimento; preservar zeros à esquerda, acentos e texto original. Não autocorrigir dígitos duvidosos. Campo ausente = null; ambíguo = alerta e revisão. Dados inválidos podem permanecer como candidato bruto, não como valor validado.
6.  Pydantic valida contrato. Evidência deve apontar texto e caixa realmente detectados. Escore baixo ou conflito gera revisão. Nenhum resultado é automaticamente aprovado. Limiares iniciais são hipóteses, calibrar com dados sintéticos.

## 6. Contrato API

`GET /health` verifica serviço e informa disponibilidade do motor sem dados pessoais. `POST /v1/documents/extract` recebe `image` e opcional `side` (front/back/unknown). Retorna 200 inclusive para extração parcial; 400/415 para arquivo inválido ou formato incompatível, 413 para limite excedido, 503 para motor indisponível; documentar timeout. Não devolver stack trace. OpenAPI é contrato de integração futura.

Exemplo fictício de resposta:

``` json
{
  "schema_version": "1.0",
  "document_type": "unknown",
  "fields": {
    "nome": "PESSOA EXEMPLO",
    "cpf": null,
    "rg": null,
    "data_nascimento": "1990-05-15",
    "filiacao": [],
    "numero_registro_cnh": null
  },
  "evidence": {
    "nome": {"raw_text": "PESSOA EXEMPLO", "ocr_score": 0.91, "bbox": [[10,20],[100,20],[100,35],[10,35]], "side": "front"}
  },
  "warnings": ["CPF ausente ou inválido", "Tipo não confirmado"],
  "requires_human_review": true,
  "processing_ms": 1234
}
```

Valores e escores ilustrativos. Evidências de campos múltiplos podem ser listas; definir schema consistente antes da implementação. Coordenadas em pixels da imagem processada, informar dimensões e transformação se sobrepor à original. Não retornar foto ou recorte por padrão. Integração futura: mapear campos confirmados para formulário de envolvidos, sem gravar automaticamente no MySQL.

## 7. Estrutura proposta

``` text
CopilotoOCR/
  app/
    main.py
    schemas.py
    config.py
    image_processing.py
    ocr_engine.py
    field_parser.py
    validators.py
  tests/
    unit/
    integration/
    fixtures/synthetic/
  scripts/
    generate_fixtures.py
    evaluate.py
  docs/
    relatorios/
    decisoes/
  frontend/ # opcional
  requirements.txt
  .gitignore
  README.md
  PROGRESSO.md
  PLANO_MESTRE.md
```

Ignorar venv, caches, pesos, uploads, temporários, logs, credenciais e resultados não sanitizados. Fixtures exclusivamente sintéticas e claramente identificadas. Dependências e licenças verificadas e documentadas.

## 8. Avaliação científica

Pergunta: pré-processamento melhora a extração de campos em imagens sintéticas degradadas? Comparar OCR original versus OCR com pré-processamento, mesmo motor e mesmas imagens. Não presumir melhora. Gerar pelo menos 10 documentos sintéticos distintos e variantes de rotação, sombra, desfoque, perspectiva e compressão; separar documentos de ajuste dos de avaliação, sem variantes do mesmo documento em ambos. Guardar ground truth JSON e transcrição de referência; fixar seed e registrar condições. Não usar fotos reais. Reportar resultados por campo e condição, incluindo falhas.

-   CER = (substituições + exclusões + inserções de caracteres)/caracteres de referência; WER análogo por palavras. Definir normalização antes de medir; não esconder erros de dígitos.
-   Exact match por campo: valores corretos / campos esperados presentes. Separar CPF, nome, data e filiação. Medir campos ausentes inventados e taxa de revisão.
-   Latência ponta a ponta em ms, mediana e p95 (amostra pequena: indicar limitação); separar carregamento inicial de inferência aquecida.
-   Taxa de JSON válido e de documentos com todos os campos corretos. Avaliar cobertura e erros, não apenas confiança média.
-   Metas iniciais de engenharia: 100% de respostas de sucesso conformes ao schema, nenhum preenchimento inventado em fixtures negativas, revisão obrigatória, 90% de exact match em imagens limpas do layout suportado como meta a validar, não garantia. Não maquiar resultados nem declarar adequação operacional.

## 9. Etapas sequenciais e critérios de aceite

  ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------
  Etapa                   Entrega                                                     Testes e aceite
  ----------------------- ----------------------------------------------------------- ----------------------------------------------------------------------------------------
  01                      Inspeção do notebook, versões, CPU/GPU, ambiente e escopo   Verificar Python, venv, imports, Git, compatibilidade; registrar bloqueios

  02                      Estrutura Python, dependências, FastAPI, health             pytest health, inicialização e erros; lint

  03                      Gerador de documentos sintéticos e ground truth             Reprodutibilidade, campos, marca SEM VALIDADE, separação ajuste/teste

  04                      Upload e validação de imagem                                JPEG/PNG válidos, corrompidos, MIME falso, tamanho/pixels, EXIF

  05                      Motor PaddleOCR local                                       Inferência real em fixture limpa, texto/caixas/escores, indisponibilidade; medir tempo

  06                      Pré-processamento OpenCV                                    Dimensões, orientação, transformação, variantes degradadas; comparação preliminar

  07                      Parser por rótulos e geometria                              Campos ausentes, ambíguos, múltiplos, acentos, ordem variável, zeros

  08                      Normalização, validação e schema Pydantic                   CPF válido/inválido sintético, datas impossíveis, null, filiação, JSON

  09                      Integração endpoint completo                                Upload até JSON com OCR real, erro controlado, sem retenção, revisão obrigatória

  10                      Experimento e relatório                                     CER/WER, exact match, latência, erros; resultados reais e gráficos opcionais

  11                      Interface Angular Material opcional                         Upload/preview, campos editáveis, alertas, confirmação, responsividade, E2E

  12                      Documentação final e demonstração                           Instalação reproduzível, execução offline após pesos, regressão, roteiro e defesa
  ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------

Cada linha é uma etapa independente com autorização, testes, explicação, relatório, aprovação e commit/push privado. Etapa 11 pode ser adiada mediante aprovação; Swagger é suficiente para provar o endpoint. Não integrar ao projeto principal sem nova autorização.

## 10. Relatório obrigatório por etapa

`docs/relatorios/ETAPA-NN.md`: objetivo; conceitos CIASEG; implementação e arquivos; como funciona (exemplos de código); justificativa; alternativas e tradeoffs; comandos e resultados reais dos testes; evidências de inferência quando aplicável; limitações; riscos e privacidade; critérios de aceite; perguntas e respostas de banca; próximos passos propostos; status de aprovação. Registrar ADR para motor OCR, parser, pré-processamento e contrato. Não apresentar testes planejados como executados.

## 11. Defesa e demonstração

Mostrar foto sintética, caixas detectadas, texto reconhecido, JSON e revisão; repetir com foto degradada e mostrar alertas. Explicar diferença entre detecção, reconhecimento, extração, validação e autenticação; por que local, por que não LLM, por que pré-treinado, como medir erros e por que confiança não garante correção. Se houver tempo, demonstrar interface móvel. Preparar fixtures e pesos antes da apresentação; não depender de internet. Não prometer leitura universal de RG/CNH/CIN. Este projeto é uma prova de conceito, não sistema homologado.

## 12. Pendências e decisões propostas

PaddleOCR, OpenCV, FastAPI, layout inicial, nome de pasta, limites e metas são recomendações, a confirmar na etapa 01. Modelo específico e versão dependem da compatibilidade e dos testes; material de aula não foi consultado. Não há código implementado nem resultados medidos. Documentação de referência: https://www.paddleocr.ai/ ; https://docs.opencv.org/ ; https://fastapi.tiangolo.com/ ; https://docs.pydantic.dev/ .

**Comando inicial ao Codex:** Leia integralmente PLANO_MESTRE.md. Atue como engenheiro e professor. Apresente apenas o planejamento da etapa 01 e aguarde minha autorização. Não implemente, não crie remoto nem avance sem aprovação.
