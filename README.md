# AHP aplicado ao manejo de plantas daninhas no milho

Projeto computacional do estudo de caso de apoio à decisão em Lorena/SP, Universidade Federal Fluminense (UFF). Compara manejo manual, mecânico convencional, químico e robotizado por AHP, com os dados concretos fornecidos pelo pesquisador e identificação dos registros locais, valores calculados, referências externas e preferências.

Autor correspondente: João Carlos Romero Monteiro — joaocrm@id.uff.br; joaocrmonteiro@gmail.com. Orientação e coautoria proposta: Cecilia Toledo Hernandez — ctoledo@id.uff.br; participação na autoria sujeita à aprovação da docente.

**Estado do estudo:** a planilha `Coleta AHP.xlsm` contém 153 comparações, usadas para formar 44 matrizes na análise individual e agregada. Em 12/12/2026, o pesquisador confirmou que os dados fornecidos são concretos. O artigo incorpora essa confirmação, explicita o AHP e relaciona os resultados aos seis hectares da propriedade. Os rótulos históricos da planilha e seus avisos permanecem preservados. O PDF segue para revisão dos autores; veja [estado editorial](docs/revisao.md) e [mapeamento](docs/input-schema.md).

## Instalação e execução

Requer Python >=3.12,<4, Poetry 2.2 e, para o artigo, latexmk/TeX Live ou Tectonic.

```sh
make install
make test
make lint
poetry run python scripts/build_paper.py --draft
```

Reprodução da planilha fornecida:

```sh
poetry run python main.py --input "Coleta AHP.xlsm" --output outputs --mode recorded --language pt-BR --latex paper/generated
make reproduce
```

`make reproduce` valida o lock, executa Ruff e pytest, processa dados e compila `paper/build/artigo_cientifico.pdf` e `paper/build/overleaf_artigo_cientifico.zip`. Ausência da planilha ou inconsistência crítica impede a reprodução. `--draft` não substitui esse aceite.

CLI: `poetry run python main.py --help`. Pesos: `--weights 1 1 1`; idioma: `pt-BR` ou `en`; formatos: `--formats csv json xlsx`; `--config` permite outros parâmetros de sensibilidade e limite RC. `--build-paper` compila após análise com `--latex paper/generated`. `make figures` regenera a análise; `make clean` remove apenas auxiliares, preserva fontes e resultados.

## Metodologia

C1 Econômico → S11 custo; C2 Operacional → S21 capacidade, S22 trabalho; C3 Agronômico → S31 controle, S32 danos; C4 Ambiental → S41 energia final, S42 massa de ingrediente ativo. Capacidade e controle são benefícios; os demais são custos. Nomes, indicadores, preferências, limites, confirmação de pesos iguais e composição monetária vêm da planilha. `config/study.yaml` contém somente controles de análise; `questionario.yaml` define a coleta e a hierarquia AHP; `config/excel.yaml` contém somente o mapeamento do Excel legado. Informações adicionais do pesquisador sem campos próprios na fonte estão em `data/supplementary/prototype.yaml`.

Cada participante: 51 comparações, 11 matrizes (8 de ordem quatro, 3 de ordem dois). Três participantes e agregação: 44 matrizes. Prioridades pelo autovetor principal; CI=(lambda−n)/(n−1); RC=CI/RI, RI4=0,90. Ordem dois é consistente por construção. RC<=0,10 não comprova qualidade dos dados. Agregação de julgamentos por média geométrica ponderada, pesos iguais na referência. Síntese por soma ponderada das prioridades locais.

`recorded` é o padrão e usa Q01–Q51 da entrada. `computed` preserva Q01–Q09 e converte os indicadores por utilidade, compressão de amplitude até 9, arredondamento inteiro (metade para cima), empate=1, mínimo 2 para diferenças. Energia e herbicidas usam níveis ordinais logarítmicos para tratar zeros. Essa conversão é específica do modelo. Matrizes inconsistentes geram alertas com tríades; nunca são ajustadas automaticamente.

Sensibilidade varia cada critério em 0–100%, redistribui proporcionalmente os demais e calcula cruzamentos analíticos, intervalos de liderança e variações relativas ±10/20%. Cenários de indicadores recalculam somente a matriz afetada e verificam elegibilidade novamente. Sensibilidade de participantes inclui exclusão e perturbação de pesos. Essas extensões não reescrevem conclusões científicas.

## Arquitetura e artefatos

- `src/ahp_maize/`: configuração, leitura Excel, validação, matemática AHP, sensibilidade, gráficos, exportação e pipeline.
- `config/study.yaml`: limite RC e cenários de sensibilidade; `questionario.yaml`: coleta e hierarquia; `config/excel.yaml`: adaptador legado; `paper/claims.yaml`: expectativas do texto em revisão.
- `data/raw/`: reservado à fonte primária, nunca modificada pelo pipeline.
- `outputs/` (resultados da análise solicitada): tabelas CSV/JSON/XLSX, resultados completos, manifesto e gráficos PNG 300 DPI/PDF/SVG.
- `paper/original/`: original preservado; `paper/main.tex`: versão em revisão com resultados dinâmicos; `paper/generated/`: tabelas, figuras e macros; `paper/build/`: PDF e ZIP.
- `tests/`: testes sintéticos e regressão do legado; `.github/workflows/`: checks e reprodução primária (falha se os insumos estiverem ausentes).
- `tests/fixtures/`: entradas sintéticas exclusivas dos testes; não há fluxo de demonstração no produto.

O manifesto registra Python, dependências, hashes SHA-256 de entrada/configuração, commit, estado Git, modo, pesos, avisos, resultados e arquivos. Timestamp, metadados PDF e ZIP podem variar; a exigência determinística é numérica. As versões estão em `poetry.lock`. `poetry export` requer plugin separado, por isso não há `requirements.txt` concorrente.

## Artigo e Overleaf

A fonte original não é substituída. A versão em revisão mantém a estrutura em duas colunas e o conteúdo científico, migra seis referências para BibTeX/natbib e consome tabelas, macros e PDFs. Mudanças de líder, segunda posição, consistência ou menor custo produzem alerta. As interpretações complexas exigem revisão humana antes de submissão e não são reescritas automaticamente. O ZIP contém os artefatos gerados: extrair e escolher `main.tex` no Overleaf; Python não é necessário lá. Fotografia ausente é indicada explicitamente.

## Interpretação e limitações

A prioridade AHP é condicional às preferências, aos indicadores e à discretização. Não é probabilidade, ganho causal ou comprovação da superioridade do robô. Energia final não inclui fabricação/metabolismo; massa de ingrediente ativo não mede toxicidade. Controle mínimo de 80% e dano máximo de 10% são limites assumidos, sem validação agronômica independente. Cenários não são recomendações fitossanitárias.

95% de controle, 3% de danos e 6 h/ha do robô são dados de campo fornecidos e confirmados pelo pesquisador. Vida útil de 2.500 ha é parâmetro econômico de rateio; energia de rede é calculada a partir da bateria e da eficiência adotada. O custo detalhado não substitui o indicador de entrada arredondado. A confirmação do autor não transforma esses cálculos em medições diretas nem modifica a planilha. A autorização dos nomes e a validação dos perfis foram informadas pelo pesquisador.

Na planilha atual, `recorded` e `computed` diferem nas prioridades individuais em até 7,9779 pontos percentuais. O artigo usa `recorded`, preservando as comparações registradas. Sensibilidade varia os dados ou preferências em cenários identificados; não reclassifica a base como incerta.

## Citação e referências

Use `CITATION.cff` para citar o software. Não há DOI, ORCID nem publicação em periódico do próprio projeto confirmados. Metadados das seis referências conferidos em 12/12/2026; as listas de autores de Leinecker e Upadhyay foram completadas a partir das fontes. Veja `paper/references.bib` e o alcance da verificação em `docs/revisao.md`.

Repositório: https://github.com/Jootiinha/ahp-maize-weed-management . Licenciamento de código/dados/manuscrito ainda exige escolha do titular; veja `LICENSE`.

## Compilação e revisão científica

A compilação gera um documento explicitamente identificado para revisão, inclusive em `artigo_cientifico.pdf`. As divergências documentais conhecidas são expostas no artigo e nos relatórios. Incompatibilidades de resultados, entrada ou contexto com a referência de `paper/claims.yaml` bloqueiam a compilação regular e permitem inspeção com `--draft`. O build não exige arquivo externo de aprovação editorial; a submissão científica exige revisão humana das pendências registradas.

`--consistency-limit` altera o limite de RC e `--sensitivity-points` a resolução da grade; os valores efetivos são registrados no manifesto. Antes da submissão, confira as [pendências científicas e os critérios de verificação](docs/revisao.md).

## Interface gráfica para cenários

```sh
make ui
```

Abra http://127.0.0.1:8501. O portal tem **Cenário**, **Simulação** e **Todos os cenários**.
A tela inicial começa sem exemplos e sem respostas preenchidas.
Use **Cadastrar cenário** para definir participantes, alternativas, critérios,
indicadores e perguntas diretamente pela tela. A coleta é guiada por pergunta,
indicador e comparação, com salvamento automático e retomada após recarga. Em **Simulação**, execute a análise e consulte os dados usados no cálculo. **Todos os cenários** reúne cadastros e simulações salvas, com busca e filtro por situação.

Os dados ficam em **`data/studies.sqlite3`**, criado automaticamente com SQLite
nativo do Python. O banco mantém cadastros, respostas, fontes, justificativas e
versões calculadas. JSON antigos de `data/scenarios/` são migrados sem alterar os
originais. Uma edição concorrente em outra aba é detectada, sem sobrescrita.
Consulte [o fluxo, recuperação e backup](docs/interface.md).

A simulação oferece pendências com acesso direto aos campos e revisão das
tríades inconsistentes. Comparações de versões verificam compatibilidade da
estrutura, e o histórico apresenta valores anteriores e novos. O backup completo
e a restauração sem sobrescrita ficam em **Todos os cenários → Backup e restauração**.

## Estudos genéricos sem Excel ou YAML

O cadastro visual gera a hierarquia e as comparações AHP. Perguntas de contexto
aceitam texto, número, opções e sim/não; os indicadores têm unidade, preferência
e escala. A coleta começa vazia, aceita pendências e só produz resultados após
validação. **Duplicar estrutura** permite iniciar outro cenário com coleta vazia.

Excel, JSON e [YAML](docs/questionario-yaml.md) continuam como importadores opcionais.
O fluxo genérico não consulta arquivos YAML; o estudo original do milho e seu
artigo mantêm as regras específicas. Versões podem ser baixadas em JSON e
processadas pela CLI sem a planilha nem uma configuração YAML:

```sh
poetry run python main.py --input versao-exportada.json --output outputs/cenario
```

### Apresentação visual das figuras

Os gráficos e a hierarquia AHP seguem uma apresentação científica inspirada no
PaperBanana: fundo branco, cores consistentes, valores nas barras, grades leves
e legendas externas. A hierarquia mostra os nomes dos indicadores por critério.
O gráfico de consistência inclui o limite de RC configurado.

`make figures` regenera PNG (300 DPI), PDF e SVG em `outputs/figures` e copia
os PDFs para `paper/generated/figures`. O estilo usa fontes locais, sem APIs
externas nem dependências adicionais, e não modifica cálculos ou dados.
