# Contrato Excel e bloqueio de coleta primária

**Atualização após recebimento da fonte:** `Coleta AHP.xlsm` foi disponibilizada durante a implementação. O adaptador `native_excel.py` lê o formulário real sem alterá-lo: 28 indicadores, 153 comparações com escolha/intensidade/justificativa, limites em Fazenda!B34:B35. Há divergências de proveniência: abas de participantes B3 e Dados!D32:D33. A fotografia permanece ausente. Os trechos abaixo sobre ausência inicial descrevem a primeira inspeção, não o estado final. O comando de análise padrão agora lê esse arquivo da raiz.
O leitor usa o formulário real fornecido em `Coleta AHP.xlsm`. O mapeamento efetivo está ao fim deste documento. O contrato tabular abaixo é uma interface adicional usada por fixtures e reconstruções, não uma exigência de modificar a planilha original. A entrada é sempre aberta somente para leitura.

Abas requeridas (contrato definido em `config/excel.yaml`):

- `Fazenda`: cabeçalhos `campo`, `valor`. Somente informações da propriedade necessárias ao estudo; evitar endereços, documentos e contatos pessoais.
- `Dados`: `indicador`, `unidade`, `A1`, `A2`, `A3`, `A4`, `fonte`, `observacao`. Uma linha por S11, S21, S22, S31, S32, S41, S42. Unidades exatas do YAML; conversões não são presumidas.
- `Joao`, `Henrique`, `Luiz`: `questao`, `razao_A_B`, `justificativa`. Uma linha por questão. Razão A/B já orientada: 3 significa A preferido a B; 1/3 significa B preferido a A. Quando o formulário real usar escolha + intensidade, o adaptador deverá verificar e converter ambos explicitamente.

Q01–Q06: pares lexicográficos C1/C2, C1/C3, C1/C4, C2/C3, C2/C4, C3/C4. Q07: S21/S22; Q08: S31/S32; Q09: S41/S42. Q10–Q15: alternativas sob S11; depois seis pares para cada indicador, em ordem configurada, até Q51. Os pares são A1/A2, A1/A3, A1/A4, A2/A3, A2/A4, A3/A4. Este mapeamento reproduz o legado; requer confirmação contra as questões originais.

Vírgulas decimais são aceitas, mas separadores de milhares ambíguos não. Fórmulas requerem valores armazenados; openpyxl não executa fórmulas. Ausência, duplicação, valor não finito, escala inválida e unidade incompatível interrompem a leitura.

`data/processed/demo_reconstructed.xlsx` é criado por `scripts/create_demo.py` exclusivamente a partir dos 27 julgamentos CSV e dos indicadores fixos do script antigo. Marca `Fazenda/provenance=reconstructed`; o pipeline rejeita esse arquivo sem `--allow-reconstructed`. Não contém as justificativas originais. Nunca movê-lo para `data/raw/` nem apresentá-lo como coleta.

## Mapeamento efetivo do formulário 1.1

Dados!A8:F35: alternativa, indicador/unidade, valor, classificação, fonte e observação. Fazenda!B34:B35: limites. Participantes: linhas identificadas por Q01–Q51 em A; B e C são os elementos comparados, D a escolha, E a força e F a justificativa. Se D=Igual exige E=1; se D=B usa força direta; se D=C usa recíproco. Ordem e rótulos são validados. Fontes exportadas conservam os endereços. Fazenda!B6 contém identificação fiscal e não é exportada. A aba Registro revisao documenta alterações computacionais anteriores; não se confunde com consentimento de validação. A informação posterior do pesquisador sobre validação é preservada como relato, separada da classificação existente na planilha.

## Fonte única após simplificação da configuração

`study.yaml` controla RC e sensibilidade. O leitor nativo obtém participantes em B2 de suas abas; alternativas e nomes de indicadores em Dados!A8:B35; nomes dos critérios em Q01–Q06; sentidos de preferência em Dados!B39:B45; limites em Fazenda!B34:B35; e confirmação de pesos iguais em Fazenda!B38. Os valores monetários da composição do robô são extraídos da nota explícita de Dados!F29 (Energia/trabalho/depreciação/manutenção R$ valor). Uma alteração incompatível nessa nota falha explicitamente; não se infere um valor ausente nem se escreve o total sobre Dados!C29. Uma futura aba estruturada de componentes evitaria depender do formato dessa nota, mas o pipeline não modifica a planilha original.

O modelo mantém a ordem da hierarquia, regra ordinal e unidades/rótulos esperados para validar a entrada; não deve aceitar automaticamente uma unidade desconhecida apenas porque veio do Excel. Premissas sem campo na fonte (por exemplo, vida econômica e especificações adicionais) são dados complementares do pesquisador, separados da configuração de execução. Expectativas de líder/custo do texto pertencem a `paper/claims.yaml`, não são parâmetros do algoritmo.
