# Revisão científica e editorial

Atualização documental: 10/12/2026. Este documento reúne o estado editorial,
as limitações e as pendências antes da submissão. Registros de resultados e
validações anteriores não substituem uma nova execução do projeto.

## Fontes e rastreabilidade

- `Coleta AHP.xlsm` é a fonte primária do estudo do milho. O adaptador abre a
  planilha somente para leitura: 28 valores de indicadores e 153 comparações, com escolha,
  intensidade, justificativa e endereço de origem. O mapeamento está em
  [Contrato Excel](input-schema.md). A identificação fiscal não é exportada.
- `paper/original/artigo_original.tex` preserva o manuscrito original. O SHA-256
  registrado na entrega anterior é
  `17af511bbf63628661906fe19e3f33d5013f235e71013af080f799636b2f7dd7`.
- `paper/main.tex` é a versão para revisão; tabelas, macros e figuras são geradas
  pelo pipeline. O portal é um produto complementar, desenvolvido depois do
  material original; sua usabilidade e seus efeitos sobre decisões reais não
  foram avaliados.
- `outputs/metadata/manifest.json` registra entrada, hashes, dependências,
  configuração efetiva, pesos, avisos e arquivos da execução. Consulte esse
  manifesto e os relatórios para identificar os resultados efetivamente usados.

## Referência numérica registrada

A entrega anterior registrou os resultados abaixo para a planilha de SHA-256
`8a59bee2dbfe2c02de18ff914fb9ebf2fac42eddbc989c14b8e11730d936a761`.
Eles não foram recalculados nesta atualização documental.

| Alternativa | Prioridade agregada |
|---|---:|
| Química | 33,66815160% |
| Robô | 32,58913278% |
| Manual | 18,13411433% |
| Mecânica | 15,60860130% |

Foram registradas 44 matrizes (33 individuais e 11 agregadas), todas com
RC <= 0,10; RC máxima de 2,24618621%. Matrizes de ordem dois são consistentes
por construção. A igualdade registrada entre os modos `recorded` e `computed`
não comprova coleta independente nem validade empírica dos indicadores.

## Limitações que devem acompanhar os resultados

- As abas dos participantes classificam Q10–Q51 como simulação; o pesquisador
  relata validação pessoal posterior. Ambas as declarações devem ser preservadas
  até a reconciliação documental.
- Os valores de 95% de controle, 3% de danos e 6 h/ha do robô são observações
  informadas, sem protocolo ou registros brutos disponíveis. Dados!D32:D33
  classificam controle e danos como hipóteses.
- A vida útil de 2.500 ha é premissa econômica. A recarga de 1,2 kWh com eficiência
  assumida de 80% representa 1,5 kWh de rede e 5,4 MJ/ha; não é medição de consumo.
- O custo detalhado do robô de 153,925 BRL/ha não substitui silenciosamente o
  indicador de entrada de 153,93 BRL/ha.
- Energia final não inclui fabricação/metabolismo; massa de ingrediente ativo
  não mede toxicidade. Controle mínimo de 80% e dano máximo de 10% são limites
  assumidos, sem validação agronômica independente.
- Sensibilidades são cenários condicionais, sem aprovação fitossanitária.
  Alternativas inelegíveis permanecem no diagnóstico; não há exclusão e
  renormalização automáticas. A prioridade AHP não comprova superioridade causal.

## Compilação e revisão humana

`make reproduce` verifica o lock, executa lint e testes, processa a entrada e
compila o artigo. Requer a planilha e um compilador LaTeX disponível. O PDF
`paper/build/artigo_cientifico.pdf` continua identificado como documento para revisão.

`paper/generated/review.json` registra avisos, reconciliações e os hashes da
entrada e do contexto. `scripts/build_paper.py` bloqueia a compilação regular
quando `semantic_blocked` é verdadeiro. O comando
`poetry run python scripts/build_paper.py --draft` permite inspecionar uma versão
com incompatibilidades editoriais, após gerar os arquivos do artigo.

Os controles em `editorial.py` verificam lideranças, menor custo, consistência,
ordem dos critérios, indicador dominante, pesos dos participantes, matrizes de
alternativas comuns, elegibilidade e afirmações de sensibilidade da prosa.
`paper/claims.yaml` identifica a entrada de referência e seu contexto; os hashes
não identificam o arquivo LaTeX nem atestam aprovação científica. Outra entrada
ou contexto exige revisão da prosa. Divergências documentais são expostas nos
relatórios e no artigo, mas não bloqueiam por si sós a compilação técnica.

O build não exige arquivo externo de aprovação editorial. Compilar, passar nos
testes ou registrar uma reconciliação não equivale à aprovação científica.

## Pendências antes da submissão

1. Reconciliar B3 das três abas de participantes e Dados!D32:D33 com os relatos
   posteriores. Na interface, registrar decisão, responsável, data e evidência
   em **Reconciliação documental**, sem alterar a fonte primária.
2. Disponibilizar a fotografia original. O artigo indica sua ausência; não deve
   receber uma imagem experimental inventada.
3. Confirmar fontes do cenário químico, equivalência das operações, unidades,
   limites de elegibilidade e adequação agronômica das comparações.
4. Conferir integralmente as seis referências de `paper/references.bib`.
   O registro anterior de conferência editorial de Vahdanjoo et al. (2023) não
   foi revalidado nesta atualização. A checagem completa das demais referências
   permanece pendente; listas de autores abreviadas não devem ser completadas
   por suposição. Não há DOI, ORCID ou publicação do próprio projeto confirmados.
5. Revisar metodologia, interpretação, prosa quantitativa e conclusões com os
   responsáveis; confirmar a coautoria proposta de Cecilia Toledo Hernandez.
   Consentimento relatado não comprova aprovação ética institucional.
6. Definir o licenciamento de código, dados, manuscrito e fotografia com os
   titulares, conforme a pendência registrada em `LICENSE`.
7. Conferir os arquivos efetivamente publicados e as execuções no GitHub antes
   de declarar reprodução remota. Esta atualização documental não verificou CI
   remoto nem realizou publicação.

## Verificação técnica

Para uma nova entrega, execute `make reproduce` e confira o PDF, os avisos e o
manifesto. Extraia e compile `paper/build/overleaf_artigo_cientifico.zip`
separadamente, sem executar Python no pacote. Registre os resultados dessa
execução; relatos anteriores de sucesso não atestam o estado de uma nova versão.
