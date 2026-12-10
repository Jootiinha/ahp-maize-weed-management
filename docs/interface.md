# Interface web de estudos e cenários

Execute `make install` e `make ui`, depois abra http://127.0.0.1:8501.
A aplicação usa Flask no backend e HTML, CSS e JavaScript próprios, sem Streamlit,
sem Node e sem etapa de build do frontend. A interface é responsiva, com navegação
lateral no desktop e navegação horizontal em telas pequenas.

O motor AHP é o mesmo da CLI (`analysis.evaluate`). O adaptador HTTP fica em
`src/ahp_maize/web.py`, os arquivos visuais em `web/` e o servidor em `app.py`.
A aplicação é local, limitada ao endereço de loopback, sem autenticação ou
suporte de publicação para múltiplos usuários.

## Fluxo

1. **Visão geral:** comece pelo `questionario.yaml`, importe a planilha do projeto,
   envie um arquivo YAML/JSON/XLSX/XLSM ou reabra uma versão da biblioteca local.
2. **Coleta de dados:** preencha as perguntas tipadas do YAML, os indicadores de
   um estudo novo e confira as fontes e a caracterização importadas. Aplique os
   participantes do YAML ao estudo aberto informando o motivo. IDs estáveis
   preservam as respostas existentes; novos participantes começam sem respostas.
3. **Questionários:** selecione o participante. Todas as questões são exibidas por
   padrão, com opção A/B, escolha, intensidade de Saaty e justificativa. No estudo
   original são 51 questões por participante. O filtro por grupo informa quantas
   estão visíveis. As edições são mantidas na memória do navegador ao navegar;
   não existe um botão intermediário de “aplicar respostas”.
4. **Simulação:** escolha julgamentos registrados ou recálculo por indicadores,
   ajuste indicadores, pesos e limites aplicáveis; informe nome e motivo e clique
   em **Calcular cenário**. Dados incompletos ou inválidos geram erro explícito.
5. **Resultados:** veja ranking coletivo e individual, comparação com a referência
   ou outra versão salva, elegibilidade, pesos, consistência e sensibilidades aos
   critérios, indicadores e participantes. As curvas e os pontos de cruzamento
   vêm do motor Python. Os cenários complementares são identificados como tais.
6. **Versões e arquivos:** salve rascunho/versão, baixe JSON e ranking CSV, consulte
   origem, hash, definição congelada, alterações e participantes arquivados.

As versões locais ficam em `data/scenarios/`, ignoradas pelo Git. Uma gravação
cria um novo arquivo sem sobrescrever versões; repetir uma gravação idêntica é
idempotente. Rascunhos preservam coleta, indicadores, pesos e modo selecionado.
O JSON exportado continua compatível com a CLI e com cenários anteriores.

## Alterações em andamento

O cabeçalho indica quando existem alterações ainda não calculadas. O resultado
apresentado pertence à última versão calculada; a tela de resultados exibe aviso
quando existem edições pendentes. Exportar o ranking ou o JSON atualizado exige
recalcular ou salvar um rascunho. Abrir outro estudo pede confirmação se houver
trabalho não salvo. Recarregar ou fechar a página pode perder as edições; salve
um rascunho antes disso. O navegador apresenta aviso de saída quando aplicável.
Não há gravação automática nem sincronização entre abas.

## Modos

- **Manter julgamentos registrados** (`recorded`, padrão): usa as comparações
  coletadas. Indicadores de versões completas são somente para consulta.
- **Recalcular pelos indicadores** (`computed`): preserva as preferências de
  critérios/subcritérios e recalcula as alternativas pela regra específica do
  estudo. No milho, usa Q01–Q09 e recalcula Q10–Q51. Todos os registros continuam
  visíveis; as comparações recalculadas ficam bloqueadas para edição manual.
  Para editar esses julgamentos, volte ao modo registrado.

As intervenções são cenários, não novas medições nem julgamentos pessoalmente
validados. A interface não reescreve conclusões nem altera a planilha original.

## Reprodução sem Excel

```sh
poetry run python main.py --input data/scenarios/UUID.json --output outputs/cenario
```

O modo e os pesos salvos são usados por padrão. `--mode` e `--weights` permitem
substituições explícitas. Rascunhos incompletos não podem ser usados para gerar
resultados científicos. A definição é congelada em cada versão; alterações no
YAML valem para novos estudos/importações ou atualização explícita do elenco.
Veja [o formato e os limites do YAML](questionario-yaml.md).

## Validação

Os testes HTTP usam o cliente de testes Flask com armazenamento temporário.
Cobrem importação, regressão do ranking, todas as questões, edição de Q51 e sua
justificativa, cálculo, persistência sem sobrescrita, reabertura, coleta genérica
sem Excel, mudança de participantes e entradas inválidas. Os testes científicos
do projeto continuam validando o mesmo motor compartilhado. `node --check
web/app.js` é uma verificação adicional de sintaxe para desenvolvimento; Node
não é necessário para executar a aplicação.

Documentação do framework:
[Flask Quickstart](https://flask.palletsprojects.com/en/stable/quickstart/) e
[Flask Testing](https://flask.palletsprojects.com/en/stable/testing/).

## Coleta completa e fontes

A definição do milho contém 23 perguntas de caracterização, além dos 28 valores
indicadores × alternativas e das 51 comparações por participante. Ela inclui
janela de manejo, unidade funcional, condições de trabalho, descrições das
alternativas e premissas. Não coleta o identificador fiscal da propriedade.
Os limites iniciais de controle e dano estão em `questionario.yaml`; a importação
continua priorizando os valores da planilha. Em estudos livres sem filtro, a
interface informa **Elegibilidade não avaliada**.

Em **Coleta de dados → Origem dos indicadores**, registre classificação, fonte,
método/premissas, referência temporal e evidência. Na definição do milho,
classificação, fonte e premissas são necessárias para concluir a coleta;
rascunhos permitem pendências. Os registros importados permanecem separados das
declarações atuais. Valores alterados em cenários são identificados nas
exportações, com o valor original preservado.

Cenários antigos continuam usando seu snapshot. Para adotar os novos campos e
regras, use **Atualizar perguntas e regras pelo YAML**, informe o motivo e clique
em **Aplicar definição de coleta**. Isso cria uma nova versão e recupera somente
campos já presentes na caracterização importada. Não migra uma hierarquia diferente.

Em **Reconciliação documental**, cada divergência mostra a declaração da fonte e
o relato do pesquisador. Para marcar como documentada, informe decisão,
responsável, data e evidência. Nenhuma pendência é resolvida automaticamente, e
esse registro não atesta validade experimental. Os registros seguem no JSON,
nos relatórios e nas tabelas exportadas.

## Vinculação ao artigo

Uma nova coleta não recebe autorização automática para reescrever o artigo de
referência. Os bloqueios verificam ordem dos critérios, indicador de maior peso,
lideranças individuais/coletiva, igualdade dos pesos, matrizes de alternativas
comuns, elegibilidade, consistência e as três afirmações de sensibilidade da
prosa. A fonte do manuscrito é identificada por SHA-256 em `paper/claims.yaml`.
Uma entrada diferente exige revisão da prosa; a compilação regular é bloqueada,
mas resultados e a compilação explícita `--draft` continuam disponíveis.
Os hashes da fonte e do contexto (hierarquia, controles e premissas) não são aprovação científica e não são atualizados automaticamente.
