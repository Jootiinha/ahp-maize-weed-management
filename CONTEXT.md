# Estudos AHP

Coleta de dados e preferências para comparar alternativas mediante uma hierarquia de critérios.

## Linguagem

**Definição do estudo**:
Objetivo, participantes, alternativas, critérios, indicadores e perguntas que delimitam uma pesquisa.

**Pergunta de coleta**:
Solicitação de informação de contexto, com resposta textual, numérica, de escolha ou booleana. Sua resposta não é um peso AHP por si só.

**Comparação AHP**:
Preferência entre dois elementos irmãos da hierarquia, expressa por escolha e intensidade recíproca na escala adotada.

**Indicador**:
Desempenho mensurável ou estimado de uma alternativa em um subcritério, com unidade e sentido de preferência definidos.

**Resposta**:
Informação fornecida em uma pergunta de coleta ou comparação, com sua origem e eventual justificativa.

**Rascunho de coleta**:
Registro parcial que pode conter respostas pendentes e ainda não constitui resultado calculado.

**Cenário**:
Versão identificada dos dados, preferências e premissas de uma definição de estudo, usada em uma avaliação.

## Organização do código

- `analysis.py`: valida entradas e calcula AHP e sensibilidades; não conhece o artigo.
- `scenarios.py`: documentos, coleta parcial, revisões, histórico e armazenamento.
- `editorial.py`: expectativas e hashes do manuscrito de milho; não exporta LaTeX.
- `reporting.py`: monta tabelas e grava CSV/JSON/XLSX.
- `pipeline.py`: coordena leitura, cálculo e saídas em etapas privadas distintas.
- `latex_export.py`: exporta tabelas e números para o artigo.
- `web.py`: transporte HTTP local, usando o mesmo motor da CLI.
- `web/state.js`: edição e último resultado calculado; `api.js`: transporte HTTP;
  `ui.js` e `charts.js`: apresentação compartilhada; demais módulos: telas.
- `web/app.js`: eventos e navegação; não contém os templates das telas.

A navegação principal é Estudo → Coleta → Resultados. Simulação, detalhes de
análise e rastreabilidade são acessos secundários. Salvar fica no cabeçalho.
A organização preserva os contratos JSON, o Excel de origem e as versões locais.
