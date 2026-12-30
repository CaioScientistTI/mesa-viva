# Gate técnico v9/v10 — benchmark e foco (2026-12-30)

Registro do trabalho de 2026-12-30 (Caio + ChatGPT/Astra + Antigravity + Caju/Muse), sem inflar maturidade.

## Benchmark
Comparado a AlphaFold DB/Server, ESM Atlas, UniProt, RCSB PDB, Human Protein Atlas, CZ CELLxGENE e PhET.
- v8: 5,8/10 — protótipo editorial interativo, não infraestrutura científica executável.
- Gate AlphaFold-like: 8,0/10, nenhuma dimensão crítica abaixo de 7, FPS >=30 medido no aparelho, seleção tecido-curva-fonte, confiança no objeto, API/download versionado, acessibilidade multimodal e teste com usuarios.

## v9 gate / qualquer hardware
- 27 entidades com IDs estaveis `mv:<tipo>:<slug>`, busca facetada, URL de estado, confianca quantitativa baixavel (A 15/30, B 11/30), API estatica/manifesto/hash, instrumentacao FPS/toque/DPR, tiers alto/medio/fraco/sem-WebGL com fallback 2D.
- Nota honesta: 7,3/10. Faltam FPS/toque no aparelho real, teste com 3 usuarios, API hospedada/citavel e selecao profunda celula 3D-ponto da curva.

## v10 foco
Feedback de uso real: bonito, mas denso/poluido. Correcao: tecido protagonista, barra minima Tecido/Aprender/Buscar, caderno fechado por padrao em bottom sheet, uma decisao por tela.

## Limites cientificos preservados
N=35 replicas; 154.616 perfis agregados nao independentes; avaliacao externa retrospectiva sem lockbox/pre-registro; feedback bidirecional como hipotese; sem previsao D8-D28; `biologically_validated=false`; esquema didatico, sem reconstrucao espacial.

## Proxima prova
Medir FPS/toque no PC/tablet, testar aprendizagem com 3 usuarios, regenerar artefatos/manifestos e so entao decidir merge/publicacao.
