# Entrega e critérios de aceite

## Execução efetiva

Entrada: `Coleta AHP.xlsm`, aberta somente para leitura por openpyxl. SHA-256 `8a59bee2dbfe2c02de18ff914fb9ebf2fac42eddbc989c14b8e11730d936a761`. Abas Fazenda, Dados, Joao, Henrique e Luiz e Registro revisao inspecionadas. Indicadores: 28 células, incluindo C29 com fórmula e valor armazenado. Julgamentos: 153 com escolha, intensidade, justificativa e endereços. O identificador fiscal da propriedade não é exportado para os relatórios.

`make reproduce` executa lock check, Ruff, pytest, análise e compilação. O pacote Overleaf foi extraído em diretório temporário e compilou independentemente com Tectonic, sem executar Python no pacote. As Actions foram escritas, mas ainda não executadas no GitHub; nenhum commit, push ou PR foi realizado.

## Resultados

| Alternativa | Prioridade agregada |
|---|---:|
| Química | 33,66815160% |
| Robô | 32,58913278% |
| Manual | 18,13411433% |
| Mecânica | 15,60860130% |

44 matrizes: 33 individuais e 11 agregadas; 32 de ordem quatro e 12 de ordem dois. Todas atendem RC<=0,10; as de ordem dois são consistentes por construção. RC máxima: 2,24618621%. O ranking reproduz a referência anterior dentro da precisão publicada. Recorded e computed resultaram em diferença absoluta zero nas prioridades individuais desta planilha, coerente com o aviso de geração computacional de Q10–Q51. Isso não comprova coleta independente ou validade empírica dos indicadores.

## Arquivos e algoritmos

`src/ahp_maize/` implementa matrizes recíprocas, autovalor/autovetor principal, normalização, CI/RI/RC, tríades de inconsistência, média geométrica ponderada, síntese hierárquica, ranking com empates, conversão quantitativa específica, leitura e validação Excel, elegibilidade e sensibilidade. Os controles ficam em `config/study.yaml`; o contrato do método em `config/excel.yaml`. Dados disponíveis no Excel são lidos dele; informações adicionais do pesquisador ficam em `data/supplementary/prototype.yaml`. Não foram criadas camadas sem função própria apenas para reproduzir todos os nomes da estrutura sugerida.

Sensibilidade: grades 0–100%, perturbações relativas ±10/20%, cruzamentos analíticos e intervalos de liderança; custo/capacidade/controle/danos/trabalho/energia/herbicidas e custo químico; depreciação e manutenção; variações de pesos e exclusão de participantes. Cenários percentuais fora de 0–100% são descartados por domínio físico. Os cenários não são previsões de engenharia; substituem apenas a matriz afetada. Regras de elegibilidade são reavaliadas sem excluir e renormalizar alternativas silenciosamente.

`outputs/tables/` contém CSV, JSON e XLSX com desempenho, julgamentos, fontes, matrizes, autovetores, autovalores, pesos, RC, ranking e sensibilidade. `outputs/reports/results.json` contém também tríades, justificativas, fontes e dados de cenário. `outputs/metadata/manifest.json` registra hashes, versões, configuração efetiva, pesos, commit e estado Git, data e inventário de arquivos.

Foram geradas 27 famílias de figuras, cada uma em PNG 300 DPI, PDF e SVG: hierarquia, pesos principais/locais/globais, indicadores, rankings coletivo/individuais, comparação dos participantes, RC, quatro sensibilidades de critérios, sete de indicadores, sensibilidade de participantes, composição de custo, comparação econômica e quatro painéis de matrizes. Idiomas pt-BR/en via CLI. Tabelas LaTeX e macros vêm dos resultados; o artigo incorpora seis tabelas quantitativas geradas e três figuras/painéis científicos. Demais gráficos são suplementares.

## Artigo e bibliografia

Original preservado byte a byte somente em `paper/original/artigo_original.tex`; a cópia duplicada da raiz foi removida. `paper/main.tex` mantém título, autores, contatos, enquadramento científico, estrutura em duas colunas, discussão e conclusões, com correção explícita da proveniência dos julgamentos, integração dos resultados e nota de ausência da fotografia. Nenhuma imagem experimental foi inventada. Os limiares aproximados de grade foram substituídos por intervalos analíticos documentados. Conclusões complexas continuam sujeitas à revisão humana; os bloqueios semânticos implementados cobrem líder, segunda posição, consistência e menor custo, não equivalem a uma revisão científica automática integral.

Seis referências migradas para BibTeX/natbib com checagem de correspondência das chaves citadas. Apenas a referência de Vahdanjoo et al. teve metadados integralmente conferidos em página editorial nesta sessão; demais pendências externas estão em `docs/revisao.md`. Não há DOI/ORCID/publicação do próprio projeto inventados.

## Artefatos

- PDF: `paper/build/artigo_cientifico.pdf` — documento explicitamente para revisão, não versão aprovada para submissão.
- Overleaf: `paper/build/overleaf_artigo_cientifico.zip` — fontes, bibliografia e resultados previamente gerados.
- Relatório científico: `outputs/reports/report.md`.
- Reprodução: `make install` seguido de `make reproduce`.
- Exemplo: `poetry run python main.py --input "Coleta AHP.xlsm" --mode recorded --latex paper/generated`.

## Pendências humanas e limites do aceite

1. Reconciliar B3 das abas dos participantes (simulação sem coleta individual) com relato de validação pessoal posterior. A planilha não foi alterada.
2. Reconciliar Dados!D32:D33 (hipóteses) com as observações de 95% de eficácia e 3% de danos informadas pelo pesquisador. Não há registros brutos/protocolo para inventar ou validar.
3. Disponibilizar e inserir a fotografia original; o documento indica sua ausência.
4. Confirmar as fontes históricas do cenário químico, bibliografia pendente, equivalência de operações, limites de elegibilidade e adequação agronômica.
5. Revisar integralmente a interpretação científica antes de submissão; aprovar a coautoria proposta de Cecilia. O pipeline não emite aprovação científica nem reescreve conclusões complexas.
6. Escolher licença de código/dados/manuscrito/fotografia. `LICENSE` explicita a pendência; nenhuma concessão de direitos foi presumida.
7. Executar as Actions no GitHub após publicação autorizada dos arquivos. A publicação não foi feita nesta sessão.

Assim, o fluxo computacional e editorial local executa de ponta a ponta. O aceite científico integral permanece condicionado às pendências de documentação, fotografia, autoria e revisão; não foi declarado concluído sem essas evidências.

Skills aplicadas: context-first-scout, evidence-bound-coder, project-standards-enforcer, test-and-verification-runner e pdf.
