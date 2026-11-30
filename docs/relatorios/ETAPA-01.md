# Etapa 01 — Diagnóstico do ambiente e escopo

**Projeto:** CoPilotoOCR
**Data:** 30/11/2026
**Status:** diagnóstico executado; Etapa 02 autorizada e publicada

## Objetivo

Preparar uma prova de conceito independente de OCR para documentos fictícios, sem alterar a implementação do CoPiloto PMERJ existente. Esta etapa verifica o ambiente, registra restrições e define a recomendação técnica para a inicialização Python.

## Escopo confirmado

- Pasta independente: `CopilotoOCR/`.
- Entrada prevista: imagens sintéticas JPEG/PNG, claramente marcadas `SEM VALIDADE`.
- Saída prevista: JSON validado, com campos, evidências, alertas e revisão humana.
- Fora do escopo inicial: autenticação documental, reconhecimento facial, consulta cadastral, inferência de identidade, dados reais, chamadas externas durante a inferência, Docker, banco de dados e LLM no núcleo.
- Repositório remoto criado pelo responsável: `https://github.com/reynatojunior/CopilotoOCR`.
- Remote local `origin` configurado; nenhum commit ou push realizado.

## Inspeções e resultados reais

| Verificação | Comando/observação | Resultado |
|---|---|---|
| Python global | `python --version` | Python 3.13.0 em `C:\Users\root\AppData\Local\Programs\Python\Python313\python.exe` |
| Pip global | `python -m pip --version` | pip 25.1.1 |
| Venv do novo projeto | inspeção da pasta `CopilotoOCR` | ainda não criado; criação fica para a Etapa 02 |
| Venv do projeto existente | `backend\\ai-service\\.venv\\Scripts\\python.exe` | Python 3.13.0, sem módulo `pip`; não será reutilizado |
| Imports no Python global | `fastapi`, `pydantic`, `cv2`, `paddleocr`, `paddle`, `pytest`, `ruff` | todos ausentes |
| Python Launcher | `py -0p` | nenhum interpretador registrado pelo launcher |
| CPU | registro do Windows e `[Environment]::ProcessorCount` | Intel Core i7-7700K @ 4.20 GHz; 8 processadores lógicos |
| GPU | `nvidia-smi` | NVIDIA GeForce GTX 1060 6GB; driver 581.80; 6144 MiB |
| Git | `git --version` | Git 2.47.0.windows.1 |
| Remoto do projeto | `git remote -v` | `origin` configurado para `reynatojunior/CopilotoOCR` |
| Repositório existente | `git status --short --branch` antes da criação | `main...origin/main`, sem alterações pendentes |
| Notebooks versionados | `git ls-files` filtrado por `.ipynb` | nenhum encontrado |
| Plano | cópia do arquivo fornecido | `CopilotoOCR/PLANO_MESTRE.md` criada |

O comando WMI `Get-CimInstance` foi bloqueado pelo ambiente gerenciado; CPU e GPU foram verificadas por fontes alternativas. A consulta `git ls-remote` não pôde validar o remoto por falha de certificado CA local; a verificação TLS não foi desabilitada. Nenhuma imagem, peso ou credencial foi criado.

## Compatibilidade e recomendação

A documentação oficial atual do PaddleOCR informa Python 3.8 ou superior para o pacote `paddleocr`, mas a instalação do motor PaddlePaddle depende do wheel disponível para a combinação Windows/Python/CPU ou CUDA. O PyPI expõe versões atuais de `paddlepaddle` e `paddleocr`, porém a disponibilidade de wheel compatível deve ser validada por instalação em ambiente limpo, sem fixar versões por suposição.

Recomendação para a Etapa 02:

1. criar `CopilotoOCR/.venv` isolado;
2. testar primeiro o caminho CPU;
3. instalar somente o conjunto mínimo FastAPI, Pydantic, OpenCV headless, PaddleOCR, Pytest e Ruff;
4. registrar versões efetivamente instaladas após smoke test;
5. deixar GPU como experimento posterior, condicionado à compatibilidade real do PaddlePaddle e a uma medição comparável.

Alternativas: EasyOCR pode substituir PaddleOCR se a instalação ou a qualidade inviabilizar o caminho principal; Tesseract pode ser usado apenas como baseline opcional. Não instalar os três motores sem evidência de necessidade.

## Riscos e bloqueios

- **Risco de compatibilidade:** Python 3.13 pode não ter wheel adequado para todas as combinações PaddlePaddle no Windows. Mitigação: testar CPU em venv; se necessário, usar Python 3.12 ou 3.11 sem misturar com o projeto existente.
- **Risco de GPU:** possuir uma GTX 1060 não garante compatibilidade com a versão CUDA/PaddlePaddle escolhida. Mitigação: CPU-first e teste explícito de `is_compiled_with_cuda()` somente depois.
- **Risco de escopo:** a pasta está dentro do repositório pai e aparece como conteúdo não versionado. Mitigação: manter o projeto em subpasta, não modificar arquivos existentes, não fazer commit/push do repositório pai.
- **Risco de dados:** não usar documentos reais nem permitir retenção acidental de uploads. Mitigação: fixtures sintéticas, `.gitignore` próprio e validações desde as primeiras etapas.

Não há bloqueio crítico para iniciar a Etapa 02, mas a versão final do Python e do PaddlePaddle permanece pendente de smoke test.

## Critérios de aceite da Etapa 01

- [x] Pasta independente criada com o nome `CopilotoOCR`.
- [x] Plano mestre copiado para dentro do projeto.
- [x] Python, pip, Git, CPU e GPU registrados.
- [x] Presença de venv e imports verificada sem reutilizar o ambiente do projeto existente.
- [x] Escopo, alternativas, riscos e dependências registrados.
- [x] Nenhuma implementação de OCR, download de pesos, remoto ou commit realizado.
- [x] Aprovação explícita para iniciar a Etapa 02 recebida.
- [x] Primeiro commit e push executados após revisão e autorização.

## Plano da próxima etapa — Etapa 02

### Entrega proposta

Criar a estrutura Python mínima do projeto, o ambiente virtual próprio, dependências reproduzíveis, configuração inicial, FastAPI e `GET /health` com indicação segura da disponibilidade do motor, sem dados pessoais.

### Arquivos previstos

- `CopilotoOCR/app/main.py`
- `CopilotoOCR/app/config.py`
- `CopilotoOCR/app/__init__.py`
- `CopilotoOCR/tests/test_health.py`
- `CopilotoOCR/requirements.txt` ou `pyproject.toml` com lock conforme o resultado do smoke test
- `CopilotoOCR/.gitignore`
- `CopilotoOCR/README.md`
- `CopilotoOCR/docs/decisoes/ADR-001-motor-e-ambiente.md`
- atualização posterior de `CopilotoOCR/PROGRESSO.md`, somente após aprovação da etapa e dos testes

### Testes e aceite previstos

- health positivo com motor disponível;
- resposta sem dados pessoais e sem stack trace;
- caminho controlado quando o motor estiver indisponível;
- inicialização local em `localhost`;
- pytest, lint e smoke de import/build aplicáveis;
- versões reais e falhas registradas no relatório da etapa.

## Fontes técnicas consultadas

- [PaddleOCR — Installation](https://www.paddleocr.ai/latest/en/version3.x/installation.html)
- [PaddleOCR — Quick Start](https://www.paddleocr.ai/main/en/quick_start.html)
- [PaddleOCR — PaddlePaddle installation](https://www.paddleocr.ai/latest/en/version3.x/paddlepaddle_installation.html)

## Perguntas para banca

1. Por que um venv próprio é necessário neste projeto?
2. Por que a GPU detectada não é automaticamente usada?
3. Qual é a diferença entre detectar regiões de texto e reconhecer caracteres?
4. Por que a confiança do OCR não equivale à validade ou autenticidade de um documento?

## Status de aprovação

**Etapa 01:** executada e documentada.
**Etapa 02:** autorizada, testada, commitada e publicada.
