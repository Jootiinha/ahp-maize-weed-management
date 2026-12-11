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
- `scenarios.py`: documentos, coleta parcial, revisões e histórico; exportação JSON legada.
- `storage.py`: SQLite, migração de JSON, versões imutáveis, cadastros e áreas de trabalho com revisão otimista.
- `editorial.py`: expectativas e hashes do manuscrito de milho; não exporta LaTeX.
- `reporting.py`: monta tabelas e grava CSV/JSON/XLSX.
- `pipeline.py`: coordena leitura, cálculo e saídas em etapas privadas distintas.
- `latex_export.py`: exporta tabelas e números para o artigo.
- `web.py`: transporte HTTP local, usando o mesmo motor da CLI.
- `web/state.js`: edição e último resultado calculado; `api.js`: transporte HTTP;
  `ui.js` e `charts.js`: apresentação compartilhada; demais módulos: telas.
- `web/app.js`: eventos, recuperação e navegação; não contém os templates das telas.
- `web/builder.js`: cadastro visual; `web/autosave.js`: fila serial de salvamento e recuperação local.

A navegação principal é Cenário, Simulação e Todos os cenários. A lista reúne
áreas de trabalho, cadastros e versões anteriores, com busca e filtro. Dados
exibidos nos resultados pertencem à versão calculada, não às edições pendentes. A coleta é guiada e salva automaticamente no SQLite; o cabeçalho mostra a confirmação.
A organização preserva os contratos JSON, o Excel de origem e as versões locais.


O banco padrão é `data/studies.sqlite3`. Cada análise concluída preserva uma versão
imutável; o autosave modifica somente a área de trabalho com verificação de revisão.
`data/scenarios/*.json` é uma fonte de migração idempotente, nunca removida.
Cadastros e estudos genéricos não dependem de YAML; importação e artigo de milho
mantêm seus adaptadores e configurações existentes.
