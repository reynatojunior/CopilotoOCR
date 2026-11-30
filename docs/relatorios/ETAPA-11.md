# Etapa 11 — Interface Angular Material para upload e revisão

**Projeto:** CoPilotoOCR
**Data:** 30/11/2026
**Status:** implementação concluída tecnicamente; gate final pendente

## Objetivo e conceitos CIASEG

Permitir escolher uma foto sintética no navegador, pré-visualizar, enviar ao OCR local e revisar os dados extraídos antes de confirmar e baixar o JSON. Se a leitura falhar ou vier incompleta, oferecer uma escolha explícita entre reenviar a foto e preencher manualmente. A interface enfatiza que detecção/reconhecimento de texto e validação de campos não autenticam documento nem identidade. A decisão arquitetural consta em `docs/decisoes/ADR-010-interface-local-angular.md`.

## Implementação e funcionamento

- `frontend/src/app/app.component.ts` e `.html`: seletor nativo JPEG/PNG, limite de 10 MB no cliente, prévia com URL temporária, escolha de lado, envio `multipart/form-data`, tratamento dos códigos públicos da API, campos editáveis, evidências/candidatos e avisos, escolha de reenvio ou entrada manual em caso de leitura incompleta/falha, confirmação explícita e download de JSON revisado.
- `frontend/src/styles.scss`: layout Angular Material responsivo, ícones locais e estados de upload/revisão.
- `frontend/proxy.conf.json` e `frontend/angular.json`: `/api/v1/...` no navegador vira `/v1/...` no FastAPI em localhost; frontend `4301` e backend `8101`, separados da aplicação CoPiloto PMERJ.
- `frontend/src/app/app.component.spec.ts` e `frontend/e2e/upload.spec.ts`: unidade do fluxo e E2E com fixture sintética e OCR real.
- `app/config.py`: timeout padrão de OCR de 90 para 180 segundos após observar 504 no primeiro E2E com carregamento dos modelos em CPU.
- `tests/test_extract_endpoint.py`: o teste da guarda de inferência ganhou janela suficiente para distinguir motor ocupado de atraso no agendamento da thread.
- A recusa `mime_signature_mismatch` agora é apresentada como arquivo incompatível, com instrução de exportar uma nova cópia JPEG/PNG. O mesmo arquivo não pode ser reenviado até nova seleção; a prévia isoladamente não comprova formato válido.

O fluxo começa com `input[type=file]`; `FormData` envia a imagem ao `POST /api/v1/documents/extract?side=front`. O resultado volta como JSON do contrato `1.0`. O usuário edita nome/CPF/RG/data/filiação, marca que conferiu os dados com a imagem e confirma. Qualquer edição posterior invalida a confirmação. O download inclui `human_review.confirmed=true` e `confirmed_at`. Nenhum cadastro é preenchido ou persistido automaticamente.

Se algum campo esperado do layout fictício estiver ausente, ou houver aviso de score baixo, valor inválido ou ambiguidade, a interface interrompe a revisão e oferece **Reenviar foto** ou **Preencher manualmente**. A mesma escolha aparece após falha de requisição. O reenvio mantém o estado anterior se o seletor de arquivos for cancelado e o limpa quando uma nova imagem válida é escolhida. A entrada manual aproveita campos já lidos no caso parcial, exige ao menos um dado e confirmação humana. Seu arquivo usa `review_schema_version: "1.0"`, `entry_mode: "manual"`/`"manual_completion"`, `validation_status: "not_validated"` e, quando houver, `ocr_result` original. Trata-se de formato de revisão local, não de resposta do contrato da API.

## Justificativa e alternativas

Angular Material concretiza a etapa opcional do plano e permite demonstrar a revisão pela tela. O Swagger permanece disponível para testar o contrato. Integrar ao CoPiloto PMERJ exigiria autorização e mapeamento próprios; o projeto segue independente. O proxy evita configuração CORS ampla no backend. O cliente valida para melhorar a experiência, enquanto o backend valida efetivamente o arquivo.

## Testes e evidências

Comandos executados na raiz ou em `frontend/`, conforme o caso:

```powershell
& .\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -o 'addopts=-q --basetemp=pytest-tmp-stage11c'
& .\.venv\Scripts\python.exe -m ruff check .
& .\.venv\Scripts\python.exe -m pip check
& .\.venv\Scripts\python.exe -m compileall -q app scripts tests
cd frontend
npm run build
npm run test:ci
npm run test:e2e
$env:NODE_OPTIONS='--use-system-ca'; npm audit --omit=dev --audit-level=high
```

- Python: **65 passed**; Ruff aprovou o código; `pip check` sem dependências quebradas; `compileall` sem erro. Ruff exibiu aviso de acesso a um diretório de teste temporário criado em outro contexto de execução; a verificação de código terminou com sucesso.
- Angular: build de produção concluído e **7/7 testes unitários aprovados**. O bundle inicial final mediu 669,14 kB brutos, 139,94 kB estimados em transferência; o orçamento padrão de alerta de 500 kB gerou aviso, abaixo do limite de erro de 1 MB.
- E2E final de fluxo: **6/6 passaram** em 1,7 minuto; o envio da fixture `doc-001.png` fez OCR real, preencheu nome/CPF, exigiu confirmação, e o JSON baixado continha o nome editado e `human_review.confirmed=true`; arquivo inválido foi barrado; escolha manual, reenvio após leitura parcial e baixa confiança passaram; viewport móvel de 390 px não apresentou overflow. O teste manual confirmou `entry_mode: manual` e `validation_status: not_validated`. Após ajuste visual no formulário, os **2/2 E2E focados** também passaram. As telas de escolha e formulário manual foram inspecionadas visualmente.
- Reprodução do erro de formato reportado na interface: PNG enviado como `ide.jpg`/`image/jpeg` foi recusado pelo backend e exibido como **Arquivo recusado**. O E2E focado passou **1/1** usando os servidores locais já abertos; ambos continuaram respondendo HTTP 200 após o teste.
- Ajuste posterior de parser, validado localmente nas duas imagens fornecidas sem versioná-las: a carteira antiga retornou nome, CPF candidato e registro geral; o cartão de identidade retornou nome, RG, data e duas filiações. O CPF inválido permaneceu como aviso/candidato para revisão. Foram acrescentados testes sintéticos para os dois layouts.
- Auditoria npm das dependências de produção: **0 vulnerabilidades** com `--omit=dev --audit-level=high`. A auditoria completa registrou 27 avisos em dependências de desenvolvimento (20 moderados e 7 altos); atualizações forçadas dessas ferramentas não foram aplicadas nesta etapa.

## Erros observados e correções

O npm falhou inicialmente na cadeia TLS corporativa (`UNABLE_TO_VERIFY_LEAF_SIGNATURE`); a sessão passou a usar a CA do sistema (`NODE_OPTIONS=--use-system-ca`). A versão Angular 19 gerada foi atualizada para Angular 21 compatível com o Node local e com auditoria de produção limpa. A primeira configuração E2E reutilizou por engano a porta `4200`, já ocupada pelo CoPiloto PMERJ; servidores isolados passaram a usar `4301/8101` e não reutilizar servidor existente. A primeira extração no navegador atingiu o timeout de 90 segundos; após ampliar para 180, o fluxo real passou. Os ícones Material foram corrigidos ao definir a fonte local de ligaturas. A regressão Python revelou temporização curta no teste de motor ocupado; ela foi ajustada e a suíte voltou a passar.

## Limitações, riscos e privacidade

Usar apenas imagens fictícias/sintéticas nesta prova de conceito. A prévia vive no navegador; o arquivo multipart pode usar disco temporário do framework, mas a aplicação não grava a foto ou o resultado no servidor. O JSON baixado fica no computador do usuário. O OCR pode errar em dados críticos; revisão humana é obrigatória e não autentica identidade. A regra de campos ausentes não mede nitidez e não detecta valores lidos incorretamente como se fossem válidos. A entrada manual não faz validação automática de CPF/data e seu JSON não deve ser confundido com resposta da API. A primeira carga dos modelos em CPU é demorada e o timeout de 180 segundos não é promessa de latência. A interface não integra cadastros, não suporta captura guiada pela câmera e não foi validada com documentos reais ou acessibilidade assistiva completa. O orçamento de bundle ainda sinaliza alerta; a auditoria completa das ferramentas de desenvolvimento não foi tratada por atualização forçada.

## Critérios de aceite

- [x] Upload JPEG/PNG e prévia com seleção de lado.
- [x] Campos editáveis, avisos e evidências/candidatos visíveis.
- [x] Confirmação humana explícita antes do download.
- [x] Layout móvel sem overflow na largura testada.
- [x] E2E de upload real, arquivo inválido e viewport móvel.
- [x] Repetição final do E2E com conferência do JSON editado.
- [x] Escolha de reenvio ou entrada manual após falha/leitura incompleta/baixa confiança, com testes finais.
- [ ] Gate final, atualização de `PROGRESSO.md`, revisão do diff/segredos, commit e push.

## Perguntas de banca

1. Por que o cliente e o backend validam tamanho/formato em etapas diferentes?
2. Por que o score OCR e o CPF validado não comprovam identidade?
3. Como a interface impede confirmação automática e o que acontece após editar um campo?
4. O que o proxy local muda em relação a CORS e à separação dos projetos?
5. Por que o primeiro uso em CPU pode demorar mais que uma inferência aquecida?

## Próximo passo proposto e aprovação

Etapa 12: documentação final e roteiro de demonstração offline com fixture limpa e degradada, regressão e defesa. O gate final da Etapa 11 será solicitado após a revisão do diff. A aprovação autoriza atualização de progresso e publicação no repositório privado.
