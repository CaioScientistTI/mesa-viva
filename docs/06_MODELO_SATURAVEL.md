# Modelo 01 — ativação de células satélites (didático)

## Escopo

O módulo isolado `satellite-saturable/1.0.0` é uma hipótese matemática, não uma
extensão calibrada da ODE de 12 estados. Nenhum dataset da v1 é usado para estimar
seus parâmetros. Não altera dados, resultados, manifestos ou modelos originais.

Equação: A(S) = Amax × S / (K + S). S ∈ [0,1], K > 0 e Amax > 0.
Referência: S = 0,70; K = 0,50; Amax = 100 unidades arbitrárias.
Resultado: 58,3333 unidades arbitrárias, **não uma porcentagem de células**.
Amax é a assíntota matemática da extensão da função; no domínio normalizado
S ≤ 1, ela não é atingida. A resposta em S=1 é 66,6667 no cenário de referência.
A resposta zero em S=0 é um pressuposto, não uma observação biológica.

## Executar

Após instalar o projeto:

```sh
mesa-viva saturable --signal 0.7 --k 0.5 --amax 100
pytest tests/test_saturable.py
```

A saída JSON inclui versão, configuração, hash SHA-256 da configuração
(não do dado experimental), curva, referência fixa, diferença, origem dos
parâmetros, limitações e sugestões classificadas como hipóteses. Não há
intervalo de incerteza ou observações: ambos são explicitamente nulos.

## Evidências e validação futura

1. Identificar uma via e o estímulo físico mensurável; especificar espécie,
   contexto celular, unidade, tempo de exposição e medida de ativação.
2. Coletar dados quantitativos com controle basal, doses suficientes e réplicas
   biológicas independentes. Não confundir ativação, proliferação e regeneração.
3. Pré-especificar comparação entre modelos nulo, linear, saturável (incluindo
   termo basal se necessário) e Hill; verificar resíduos e identificabilidade.
4. Estimar parâmetros com dados de treino; manter coortes independentes para
   avaliação, sem vazamento por células da mesma amostra; reportar erros e
   incerteza de parâmetros/predição e falhas de transporte.
5. Registrar referências, acesso/licença, versão de dados, protocolo, método
   de ajuste e limites de aplicação. Não alegar causalidade a partir de ajuste.

## Handoff para o Antigravity — bancada sem programação

- Consumir o contrato JSON ou expor uma API local que execute `experiment`.
  Não duplicar a equação em JavaScript como fonte científica independente.
- Slider 0–100% converte para S dividindo por 100; controles de K e Amax
  mostram unidades arbitrárias e permitem restaurar a referência.
- Mostrar curva, ponto atual, diferença em unidades e classificação
  epistemológica, mantendo avisos visíveis também em inglês.
- Exibir perguntas sugeridas e evidência necessária, não resultados inventados.
- Permitir exportar a configuração e resultado, e reproduzir a mesma execução.
- Preservar a bancada existente; testar o caso inicial 58,3333, extremos,
  valores inválidos, acessibilidade por teclado e modo de falha de conexão.
- Não conectar a ODE ou introduzir uma via molecular sem validação específica.
