# 02 — Arquitetura Científica Multiescalar e Arquitetura Computacional (Fase B)

> **Pergunta científica central:** *Quanto da regeneração muscular conseguimos compreender e prever quando deixamos de observar apenas proteínas ou populações isoladas e passamos a investigar redes bidirecionais de informação, regulação e interação multiescalar?*

---

## 1. Avaliação Crítica da Hipótese Central (Por que não é uma cascata linear)

A hipótese proposta pelo autor — de que modelagens centradas exclusivamente em proteínas (ou exclusivamente em cascatas lineares imune → satélite) omitem redes regulatórias que antecedem, condicionam e coexistem com o estado proteico — encontra respaldo sólido na literatura recente de regeneração muscular, com uma **ressalva metodológica fundamental**: **as 9 escalas biológicas não formam uma pilha unidirecional (L1 → L9), mas sim um sistema acoplado com retroalimentações bidirecionais e gargalos experimentais assimétricos**.

### Mapa das 9 Escalas Biológicas e Estatuto Epistemológico Real na v1.0

| Escala | Camada Biológica | Entidades / Mecanismos Verificados | Hipóteses de acoplamento e evidências na literatura | Estatuto na v1.0 | O que falta para previsão completa |
|---|---|---|---|---|---|
| **L1** | Sinais físicos e mecânicos | Rigidez ECM (kPa), tensão de cisalhamento, integridade da lâmina basal, perfusão / O₂ | `L2 → L1` (FAPs alteram rigidez); `L1 → L3` (Piezo1/YAP-TAZ); `L7 → L1` (EC restaura O₂) | `hypothesis` | AFM/reometria + perfusão intravital pareadas à scRNA-seq (D0–D28) |
| **L2** | Matriz extracelular e nicho estromal | `FAP_stem`, `FAP_remod`, `Col1a1/3a1`, Fibronectina, Tenascina-C, `Postn` | `L4 ↔ L2` (M1 TNF-α depura FAPs; M2 TGF-β expande FAPs); `L2 ↔ L3` (36% L-R FAP-MuSC em McKellar 2021) | `observed` (proxies celulares D0–D7) | Cross-linking (LOX), arquitetura fibrilar e área fibrótica > D7 |
| **L3** | Mecanotransdução | `Piezo1` (Ca²⁺), Integrinas (`Itgb1/7`), `RhoA/ROCK`, `YAP/TAZ`, `Syndecans (Sdc1–4)` | `L1 + L4 → L3` (TNF-α/TGF-β + rigidez convergem em YAP/TAZ); `L3 → L2 → L1` (CTGF/PAI-1) | `hypothesis` | Dinâmica temporal de translocação nuclear YAP/TAZ e influxo Ca²⁺ in vivo |
| **L4** | Sinalização e comunicação intercelular | `Mdk→Ncl/Lrp1/Sdc4`, `Ccl7/Cxcl1/Cxcl5`, `Apln/Osm/Postn`, `TNF-α/IL-6/TGF-β/VEGF` | `L2 → L4 → L7` (FAP recruta monócitos); `L7 ↔ L4 ↔ L7` (EC ↔ MuSC via Apln/Osm/Postn) | `inferred` (acoplamentos ODE + L-R) | Secretoma intersticial quantitativo (ELISA/Olink) desacoplando mRNA de proteína bioativa |
| **L5** | Epigenética e cromatina | ATAC-seq, `H3K27ac`, `p300/CBP`, `Smarca5`, metilação CpG, enhancers `Pax7/MyoD` | `L6 → L5 → L7` (`lncMREF` recruta Smarca5/p300); `L8 → L5` (`LMOD1` regula localização de `SIRT1`) | `hypothesis` | Multioma pareado (scRNA + scATAC na mesma célula) longitudinal D0–D14 |
| **L6** | RNA não codificante e redes regulatórias | myomiRs (`miR-1/133/206`), `miR-29b`, `lncMREF`, `GPRC5D-AS1` | `L7 → L6 → L7` (MyoD → miR-206 ⊣ Pax7); `L6 → L2` (miR-29b ⊣ colágeno) | `hypothesis` | 10x Chromium 3' padrão não captura miRNAs maduros (~22 nt) e subamostra lncRNAs nucleares |
| **L7** | Transcriptômica e estados celulares | `N`, `M`, `M1`, `M2`, `QSC`, `ASC`, `Mc`, `FAP_stem`, `FAP_remod`, `EC` | **Âncora empírica da v1.0** (154.616 células agregadas em 35 réplicas biológicas, 2 estudos independentes; não N de células) | `observed` | Janela D10–D28 combinando snRNA-seq (mionúcleos) + scRNA-seq + Visium |
| **L8** | Abundância e atividade proteica | CyTOF (35 marcadores, D5 De Micheli), `LMOD1–SIRT1` (PMC13436964), fluxo Martinez 2010 | `L8 → L5` (`LMOD1–SIRT1`); validação proteica de `Sdc1–4` prevista por RNA | `derived` (âncora de fluxo) | Proteômica/fosfoproteômica espacial longitudinal in vivo (SMAD2/3, STAT3, AKT/mTOR) |
| **L9** | Fenótipos funcionais | CSA da fibra, % fibrose histológica, densidade capilar, torque, JNM | `L9 → L1 → L3` (contração/reinervação retroalimenta mecanotransdução) | `hypothesis` (bloqueado na v1) | Séries pareadas de CSA, colágeno e força em D7, D14, D21 e D28 |

---

## 2. Formulação Matemática da Fatia v1.0 (ODE Multiescalar Bidirecional de 12 Estados)

Para operacionalizar a hipótese central com **parcimônia testável** (sem adicionar dezenas de parâmetros não identificáveis para camadas ainda sem dados pareados), a Mesa Viva v1.0 modela explicitamente as populações observadas nas camadas **L2 + L7** acopladas por termos saturantes de **L4**, preservando um **modo de ablação** exato para isolamento causal da hipótese.

### Vetor de Estados (`12 estados`: 2 latentes + 10 observáveis)
- **Latentes não observados em scRNA-seq:** `Md` (mionúcleos danificados/necróticos), `Nd` (neutrófilos apoptóticos).
- **Imunes observados:** `N` (neutrófilos), `M` (monócitos), `M1` (macrófagos pró-inflamatórios), `M2` (macrófagos restauradores).
- **Miogênicos observados:** `QSC` (células satélites quiescentes), `ASC` (ativadas/proliferativas), `Mc` (miócitos em diferenciação).
- **Nicho estromal e vascular observados (ausentes em Al-Ghazawi 2025):** `FAP_stem` (FAPs quiescentes), `FAP_remod` (FAPs pró-remodelamento/ECM), `EC` (células endoteliais vasculares).

### Garantias Estruturais e Acoplamentos Bidirecionais
Sejam $e_N = \max(N - N_0, 0)$, $e_{M2} = \max(M_2 - M_{2,0}, 0)$ e $e_{\text{FAPr}} = \max(\text{FAP}_r - \text{FAP}_{r,0}, 0)$ os excessos acima da homeostase basal do Dia 0, $D = \max(M_d, 0) + \max(N_d, 0)$ o debris residual e:

$$\Phi_{\text{FAP}\to\text{ASC}} = 1 + w_{\text{FAPmyo}} \frac{e_{\text{FAPr}}}{K_{\text{niche}} + e_{\text{FAPr}}}, \qquad \Phi_{\text{EC}\to\text{Mc}} = 1 + w_{\text{ECmyo}} \frac{\text{EC}}{\text{EC}_0 + \text{EC}}$$

1. **Equilíbrio Homeostático Exato:** Quando $M_d = 0$ e $y = y_{\text{basal}}$, todo termo de fluxo anula-se exatamente ($\|dy/dt\|_\infty = 0$), corrigindo o decaimento não fisiológico presente na ODE de 9 estados de Al-Ghazawi (2025).
2. **Quatro Arestas Bidirecionais Auditáveis (zeradas na Ablação `bidirectional=False`):**
   - `cMFAP` (`FAP_remod → M`): recrutamento de monócitos via quimiocinas estromais (`Ccl7/Cxcl1/Cxcl5`, De Micheli 2020).
   - `wFAPmyo` (`FAP_remod → ASC`): amplificação saturante da proliferação miogênica via Midkine/IL-6/ECM (McKellar 2021).
   - `wECmyo` (`EC → Mc`): suporte vascular à diferenciação miogênica via Apelin/OSM/Periostina (Latroche 2017).
   - `cECangMyo` (`ASC + Mc → EC`): retroalimentação mio-angiogênica sustentando recuperação capilar (Latroche 2017).

---

## 3. Arquitetura Computacional do Sistema

```mermaid
flowchart LR
    RAW["data/raw/S1_Data_AlGhazawi2025.xlsx\n(SHA-256 imutável, CC-BY 4.0)"] --> ING["mesa_viva.data.ingestion\nAuditoria forense + correção Mo/M & FACS\nDenominador biblioteca total (invariante)"]
    ING --> TRAIN["Coorte de Treino\nMcKellar 2021 (21 réplicas, 89.382 cél.)"]
    ING --> TEST["Coorte de Validação Externa Retrospectiva\nDe Micheli 2020 (ALL n=14 | NON-FACS n=9)"]
    TRAIN --> CAL["mesa_viva.validation.calibration\nMulti-start log-bounded + Bootstrap réplicas\n(NUNCA acessa De Micheli)"]
    CAL --> MODELS["Modelos Competidores\n1. Null D0 / Log-Quad / Interp Empírica\n2. Al-Ghazawi 9-est (Pub. & Refit)\n3. Mesa Viva 12-est Ablação (unidir)\n4. Mesa Viva 12-est Bidirecional"]
    MODELS --> EVAL["mesa_viva.validation.pipeline\nAvaliação retrospectiva: NMAE, Log-RMSE, L1/JS\nCobertura 90% + Skill Score + PRCC"]
    TEST --> EVAL
    EVAL --> EXP["mesa_viva.export.bundle\nStar-Schema CSV + run_manifest.json (SHA-256)\n+ mesa_viva_workbench_data.json"]
    EXP --> WEB["web/index.html\nBancada Científica Interativa Offline\n(5 níveis epistemológicos + simulador RK4)"]
```

### Contratos de Engenharia de Software
- **Separação rígida de responsabilidades:** `data/` (ingestão auditada + ontologia), `models/` (baselines + ODEs puras sem I/O), `validation/` (calibração sem vazamento + métricas + LHS-PRCC), `export/` (star-schema Power BI/auditável + manifesto SHA-256), `web/` (bancada científica HTML/JS autossuficiente).
- **Reprodutibilidade determinística:** Semente fixa (`seed=20261230`), checksum SHA-256 do dado bruto e de todos os artefatos processados, integração rígida `Radau` com verificação automática de convergência (`rtol=1e-6` vs `1e-9`) e domínio não negativo.
- **Integração Contínua (CI):** GitHub Actions executa `ruff check`, `mesa-viva audit` e `pytest -v` (16 testes automatizados de invariantes biológicos, matemáticos, forenses e contratuais).
