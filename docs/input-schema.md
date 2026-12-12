# Contrato Excel do estudo do milho

`Coleta AHP.xlsm`, na raiz, é a fonte primária. O leitor abre a planilha somente
para leitura, com `openpyxl`; não executa fórmulas nem modifica células.
`config/excel.yaml` define abas e rótulos esperados; `questionario.yaml` define
a hierarquia e o mapeamento declarativo da caracterização.

## Formulário nativo

O leitor identifica o formulário por Dados!A2 = `Dados das opções`. As abas
esperadas são `Fazenda`, `Dados`, `Joao`, `Henrique` e `Luiz`.

| Origem | Conteúdo |
|---|---|
| Dados!A8:F35 | Alternativa, indicador/unidade, valor, classificação, fonte e observação: 28 valores de indicadores × alternativas |
| Fazenda!B34:B35 | Limites de controle e dano |
| Fazenda!B38 | Confirmação de pesos iguais |
| B2 de cada aba de participante | Identificação do participante |
| Linhas Q01–Q51 nas abas de participantes | A: questão; B/C: elementos; D: escolha; E: intensidade; F: justificativa |
| Dados!B39:B45 | Sentidos de preferência dos indicadores |
| Dados!F29 | Nota com componentes de custo do robô |

Se D = `Igual`, E deve ser 1. Se D corresponde ao elemento em B, usa-se a
intensidade direta; se corresponde ao elemento em C, usa-se o recíproco.
Ordem e rótulos são validados. Os relatórios preservam os endereços de origem,
mas não exportam Fazenda!B6, que contém identificação fiscal.

Os nomes dos critérios vêm das comparações Q01–Q06; alternativas e indicadores
vêm de Dados!A8:B35. A composição monetária exige na nota de Dados!F29 os
componentes Energia/trabalho/depreciação/manutenção seguidos de `R$ valor`.
Formato incompatível falha explicitamente; o leitor não deduz valores ausentes
nem substitui Dados!C29 pela soma detalhada.

Q01–Q06 comparam C1/C2, C1/C3, C1/C4, C2/C3, C2/C4 e C3/C4. Q07 compara
S21/S22; Q08, S31/S32; Q09, S41/S42. Q10–Q51 comparam alternativas sob os sete
indicadores, com seis pares por indicador: A1/A2, A1/A3, A1/A4, A2/A3, A2/A4 e
A3/A4. São 51 comparações por participante e 11 matrizes por hierarquia.

## Validação e proveniência

Fórmulas precisam de valores armazenados no arquivo. Ausência de cache, abas
ou campos obrigatórios, duplicações, valores não finitos, escala inválida e
unidades incompatíveis interrompem a leitura. Vírgulas decimais são aceitas;
separadores de milhares ambíguos não são presumidos.

Declarações históricas de simulação em B3 das abas de participantes e
classificações de hipótese em Dados!D32:D33 permanecem preservadas no arquivo.
Em 12/12/2026, o pesquisador confirmou que os dados fornecidos são concretos;
essa confirmação é registrada no artigo e na [revisão editorial](revisao.md),
sem alterar células, julgamentos ou registrar reconciliações automaticamente
no banco. A classificação histórica e a confirmação posterior são informações
de proveniência distintas. A aba `Registro revisao` não comprova aprovação ética.

`config/study.yaml` contém controles de RC e sensibilidade. Premissas sem campo
próprio na fonte ficam em `data/supplementary/prototype.yaml`. Expectativas da
prosa pertencem a `paper/claims.yaml`; não são parâmetros para ajustar resultados.

## Contrato normalizado exclusivo dos testes

O adaptador também reconhece planilhas reconstruídas com estes cabeçalhos:

- `Fazenda`: `campo`, `valor`, incluindo proveniência `reconstructed` e os
  metadados do estudo exigidos pelo leitor.
- `Dados`: `indicador`, `unidade`, `A1`, `A2`, `A3`, `A4`, `fonte`, `observacao`.
- `Joao`, `Henrique`, `Luiz`: `questao`, `razao_A_B`, `justificativa`.

Uma razão A/B igual a 3 significa A preferido a B; 1/3 significa B preferido a A.
Esse contrato é reservado às fixtures de `tests/workbook_factory.py`, criadas
em diretórios temporários. Ele não exige reformatação da planilha original e
não substitui coleta primária. O produto não oferece gerador de demonstração.

Para novos estudos com outra estrutura, use o cadastro visual ou a
[importação opcional de YAML](questionario-yaml.md), em vez de reinterpretar
células do formulário de milho.
