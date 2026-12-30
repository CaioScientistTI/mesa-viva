# 03 — Mapa de Datasets Públicos Verificados (Fase B)

> **Critério de inclusão:** Cada referência abaixo foi verificada individualmente quanto à existência, DOI/PMCID/acesso GEO-Dryad, espécie, protocolo de lesão, resolução temporal, limitações e compatibilidade cruzada antes de constar no registro [`src/mesa_viva/data/registry.py`](../src/mesa_viva/data/registry.py).

---

## 1. Datasets Integrados na Fatia v1.0 (Empíricos Ativos)

### 1.1 Al-Ghazawi et al. (2025) — Tabelas Harmonizadas CC-BY 4.0
- **Citação:** Al-Ghazawi R, Lezzeik H, Shao X, Perkins TJ (2025). *Differential equation modeling of cell population dynamics in skeletal muscle regeneration from single-cell transcriptomic data*. **PLOS Computational Biology** 21(10): e1013575.
- **Identificadores:** `DOI: 10.1371/journal.pcbi.1013575` | `PMCID: PMC12533972` | Licença: **CC-BY 4.0**.
- **Arquivo local auditado:** [`data/raw/S1_Data_AlGhazawi2025.xlsx`](../data/raw/S1_Data_AlGhazawi2025.xlsx) (`SHA-256: e97033572083b2a81005e871c3d7851c6c19286d16cbb95951406cc5dd6b8d62`).
- **Conteúdo:** Reprocessamento harmonizado (Seurat v5, 19 tipos celulares anotados) de dois estudos longitudinais independentes de lesão por notexina em *Tibialis anterior* de *Mus musculus* C57BL/6 (total: **154.616 células pós-QC** em **35 réplicas biológicas**, unidade inferencial; células não são observações independentes).
- **Correções forenses aplicadas pela Mesa Viva:** (1) recuperação das 59 células `'Mo/M Monocytes'` em De Micheli perdidas na linha 50 de `S1_Code.py`; (2) correção da colisão `D0_FACS_01`/`D0_FACS_02` na linha 106 de `S1_Code.py`; (3) normalização pelo total da biblioteca sequenciada por réplica (`total_library`).

### 1.2 McKellar et al. (2021) — Coorte de Treino na v1.0
- **Citação:** McKellar DW et al. (2021). *Large-scale integration of single-cell transcriptomic data captures transitional progenitor states in mouse skeletal muscle regeneration*. **Communications Biology** 4: 1280.
- **Identificadores:** `DOI: 10.1038/s42003-021-02810-x` | `PMCID: PMC8589952` | Dryad: `10.5061/dryad.t4b8gtj34` | Licença: **CC-BY 4.0**.
- **Subset integrado na v1.0:** 21 réplicas biológicas (`Old_D0_A`..`Old_D7_C`), **89.382 células pós-QC**, camundongos C57BL/6J **fêmeas idosas (20 meses)**, lesão por notexina no TA, 6 pontos temporais: **D0, D1, D2, D3.5, D5, D7**.
- **Modalidades adicionais do estudo original:** Compêndio integrado de 365.011 células/núcleos (0–21 dpi, 111 amostras) + transcriptômica espacial 10x Visium (D2, D5, D7) + análise CellChat demonstrando que FAPs possuem a maior força de comunicação L-R com MuSCs (58% secretada, ex. `Mdk → Ncl/Lrp1/Sdc4`; 36% ECM-receptor).
- **Limitações principais:** Subset longitudinal novo é exclusivamente de fêmeas idosas (20m) e encerra em D7; mistura de scRNA-seq vs. snRNA-seq no compêndio total introduz vieses na detecção de mionúcleos e lncRNAs nucleares (ex. `Meg3`).

### 1.3 De Micheli et al. (2020) — Coorte de Validação Externa Retrospectiva na v1.0
- **Citação:** De Micheli AJ et al. (2020). *Single-cell analysis of the muscle stem cell hierarchy identifies heterotypic communication signals involved in skeletal muscle regeneration*. **Cell Reports** 30(10): 3583–3595.e5.
- **Identificadores:** `DOI: 10.1016/j.celrep.2020.02.067` | `PMCID: PMC7091476`.
- **Subset integrado na v1.0:** 14 réplicas biológicas (`D0_A`..`D7_FACS`), **65.234 células pós-QC**, camundongos C57BL/6 **adultos (4–7 meses)**, lesão por notexina no TA, 4 pontos temporais: **D0, D2, D5, D7**.
- **Estratificação obrigatória de viés técnico:** 9 réplicas de músculo total (*whole-muscle*, `NON-FACS`) vs. 5 réplicas submetidas a *sorting* de viabilidade por Calcein FACS (`FACS`), método que De Micheli et al. (2020, Fig. S2) demonstraram depletar MuSCs e macrófagos M2.
- **Modalidades adicionais do estudo original:** Citometria de massa CyTOF no Dia 5 (35 anticorpos, 19.028 células) validando heterogeneidade proteica de Syndecans (`Sdc1–4`) prevista por scRNA-seq, além de 158 pares ligante-receptor pós-lesão (incluindo quimiocinas `Ccl7/Cxcl1/Cxcl5` expressas por FAPs no D2).
- **Limitações principais:** Não amostrou D1 nem D3.5 (picos de neutrófilos e ASCs); termina em D7; sem CSA/fibrose histológica pareada.

---

## 2. Datasets Públicos Verificados para Evolução Multiescalar (Fatias v2–v3)

| Dataset | Referência & Acesso Verificado | Escala(s) Alvo | Resolução Temporal & Protocolo | Por que NÃO entrou na v1.0 e como entra na v2/v3 |
|---|---|---|---|---|
| **Walter, McKellar et al. (2024)** | *Nature Aging* (`PMC11645289` / `10.1101/2023.05.25.542370`) | L7 + Efeito Etário | 273.923 cél. (65 amostras), jovens (5m), idosos (20m), geriátricos (26m), 6 timepoints | **Prioridade #1 da v2:** permite separar formalmente o efeito de idade que hoje confunde o transporte McKellar (20m) → De Micheli (4–7m). Exige harmonização de rótulos Seurat/scVI. |
| **Latroche & Chazaud (2017)** | *Cell Reports* 21(13):3932 (`DOI: 10.1016/j.celrep.2017.11.104`, `GEO: GSE103684`, `PMC5785732`) | L4 + L7 + **L9 (CSA/capilares)** | D0, D2, D4, D8 (CTX) + perturbação in vivo `Apln`/`Osm`/`Postn` + CSA | Fornece evidência experimental externa para mecanismos candidatos do eixo `EC ↔ MuSC`, sem validar os acoplamentos específicos da ODE v1.0; dados de expressão são bulk *sorted* (não frações teciduais diretas). |
| **Patsalos et al. (2024)** | *JCI* 134:173858 (`PMC11473166`, ATAC-seq `GEO: GSE129393`, `GSE262945`) | **L5 (ATAC-seq)** + L4 Espacial + L7 Mieloide | D1, D2, D4 (CTX e D2.mdx), Visium ST D4 + cromatina | Permite substituir o binário M1/M2 por estados contínuos (`GFEMs` GPNMB⁺) e acoplar acessibilidade de cromatina (L5); requer controle de protocolo CTX vs. NTX. |
| **Proteômica LMOD1–SIRT1 (2026)** | *Open Access PMC* (`PMC13436964`, ago 2026) | **L8 (Proteômica)** ↔ L5 | >6.000 proteínas (LC-MS/MS, 5 dias mioblastos) + validação CTX in vivo | Demonstra acoplamento proteoma → desacetilase epigenética (`LMOD1–SIRT1`). Série temporal primária é in vitro, exigindo modelo ponte in vitro → in vivo. |
| **Lv et al. (2022)** | *Nucleic Acids Res* 50(18):10733 (`lncMREF`) | **L6 (ncRNA)** → L5 | Diferenciação miogênica e lesão muscular murina | Evidência mecanística de `lncMREF` recrutando `Smarca5/p300`; falta série temporal multiômica pareada em tecido inteiro. |

---

## 3. Matriz de Compatibilidade e Barreiras de Harmonização

1. **Protocolo de lesão (Notexina vs. Cardiotoxina vs. BaCl₂):** McKellar (subset) e De Micheli compartilham exatamente o mesmo modelo (**Notexina em TA de C57BL/6**), minimizando viés de agente lesivo na v1.0. Integrar estudos de CTX (`GSE103684`, `JCI 173858`) na v2 exigirá covariável explícita de protocolo.
2. **Assimetria de escala (`observed` proporção vs. `derived` células/mm³):** A ancoragem externa de Martinez et al. (2010) contém apenas 4 medições diretas de fluxo (`D0, D1, D3.5, D7`) e interpolação linear em `D2` e `D5`. Por isso, a Mesa Viva **nunca** reporta desempenho apenas em `células/mm³` — reporta simultaneamente métricas livres de escala no simplex (`L1` e divergência de Jensen-Shannon).
3. **Lacunas empíricas sem dataset público pareado suficiente (bloqueadas para previsão na v1.0):**
   - Dinâmica longitudinal D8–D28 pareada a CSA, fibrose histológica e força específica;
   - Reometria/AFM longitudinal pareada à scRNA-seq (L1);
   - Quantificação pareada de miRNAs/lncRNAs + ATAC-seq + proteômica/secretoma nos mesmos animais (L3/L5/L6/L8).
