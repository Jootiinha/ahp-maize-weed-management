# AHP Maize Weed Management

Código de reprodução reconstruído a partir do procedimento do artigo e das nove comparações iniciais de cada perfil da planilha original. Não é uma cópia byte a byte do script anterior. Os perfis são pseudonimizados. As comparações das alternativas são geradas por regra computacional, não por entrevistas independentes. Os indicadores incluem observações relatadas e estimativas.

## Execução

```sh
poetry install
poetry run python analise.py
```

Requer Python 3.12 ou superior e Poetry 2. Use `poetry env use python3.12` se o Poetry selecionar outra versão do Python. As versões das dependências ficam registradas em `poetry.lock`.

## Estrutura

- `analise.py`: executa a análise AHP e a sensibilidade.
- `pyproject.toml` e `poetry.lock`: configuração e versões das dependências.
- `dados/criterios.csv`: comparações de entrada dos perfis pseudonimizados.
- `saidas/`: matrizes e resultados CSV, gráficos de ranking, pesos e sensibilidade.

O comando cria `saidas/` quando necessário e atualiza os arquivos gerados nela. A análise de sensibilidade de parâmetros é impressa no terminal. Confira os resultados com a versão do manuscrito antes de publicar. Não publique planilhas identificáveis sem autorização.
