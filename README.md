# Seleção de tecnologias de manejo de plantas daninhas no milho

## Unidade e origem das entradas

O autor atualizou a estimativa de campo do controle robótico de 75% para **80% ao fim de duas passadas por linha**, entre V2 e V4, em milho com espaçamento de 50 cm. As 12 horas por hectare físico já incluem as duas passadas. A unidade de análise é uma limpeza concluída. O custo, a energia, o dano estimado e a capacidade referem-se à mesma unidade.

O produtor informou uma limpeza dos 6 ha por safra e duas safras por ano para fins de rateio. Estima dois anos de vida útil com manutenção a cada safra. Assim, o robô atende 12 ha por ano e soma 24 ha de serviço em quatro safras (288 horas). Os 6 ha físicos permanecem os mesmos.

A supervisão integral custa R$ 225/ha. A depreciação sem valor residual é de R$ 5.000/24 ha. A manutenção de aproximadamente R$ 100 por safra (lâmina, lubrificação das correntes e eventuais componentes da roda) equivale a R$ 100/6 ha. Antes da energia, a soma é R$ 450/ha.

Usa-se uma [Pioneiro MBR 9A-YS](https://bateriaspioneiro.com.br/produto/mbr-9a-ys-bateria-automotiva-pioneiro-mbr-9a-ys-12v/) por vez. A tensão de 12 V e a capacidade de 9 Ah em C10 dão 108 Wh nominais. O produtor relata cerca de 8 h por carga. Para esta duração, mesmo o uso de toda a energia nominal corresponderia a apenas 13,5 W médios. O consumo dos motores sob carga e os intervalos de acionamento precisam ser medidos para confrontar essa média com a potência informada pelo fornecedor.

O modelo usa 1,5 carga equivalente por hectare e supõe reposição integral de 108 Wh com rendimento de recarga de 80%. O resultado é 0,2025 kWh (0,729 MJ) da rede por hectare e R$ 0,19/ha a R$ 0,95/kWh. O rendimento é uma hipótese de cálculo. Não há leitura na tomada. O custo estimado total de R$ 450,19/ha praticamente empata com o manual e o mecânico.

### Observações visuais de uma safra

O arquivo `dados/observacoes_campo.csv` transcreve a aba `Safra` de `milho-safra.xlsx`. O identificador `2026-06` vem de C3. A coluna `linha_fonte` remete às linhas 10 a 17 de B:G. O campo de data contém apenas o mês. O código da safra não foi usado para inferir o mês do plantio.

O produtor confirmou plantio por volta de julho de 2026, manejos em agosto e outubro e coleta das informações em novembro e dezembro. As linhas 14 a 17 registram quatro limpezas distintas do robô no talhão 3. As duas primeiras têm respostas idênticas. Cada linha entra uma única vez. Não se multiplica o uso anual nos seis hectares pela quantidade de registros de um talhão.

O manejo mecânico utilizou trator Massey Ferguson 275, ano 1980. O produtor informou contagem manual de plantas para avaliar dano ao milho em 2 m². A ficha não contém os totais de plantas avaliadas ou atingidas. Cada manejo tem um talhão distinto e não há testemunha registrada.

Os registros descrevem o mato restante e a presença de dano visível. As estimativas de eficácia e dano da Tabela 1 têm outra base. Os registros visuais não são usados como taxas no AHP ou como parâmetros da simulação.

### Confronto com os registros de campo e verificação do modelo

`comparar_campo.py` lê a ficha transcrita e produz `dados/campo_c3.csv`. O cruzamento retrospectivo exige “Pouco” e “Não” na mesma linha. Os denominadores são limpezas. Cada manejo corresponde a um talhão. As categorias de mato e dano não equivalem ao filtro 80/10. As fotos da plataforma não mostram unidades amostrais antes e depois.

Em cada regra, o script soma as parcelas ponderadas de eficácia e dano na referência principal sem filtro e divide pelo peso total de C3. Os percentuais em cada coluna de C3 somam 100%. O cruzamento visual é calculado separadamente. Ele não alimenta a pontuação.

`verificar_estudo.py` confere a correspondência com a ficha, retira uma observação de cada vez para testar a dependência da linha 16, calcula C3 em M2 por normalização direta e verifica as preferências de Q08. As escolhas por perfil decorrem do modelo. A ficha não registra uma votação direta sobre os manejos ou os cortes 80/10.

A verificação física supõe uma linha por percurso. Duas passadas em 10.000 m² com espaçamento de 0,50 m implicam 40 km e média de 54 s por 50 m em 12 h. Ao longo de quatro safras, 288 h de supervisão, construção, quatro manutenções e 4,86 kWh de recarga estimada custariam R$ 10.804,62. O cálculo usa os valores sem arredondamento. Não há comprovantes de despesa ou medição de consumo no pacote.

### Origem das células da Tabela 1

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

## Artigo e Overleaf

Defina `artigo.tex` como documento principal. Mantenha `robo1.jpg` e `robo2.jpg` na raiz e os PDFs vetoriais em `figuras/`. As figuras prontas dispensam a execução de Python para compilar. Localmente, com Tectonic instalado, use `tectonic artigo.tex`. Os números no texto são revisados manualmente e devem ser conferidos quando mudarem as entradas.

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
python verificar_estudo.py
python figuras.py
```

Com os dados do pacote, execute `python verificar_estudo.py` para conferir as tabelas. Para regenerar apenas as quatro análises de estabilidade, execute `python robustez.py --saida dados` antes da verificação. O comando usa o amostrador de `modelo.py`, a semente 42 e 100.000 iterações no cenário principal. Os arquivos individuais de Monte Carlo são dispensáveis para esse comando.

O script de auditoria verifica o prefixo, os escores, o líder, o número de registros e duplicações. Não use a opção `-O` do Python, que desativa as asserções. A execução de 10 mil é um prefixo da de 100 mil. Para redesenhar os gráficos a partir dos resumos existentes, basta executar `python figuras.py`.

## Leitura dos resultados

- `modelo.py` registra Q01–Q09, os desempenhos e a equação de custo. As triangulares de controle robótico, vida e manutenção são T(60, 80, 90) em %, T(1, 2, 3) em anos e T(80, 100, 130) em reais por safra. Os extremos e os demais parâmetros de dispersão são exploratórios. Os formulários originais não estão no pacote.
- `ranking.csv` e `consistencia.csv` incluem sete perfis. As linhas de J correspondem a João, Henrique e Luiz, nessa ordem. O apêndice apresenta as respostas na ordem João, Luiz e Henrique. O primeiro autor confirmou que as autorizações assinadas pelos três participantes permitem divulgar seus nomes. Os documentos pessoais não integram o pacote. Não foi informado parecer ou dispensa institucional.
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
