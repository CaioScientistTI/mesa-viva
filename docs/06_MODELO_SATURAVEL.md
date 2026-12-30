# 06 — Hipótese saturável e nicho didático

## Estatuto

A bancada saturável é **arte científica interativa e hipótese matemática**, não
um resultado experimental. Ela está isolada da ODE de 12 estados, não foi
calibrada em observações e não sustenta eficácia, dose ou ativação celular real.

## Equação

\[
A(S)=A_{max}\frac{S}{K+S},\qquad S\in[0,1]
\]

- `S`: estímulo normalizado, sem unidade biológica direta.
- `K`: estímulo teórico de meia-resposta.
- `Amax`: limite teórico em unidades arbitrárias.
- Referência fixa: `S=0,7`, `K=0,5`, `Amax=100`, resposta `58,333...` u.a.

O contrato da API declara `epistemic_level="hypothesis"`,
`biologically_validated=false` e `observations=null`. Importar um JSON nunca
confia no resultado importado: os parâmetros são recalculados no Python local.

## Nicho em 3D

O painel do nicho é um esquema didático. Posição, forma, escala e quantidade de
símbolos são ilustrativas; **não é uma reconstrução espacial** nem uma simulação.
Os números exibidos vêm do resumo incorporado da Mesa Viva e dias ausentes não
são interpolados. A proporção média não representa abundância absoluta no tecido.

## Uso local

```bash
mesa-viva serve
mesa-viva saturable --signal 0.7 --k 0.5 --amax 100
python -m pytest tests/test_saturable.py tests/test_workbench_repair.py
node tests/test_niche.js
```

O servidor escuta em `127.0.0.1` por padrão, limita o corpo JSON, valida tipos
e intervalos e serve apenas arquivos estáticos permitidos dentro de `web/`.
