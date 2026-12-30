# 04 — Plano de Validação Experimental e Computacional (Fase C / Fase E)

> **Princípio orientador:** *Abandonar qualquer falsa impressão de previsibilidade.* Um modelo mecanístico só merece credibilidade quando supera (ou expõe claramente onde falha frente a) baselines simples em dados de um estudo independente nunca vistos durante a calibração, com avaliação explícita da cobertura e separação de ajuste e teste; calibração da incerteza é objetivo a demonstrar.

---

## 1. Taxonomia Epistemológica Obrigatória (5 Camadas)

Todo artefato gerado pela Mesa Viva (CSVs star-schema, JSON do workbench, manifesto SHA-256 e interface interativa) rotula explicitamente cada número em uma de cinco categorias mutuamente exclusivas:

| Estatuto | O que representa na Mesa Viva v1.0 | Exemplo concreto |
|---|---|---|
| `observed` | Contagens celulares brutas e proporções no simplex diretamente das tabelas scRNA-seq pós-QC | 89.382 cél. McKellar (2021); 65.234 cél. De Micheli (2020); recuperação de 59 cél. `Mo/M Monocytes` |
| `derived` | Grandezas convertidas por ancoragem externa ou transformação matemática com premissas explícitas | Abundâncias em `células/mm³` ancoradas à citometria de fluxo de Martinez et al. (2010) em `M + M1 + M2` |
| `inferred` | Parâmetros cinéticos calibrados, dispersão bootstrap (CV de identificabilidade) e coeficientes PRCC | 27 taxas cinéticas e pesos de acoplamento ajustados estritamente em McKellar |
| `predicted` | Trajetórias fora da amostra e bandas preditivas de 50%/90% avaliadas retrospectivamente em De Micheli | Erros NMAE, Log-RMSE, Simplex L1/JS e cobertura empírica de 90% em De Micheli `NON-FACS` e `ALL` |
| `hypothesis` | Regimes sem observação experimental integrada ou extrapolações mecanísticas *in silico* | Dias 8–28, CSA da fibra, fibrose histológica, rigidez L1, ATAC L5, ncRNA L6 e simulações da Aba 4 |

---

## 2. Protocolo Zero-Leakage (Separação Estrita Treino vs. Avaliação Externa Retrospectiva)

1. **Coorte de Treino Única (`McKellar et al., 2021`, 21 réplicas, D0/D1/D2/D3.5/D5/D7):**
   - Toda estimação de parâmetros (`least_squares(..., method="trf", loss="soft_l1")`), regularização L2 nos pesos bidirecionais (`wFAPmyo`, `wECmyo`), escalas de normalização (`scales_7`, `scales_10`) e reamostragem bootstrap por réplica biológica ocorre **exclusivamente** sobre McKellar.
   - Os dados de De Micheli **nunca** são importados ou acessados por [`src/mesa_viva/validation/calibration.py`](../src/mesa_viva/validation/calibration.py).
2. **Coorte de Validação Externa Retrospectiva (`De Micheli et al., 2020`, 14 réplicas, D0/D2/D5/D7):**
   - Avaliada sob **duas estratificações obrigatórias** para isolar o viés técnico de *sorting* Calcein FACS provado por De Micheli et al. (2020, Fig. S2):
     - **`blind_demicheli_non_facs` (`n=9`):** músculo total sem sorting (subconjunto sem sorting; persistem diferenças entre estudos).
     - **`blind_demicheli_all` (`n=14`):** inclui as 5 réplicas FACS (estresse de robustez sob viés técnico).
   - Avaliada sob **dois regimes de condição inicial**:
     - **`zero_target_transport`:** utiliza **zero** dados do estudo-alvo (parte de `D0` de McKellar e prevê `D2, D5, D7` de De Micheli).
     - **`d0_baseline_conditioned`:** condiciona apenas o estado basal não lesionado `D0` de De Micheli e avalia retrospectivamente a resposta pós-lesão (`D2, D5, D7`), testando se conhecer a linha de base de um tecido de outra idade (4–7m vs. 20m) melhora a transferência mecanística.

---

## 3. Suite de Comparação contra Baselines e Ablação Computacional

Seguindo as recomendações metodológicas de benchmarking em biologia de sistemas (Ahlmann-Eltze et al., *Nature Methods* 2025), nenhum modelo mecanístico é avaliado no vácuo. Comparamos 7 modelos no mesmo conjunto de dados e na mesma normalização invariante (`denominator="total_library"`):

1. **`null_d0_constant`:** prevê equilíbrio basal D0 constante em todos os dias pós-lesão (define o denominador do *Skill Score*: `1 - NMAE_modelo / NMAE_null`).
2. **`log_quadratic_trend`:** regressão quadrática regularizada em `log1p(y)` sobre o tempo, ajustada apenas em McKellar.
3. **`empirical_train_interp`:** interpolação linear direta das médias de McKellar para os dias do teste (baseline estatístico forte de transporte direto de curva sem equações mecanísticas).
4. **`ode_unidirectional_published`:** ODE de 9 estados com os 17 parâmetros publicados na Tabela 1 de Al-Ghazawi et al. (2025).
5. **`ode_unidirectional_refit`:** mesma estrutura de 9 estados reajustada sob o mesmo otimizador e função-alvo na biblioteca invariante (comparação justa em `shared_7_immune_myogenic`).
6. **`ode_multiscale_ablation_unidir`:** ODE de 12 estados da Mesa Viva com `FAP_stem`, `FAP_remod` e `EC` ativos, porém com as **4 arestas bidirecionais zeradas** (`cMFAP = wFAPmyo = wECmyo = cECangMyo = 0`).
7. **`ode_multiscale_bidirectional`:** ODE de 12 estados completa com retroalimentações bidirecionais `FAP → M`, `FAP → ASC`, `EC → Mc` e `ASC/Mc → EC`.

---

## 4. Métricas Duais (Absolutas Derivadas + Livres de Escala no Simplex) e Calibração de Incerteza

| Dimensão | Métricas | Por que é obrigatória |
|---|---|---|
| **Escala derivada (`células/mm³`)** | `Mean NMAE`, `Log-RMSE`, `Skill vs Null D0` | `NMAE` mede erro proporcional às escalas de treino; `Log-RMSE` impede que populações raras e biologicamente decisivas (`QSC`, `ASC`, `Mc`) sejam ofuscadas por macrófagos abundantes. |
| **Escala observada pura (Simplex)** | `Compositional L1`, `Jensen-Shannon Divergence (base 2)` | **100% invariantes à ancoragem de Martinez et al. (2010).** Mesmo que a calibração absoluta de fluxo difira entre camundongos de 4–7m e 20m, `L1` e `JS` auditam a estrutura relativa real medida pela scRNA-seq. |
| **Ordenação relativa** | `Spearman ρ` global e temporal por estado | Verifica se a hierarquia de abundância e a direção temporal das populações se preservam fora da amostra. |
| **Calibração de incerteza** | `Cobertura empírica 90% [p05, p95]` e largura relativa | Mede se os intervalos preditivos gerados por bootstrap de réplicas biológicas de fato cobrem ~90% das observações externas — expondo explicitamente subcobertura causada por deslocamento de domínio (ex.: idade 20m → 4–7m). |
| **Identificabilidade & Alavancagem** | `Bootstrap CV` por parâmetro + `LHS-PRCC (±30%)` | Flagga abertamente parâmetros que são simultaneamente muito influentes no desfecho (`|PRCC|` alto) e fracamente identificáveis (`CV ≥ 0.65`) — indicando exatamente quais taxas precisam de medição direta em bancada. |

---

## 5. Invariantes Matemáticos e Físicos Automatizados em CI

O suite `pytest` em [`tests/`](../tests/) bloqueia qualquer regressão se falhar qualquer um dos contratos abaixo:
- **Integridade de dados brutos:** SHA-256 exato de `S1_Data_AlGhazawi2025.xlsx`; recuperação auditada das 59 células `'Mo/M Monocytes'`; preservação sem colisão de `D0_FACS_01`/`D0_FACS_02`; reprodução bit-a-bit da Planilha E de Al-Ghazawi (2025) sob `denominator="subset"`; invariância exata (`rtol=1e-12`) entre tabelas de 7 e 10 estados sob `denominator="total_library"`.
- **Invariante homeostático (`Md = 0`):** `||dy/dt|| = 0` no ponto fixo saudável e desvio máximo em 28 dias `< 1e-10 células/mm³` (contrastado com a violação documentada da ODE de Al-Ghazawi).
- **Estabilidade e convergência numérica:** não-negatividade estrita, rejeição explícita de explosões numéricas (`> 1e7`) ou `NaN`, determinismo bit-a-bit e convergência `Radau` (`rtol=1e-6` vs `1e-9` com diferença relativa `< 1e-3`).
- **Contrato de exportação:** todo artefato listado em `run_manifest.json` existe, bate com seu SHA-256 e carrega estatuto epistemológico válido em todas as linhas.

---

## 6. Protocolo de Validação Experimental Prospectiva (Para Fases v2–v3)

Para testar causalmente a hipótese central além de correlações observacionais em D0–D7, o desenho experimental mínimo discriminante é:

1. **Validação Computacional Externa Multi-Idade (Fatia v2):** Integrar Walter, McKellar et al. (2024, `PMC11645289`, 273.923 cél. em 5m / 20m / 26m) e testar transferência cruzada estratificada por faixa etária (treino 5m → teste De Micheli 4–7m; treino 20m → teste Walter 20m), desacoplando finalmente erro de modelo vs. erro de idade.
2. **Experimento Bancada Discriminante #1 (Acoplamento `FAP_remod ↔ MuSC/Monócito`):** Perturbação direcionada do eixo Midkine (`Mdk`) ou quimiocinas `Ccl7/Cxcl5` em lesão por notexina com leitura pareada de scRNA-seq + citometria absoluta em D2, D3.5 e D5 — comparando diretamente a resposta observada contra a predição da ODE bidirecional vs. ablação unidirecional.
3. **Experimento Bancada Discriminante #2 (Ponte L1/L2/L7 → L9 em D14–D28):** Coorte longitudinal de C57BL/6 (machos e fêmeas, 5m e 20m) com medições pareadas de sc/snRNA-seq, AFM/rigidez da matriz, translocação nuclear YAP/TAZ, histologia CSA/colágeno e força específica em D0, D3.5, D7, D14 e D28 — única condição cientificamente válida para liberar previsões de CSA e fibrose na Mesa Viva.
