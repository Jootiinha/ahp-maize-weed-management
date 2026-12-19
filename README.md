# Análise da sensibilidade e da robustez do AHP na seleção de estratégias de manejo de plantas daninhas no milho

*Um estudo de caso na agricultura familiar*

**[Artigo em PDF](artigo.pdf)** · **[Material suplementar em PDF](suplemento.pdf)** · [Dados e resultados](dados/) · [Painel interativo](painel-AHP.html)

Fontes em LaTeX · [Artigo](podes/artigo.tex) · [Suplemento](suplemento.tex)

**Se o robô deixa de atender ao controle mínimo de plantas daninhas, por que a ordem entre a capina manual e o trator pode mudar?** O estudo investiga essa questão com o Processo de Análise Hierárquica (AHP) em uma propriedade familiar de Lorena (SP).

A comparação pareada distingue a exclusão do vencedor pelo filtro da inversão entre alternativas que continuam elegíveis. Em cada cenário, os pesos e os desempenhos permanecem iguais antes e depois da mudança do filtro.

## Principais resultados

Com dados fixos, **controle mínimo de 80% e dano máximo de 10%** (filtro 80/10), a escolha depende de como se representa a operação. O peso total desse critério permanece constante.

| Indicadores da operação | Líder na síntese distributiva | Líder na síntese ideal |
| --- | --- | --- |
| Apenas capacidade (hierarquia de referência) | Trator | Capina manual |
| Capacidade e horas de trabalho da equipe | Robô | Robô |

A síntese distributiva divide a nota de cada alternativa pela soma das notas do indicador. A ideal divide pela maior nota. A saída do robô pode mudar essas referências e, com elas, a classificação.

Dos 100.000 sorteios de Monte Carlo, 19.423 admitiram os três manejos em 80/10. Em **10.843** deles, apenas o robô saiu ao elevar o controle mínimo para 85%, mantendo o teto de dano. A tabela mostra a frequência de inversão entre capina manual e trator nesses pares, na hierarquia de referência.

| Agregação das preferências | Distributiva | Ideal |
| --- | ---: | ---: |
| Julgamentos individuais (AIJ) | 42,45% | 9,51% |
| Prioridades individuais (AIP) | 38,44% | 11,07% |

Na AIJ, a média geométrica dos julgamentos produz uma matriz comum. Na AIP, calcula-se a média aritmética das prioridades finais normalizadas de cada participante. Com AIJ, a síntese ideal preservou a ordem nos 3.835 pares em que a saída do robô manteve a maior utilidade de cada indicador.

Os resultados acima usam razões contínuas (M2). O estudo também testa razões discretizadas (M1) e escala linear (M3). Para explorar o peso do controle em relação ao dano, baixe o [painel HTML](painel-AHP.html) e abra-o no navegador.

## Origem e alcance dos dados

- **Julgamentos.** O proprietário e dois funcionários responderam individualmente às comparações solicitadas para exemplificar o AHP neste artigo e confirmaram suas respostas. Os três autorizaram a divulgação dos nomes. Os perfis permitem testar a sensibilidade à composição do grupo e à forma de agregação.
- **Campo.** A [planilha preenchida em Excel](dados/milho-safra.xlsx) reúne oito limpezas distintas em uma safra de milho de 2026, com um talhão por manejo. Os registros descrevem mato residual e dano visível. As taxas de controle e dano usadas no AHP provêm de estimativas locais e valores de referência, conforme a Tabela 2 do artigo.
- **Unidade de comparação.** Uma limpeza completa por hectare. Para o robô, as 12 h/ha já incluem duas passadas por linha. O controle estimado de 80% refere-se à limpeza completa. O rateio do custo considera uma limpeza dos mesmos 6 ha por safra, duas safras por ano e dois anos de vida útil.
- **Simulações.** As distribuições são hipóteses dos autores. As frequências descrevem a estabilidade da decisão nos cenários testados. Uma safra e três perfis não permitem estimar a probabilidade de sucesso na lavoura nem generalizar as preferências para a agricultura familiar.

O [suplemento em PDF](suplemento.pdf) detalha os testes de sensibilidade (S1–S2), o manejo químico hipotético (S3), a pontuação e a agregação das preferências (S4–S6), os registros de campo (S7) e as premissas de custo e energia (S8).

### Como conferir os julgamentos do AHP

A [planilha de julgamentos preenchida (Excel)](dados/julgamentos-ahp.xlsx) é um recorte da ficha consolidada recuperada do histórico. As abas `Joao`, `Henrique` e `Luiz` preservam as opções, as escolhas e as intensidades de Q01 a Q09. A cópia pública omite a identificação fiscal da fazenda, informações de trabalho, datas individuais, justificativas em texto livre e metadados de edição.

Para conferir a matriz `J` de [modelo.py](modelo.py), leia as linhas 12 a 17, 19, 21 e 23 de cada aba. A coluna D registra a escolha e a E, a intensidade. Se a escolha for a opção A, use a intensidade. Para a opção B, use o inverso. Em caso de igualdade, use 1. Os 27 valores conferem com o modelo.

Q01 a Q06 comparam os quatro critérios. Q07 compara capacidade e trabalho. Q08 compara controle e dano. Q09 compara energia e herbicidas apenas no cenário ampliado do suplemento. Q10 a Q51 foram simuladas na ficha recuperada e ficaram fora da cópia pública.

### Como conferir a transcrição da ficha de campo

Na aba `Safra`, a célula `C3` identifica a safra e o intervalo `B10:G17` contém as oito limpezas. A coluna `linha_fonte` do [CSV usado pelos scripts](dados/observacoes_campo.csv) indica a linha correspondente no Excel. As linhas 14 e 15 têm respostas iguais e registram duas limpezas distintas.

A cópia pública da ficha de campo preserva os dados e as fórmulas da planilha original. Foram removidos apenas metadados de edição, incluindo a identificação do último editor e o caminho local do arquivo.

## Onde conferir os resultados

| Pergunta | Arquivos |
| --- | --- |
| Como os julgamentos se tornam pesos? | [Modelo e entradas](modelo.py) · [Pesos e consistência](dados/ahp_pesos.csv) |
| Quem lidera com dados fixos? | [Prioridades nos dois filtros](dados/m2_fixos.csv) · [Composição do grupo](dados/ranking.csv) |
| Quando a ordem muda e quando o vencedor muda? | [Inversões por síntese](dados/pares_cruzamento.csv) · [Máximos de utilidade](dados/pares_maximos.csv) · [Trocas de vencedor](dados/m2_eventos.csv) |
| O que afeta a liderança do robô? | [Julgamentos e desempenhos](dados/m2_fontes_trabalho.csv) · [Amplitude das distribuições](dados/m2_amplitudes.csv) |
| Como o teto de dano afeta a decisão? | [Elegibilidade](dados/limiares.csv) · [Liderança por filtro](dados/lideranca_limites.csv) |

Nos CSVs de resultados, `D` indica a síntese distributiva e `I`, a ideal. A ordem das linhas de `J` coincide com a das abas (João, Henrique e Luiz). O Apêndice A apresenta João, Luiz e Henrique. Confira os nomes ao comparar os perfis.

## Compilar o artigo e o suplemento

Na raiz do projeto, com o Tectonic instalado, execute os comandos abaixo. As figuras já estão incluídas. A compilação dispensa Python.

```bash
tectonic -o . podes/artigo.tex
tectonic suplemento.tex
```

Os arquivos `artigo.pdf` e `suplemento.pdf` são gerados na raiz. Para usar o Overleaf, compacte **o conteúdo de [podes/](podes/)** com `artigo.tex` na raiz do ZIP e importe o arquivo.

## Verificar e reproduzir o estudo

Para conferir os resultados distribuídos sem repetir as simulações, use Python 3.10 ou superior na raiz do projeto. Os comandos a seguir usam um ambiente virtual em macOS ou Linux.

```bash
python3 -m venv venv
source venv/bin/activate
python -m pip install -r requirements.txt
python verificar_estudo.py
```

O [verificador](verificar_estudo.py) confere a ficha, os pesos, os filtros, os resultados pareados e os coeficientes do painel. Execute sem a opção `-O`, que desativa as asserções.

<details>
<summary>Reproduzir apenas as comparações pareadas em M2</summary>

O comando abaixo gera as oito tabelas `pares_*.csv` em uma pasta separada, com a semente 42. Compare os arquivos com os de [dados/](dados/). O verificador lê apenas `dados/`.

```bash
python pareamento_ahp.py --saida novos_pares
```

</details>

<details>
<summary>Regenerar todas as tabelas e figuras</summary>

**Use uma cópia do projeto.** Esta sequência substitui resultados em `dados/`, `figuras/` e `podes/figuras/`. A auditoria compara os primeiros 10.000 sorteios da execução de 100.000 com a execução menor, ambas com a semente 42.

```bash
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

Se alterar as entradas, confira os valores transcritos nos textos e nas tabelas LaTeX. Para atualizar o painel, sincronize a constante `dados` do HTML com [ahp_painel.json](dados/ahp_painel.json).

</details>

A verificação do estudo usou Python 3.15.2, NumPy 2.5.5, pandas 3.1.2, Matplotlib 3.11.2 e Seaborn 0.13.2.

Suplemento computacional `AHP-PODes-2026-12-18` · [Dados e programas dos cálculos originais](https://github.com/Jootiinha/ahp-maize-weed-management/tree/6adeaa5f3235f6c831864abf37f2136252efed07)
