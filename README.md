# Artigo — versão revisada após Monte Carlo (dezembro de 2026)

## Compilar no Overleaf
Carregue este ZIP como novo projeto. Defina `artigo.tex` como documento principal e pdfLaTeX como compilador. As fotos e os PDFs vetoriais necessários já integram o pacote. Não é preciso executar Python para compilar.

## Reproduzir gráficos e analisar resultados
Python 3.10+, dependências em `requirements.txt`.

```bash
pip install -r requirements.txt
python figuras.py
```

As figuras são geradas em `figuras/` nos formatos PDF vetorial e PNG de 300 dpi, utilizando os CSVs de resumo em `dados/`. Esses CSVs correspondem aos resultados de 100 mil e 10 mil iterações fornecidos pelo autor. A pasta inclui a classificação e as RC determinísticas, as frequências, os quantis, a elegibilidade e a comparação entre execuções.

Para recalcular/validar os resumos diretamente a partir dos arquivos completos originais (estes não foram incluídos no ZIP para evitar duplicação de ~125 MB):

```bash
python auditar_resultados.py /caminho/monte_carlo.csv /caminho/monte_carlo_10000.csv
python figuras.py
```

Para fazer novas execuções com o modelo original:

```bash
python modelo.py --n 10000 --seed 42 --output novos_10k
python modelo.py --n 100000 --seed 42 --output novos_100k
```

O modelo de Monte Carlo foi preservado para corresponder aos resultados enviados. A auditoria comprova identidade do prefixo de 10 mil iterações, soma unitária das prioridades e ausência de empates exatos no CSV. Os resultados são exploratórios: distribuições e parâmetros de utilidade não são calibrados, e a RC é registrada apenas na análise determinística. A simulação não avalia perdas de produtividade reais. Não use frequências como probabilidades empíricas de sucesso do robô.

As imagens são registros fotográficos fornecidos pelo autor. Antes da submissão, confirmar metadados de campo, pesos revalidados após reformulação da hierarquia, configuração elétrica, questão ética institucional e coautoria.
