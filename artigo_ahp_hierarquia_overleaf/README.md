# Artigo AHP — manejo de plantas daninhas no milho

Esta pasta contém a versão fornecida do artigo, a coleta e os scripts necessários
para reproduzir suas matrizes, prioridades e figuras.

```text
artigo_ahp_hierarquia_overleaf/
├── artigo_cientifico.tex       # Fonte principal do artigo
├── dados/
│   └── Coleta_AHP_ajustada.xlsx
├── scripts/
│   ├── analise.py              # Matrizes, ranking, gráficos e sensibilidade
│   └── gerar_hierarquia.py     # Diagrama da hierarquia AHP
├── figuras/                   # Figuras em PDF, PNG e SVG e foto do protótipo
├── resultados/
│   ├── matrizes.csv
│   └── resultados.csv
├── build/
│   └── artigo_cientifico.pdf   # PDF do artigo
├── requirements.txt
└── README.md
```

## Preparar o ambiente

No terminal, entre nesta pasta e execute:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Reproduzir a análise e a hierarquia

```bash
python scripts/analise.py
python scripts/gerar_hierarquia.py
```

A análise lê as abas `Joao`, `Henrique` e `Luiz`, com as questões Q01 a Q51,
sem modificar a planilha. Grava os dois CSVs em `resultados/` e os gráficos
`pesos`, `ranking` e `sens0` a `sens3` em `figuras/`. As prioridades,
razões de consistência e cenários de sensibilidade também aparecem no terminal.
O segundo script grava `hierarquia_ahp` em `figuras/`. Cada figura é gerada em
PDF, PNG e SVG. A foto `prototipo.jpg` é um arquivo fornecido pelo autor.

Uma nova execução substitui os arquivos de saída de mesmo nome. Para testar
outra coleta ou preservar as saídas atuais, informe outros caminhos:

```bash
python scripts/analise.py --dados dados/Coleta_AHP_ajustada.xlsx --figuras /tmp/ahp/figuras --resultados /tmp/ahp/resultados
python scripts/gerar_hierarquia.py --saida /tmp/ahp/figuras
```

Os caminhos padrão são relativos à localização dos scripts, permitindo executar
os arquivos a partir de outra pasta. Caminhos fornecidos nos argumentos são
relativos à pasta atual do terminal. Use `--help` para consultar as opções.
Importar os scripts como módulos não executa a análise nem grava arquivos.

## Compilar o artigo

Com o Tectonic instalado, execute nesta pasta:

```bash
tectonic --keep-logs --outdir build artigo_cientifico.tex
```

O PDF fica em `build/artigo_cientifico.pdf`. No Overleaf, envie
`artigo_cientifico.tex` e a pasta `figuras/`, preservando essa estrutura, e
selecione `artigo_cientifico.tex` como documento principal, com compilador
pdfLaTeX. Os arquivos de coleta e os scripts podem acompanhar o projeto para
conferência, mas não são usados pelo LaTeX.

## Escopo dos resultados

As fórmulas, os julgamentos e os cenários de sensibilidade da versão fornecida
foram preservados nesta organização. Os valores da matriz de desempenho usados
na sensibilidade continuam explícitos em `scripts/analise.py`; ao revisar o
cenário científico, confira sua correspondência com a planilha e o artigo.
Reproduzir os cálculos não substitui a validação científica dos dados e das
premissas descritas no manuscrito.
