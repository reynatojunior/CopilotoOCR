# ADR-005 — Pré-processamento OpenCV explícito e rastreável

## Contexto

O plano exige comparar a imagem original com transformações clássicas, preservando a possibilidade de revisão humana e evitando uma etapa de binarização aplicada indiscriminadamente. A avaliação deve distinguir transformação de imagem de melhoria efetiva do OCR.

## Decisão

Implementar um pipeline local em `app/image_preprocessing.py` com quatro capacidades explícitas:

- aplicar orientação EXIF antes da conversão para BGR;
- redimensionar proporcionalmente quando o maior lado exceder o limite configurado;
- aplicar CLAHE somente no canal L do espaço LAB;
- aplicar warp de perspectiva somente quando quatro pontos e, opcionalmente, o tamanho de saída forem fornecidos.

Cada execução retorna a imagem BGR e `PreprocessMetadata`, com dimensões originais/finais, flags e a ordem das transformações. A função não grava a imagem original nem aplica limiarização/binarização automática.

## Alternativas e trade-offs

- Binarização global: não adotada por poder apagar caracteres em sombra, compressão ou baixa iluminação.
- CLAHE em escala de cinza: não adotada como padrão porque descarta a informação cromática antes de uma necessidade comprovada; o CLAHE no canal L preserva os canais de cor.
- Redimensionamento fixo: não adotado; o cálculo proporcional preserva o aspecto.
- Correção de perspectiva automática: não adotada nesta etapa; exige pontos confiáveis e não se deve inventar coordenadas.
- Pipeline sempre ativo no endpoint: adiado; a comparação deve medir original e variante com o mesmo motor antes de alterar o contrato do endpoint.

## Consequências

- O pipeline é determinístico, local e auditável.
- O custo e os efeitos de cada transformação podem ser medidos separadamente.
- O resultado da Etapa 06 é preliminar: uma única fixture limpa não sustenta conclusão de melhoria geral.
- A etapa posterior de experimento deve calcular CER/WER, exact match por campo e latência em amostra maior.
