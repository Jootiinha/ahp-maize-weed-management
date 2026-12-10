# Revisão científica e editorial — 10/12/2026

**Atualização após recebimento da fonte:** `Coleta AHP.xlsm` foi disponibilizada durante a implementação. O adaptador `native_excel.py` lê o formulário real sem alterá-lo: 28 indicadores, 153 comparações com escolha/intensidade/justificativa, limites em Fazenda!B34:B35. Há divergências de proveniência: abas de participantes B3 e Dados!D32:D33. A fotografia permanece ausente. Os trechos abaixo sobre ausência inicial descrevem a primeira inspeção, não o estado final. O comando de análise padrão agora lê esse arquivo da raiz.
## Inventário confirmado

O artigo original foi lido integralmente e copiado sem edição para `paper/original/artigo_original.tex`. SHA-256: `17af511bbf63628661906fe19e3f33d5013f235e71013af080f799636b2f7dd7`. A cópia duplicada da raiz foi removida na limpeza do legado; a fonte original permanece em `paper/original/`. O repositório tinha o script legado, 27 registros CSV (Q01–Q09), dois CSVs derivados e seis PNGs. Matrizes e CSVs foram lidos numericamente nos testes; os gráficos legados foram tratados como artefatos, não como fonte de dados, e removidos na limpeza posterior. Não havia planilha Excel, fotografia ou registros agronômicos brutos.

## Divergências e correções

1. O manuscrito afirma leitura de 153 comparações; o script só lê 27 e calcula as demais. Implementados modos distintos e aviso de reconstrução. Não afirmar validação documental de Q10–Q51 sem planilha.
2. Resumo, abstract, pesos, prioridades, RC, custos e limiares estavam escritos manualmente. Tabelas quantitativas substituídas por arquivos gerados; prioridades e parte dos resultados em prosa usam macros. Premissas e observações relatadas permanecem texto científico. A revisão integral da prosa quantitativa ainda requer planilha e autor: não tratar esta versão como final.
3. Limiares antigos são aproximações de grade. O novo cálculo obtém todos os cruzamentos por interseções analíticas de funções afins; exporta intervalos e grades para conferência. Essa alteração está explicitada no texto.
4. O custo detalhado do robô é 153,925 BRL/ha, enquanto a entrada legada arredonda para 153,93. O AHP mantém o indicador de entrada; não substitui silenciosamente pelo total detalhado. A diferença de 0,005 é arredondamento.
5. Energia final do robô usa uma recarga nominal de 1,2 kWh com eficiência assumida 80%, resultando 1,5 kWh de rede e 5,4 MJ/ha. Isso é premissa de custo, não medição de consumo nem potência nominal dos motores.
6. A vida de 2.500 ha é premissa econômica. Eficácia 95%, danos 3% e 6 h/ha são observações relatadas; sem registros brutos ou protocolo disponível, não são ensaio comparativo controlado.
7. A fotografia referenciada não existe: substituída por nota de ausência na versão de revisão, sem imagem artificial. Inserção final depende da imagem original.
8. Elegibilidade é verificada na base e nos cenários. Alternativas inelegíveis permanecem no diagnóstico, com alerta; não se realiza exclusão e renormalização sem decisão metodológica.
9. Sensibilidade aos pesos dos participantes, exclusão individual, depreciação, manutenção e outros indicadores são extensões complementares. Não foram incorporadas automaticamente às conclusões originais.
10. Coautoria proposta de Cecilia é preservada, sujeita à aprovação; não foram atribuídas novas contribuições.

## Bibliografia

Seis entradas migradas para `paper/references.bib`, com chaves autor-data natbib, sem criação de DOI/ORCID. Metadados são transcritos do manuscrito. A página editorial MDPI confirmou título, autores, ano, volume e páginas de Vahdanjoo et al. (2023): https://www.mdpi.com/2624-7402/5/1/20 . O DOI de Saaty redirecionou ao editor, mas o conteúdo foi insuficiente para revisão integral. A resolução externa dos outros quatro DOIs não retornou conteúdo acessível nesta sessão; verificação bibliográfica completa permanece pendente. `others` preserva os et al. de Leinecker e Upadhyay sem inventar coautores. Não foi alegada revisão sistemática.

## Bloqueio editorial

`paper/generated/review.json` registra alertas e hash da entrada. O PDF final exige ausência de alertas críticos e `config/editorial_review.json` com `approved: true`, `input_hash` e `config_hash` correspondentes, produzido somente após revisão humana do artigo e dos dados. Essa confirmação não é criada pelo pipeline. A versão `--draft` é explicitamente para revisão e não satisfaz aceite científico final. Não sobrescreve o original.

Pendências: planilha primária, seu mapeamento real, justificativas individuais, fotografia, confirmação de unidades/fontes e limites, revisão completa das afirmações condicionadas aos dados, autoria e bibliografia. Não há evidência suficiente no projeto para afirmar validação desses itens.

## Política de compilação atualizada

A compilação gera um documento explicitamente identificado para revisão, inclusive em `artigo_cientifico.pdf`. As divergências documentais conhecidas são expostas no artigo e nos relatórios. Elas não bloqueiam o build técnico; afirmações semânticas incompatíveis (líder, segunda posição, consistência ou menor custo) bloqueiam a versão regular e permitem apenas `--draft`. Não é necessário um arquivo de aprovação artificial para executar `make reproduce`. A submissão científica continua exigindo revisão humana das pendências registradas. A menção anterior a `editorial_review.json` foi superada por esta política.

## Correções de alinhamento entre aplicação e manuscrito

- Novas coletas pelo YAML mantêm os limites agronômicos declarados; estudos livres
  sem filtro indicam elegibilidade não avaliada. A vinculação ao artigo original
  permanece separada da criação de uma nova coleta.
- A caracterização foi ampliada de três para 23 perguntas a partir dos campos
  não fiscais do formulário. Foram acrescentados registro e validação da origem
  por indicador/alternativa e reconciliações documentais versionadas.
- Os bloqueios semânticos agora incluem a ordem dos critérios, indicador dominante,
  lideranças individuais, pesos iguais, matrizes de alternativas comuns,
  elegibilidade e as afirmações de sensibilidade de eficácia, capacidade e custo.
  A regressão em que o operacional passa a 53,33% agora gera alerta explícito.
- O SHA-256 da fonte do manuscrito é registrado em `paper/claims.yaml`. Outra
  entrada não reutiliza silenciosamente a interpretação científica do texto:
  o relatório identifica a mudança e a compilação regular exige revisão.
  Não se trata de aprovação científica automática ou de alteração do original.
- O artigo passa a consumir uma tabela gerada com os estados de reconciliação.
  As cinco divergências detectadas permanecem pendentes nesta entrega. Não foram
  criados comprovantes, datas de validação ou registros experimentais.

Essas mudanças corrigem mecanismos de coleta e controle; a conciliação factual
entre o conteúdo original do Excel e os relatos do pesquisador continua dependendo
de documentação fornecida pelos responsáveis.

A caracterização declarativa é lida por um único adaptador compartilhado pela CLI e pela interface. Campos obrigatórios ausentes impedem resultados completos; a importação pela interface permite continuar como rascunho.

## Inclusão do portal no artigo

A subseção 3.5, “Implementação computacional e portal web”, descreve a execução
local, Python/Flask, a interface HTML/CSS/JavaScript, as bibliotecas científicas,
o gerenciamento de dependências por Poetry e o motor AHP compartilhado com a CLI.
Explica a definição YAML, importação/coleta, modos recorded/computed, indicadores,
comparações, rastreabilidade, versões JSON e reconciliação documental.

Foi incluído um diagrama vetorial do fluxo funcional, construído diretamente em
LaTeX, e indicada a URL https://github.com/Jootiinha/ahp-maize-weed-management.
As declarações de disponibilidade remetem à subseção e condicionam a identificação
da versão disponibilizada à conferência dos arquivos efetivamente publicados.
A consulta externa ao endereço não retornou conteúdo acessível nesta sessão;
não foi afirmada a publicação remota destas alterações locais.

A declaração de uso de IA também registra assistência na implementação do portal e nos testes.

A cronologia é explícita: o portal foi desenvolvido após o material original, e
a planilha continua como fonte primária dos resultados apresentados. A conclusão
identifica o portal como produto complementar e registra que usabilidade e efeitos
sobre decisões reais não foram avaliados. Não foram alterados dados, equações,
resultados, conclusões agronômicas, autoria ou referências bibliográficas.
O espaçamento entre as referências foi ajustado para evitar uma página final contendo
somente as últimas linhas de uma referência, mantendo o template de duas colunas.

Validação desta inclusão: os dois checks editoriais de bibliografia/tabelas
dinâmicas e preservação do original passaram. O PDF compilou com referências
resolvidas e foi conferido visualmente, com sete páginas. O pacote Overleaf final
foi extraído em diretório temporário e compilado de forma independente, sem
executar Python no pacote e sem citações/referências indefinidas ou caixas excedentes.
