# Revisão científica e editorial

Atualização: 12/12/2026. Este documento registra a confirmação do pesquisador,
a versão da base revisada e o alcance das verificações. O manuscrito permanece
para revisão dos autores; a compilação não constitui aprovação para submissão.

## Confirmação dos dados e tratamento editorial

Nesta revisão, João Carlos Romero Monteiro esclareceu: “Os dados que tenho não
são incertos, são dados concretos.” O artigo foi reescrito considerando essa
confirmação. Os desempenhos fornecidos são dados do estudo de caso; custos
calculados, coeficientes externos e parâmetros de rateio conservam a descrição
de sua origem e função. A sensibilidade modifica valores em cenários separados,
sem reclassificar os dados de referência como incertos.

A confirmação do autor é evidência de sua declaração sobre os dados. Ela não é
apresentada como ensaio independente, medição direta de todas as grandezas ou
aprovação ética. A revisão não atribui protocolo, tamanho amostral ou coleta em
datas que não estejam documentados. A avaliação de 13/08/2026 permanece
identificada como proposta no planejamento da fonte.

As abas de participantes ainda possuem rótulos históricos sobre a origem
computacional de Q10–Q51; Dados!D32:D33 ainda classificam percentuais do robô
como hipótese. A planilha foi preservada integralmente. Esses rótulos não são
usados no manuscrito para desqualificar os dados confirmados pelo autor.
Os relatórios técnicos continuam expondo as classificações originais.

Não foram preenchidos registros de reconciliação no banco nem criadas
assinaturas, documentos de coleta ou aprovações em nome de participantes.
A confirmação editorial acima é separada desses registros operacionais.

## Fonte, modo de análise e resultados atuais

A fonte é `Coleta AHP.xlsm`, SHA-256
`077d9ef7bbb2bf9de5375d8a48e8eae58fc5bb6ee600b0131d9ff788066843d6`.
O leitor utiliza 28 valores de indicadores e 153 comparações, com endereços de
origem; a identificação fiscal não é exportada. Veja o [contrato Excel](input-schema.md).

A revisão utiliza o modo `recorded`: Q01–Q51 são lidas exatamente como
registradas. São 27 comparações de critérios/indicadores e 126 registros de
alternativas, correspondentes a 42 pares comuns aos três perfis. Não se trata
de 153 julgamentos humanos independentes.

| Alternativa | Prioridade coletiva recalculada |
|---|---:|
| Química | 33,66815160% |
| Robô | 32,58913278% |
| Manual | 18,13411433% |
| Mecânica | 15,60860130% |

As 44 matrizes atendem a RC <= 0,10; RC máxima de 2,24618621%. Matrizes de
ordem dois são consistentes por construção. Consistência é coerência interna
das comparações, distinta da procedência dos indicadores.

Na base atual, `computed` reconstrói as comparações a partir dos indicadores e
não equivale a `recorded`. A maior diferença nas prioridades individuais é de
7,97789927 pontos percentuais, no perfil de Luiz. O ranking de referência não
foi substituído por esse recálculo. A antiga menção documental à igualdade
dos modos não se aplica à planilha atual.

As expectativas de `paper/claims.yaml` foram mantidas e seus hashes de entrada
e contexto atualizados após a revisão da base, dos resultados e da prosa.
O contexto revisado é
`f93391fd7e4f610983efbbaf7de2b4574b6f67feca48c20f7f1ea1fdea16fc21`.
Isso identifica a referência editorial atual, sem atestar aprovação científica.

## Melhorias incorporadas

- Introdução centrada na decisão da propriedade e nos objetivos conflitantes.
- Explicação da escala, reciprocidade, consistência, agregação de julgamentos,
  pesos globais e síntese, com matriz de custo da execução real.
- Hierarquia ilustrada e justificativa dos sete indicadores; pesos iguais
  vinculados à aceitação registrada em Fazenda!B38.
- Contribuições de cada indicador para as prioridades química e robotizada.
- Totais de custo, horas operacionais e horas-pessoa para a área cadastrada;
  equivalências de disponibilidade de trabalho distinguidas de um cronograma.
- Sensibilidade com limiar econômico e indicação de elegibilidade por cenário.
- Distinção explícita entre comparações registradas e recalculadas.
- Portal atualizado para cadastro visual, coleta guiada, SQLite e versões.
- Ressalvas repetidas substituídas por uma subseção de alcance da análise.

Os novos números e tabelas são derivados em `latex_export.py` dos resultados,
matrizes, indicadores e área da própria execução. O motor AHP e os valores de
entrada não foram modificados. O manuscrito original em `paper/original/`
permanece preservado.

## Alcance dos indicadores e do planejamento

- Energia de rede do robô: 1,2 kWh nominais / 0,80 = 1,5 kWh = 5,4 MJ/ha.
  É cálculo pelos coeficientes da base, não uma leitura de medidor acrescentada
  nesta revisão.
- Custo detalhado do robô: R$ 153,925/ha; o cálculo AHP preserva o indicador
  de entrada de R$ 153,93/ha. Vida útil de 2.500 ha é parâmetro de rateio.
- O custo químico utiliza a composição histórica registrada na fonte. A
  data-base declarada na caracterização não transforma esse valor em cotação
  contemporânea; outra safra ou decisão de investimento requer atualização.
- Energia final exclui metabolismo e fabricação; massa de ingrediente ativo
  mede uso de insumo, não toxicidade. Os limites de 80% de controle e 10% de
  dano são os critérios de aceitação adotados pela propriedade.
- O tempo total usa área/capacidade. Capacidades de 0,3333 e 0,1667 ha/h são
  arredondadas; o artigo apresenta aproximadamente 18 e 36 horas.
- As tarefas podem exigir presença simultânea. Seis dias equivalentes da
  disponibilidade combinada de Henrique e Luiz não garantem seis dias de
  execução, nem incluem automaticamente clima, recarga e outras atividades.
- Cenários de indicadores mantêm as outras matrizes fixas. Não são projeções
  simultâneas de engenharia nem prescrição de produto ou dose.

## Conferência bibliográfica em 12/12/2026

Foram conferidos os metadados das seis referências. As listas completas de
autores de Leinecker e Upadhyay foram obtidas dos registros de DOI do Crossref,
sem completar nomes por suposição.

| Referência | Fonte consultada | Alcance |
|---|---|---|
| Saaty (2008) | [Artigo](https://fis.freshwatertools.eu/files/MARS_casestudies/CS_South_LowerDanube/Saaty%282008%29Decision%20making%20with%20the%20analytic%20hierarchy%20process.pdf), [DOI](https://doi.org/10.1504/IJSSCI.2008.017590) e Crossref | Método, síntese, decisão em grupo e identificação bibliográfica |
| Forman e Peniwati (1998) | [EconPapers](https://econpapers.repec.org/article/eeeejores/v_3a108_3ay_3a1998_3ai_3a1_3ap_3a165-169.htm) e [Crossref](https://api.crossref.org/works/10.1016%2FS0377-2217(97)00244-0) | Metadados e identificação dos métodos de agregação; texto integral restrito |
| Ünal (2024) | [Periódico e resumo](https://agrifoodscience.com/index.php/TURJAF/article/view/6722) e Crossref | Autoria, publicação e aplicação do AHP ao milho |
| Leinecker et al. (2026) | [SciELO](https://www.scielo.br/j/brag/a/Dh3SJzrCMRzXqBmSbf9jXBk/?lang=en) e [Crossref](https://api.crossref.org/works/10.1590%2F1678-4499.20260093) | Metadados completos e conteúdo indexado; abertura integral indisponível nesta sessão |
| Upadhyay et al. (2024) | [Crossref](https://api.crossref.org/works/10.1016%2Fj.compag.2024.109363) e registros bibliográficos indexados | Metadados completos e escopo da revisão; texto integral não inspecionado |
| Vahdanjoo et al. (2023) | [MDPI](https://www.mdpi.com/2624-7402/5/1/20) | Autoria, páginas e conteúdo da avaliação operacional, econômica e ambiental |

A conferência de referências não verifica os documentos de origem de cada
coeficiente químico histórico citado dentro da planilha. O artigo não os
apresenta como medições locais nem como parâmetros extraídos dos seis trabalhos
acima. Não há DOI ou publicação em periódico do próprio projeto confirmados.

## Reprodução e revisão dos autores

`make reproduce` valida o lock, executa lint e testes, processa a fonte e compila
`paper/build/artigo_cientifico.pdf` e o ZIP para Overleaf. O manifesto em
`outputs/metadata/manifest.json` registra hashes, versões, modo e configuração.

`paper/generated/review.json` preserva os avisos documentais e os controles
semânticos. Mudanças incompatíveis com a referência editorial bloqueiam a
compilação regular; `--draft` serve à inspeção. A revisão não desativou controles
nem suprimiu avisos no leitor ou no banco de dados.

Antes da submissão, os autores precisam aprovar o texto, confirmar a coautoria
proposta da orientadora e os requisitos institucionais aplicáveis. Fotografia
original pode complementar a descrição do protótipo; nenhum espaço reservado
ou imagem artificial foi incluído no artigo. Licenciamento e disponibilização
pública dependem das decisões dos titulares. Esta revisão não publica nem
atesta execução em CI remoto.

## Validação desta revisão

- `make reproduce`: lock válido, Ruff aprovado, 122 testes aprovados, análise
  executada e artigo compilado. Inclui duas regressões novas para áreas de três
  e seis hectares, soma das contribuições e elegibilidade dos cenários.
- `paper/generated/review.json`: `semantic_blocked=false`, sem alertas
  semânticos. Os nove avisos históricos de proveniência permanecem disponíveis.
- SHA-256 da planilha igual antes e depois da revisão; prioridades coletivas
  preservadas. O manuscrito original não foi editado.
- PDF de nove páginas renderizado para inspeção visual, com conferência das
  tabelas, figuras, cabeçalhos e referências. Não foram detectados cortes ou
  sobreposições; compilação sem citações/referências indefinidas ou overfull.
- Pacote Overleaf extraído em diretório temporário e compilado diretamente
  com Tectonic, sem Python ou acesso à planilha. A compilação emite avisos de
  espaçamento `underfull`, sem impedir a geração do PDF.
- `git diff --check` aprovado. Não foram realizados commit, operações de branch
  ou publicação. A interface do portal não foi retestada nesta revisão editorial.
