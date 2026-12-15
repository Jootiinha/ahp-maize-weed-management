# Seleção de tecnologias de manejo de plantas daninhas no milho

## Unidade e origem das entradas

O autor atualizou a estimativa de campo do controle robótico de 75% para **80% ao fim de duas passadas por linha**, entre V2 e V4, em milho com espaçamento de 50 cm. As 12 horas por hectare físico já incluem as duas passadas. A unidade de análise é uma limpeza concluída. O custo, a energia, o dano estimado e a capacidade referem-se à mesma unidade.

O uso informado é de duas safras anuais. Uma limpeza por safra nos seis hectares é hipótese para comparar vidas úteis. Assim, 60, 120 e 300 hectares acumulados correspondem a 5, 10 e 25 anos. Os valores não atestam durabilidade. A execução anterior usava outra estimativa de controle e não deve ser combinada com os novos CSVs.

### Observações visuais de uma safra

O arquivo `dados/observacoes_campo.csv` transcreve a aba `Safra` de `milho-safra.xlsx`. O identificador `2026-06` vem de C3. A coluna `linha_fonte` remete às linhas 10 a 17 de B:G. O campo de data contém apenas o mês. O código da safra não foi usado para inferir o mês do plantio.

A tabela de campo do artigo agrupa as oito linhas por manejo, talhão e mês. As linhas 14 e 15 têm o mesmo conteúdo e foram preservadas. Não há identificação de cada passada ou limpeza nem registros sem manejo. Cada método está associado a um talhão distinto.

Os registros descrevem o mato restante e a presença de dano visível. As estimativas de eficácia e dano da Tabela 1 têm outra base. Os registros visuais não são usados como taxas no AHP ou como parâmetros da simulação.

### Origem das células da Tabela 1

Cada coluna se refere a uma limpeza por hectare físico. “Referência” indica uma entrada adotada sem registro primário no pacote. “Estimativa local” identifica o relato de campo. Os dados de campo são do estudo de 2026, sem datas individualizadas por indicador. A referência comercial da Aegro tem data-base de 23/07/2026.

| Indicador | Manual | Mecânico | Químico hipotético | Robô |
|---|---|---|---|---|
| Custo (R$/ha) | 450, equivalentes a 24 h-pessoa × 18,75 | 450 de referência, sem decomposição | 49,09 de insumo da Aegro + 100 de máquina + 40 de trabalho por hipótese | 244,30 calculados por `operacao_robo` |
| Capacidade (ha/h) | 1/8 por equipe, uma jornada | 1/3 de referência | 1 por hipótese | 1/12 pelo tempo total informado |
| Trabalho (h-pessoa/ha) | 24 de referência | 8 de referência | 2 por hipótese | 12 com supervisão integral |
| Controle (%) | 90, estimativa local | 90, estimativa local | 90 por hipótese | 80, estimativa local após duas passadas |
| Dano (%) | 4 de referência | 10 de referência | 3 por hipótese | 3, estimativa local aplicada à limpeza |
| Energia (MJ/ha) | 0 pelo recorte de energia direta | 720 de referência | 216 por hipótese | 8,1 por conversão de 2,25 kWh estimados |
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
python verificar_estudo.py
python figuras.py
```

O script de auditoria verifica o prefixo, os escores, o líder, o número de registros e duplicações. Não use a opção `-O` do Python, que desativa as asserções. A execução de 10 mil é um prefixo da de 100 mil. Para redesenhar os gráficos a partir dos resumos existentes, basta executar `python figuras.py`.

## Leitura dos resultados

- `modelo.py` registra Q01–Q09, os desempenhos e a equação de custo. A triangular de controle robótico é T(60, 80, 90). Os extremos e os demais parâmetros de dispersão são exploratórios. Os formulários originais não estão no pacote.
- `ranking.csv` e `consistencia.csv` incluem sete perfis. P1, P2 e P3 seguem a ordem das três linhas de J. Os CSVs preservam os identificadores da base de trabalho. Antes de divulgação externa, conferir autorizações, identificação dos participantes e situação institucional da pesquisa.
- `frequencias*.csv` e `quantis*.csv` resumem os sorteios. Ausência de uma categoria de liderança significa zero vitórias. Os quantis filtrados usam apenas as alternativas elegíveis. `comparacao_10k_100k.csv` mostra diferenças em pontos percentuais.
- `elegibilidade.csv` e `lideranca_condicional.csv` separam elegibilidade e vitórias. Em cada recorte, divida a contagem pelo respectivo n quando positivo. As linhas de escores preservados e recalculados compartilham a mesma contagem de trocas.
- `limiares.csv` contém contagens de elegibilidade para cinco filtros nos mesmos 100 mil sorteios. `fontes_variacao.csv` compara os três blocos de variação nas primeiras 10 mil iterações sem filtro, no cenário principal.
- `contribuicoes.csv` decompõe M2. `variacao_local.csv` traz os testes de custo, dano e controle, incluindo a faixa de 1% em M1 e as âncoras de 60% e 98% em M3. São contrastes ilustrativos, sem alteração das regras centrais. `utilizacao.csv` compara depreciação e equilíbrio econômico.

A simulação não mede perda de rendimento, durabilidade ou taxa de sucesso no campo. As estimativas locais, os julgamentos e as premissas de modelagem têm origens distintas.
