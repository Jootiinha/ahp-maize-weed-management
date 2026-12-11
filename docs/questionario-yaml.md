# Importação opcional de definição YAML

Para importar uma definição, prepare um arquivo YAML no formato abaixo. `questionario.yaml`, na raiz, contém a definição do estudo do milho, sem medições nem respostas preenchidas. `config/study.yaml` contém controles numéricos de execução; `config/excel.yaml` descreve o adaptador do formulário Excel original.

O fluxo principal usa **Cenário → Cadastrar cenário**, sem precisar de YAML. Para reutilizar uma definição declarativa, use a importação de arquivos em **Todos os cenários**. A importação de YAML abre uma coleta vazia, sem converter campos ausentes em respostas de igualdade ou valores observados.

## Estrutura

```yaml
version: 1
id: compra-maquina
title: Escolha de uma máquina
participants:
  - {id: gestor, label: Gestor, weight: 1}
  - {id: operador, label: Operador, weight: 1}
alternatives:
  - {id: A1, label: Máquina A}
  - {id: A2, label: Máquina B}
criteria:
  - id: investimento
    label: Investimento
    indicators:
      - {id: custo, label: Custo total, unit: BRL, preference: min, conversion: ratio}
  - id: produtividade
    label: Produtividade
    indicators:
      - {id: capacidade, label: Capacidade, unit: ha/h, preference: max, conversion: ratio}
questions:
  - {id: cidade, label: Cidade de utilização, type: text, required: true}
  - {id: area, label: Área atendida, type: number, unit: ha, min: 0}
  - id: finalidade
    label: Finalidade da compra
    type: select
    options: [Primeira aquisição, Substituição, Ampliação]
  - {id: treinamento, label: Precisa de treinamento, type: boolean}
```

- `id` é a identidade estável. Use letras, números, `_` e `-`, começando por letra; não repita IDs.
- `label` é o texto mostrado. `label_en` é opcional para critérios e alternativas.
- `participants` define participantes e pesos iniciais; a aplicação normaliza os pesos.
- `criteria[].indicators` define os subcritérios. Um critério com somente um indicador não precisa de comparação interna: peso local igual a um.
- `preference: min|max` define menor/maior preferível. `conversion: ratio` exige indicadores positivos; `ordinal` admite zero e usa a regra ordinal específica já documentada no estudo. Não é uma regra universal do AHP.
- `questions` aceita `text`, `number`, `select` e `boolean`; `required`, `min` e `max` controlam validação. `options` pertence às perguntas `select`. Perguntas cadastrais não entram automaticamente na síntese AHP.

O objetivo da coleta e o indicador que participa do cálculo são conceitos distintos. Para fazer um novo aspecto influenciar o ranking, adicione um indicador à hierarquia e informe os desempenhos/comparações necessários. Não basta adicionar uma pergunta textual ou uma opção de cadastro.

## Comparações geradas

A aplicação gera todos os pares de critérios, todos os pares de subcritérios irmãos e todos os pares de alternativas sob cada indicador. Cada grupo de n elementos exige n(n−1)/2 comparações. Os códigos Q01… são de apresentação; cada par também possui identidade composta pelos IDs do grupo e dos elementos.

A definição atual do milho produz 51 comparações por participante e 11 matrizes. Outra definição pode gerar quantidades diferentes; a interface, o motor matemático, rankings e exportações usam as dimensões efetivas.

## Preencher e preservar versões

1. Abra o cenário e use **Preencher dados** para a coleta guiada de perguntas, indicadores e comparações por participante. O formulário completo também está disponível.
2. Aguarde a indicação **Salvo automaticamente** antes de fechar. Campos pendentes permanecem no rascunho; falhas de gravação e conflitos exigem atenção. Veja [recuperação e backup](interface.md#sqlite-versões-e-recuperação).
3. Quando os dados estiverem completos, use **Simulação → Executar simulação**. O cálculo salva uma versão imutável.
4. Para baixar a coleta atual, calcule ou use **Salvar rascunho** nos detalhes de arquivos antes de baixar o JSON. O pipeline científico rejeita arquivos ainda marcados como rascunho.

Cada cenário inclui uma cópia da definição e seu hash. Editar o YAML da raiz não reinterpreta respostas antigas: a alteração vale para novos estudos ou novas importações explícitas. Não há migração automática de respostas para uma hierarquia alterada. Cenários antigos sem definição incorporada têm sua estrutura reconstituída dos próprios metadados, preservando a interpretação anterior.

## Excel e artigo original

O Excel atual continua importável com a definição original. Seus valores, nomes, limites e julgamentos continuam sendo fonte dos dados importados. O campo opcional `excel: {sheet: Fazenda, cell: B7}` numa pergunta permite preencher uma resposta durante essa importação. Ele não é necessário em novos estudos preenchidos pela interface.

O adaptador Excel corresponde ao formulário de milho com quatro alternativas, sete indicadores e três participantes. Uma estrutura diferente deve iniciar nova coleta pelo cadastro visual ou por YAML; o importador não deve reinterpretar células antigas como perguntas novas. Veja o [contrato Excel](input-schema.md).

O artigo LaTeX está associado ao estudo do milho. Estudos genéricos podem exportar dados, relatórios e gráficos pela CLI usando o JSON salvo, mas a integração com esse artigo é bloqueada quando o estudo não é o original. Não há criação automática de novas conclusões científicas.

## Limites explícitos

A hierarquia tem critérios e um nível de indicadores/subcritérios. Cada matriz suporta até dez elementos, limite da tabela RI cadastrada. Alternativas: de duas a dez; critérios: de um a dez; cada critério: de um a dez indicadores. A quantidade de participantes é variável e não define a ordem de uma matriz AHP. Não há hierarquia recursiva arbitrária nesta versão. Filtros agronômicos e composição econômica do robô pertencem ao estudo original; não são pressupostos em uma nova pesquisa genérica.

## Adicionar, remover ou reordenar participantes

A lista `participants` pode ter quantidade variável. Cada entrada define uma pessoa, sua identificação na tela e o peso inicial:

```yaml
participants:
  - {id: Joao, label: João, weight: 1}
  - {id: Henrique, label: Henrique, weight: 1}
  - {id: Luiz, label: Luiz, weight: 1}
  - {id: nova_pessoa, label: Nome da nova pessoa, weight: 1}
```

Para um cenário novo, importe a definição com a lista desejada ou informe os participantes no cadastro visual. Editar `questionario.yaml` não altera automaticamente um cenário aberto.

O adaptador de compatibilidade `POST /api/participants` aceita uma definição explícita e um motivo em `roster_reason`. Ele cria uma nova versão com estas regras; não há botão de atualização pelo YAML no fluxo visual atual:

- Mesmo `id`: preserva respostas e justificativas, mesmo quando a posição ou o rótulo muda.
- Novo `id`: começa com respostas pendentes; não recebe cópia das respostas de outra pessoa.
- Remoção: a pessoa sai da composição ativa, mas suas respostas são arquivadas na nova versão e nas versões anteriores.
- `weight` omitido: preserva o peso atual de uma pessoa existente e usa 1 para uma nova pessoa. Se informado, aplica o peso do YAML.

Não reutilize o `id` de uma pessoa para outra. Para nomes iguais, use rótulos distintos, por exemplo, nome e função. Somente os participantes são atualizados por essa ação; outras mudanças na hierarquia ou nas perguntas exigem um estudo/versão de definição apropriado.

A nova composição fica como rascunho enquanto faltarem respostas ou indicadores. No modo registrado, são necessárias todas as comparações; no recálculo pelos indicadores, são necessárias as comparações de critérios/subcritérios, e as de alternativas são calculadas sem inventar respostas registradas.

Ao importar o Excel com uma definição explicitamente fornecida ao adaptador, a interface lê as pessoas presentes no formulário e aplica a lista dessa definição por ID. Pessoas adicionais ficam pendentes até a coleta. Sem definição explícita, a importação usa a composição original. A execução direta do Excel pela CLI recusa uma composição divergente da definição configurada: nesse caso, conclua a coleta na interface e execute o JSON salvo. O artigo original permanece associado à composição científica original.

## Regras agronômicas e proveniência

```yaml
eligibility:
  min_control: 80
  max_damage: 10
provenance:
  required: true
  classifications:
    - Medição local
    - Observação de campo informada
    - Estimativa técnica
    - Hipótese de simulação
    - Caracterização da alternativa
```

O filtro agronômico exige os indicadores S31 e S32 em porcentagem, maximizando
controle e minimizando danos, com ambos os limites entre 0 e 100. Omitir o bloco
significa que a elegibilidade não foi avaliada; não significa aprovação técnica.
Novas coletas preservam as regras declaradas no YAML, mas ficam separadas da
vinculação editorial ao artigo original. Os valores de referência não são
preenchidos automaticamente em novos estudos.

Com `provenance.required: true`, cada combinação alternativa/indicador exige
classificação, fonte e premissas para concluir o cálculo; não impede salvar
rascunhos. Referência temporal e identificador de evidência podem ser registrados
separadamente. A fonte primária importada não é sobrescrita por essas declarações.
