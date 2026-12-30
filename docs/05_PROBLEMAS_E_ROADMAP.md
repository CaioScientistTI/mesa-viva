# 05 — Lista Priorizada de Problemas, Melhorias e Relatório Antes vs. Depois (Fases A–E)

> **Entregáveis 6 e 9:** Priorização técnica e científica (P0 / P1 / P2) baseada nos resultados reais executados na Fatia v1.0, seguida da comparação auditável entre o estado anterior (Blueprint v0.4 sintético / sem código) e o estado atual (`Mesa Viva v1.0`).

---

## 1. Síntese Honesta dos Resultados Empíricos da Fatia v1.0

Todos os números abaixo provêm diretamente de [`data/processed/fact_validation_metrics.csv`](../data/processed/fact_validation_metrics.csv), [`fact_parameter_identifiability.csv`](../data/processed/fact_parameter_identifiability.csv) e [`fact_sensitivity_prcc.csv`](../data/processed/fact_sensitivity_prcc.csv) (semente fixa `20261230`, treino exclusivo em McKellar `n=21`, avaliação externa retrospectiva em De Micheli `n=14` / `n=9`).

### O que a Fatia v1.0 descreveu na avaliação quantitativa externa retrospectiva
1. **Comparação com baselines não mecanísticos em avaliação externa retrospectiva:**
   - Em **`blind_demicheli_non_facs` (`zero_target_transport`, 10 populações)**:
     - `Mesa Viva Bidirecional 12-est.` atingiu **NMAE = `0.3359`** (**+44,5% de skill vs. Null D0** e **−14,7% de erro vs. Interpolação Empírica `0.3938`**), **Log-RMSE = `0.8918`**, **Simplex L1 = `0.3849`** (livre da escala Martinez 2010, −15,3% vs. Interpolação `0.4543`), **Simplex JS = `0.0525`** e **Spearman ρ = `0.8902`**.
   - Em **`blind_demicheli_all` (`d0_baseline_conditioned`, 10 populações)**:
     - `Mesa Viva Bidirecional 12-est.` atingiu **NMAE = `0.2018`** (**+53,5% de skill vs. Null D0** e **−25,5% vs. Interpolação Empírica `0.2709`**), **Simplex L1 = `0.3119`**, **JS = `0.0334`** e **Spearman ρ = `0.9253`**.
2. **Desbloqueio preditivo de ~37% dos perfis celulares agregados do nicho (57.154/154.616) (`FAP_stem`, `FAP_remod`, `EC`):**
   - Totalmente ausentes em Al-Ghazawi et al. (2025), as 3 populações estromais/vasculares atingiram fora da amostra **Spearman ρ = `0.8500–0.9500`** e **Simplex JS = `0.0176–0.0207`** (vs. `0.0330–0.0593` da interpolação empírica), com **NMAE = `0.2908`** em `ALL (D0-cond.)` e **`0.5490`** em `NON-FACS (zero-target)`.
3. **Ganho em `shared_7_immune_myogenic` frente ao publicado e correção da homeostase:**
   - Em `blind_demicheli_non_facs` (`zero_target_transport`), a ODE 12-estados reduziu o **Log-RMSE** de `1.6426` (Al-Ghazawi Publicado) para **`0.9622`** e elevou a **cobertura empírica de 90%** de `14,3%` (9-est. Refit) para **`52,4%`**.
   - Em tecido saudável (`Md = 0`, 28 dias), a ODE publicada de Al-Ghazawi perde **`42,87 células/mm³`**, enquanto a Mesa Viva 12-estados preserva equilíbrio exato (**`drift = 0,0`**).
4. **Hipótese discriminante gerada pela PRCC:**
   - Na ODE bidirecional, a taxa de proliferação de células satélites (`cASCpro`) emerge como o **parâmetro com maior associação de sensibilidade à recuperação endotelial no modelo no Dia 7 (`EC_D7_vascular`, PRCC = `+0.84`, p = `1.6e-42`)**, ao passo que em modelos unidirecionais seu efeito sobre `EC` é rigorosamente zero — definindo um experimento de bancada falsificável imediato.

### O que a Fatia v1.0 revelou honestamente como limite (sem mascarar falhas)
1. **Colinearidade observacional entre `Bidirecional` vs. `Ablação Unidirecional` em D0–D7:**
   - Nos dados observacionais não perturbados, o ganho incremental da versão bidirecional sobre a ablação é pequeno e misto entre regimes (`0.3359 vs 0.3375` em `non_facs zero-target`; `0.2018 vs 0.2067` em `all D0-cond.`; `0.3736 vs 0.3613` em `non_facs D0-cond.`).
   - **Diagnóstico de identificabilidade prática (não causal):** Todos os **4 parâmetros bidirecionais (`cMFAP` CV `0.71`, `wFAPmyo` CV `0.87`, `wECmyo` CV `1.76`, `cECangMyo` CV `1.10`)** mais `cM1Nd`, `cFAPclr` e `cECangM2` são **fracamente identificáveis** apenas a partir de séries temporais não perturbadas (enquanto 14 taxas centrais são fortemente identificáveis, `CV = 0.09–0.30`). *Conclusão científica:* dados observacionais D0–D7 não bastam para separar univocamente feedback unidirecional de bidirecional — exigem dados de perturbação causal.
2. **Subcobertura dos intervalos preditivos de 90% (`36,7%–52,4%` em De Micheli):**
   - O bootstrap por réplica biológica captura a variância intra-estudo de fêmeas idosas (McKellar, 20m), mas **não** captura o deslocamento de domínio inter-coorte (idade 20m → 4–7m, lote de laboratório e erro de ancoragem Martinez 2010).

---

## 2. Lista Priorizada de Problemas e Melhorias (Backlog Científico)

### Prioridade P0 — Críticas para Validade Causal e Transferência Inter-Coorte (Fatia v2)
1. **Desacoplar efeito etário do efeito de laboratório (Dataset Walter/McKellar 2024 — `PMC11645289`):**
   - *Problema:* Treinar em 20m (McKellar) e testar em 4–7m (De Micheli) confunde erro estrutural da ODE com senescência etária e causa subcobertura (`50%` vs `90%`).
   - *Ação:* Integrar as 273.923 células (5m / 20m / 26m) com covariável explícita de idade e testar transferência pareada na mesma faixa etária (5m → De Micheli 4–7m).
2. **Quebrar degenerescência dos 4 parâmetros bidirecionais com dados intervencionais (Latroche 2017 `GSE103684` + perturbações FAP):**
   - *Problema:* `cMFAP`, `wFAPmyo`, `wECmyo`, `cECangMyo` têm `CV > 0.70` sob dados observacionais puros.
   - *Ação:* Incorporar razões de resposta sob bloqueio de `Apln`/`Osm`/`Postn` (Latroche 2017) e depleção de macrófagos/FAPs como restrições de verossimilhança conjunta (calibração bayesiana hierárquica / MCMC).
3. **Estender horizonte temporal além do Dia 7 com observáveis funcionais (L9: CSA, Fibrose, Força):**
   - *Problema:* Sem dados observados em D14–D28, qualquer projeção de CSA ou fibrose histológica é especulativa e está bloqueada na v1.0.
   - *Ação:* Integrar série pareada D0–D28 (sc/snRNA-seq + histologia CSA/colágeno) antes de destravar o módulo L9.

### Prioridade P1 — Expansão Multiescalar (Camadas L1, L3, L5, L6, L8 — Fatia v3)
4. **Substituir o binário M1/M2 por estados contínuos mieloides + ATAC-seq (Patsalos et al. 2024, `JCI 173858`, `GSE262945`):**
   - *Problema:* Macrófagos reparativos reais (`GFEMs` GPNMB⁺ expressando IGF1/GDF3/GDF15) operam em espectro espacial e cromatínico, não apenas em dois compartimentos rígidos.
5. **Substituir a âncora única de Martinez (2010) por modelo de observação composicional-Dirichlet (scRNA + citometria):**
   - *Problema:* `target_mean` depende de 4 pontos de citometria com interpolação linear em D2/D5.
   - *Ação:* Ajustar verossimilhança diretamente sobre contagens multinomial-Dirichlet observadas + priors de citometria com erro explícito (propagando incerteza de escala para a cobertura 90%).
6. **Acoplar módulo mecano-estromal explícito (L1 rigidez kPa ↔ L3 Piezo1/YAP-TAZ ↔ L2 colágeno) quando houver séries pareadas de AFM/reometria.**

### Prioridade P2 — Engenharia, Performance e Reprodutibilidade
7. **Paralelizar bootstraps via `ProcessPoolExecutor`:** reduzir `mesa-viva run` de ~130s para ~35s em máquinas multi-core mantendo determinismo por semente pré-alocada.
8. **Publicar empacotamento containerizado (`Dockerfile`) e suporte a importação de `.h5ad` (AnnData/Scanpy) direto na CLI.**

---

## 3. Relatório Comparativo: Estado Anterior (v0.4) vs. Estado Atual (`Mesa Viva v1.0`)

| Critério Científico / Técnico | Estado Anterior (Blueprint v0.4) | Estado Atual (`Mesa Viva v1.0` no GitHub) |
|---|---|---|
| **Código-fonte executável** | Inexistente (0 linhas de código; repositório inexistente) | Pacote Python instalável (`mesa-viva`), CLI auditável, 24 testes Python automatizados e 1 contrato JavaScript e CI no GitHub Actions |
| **Origem dos dados** | 100% parâmetros sintéticos; nenhuma tabela experimental ingerida | **154.616 células agregadas, 35 réplicas biológicas** (McKellar 2021 + De Micheli 2020); hash verifica integridade, não autenticidade |
| **Auditoria forense da literatura** | Nenhuma verificação de integridade dos scripts publicados | **2 bugs reais descobertos e corrigidos** em `S1_Code.py` (`Mo/M` 59 cél. + colisão `D0_FACS_01/02`) + eliminação do viés de subconjunto |
| **Escopo biológico modelado** | Apenas 7 estados imune+MuSC citados (descartando ~37% dos perfis agregados (57.154/154.616)) | **12 estados (10 observáveis)** incluindo `FAP_stem`, `FAP_remod` e `EC` + ontologia formal das 9 escalas |
| **Homeostase em músculo saudável (`Md=0`)** | Não verificada (ODE publicada perde `42,87 cél/mm³` em 28d) | **Equilíbrio exato verificado em CI (`drift = 0,0` em 28 dias)** |
| **Prevenção de vazamento & Baselines** | Sem divisão treino/teste e sem baselines | Separação estrita McKellar → De Micheli (`ALL` e `NON-FACS`), 2 regimes D0, 3 baselines + ablação computacional |
| **Separação de escala (Martinez 2010)** | Não tratada | Avaliação dual obrigatória: `NMAE`/`Log-RMSE` (derivado) + `Simplex L1`/`JS` (100% livre de escala) |
| **Incerteza & Identificabilidade** | Nenhuma | Bootstrap por réplica biológica (bandas 50%/90%), cobertura empírica auditada, CV de identificabilidade dos 27 parâmetros e LHS-PRCC (180 amostras) |
| **Honestidade sobre limites (D8–D28, CSA, fibrose)** | Simulava 28 dias, CSA, fibrose e intervenções sintéticas sem aviso | **Bloqueio explícito de D8–D28/CSA/fibrose**, 5 badges epistemológicos em todos os CSVs/UI e banner permanente na Aba 4 (*Modo Hipótese In Silico*) |
| **Visualização científica** | Mockup roxo estático ("Fibra & Fluxo") rejeitado pelo autor | Bancada editorial científica offline (`web/index.html`, 4 abas, Canvas 2D esquemático rotulado, SVGs interativos, simulador RK4 local, exportação CSV/JSON) |
