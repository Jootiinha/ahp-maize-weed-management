# Interface web de estudos e cenários

Execute `make install` e `make ui`, depois abra http://127.0.0.1:8501.
A aplicação usa Flask no backend e HTML, CSS e JavaScript próprios, sem Streamlit,
sem Node e sem etapa de build do frontend. A interface é responsiva, com navegação
lateral no desktop e navegação horizontal em telas pequenas.

O motor AHP é o mesmo da CLI (`analysis.evaluate`). Validação de documentos não
executa sensibilidades: importação e abertura calculam uma vez para apresentar
resultados; salvar e listar versões apenas validam os documentos. As regras do
manuscrito ficam em `editorial.py`, fora do motor numérico. O adaptador HTTP fica em
`src/ahp_maize/web.py`, os arquivos visuais em `web/` e o servidor em `app.py`.
A aplicação é local, limitada ao endereço de loopback, sem autenticação ou
suporte de publicação para múltiplos usuários.

## Fluxo do portal

A navegação principal tem **Cenário**, **Simulação** e **Todos os cenários**.

1. Em **Cenário → Cadastrar cenário**, informe a identificação, participantes,
   alternativas, critérios, indicadores e perguntas. O cadastro começa vazio e
   é salvo automaticamente. Depois preencha os dados e as respostas pela coleta
   guiada, com acesso ao formulário completo quando necessário.
2. Em **Simulação**, informe nome e descrição e clique em **Executar simulação**.
   A tela informa quantos campos de coleta estão pendentes; a validação definitiva
   é feita pelo backend. **Pendências da coleta** identifica cada pergunta, valor,
   fonte ou comparação ausente. Selecione um item para abrir e focar seu campo,
   incluindo o participante correspondente. Base do cálculo, indicadores, pesos e limites ficam em
   **Configurações avançadas**. O cálculo salva uma versão imutável.
3. Em **Dados da simulação**, consulte ranking, elegibilidade e resultados por
   participante. **Dados usados nesta simulação** mostra os indicadores, respostas,
   pesos, justificativas, fontes e evidências da versão calculada. Edições posteriores
   permanecem no rascunho e não substituem os dados apresentados nessa seção.

A comparação de versões só apresenta diferenças numéricas quando objetivo,
alternativas, identificadores, hierarquia, unidades e escalas são compatíveis.
Versões incompatíveis continuam selecionáveis, com explicação do impedimento.
Mudanças de participantes, pesos, modo, limites, indicadores e julgamentos são
explicitadas nas comparações compatíveis.

**Revisar inconsistências** apresenta as tríades em ordem decrescente de desvio,
por matriz e participante, incluindo o coletivo. Os atalhos abrem as comparações
individuais correspondentes; matrizes recalculadas remetem aos indicadores.
São diagnósticos da última simulação, sem ajuste automático de respostas.
O histórico mostra campo, valor anterior e novo valor, mantendo justificativas,
fontes e evidências. O registro original em JSON continua disponível.

**Todos os cenários** reúne cenários atuais, cadastros em andamento e versões
anteriores salvas. Permite busca pelo nome (sem distinguir acentos) e filtro por
situação: cadastro em andamento, não simulado, simulado e dados alterados após a
simulação. É possível abrir o cenário, preparar uma execução ou ver a simulação
salva. Versões anteriores continuam na mesma lista, sem duplicar a versão atual.

A listagem usa uma tabela com nome, situação, atualização e ações, mantendo busca
e filtros. **Excluir** pede confirmação: no cenário atual, remove a coleta, suas
versões e as áreas de trabalho vinculadas; em uma versão anterior, remove apenas
aquela versão; em um cadastro em andamento, remove apenas o cadastro. A exclusão
é permanente no banco local, preserva outros cenários e não altera planilhas,
JSON originais ou downloads. Itens excluídos não são restaurados pela migração de
JSON ao reiniciar. Se o item mudar em outra aba, atualize a lista antes de excluir.

O cadastro e a coleta mantêm salvamento automático e retomada após recarga.
O cabeçalho distingue **Aguardando salvamento**, **Salvando**, **Salvo automaticamente**,
falha e conflito. Navegar para outro cenário aguarda a gravação pendente; uma
falha não é tratada como salvamento concluído. Informações incompletas permanecem
como rascunho e não produzem resultados científicos.

As perguntas adicionais guardam o contexto. As comparações AHP são geradas a
partir dos critérios e indicadores e recebem as respostas manuais de cada
participante. O modo inicial mantém os julgamentos registrados. A importação de
arquivos existentes fica em um acesso secundário de **Todos os cenários**.

**Duplicar estrutura**, em **Estrutura e opções do cenário**, inicia outro cenário
com a mesma definição e coleta vazia. Fontes originais, reconciliação documental,
arquivos e histórico continuam disponíveis nas seções de detalhe.

## SQLite, versões e recuperação

O banco local é `data/studies.sqlite3`, criado automaticamente. A biblioteca de
estudos, cadastros em andamento, respostas, fontes, justificativas e versões são
persistidas nele. As tabelas de estudos, versões, áreas de trabalho e cadastros
mantêm os documentos JSON completos para preservar os contratos de exportação.
SQLite vem com Python; não há servidor de banco ou dependência adicional.

Na primeira abertura, arquivos válidos de `data/scenarios/*.json` são migrados
idempotentemente, sem remover ou alterar os originais. Arquivos inválidos são
identificados nos avisos da biblioteca. Repetir uma gravação de versão idêntica
é permitido; alterar uma versão existente com o mesmo ID é rejeitado.

O salvamento automático atualiza a área de trabalho, sem criar uma versão a cada
tecla e sem modificar resultados anteriores. O resultado visível é o último
calculado, com aviso quando há edições pendentes. Para exportar a coleta atual em
JSON, conclua o cálculo ou use **Salvar rascunho** antes do download.

Cada gravação verifica a revisão da área de trabalho. Duas abas podem abrir o
mesmo estudo, mas uma aba desatualizada recebe conflito HTTP 409 e não sobrescreve
a outra. Nesse caso, reabra o estudo: uma recuperação local pode ser salva como
outro rascunho, preservando ambas as coletas. Não há mesclagem automática.

Falhas de rede ou SQLite mantêm as edições na tela e uma cópia de recuperação no
armazenamento deste navegador. Há nova tentativa automática e botão para tentar
novamente ou baixar a recuperação. Uma gravação só é anunciada como concluída
após a confirmação do backend. Edições ainda não confirmadas acionam o aviso de
saída. A cópia do navegador é uma proteção adicional; não substitui o banco.

Em **Todos os cenários → Backup e restauração**, ou em **Versões e arquivos**,
use **Baixar backup completo**. O portal aguarda o salvamento pendente e gera um
snapshot transacional da biblioteca em `.ahp-backup.json`, incluindo versões,
áreas de trabalho com respostas ainda não simuladas, cadastros e exclusões.
Gravações já confirmadas no WAL também entram; não é necessário encerrar o servidor.
Arquivos citados nos campos de evidência e planilhas externas não são anexados.

**Restaurar backup da biblioteca** aceita esse arquivo de até 32 MB e pede
confirmação. Acrescenta registros ausentes e mantém registros idênticos.
Se houver qualquer registro divergente, vínculo inválido ou conflito com exclusão,
toda a restauração é cancelada, preservando os dados atuais. Assim, um backup
antigo não sobrescreve uma coleta mais recente. Em uma biblioteca vazia, recupera
integralmente o estado salvo, inclusive o progresso da coleta. O backup da
biblioteca é diferente do JSON de uma única versão, usado na CLI.

Como alternativa manual, encerre a aplicação antes de copiar `data/studies.sqlite3`.
Não copie somente o arquivo principal durante gravações: SQLite pode usar `-wal`
e `-shm`. O banco e esses auxiliares são ignorados pelo Git, e `make clean` os
preserva. A aplicação continua local e sem sincronização automática entre computadores.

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
poetry run python main.py --input caminho/versao-exportada.json --output outputs/cenario
```

O modo e os pesos salvos são usados por padrão. `--mode` e `--weights` permitem
substituições explícitas. Rascunhos incompletos não podem ser usados para gerar
resultados científicos. A definição é congelada em cada versão; alterações em
uma definição não modificam respostas anteriores. Estudos genéricos exportados
usam os controles internos e não precisam de YAML. `--config` continua disponível
para controles numéricos específicos. A [importação YAML](questionario-yaml.md)
é uma opção de compatibilidade.

## Validação

Os testes HTTP usam o cliente de testes Flask com armazenamento temporário.
Cobrem importação, regressão do ranking, todas as questões, edição de Q51 e sua
justificativa, cálculo, persistência sem sobrescrita, reabertura, coleta genérica
sem Excel/YAML, SQLite, reinício/retomada, migração de JSON, versões imutáveis,
conflitos de revisão, falhas de gravação, mudança de participantes e entradas inválidas. Os testes científicos
do projeto continuam validando o mesmo motor compartilhado.
`node --experimental-default-type=module --check web/app.js` é uma verificação
adicional de sintaxe para desenvolvimento; Node
não é necessário para executar a aplicação. Quando Node está disponível,
`tests/test_frontend.py` também renderiza os módulos de tela com snapshots HTTP
reais e verifica questões, fontes, histórico e isolamento das edições.
As regressões de revisão usam matrizes inconsistentes calculadas pelo motor real.
Os testes de backup cobrem WAL, retomada, idempotência, conflitos, entradas
inválidas e rollback integral, com armazenamento temporário.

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

Cenários antigos continuam usando seu snapshot. O cadastro visual cria estudos
independentes da definição do milho. Os endpoints legados de atualização de
participantes e perguntas ainda aceitam uma definição JSON explícita; não são
necessários para criar ou preencher um novo estudo pela interface.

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
prosa. A entrada de referência do manuscrito é identificada por SHA-256 em
`paper/claims.yaml`; esse hash não identifica o arquivo LaTeX.
Uma entrada diferente exige revisão da prosa; a compilação regular é bloqueada,
mas resultados e a compilação explícita `--draft` continuam disponíveis.
Os hashes da entrada e do contexto (hierarquia, controles e premissas) não são aprovação científica e não são atualizados automaticamente.
