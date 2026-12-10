# Interface de cenários

Execute `make ui` e abra http://127.0.0.1:8501. A aplicação usa Streamlit, com a mesma implementação AHP da CLI (`analysis.evaluate`); não há outra fórmula de ranking na interface. Uso local, limitado ao endereço de loopback. Não há autenticação nem suporte de publicação para múltiplos usuários nesta entrega.

## Fluxo

1. Importe a planilha do projeto ou envie XLSX/XLSM. Ela é aberta apenas para leitura. Indicadores, fontes, justificativas, nomes, limites e julgamentos são normalizados para um documento de estudo.
2. Em **Simular cenário**, dê um nome, edite os indicadores, pesos dos participantes, limites agronômicos ou julgamentos e registre o motivo. Clique em **Calcular cenário**.
3. Veja ranking, variação em pontos percentuais em relação ao cenário aberto, elegibilidade e RC. Inconsistências ficam visíveis; não há ajuste automático de julgamentos nem exclusão silenciosa de alternativas inelegíveis.
4. Salve uma versão local ou baixe JSON/CSV. Cada versão tem UUID, versão anterior, origem com SHA-256, motivo, data e diferenças. Alterações são hipóteses do cenário, não novas medições nem validações atribuídas a participantes.
5. Reabra um cenário JSON ou escolha uma versão local. A planilha não é consultada para recalcular esses documentos. Use **Usar este cenário como nova referência** para encadear revisões.
6. Em **Comparar e explorar**, compare referência/cenário e outras versões salvas. Examine curvas e intervalos de liderança por critério.

Os arquivos locais ficam em `data/scenarios/`, ignorados pelo Git. A gravação cria novos arquivos sem sobrescrever versões. Enquanto não salvar ou baixar, as alterações existem apenas na sessão do navegador; fechar a sessão pode perdê-las. O serviço local precisa continuar em execução.

## Modos

- **Manter julgamentos registrados** (`recorded`): usa as 51 razões de cada participante. Alterar indicadores nesse modo seria enganoso, pois não mudaria as matrizes de alternativas; por isso essa combinação é rejeitada.
- **Recalcular pelos indicadores** (`computed`): preserva Q01–Q09 e recalcula Q10–Q51 a partir dos indicadores. A edição de julgamentos mostra somente as questões utilizadas por esse modo. Os julgamentos da referência são preservados.

As comparações são exibidas com seus elementos A/B. A intensidade digitada como razão deve respeitar a escala de Saaty (1–9 e recíprocos). Alterações de preferências em cenários não são apresentadas como novos julgamentos validados pelos participantes.

## Reprodução sem Excel

Um cenário salvo também é uma entrada da CLI:

```sh
poetry run python main.py --input data/scenarios/UUID.json --output outputs/cenario
```

O modo e os pesos salvos são usados por padrão; `--mode` e `--weights` permitem substituições explícitas. O manifesto registra o hash do JSON, identificação da versão, origem e intervenções. Use outro diretório de saída para manter a análise de referência separada.

## Alcance da substituição

Para simular e reproduzir cenários deste estudo, o Excel passa a ser apenas uma fonte de importação inicial. O JSON é o formato nativo de trabalho e pode ser reaberto sem o arquivo original. A interface mantém a hierarquia científica existente (quatro alternativas, três participantes, sete indicadores). Ainda não é um construtor genérico de novas pesquisas AHP nem um formulário completo para cadastrar outra propriedade ou novos participantes. A fotografia, revisão científica, consentimentos e aprovação editorial continuam seus fluxos próprios. A interface não modifica o artigo ao salvar um cenário.

## Validação

Testes de domínio verificam independência do Excel, regressão, inversão de ranking, preservação da origem, histórico sem sobrescrita, modos, entradas inválidas e inelegibilidade. O AppTest do Streamlit cobre importação, edição de peso, cálculo, gravação e uso como nova referência. A ferramenta de navegador desta sessão estava indisponível; a inspeção visual manual em navegador permanece pendente. A saúde HTTP do servidor local foi verificada.

Documentação das APIs utilizadas: https://docs.streamlit.io/develop/api-reference/data/st.data_editor e https://docs.streamlit.io/develop/api-reference/widgets/st.download_button .
