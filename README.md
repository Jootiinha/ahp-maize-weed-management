# Análise da sensibilidade e da robustez do AHP na seleção de estratégias de manejo de plantas daninhas no milho

*Um estudo de caso na agricultura familiar*

Suplemento computacional `AHP-PODes-2026-12-18`. As três regras de referência usam os mesmos pesos AHP em cada sorteio. M1 discretiza as razões, M2 usa razões contínuas e M3 combina pesos AHP e escalas lineares. TOPSIS, ELECTRE e PROMETHEE aparecem no referencial como comparação conceitual.

A [versão de referência](https://github.com/Jootiinha/ahp-maize-weed-management/tree/6adeaa5f3235f6c831864abf37f2136252efed07) identifica os dados e os programas dos cálculos originais. Este pacote inclui também o manuscrito revisado e os testes complementares abaixo. A página inicial do repositório pode corresponder a outra versão.

## Testes adicionais do AHP

Na raiz deste pacote, com as dependências de `requirements.txt`, execute `python amplitudes_m2.py --saida resultados_amplitudes`. Compare os dois arquivos gerados com os de `dados/`. A rotina importa `modelo.py` e `contrastes_m2.py` e preserva a sequência de sorteios da análise original.

- `m2_amplitudes.csv` reproduz a tabela da seção S1 sobre as amplitudes das distribuições. Cada linha usa 100.000 sorteios com semente 42. O fator 0,8 ou 1,2 multiplica a distância de cada entrada triangular à moda antes de calcular os indicadores derivados. O teste dos julgamentos varia somente o desvio logarítmico de 0,15 para 0,12 ou 0,18. Os filtros são reaplicados em cada configuração. As colunas D e I usam os mesmos pares por linha.
- `m2_fontes_trabalho.csv` reproduz as barras da figura de liderança do robô com trabalho explícito. Usam-se os mesmos 19.423 casos elegíveis em 80/10 na referência e o peso de Q07. As três linhas variam julgamentos, desempenhos ou ambos. O fator fixo assume os valores originais. As frequências representam cenários do modelo.

## Unidade e origem das entradas

Os julgamentos foram solicitados especificamente para exemplificar a aplicação do AHP no artigo. O proprietário e dois funcionários responderam individualmente às comparações e confirmaram suas respostas. Os perfis servem para testar a sensibilidade da classificação à composição do grupo e à regra de agregação. O estudo não estima as preferências da população de agricultores familiares.

O autor atualizou a estimativa de campo do controle robótico de 75% para **80% ao fim de duas passadas por linha**, entre V2 e V4, em milho com espaçamento de 50 cm. As 12 horas por hectare físico já incluem as duas passadas. A unidade de análise é uma limpeza concluída. O custo, a energia, o dano estimado e a capacidade referem-se à mesma unidade.

O produtor informou uma limpeza dos 6 ha por safra e duas safras por ano para fins de rateio. Estima dois anos de vida útil com manutenção a cada safra. Assim, o robô atende 12 ha por ano e soma 24 ha de serviço em quatro safras (288 horas). Os 6 ha físicos permanecem os mesmos.

A supervisão integral custa R$ 225/ha. A depreciação sem valor residual é de R$ 5.000/24 ha. A manutenção de aproximadamente R$ 100 por safra (lâmina, lubrificação das correntes e eventuais componentes da roda) equivale a R$ 100/6 ha. Antes da energia, a soma é R$ 450/ha.

Usa-se uma [Pioneiro MBR 9A-YS](https://bateriaspioneiro.com.br/produto/mbr-9a-ys-bateria-automotiva-pioneiro-mbr-9a-ys-12v/) por vez. A tensão de 12 V e a capacidade de 9 Ah em C10 dão 108 Wh nominais. O produtor relata cerca de 8 h por carga. Para esta duração, mesmo o uso de toda a energia nominal corresponderia a apenas 13,5 W médios. O consumo dos motores sob carga e os intervalos de acionamento precisam ser medidos para confrontar essa média com a potência informada pelo fornecedor.

O modelo usa 1,5 carga equivalente por hectare e supõe reposição integral de 108 Wh com rendimento de recarga de 80%. O resultado é 0,2025 kWh (0,729 MJ) da rede por hectare e R$ 0,19/ha a R$ 0,95/kWh. O rendimento é uma hipótese de cálculo. Não há leitura na tomada. O custo estimado total de R$ 450,19/ha praticamente empata com o manual e o mecânico.

### Observações visuais de uma safra

O arquivo `dados/observacoes_campo.csv` transcreve a aba `Safra` de `milho-safra.xlsx`. O identificador `2026-06` vem de C3. A coluna `linha_fonte` remete às linhas 10 a 17 de B:G. O campo de data contém apenas o mês. O código da safra não foi usado para inferir o mês do plantio.

O produtor confirmou plantio por volta de julho de 2026, manejos em agosto e outubro e coleta das informações em novembro e dezembro. As linhas 14 a 17 registram quatro limpezas distintas do robô no talhão 3. As duas primeiras têm respostas idênticas. Cada linha entra uma única vez. Não se multiplica o uso anual nos seis hectares pela quantidade de registros de um talhão.

O manejo mecânico utilizou trator Massey Ferguson 275, ano 1980. O produtor informou contagem manual de plantas para avaliar dano ao milho em 2 m². A ficha não contém os totais de plantas avaliadas ou atingidas. Cada manejo tem um talhão distinto e não há testemunha registrada.

Os registros descrevem o mato restante e a presença de dano visível. As estimativas de eficácia e dano da tabela de entradas por hectare têm outra base. Os registros visuais não são usados como taxas no AHP ou como parâmetros da simulação.

### Confronto com os registros de campo e verificação do modelo

`comparar_campo.py` lê a ficha transcrita e produz `dados/campo_c3.csv`. O cruzamento retrospectivo exige “Pouco” e “Não” na mesma linha. Os denominadores são limpezas. Cada manejo corresponde a um talhão. As categorias de mato e dano não equivalem ao filtro 80/10. As fotos da plataforma não mostram unidades amostrais antes e depois.

Em cada regra, o script soma as parcelas ponderadas de eficácia e dano na referência principal sem filtro e divide pelo peso total de C3. Os percentuais em cada coluna de C3 somam 100%. O cruzamento visual é calculado separadamente. Ele não alimenta a pontuação.

`verificar_estudo.py` confere a correspondência com a ficha, retira uma observação de cada vez para testar a dependência da linha 16, calcula C3 em M2 por normalização direta e verifica as preferências de Q08. As escolhas por perfil decorrem do modelo. A ficha não registra uma votação direta sobre os manejos ou os cortes 80/10.

A verificação física supõe uma linha por percurso. Duas passadas em 10.000 m² com espaçamento de 0,50 m implicam 40 km e média de 54 s por 50 m em 12 h. Ao longo de quatro safras, 288 h de supervisão, construção, quatro manutenções e 4,86 kWh de recarga estimada custariam R$ 10.804,62. O cálculo usa os valores sem arredondamento. Não há comprovantes de despesa ou medição de consumo no pacote.

### Origem das entradas por hectare e da seção S3 do suplemento

Cada coluna se refere a uma limpeza por hectare físico. “Referência” indica uma entrada adotada sem registro primário no pacote. “Estimativa local” identifica o relato de campo. Os dados de campo são do estudo de 2026, sem datas individualizadas por indicador. A referência comercial da Aegro tem data-base de 23/07/2026.

| Indicador | Manual | Mecânico | Químico hipotético | Robô |
|---|---|---|---|---|
| Custo (R$/ha) | 450, equivalentes a 24 h-pessoa × 18,75 | 450 de referência, sem decomposição | 49,09 de insumo da Aegro + 100 de máquina + 40 de trabalho por hipótese | 450,19 calculados por `operacao_robo` |
| Capacidade (ha/h) | 1/8 por equipe, uma jornada | 1/3 de referência | 1 por hipótese | 1/12 pelo tempo total informado |
| Trabalho (h-pessoa/ha) | 24 de referência | 8 de referência | 2 por hipótese | 12 com supervisão integral |
| Controle (%) | 90, estimativa local | 90, estimativa local | 90 por hipótese | 80, estimativa local após duas passadas |
| Dano (%) | 4 de referência | 10 de referência | 3 por hipótese | 3, estimativa local aplicada à limpeza |
| Energia (MJ/ha) | 0 pelo recorte de energia direta | 720 de referência | 216 por hipótese | 0,729 por conversão de 0,2025 kWh estimados |
| Ingrediente ativo (kg/ha) | 0, sem uso | 0, sem uso | 1,2 por hipótese | 0, sem uso |

## Versão final do artigo para a PODes

A única versão do manuscrito está em [podes/artigo.tex](podes/artigo.tex). Para compilar localmente, execute `tectonic -o . podes/artigo.tex` na raiz do projeto. Para usar o Overleaf, compacte o conteúdo de `podes/` com `artigo.tex` na raiz do ZIP e importe o arquivo.

O [material suplementar](suplemento.tex) pode ser compilado separadamente com `tectonic suplemento.tex` na raiz do projeto. As figuras prontas dispensam Python para compilar. Se mudar as entradas, atualize também os números nos textos e nas tabelas.

Os scripts de reprodução gravam os gráficos do artigo em `podes/figuras/` e os do suplemento em `figuras/`. A pasta `figuras/` também recebe cópias auxiliares em PNG e o diagrama `hierarquia.pdf`. O Git ignora essas exportações. A hierarquia publicada é composta diretamente em LaTeX.

A pasta local `submissao-podes/` reúne o PDF do artigo, a carta de apresentação em PDF e o ZIP dos fontes LaTeX do manuscrito. O Git ignora essa pasta para preservar os dados de contato da carta.

## Reprodução do estudo

Use Python 3.10 ou posterior em ambiente virtual, na raiz do projeto. A revisão foi executada com NumPy 2.5.5, pandas 3.1.2, Matplotlib 3.11.2 e Seaborn 0.13.2. Os comandos abaixo regeneram os resumos e as figuras. Reserve espaço para os CSVs completos das duas execuções.

```bash
python -m pip install -r requirements.txt
python modelo.py --n 10000 --seed 42 --output novos_10k
python modelo.py --n 100000 --seed 42 --output novos_100k
cp novos_100k/ranking.csv novos_100k/consistencia.csv dados/
python auditar_resultados.py novos_100k/monte_carlo.csv novos_10k/monte_carlo.csv --saida dados
python sensibilidade.py --seed 42 --saida dados
python comparar_campo.py
python robustez.py --saida dados
python comparar_cortes.py --saida dados
python sintese_ahp.py --saida dados
python pareamento_ahp.py --saida dados
python contrastes_m2.py --saida dados
python amplitudes_m2.py --saida dados
python verificar_estudo.py
python figuras.py
python graficos_ahp.py
```

Com os dados do pacote, execute `python verificar_estudo.py` para conferir as tabelas. Para regenerar apenas as quatro análises de estabilidade, execute `python robustez.py --saida dados` antes da verificação. O comando usa o amostrador de `modelo.py`, a semente 42 e 100.000 iterações no cenário principal. Os arquivos individuais de Monte Carlo são dispensáveis para esse comando.

O script de auditoria verifica o prefixo, os escores, o líder, o número de registros e duplicações. Não use a opção `-O` do Python, que desativa as asserções. A execução de 10 mil é um prefixo da de 100 mil.

O comando `python figuras.py` redesenha os gráficos do apêndice e do suplemento. Para gerar as Figuras 3 a 5 do artigo em PDF e PNG, execute `python graficos_ahp.py`. Na Figura 3a, o script usa os coeficientes de `ahp_painel.json` para variar o peso do controle (Q08). Na Figura 3b, varia de 0 a 1 a parcela do peso da operação atribuída ao trabalho (Q07), mantendo o filtro 80/10 e os demais indicadores fixos. Para cada síntese, a inclinação do escore é o peso da operação vezes a diferença entre as notas locais de trabalho e capacidade. O script verifica os empates e confere os dois cenários de referência em `m2_fixos.csv`.

Para a Figura 4, o programa recria os 100.000 sorteios com a semente 42, seleciona os 10.843 pares em que apenas o robô sai e confere as inversões com `pares_cruzamento.csv`. A Figura 5 agrupa as vitórias por conjunto elegível a partir de `transicoes_m2.csv`. Os arquivos individuais de Monte Carlo são dispensáveis.

Na Tabela 4, a amplitude é a diferença entre os pesos individuais máximo e mínimo em `ahp_pesos.csv`, excluindo a linha Grupo e arredondando só no fim. Na Tabela 16, somam-se os casos de `pares_maximos.csv` com pelo menos um máximo alterado antes de calcular as frequências. Na síntese ideal, somam-se os dois sentidos de inversão. O teste com julgamentos fixos está em `m2_sensibilidade.csv`.

## Leitura dos resultados

- `modelo.py` registra Q01–Q09, os desempenhos e a equação de custo. As triangulares de controle robótico, vida e manutenção são T(60, 80, 90) em %, T(1, 2, 3) em anos e T(80, 100, 130) em reais por safra. Os extremos e os demais parâmetros de dispersão são exploratórios. Os formulários originais não estão no pacote.
- `ranking.csv` e `consistencia.csv` incluem sete perfis. As linhas de J correspondem a João, Henrique e Luiz, nessa ordem. O apêndice apresenta as respostas na ordem João, Luiz e Henrique. O primeiro autor confirmou que as autorizações assinadas pelos três participantes permitem divulgar seus nomes. Os documentos pessoais não integram o pacote. O primeiro autor confirmou a aprovação institucional e dos coautores para submissão exclusiva à PODes. Não foi informado parecer de comitê de ética ou documento de dispensa.
- `frequencias*.csv` e `quantis*.csv` resumem os sorteios. Ausência de uma categoria de liderança significa zero vitórias. Os quantis filtrados usam apenas as alternativas elegíveis. `comparacao_10k_100k.csv` mostra diferenças em pontos percentuais.
- `elegibilidade.csv` e `lideranca_condicional.csv` separam elegibilidade e vitórias. Em cada recorte, divida a contagem pelo respectivo n quando positivo. As linhas de escores preservados e recalculados compartilham a mesma contagem de trocas.
- `limiares.csv` contém contagens de elegibilidade para cinco filtros nos mesmos 100 mil sorteios. `lideranca_limites.csv` conta os vencedores após recálculo para cada filtro e regra, com uma coluna para ausência de elegíveis. `fontes_variacao.csv` compara os três blocos de variação nas primeiras 10 mil iterações sem filtro, no cenário principal.
- `contribuicoes.csv` decompõe M2. `variacao_local.csv` traz os testes de custo, dano e controle, incluindo a faixa de 1% em torno do custo mecânico em M1, variações de um centavo no custo do robô e as âncoras de 60% e 98% em M3. São contrastes ilustrativos, sem alteração das regras centrais. `utilizacao.csv` compara depreciação e equilíbrio econômico. Em `equilibrio_pct`, um valor negativo representa o ganho de produção necessário para compensar o custo maior.
- `limiares_operacionais.csv` contém os empates entre robô e mecânico em M2, sem filtro. Em `operacao`, variam tempo, supervisão integral, capacidade, energia e custo. Em `supervisao`, a operação dura 12 horas e varia apenas a parcela do trabalho cobrada no custo. Nenhum dos dois testes altera o controle ou o dano.

## Estabilidade da classificação

As quatro análises exploratórias de `robustez.py` foram propostas após a leitura dos resultados de referência. Elas usam os mesmos dados de campo, as mesmas preferências e os mesmos sorteios. O programa gera cinco arquivos em `dados/`.

1. **Inversão.** `cortes.csv` mostra as prioridades determinísticas, como frações, com teto de dano de 10% e controle mínimo de 80%, 80,01% ou 85%. Célula vazia indica exclusão. O valor intermediário verifica a fronteira matemática. O texto usa 85% como contraste principal.
2. **Transições em M2.** `transicoes_m2.csv` contém as contagens positivas por conjunto elegível, vencedor com notas preservadas e vencedor após recálculo em 80/10. `margens_m2.csv` mostra a média da contribuição de cada indicador em pontos percentuais, sempre manual menos concorrente, sobre todos os sorteios do par indicado. Inclui os casos sem mudança de líder. A1 representa o manual, A2 o mecânico e A4 o robô.
3. **Energia.** `sem_c4.csv` conta vitórias nos três métodos em 80/10 sem C4. Recalculam-se os pesos da submatriz de critérios. O custo conserva a eletricidade e o trabalho, sem pontuação separada para trabalho. Em `sensibilidade_m2.csv`, o teste com 18, 36 e 72 MJ/ha mantém C4 e altera apenas a escala de energia com fator de dispersão igual a 1.
4. **Dispersão.** A linha de `sensibilidade_m2.csv` com fator 0,5 mantém a escala de 36 MJ/ha. O controle e o dano de cada opção passam ao ponto médio entre a referência e o valor sorteado. A transformação aproxima da referência os extremos e a média de cada distribuição. O programa verifica a identidade dos elegíveis sorteio a sorteio.

Para a análise de transições, as utilidades de M2 são normalizadas diretamente. O código confere as contagens da referência e compara os escores com o cálculo por autovetor a cada cem sorteios, com e sem filtro. O teste verifica a implementação do modelo e não fornece evidência experimental adicional.

O erro padrão de Monte Carlo da diferença entre as frequências mecânica e manual em M1 sem filtro é calculado em `verificar_estudo.py` com as proporções p e q e N = 100.000. Em pontos percentuais, vale 100 × √[(p + q − (p − q)²)/(N − 1)]. Esse erro descreve a variação numérica sob o modelo.

A simulação não mede perda de rendimento, durabilidade ou taxa de sucesso no campo. As estimativas locais, os julgamentos e as premissas de modelagem têm origens distintas.

## Comparação pareada e sensibilidade aos empates

Execute `python comparar_cortes.py --saida dados` para regenerar as cinco tabelas desta etapa exploratória. A rotina usa o amostrador original, semente 42 e os mesmos 100.000 sorteios. A execução foi conferida com Python 3.15.2, NumPy 2.5.5 e pandas 3.1.2. Não depende dos arquivos completos de Monte Carlo.

- `inversoes.csv` acompanha os 10.843 sorteios que passaram de A1, A2 e A4 em 80/10 para A1 e A2 em 85/10. Em cada coluna de melhor do par, 0 identifica manual e 1 identifica mecânico. Os dois indicadores seguintes assinalam se o robô era último ou primeiro antes de sair. Dois zeros indicam segundo lugar. A coluna n conta os sorteios. O programa exige ausência de empates neste recorte e confere M2 por normalização direta nos dois cortes.
- `empates.csv` registra os escores percentuais e a margem manual menos mecânico em cada corte ao variar separadamente o custo ou o controle manual. `margens_fixas.csv` decompõe a margem do exemplo de referência em M2, em pontos percentuais.
- `margens.csv` mantém o filtro em 80/10. Compara notas preservadas e recalculadas nos 38.951 casos de manual e mecânico sem robô e nas 16.483 trocas de líder desse par. Esses denominadores são diferentes do recorte de mudança de corte.
- `energia.csv` compara as contagens de liderança de M2 em 80/10 na referência e sem C4. A variante proporcional preserva as razões entre os pesos remanescentes. A outra estima os pesos da submatriz. A rotina confere os escores da submatriz em mil sorteios e verifica as 674 mudanças de líder entre as duas variantes.

## Síntese, agregação e preferências no AHP

Execute `python sintese_ahp.py --saida dados` para reproduzir as análises de pesos, consistência, trabalho e síntese com o amostrador original e a semente 42. A execução não exige os CSVs individuais de Monte Carlo. O arquivo `painel-AHP.html` funciona localmente no navegador. Ele varia somente o peso de Q08 dentro de C3 e o modo de síntese em M2, com as entradas fixas.

| Arquivo em dados/ | Interpretação |
|---|---|
| ahp_pesos.csv | Pesos de critérios e pesos globais de controle e dano por perfil. A RC é uma fração. |
| ahp_fixos.csv | Prioridades em frações para AIJ e AIP em cada regra. A variante ideal de M2 usa o máximo entre os elegíveis e normaliza a soma global apenas para exibição. |
| ahp_sintese.csv | As lideranças e as divergências em 80/10 usam os 100.000 sorteios. As inversões ao passar de 80/10 a 85/10 usam os 10.843 casos com saída exclusiva do robô. A2_A1 indica que o manual ultrapassou o mecânico. |
| ahp_trabalho.csv | Escores ao aplicar Q07, redistribuir proporcionalmente o peso global do trabalho ou manter C2 integralmente na capacidade. |
| ahp_limites_Q08.csv | Intervalos de liderança no modo distributivo com peso local do controle entre 0,10 e 0,90. As fronteiras internas representam empates. |
| ahp_consistencia_simulada.csv | Média, percentil 95 e máximo das razões de consistência em frações, além da contagem acima de 0,10. A segunda linha usa o máximo local de M1 em cada sorteio no cenário principal sem filtro. |
| ahp_painel.json | Interceptos e inclinações dos escores como funções do peso local do controle, além do peso do grupo. O verificador confronta esses valores com os incorporados no painel HTML. |

AIJ agrega julgamentos pela média geométrica antes de calcular os pesos. AIP toma a média aritmética dos escores individuais finais. Na síntese distributiva, como as prioridades locais dos manejos são comuns às pessoas, o cálculo em lote pode usar a média dos pesos globais. A rotina confronta essa equivalência e o modo ideal com cálculos separados nos dois cortes em 109 casos do recorte. Os demais parâmetros são mantidos a cada contraste.

O painel representa as entradas desta versão. Se os parâmetros forem alterados em outro estudo, sincronize os coeficientes incorporados em `const dados` no HTML com o novo JSON antes de distribuir o painel. O verificador acusa qualquer divergência.

## Comparações pareadas em M2

Execute `python pareamento_ahp.py --saida dados` e depois `python verificar_estudo.py`. Para preservar os CSVs distribuídos, também é possível gerar as oito tabelas em outro diretório com `--saida novos_pares`. O verificador lê a pasta `dados`. O cálculo regenera 100.000 sorteios do cenário principal com a semente 42 e seleciona os 10.843 em que as três opções passam em 80/10 e só o robô sai em 85/10. Não requer novas observações nem os arquivos individuais de Monte Carlo.

As análises são exploratórias. D indica a síntese distributiva e I a ideal relativa. Em AIP_I, cada participante contribui com um vetor de prioridades finais normalizado para soma um. Em AIP_I_bruto, calcula-se primeiro a média dos escores brutos e só então se normaliza o resultado. A rotina confere a identidade algébrica em cada corte e compara a AIP ideal com o cálculo por autovetor em 109 sorteios por corte.

| Arquivo em `dados/` | Conteúdo |
| --- | --- |
| pares_coeficientes.csv | Pesos AHP e coeficientes equivalentes em frações. Parcelas da margem manual menos mecânico em pontos percentuais, com entradas fixas. |
| pares_cruzamento.csv | Contagens por sentido de inversão, frequência percentual por variante e teste da média dos escores ideais brutos. |
| pares_pareamento.csv | Tabela de ocorrência conjunta de inversões sob AIJ, nos mesmos sorteios. |
| pares_sentidos.csv | Sentido de cada inversão nos dois modos. Estável indica que a ordem interna do par foi preservada. |
| pares_contrastes.csv | Diferença distributiva menos ideal com AIJ, erro padrão de Monte Carlo pareado e diferença dos contrastes AIJ menos AIP, em pontos percentuais. |
| pares_maximos.csv | Frequência de perda de máximos de utilidade e inversões em cada grupo com AIJ. |
| pares_isolamento.csv | Testes de atualização isolada do custo e do dano na síntese ideal com AIJ. |
| pares_margem_minima.csv | Inversões sob AIJ com margens absolutas estritamente superiores ao limite nos dois cortes. O denominador permanece 10.843. |

## Hierarquia, dano e mudança de vencedor

O artigo reúne julgamentos e perfis no apêndice A, diagnósticos da inversão em B, tratamento do trabalho, dano e ficha de campo em C e comparação das regras em D. No suplemento, S1 e S2 detalham os testes complementares de M2, S3 isola a alternativa química hipotética e S4 a S8 documentam procedimentos, perfis, filtros, campo e custos.

Para reproduzir só os contrastes novos sem sobrescrever os dados distribuídos, execute `python contrastes_m2.py --saida novos_contrastes`. O script reutiliza o amostrador de `modelo.py`, a semente 42 e a mesma seleção de 10.843 sorteios. A retirada hipotética em 80/10 usa 19.423 sorteios. Em todas as tabelas abaixo, D indica síntese distributiva, I indica ideal e a agregação dos julgamentos é a AIJ.

| Arquivo | Conteúdo |
| --- | --- |
| m2_sensibilidade.csv | Contagens e percentuais de inversão por variante de C2, expoente do dano, julgamentos fixos e retirada hipotética. A linha de referência usa expoente 1. |
| m2_fixos.csv | Prioridades em percentuais e liderança nos dois cortes com entradas fixas. |
| m2_limiares_dano.csv | Expoentes de empate na liderança em 80/10. São parâmetros matemáticos da função de dano. |
| m2_eventos.csv | Inversão do par, exclusão do líder, troca entre remanescentes e mudança total. Apenas a exclusão do líder e a troca entre remanescentes se somam para obter a mudança total. |
| m2_liderancas.csv | Transições de vencedor nos dois cortes e quantidade de inversões do par em cada transição. |
| m2_geometrica.csv | Prioridades em frações para o produto geométrico ponderado entre indicadores. A invariância da razão do par é conferida nos dois cortes e nas duas normalizações. |

As análises são exploratórias. A única safra registrada foi preservada. A comparação dos cenários não mede efeitos agronômicos causais.
