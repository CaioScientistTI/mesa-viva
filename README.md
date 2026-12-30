# Mesa Viva v1.0 — Protótipo Multiescalar Auditável de Regeneração Muscular

[![Mesa Viva Scientific CI](https://github.com/CaioScientistTI/mesa-viva/actions/workflows/ci.yml/badge.svg)](https://github.com/CaioScientistTI/mesa-viva/actions/workflows/ci.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12%2B-265985)
![License: MIT](https://img.shields.io/badge/license-MIT-1b6b52)
![Data: 35 biological replicates](https://img.shields.io/badge/N-35%20biological%20replicates-9c5b11)

> **Pergunta científica central:** *Quanto da regeneração muscular esquelética conseguimos compreender e prever quando deixamos de observar apenas proteínas ou compartimentos isolados e passamos a modelar redes bidirecionais de comunicação entre sistema imune, células satélites (MuSCs), progenitores estromais de matriz extracelular (FAPs) e microvasculatura endotelial (EC) — submetendo cada hipótese a validação externa retrospectiva e auditoria epistemológica rigorosa?*

A **Mesa Viva** é um protótipo computacional auditável de biologia de sistemas e bioinformática para investigação quantitativa da regeneração muscular esquelética após lesão aguda (*Tibialis anterior* murino, notexina). Diferente de simuladores sintéticos ou dashboards decorativos, o pipeline registra origem e integridade dos artefatos via `SHA-256` (consistência, não prova de autenticidade), separa **5 níveis epistemológicos** (`observed`, `derived`, `inferred`, `predicted`, `hypothesis`) e compara modelos retrospectivamente em coorte externa.

**Síntese defensável:** Protótipo auditável que melhora a descrição D0–D7 ao incluir FAPs/endotélio, mas ainda não identifica feedback bidirecional nem sustenta previsão funcional D8–D28. A ontologia de nove escalas não corresponde à integração experimental validada de todas elas.

---

> Identificadores históricos como `blind_demicheli_*` são nomes legados de compatibilidade; a avaliação é externa retrospectiva, sem pré-registro/lockbox documentado.

## Principais Achados Científicos e Forenses da v1.0

### 1. Auditoria Forense dos Dados Primários Publicados (Al-Ghazawi et al., *PLOS Comput Biol* 2025)
Ao auditar integralmente `S1_Data.xlsx` (`SHA-256: e9703357...`) e `S1_Code.py` (CC-BY 4.0) cobrindo **154.616 células pós-QC** de dois estudos longitudinais independentes (**McKellar et al., *Commun Biol* 2021** — 89.382 células, 21 réplicas; **De Micheli et al., *Cell Rep* 2020** — 65.234 células, 14 réplicas), o pipeline identificou e corrigiu os problemas abaixo. **N = 35 réplicas biológicas** (21 treino + 14 avaliação externa; NON-FACS é um subconjunto de 9 das 14). As 154.616 células são a origem agregada dos dados, não observações independentes; as métricas usam resumos por dia experimental.

- **Bug silencioso #1 (`S1_Code.py`, linha 50):** O script publicado mapeou apenas `'M0/M Monocytes'` (dígito `0`), descartando silenciosamente **59 células `'Mo/M Monocytes'`** (letra `o`) presentes em De Micheli (Planilha B). A Mesa Viva recupera e contabiliza essas 59 células automaticamente.
- **Bug silencioso #2 (`S1_Code.py`, linha 106):** O split por `_` truncou `D0_FACS_01` (106 cél.) e `D0_FACS_02` (116 cél.) na mesma chave `('D0', 'FACS')`, dividindo cada réplica pela soma combinada (`222`), o que fez o simplex do Dia 0 em De Micheli na Planilha F publicada somar **`0.750` em vez de `1.000`**. A Mesa Viva corrige o parser e impõe soma exata `1.000` em CI.
- **Viés de subconjunto vs. biblioteca total:** Renormalizar sobre apenas 7 estados infla artificialmente `QSC` no Dia 7 non-FACS de `1.894,6` para `4.067,2 cél/mm³`. A normalização pela biblioteca sequenciada total (`denominator="total_library"`) garante **invariância matemática exata (`rtol=1e-12`)** entre benchmarks de 7 e 10 estados.
- **Reincorporação de ~37% dos perfis celulares agregados do nicho (57.154/154.616):** `FAPs (Stem)`, `FAPs (Pro-remodeling)` e `Endothelial (EC)` já estavam nas planilhas brutas e haviam sido descartadas; ambos os estudos reproduzem independentemente queda de ~95% em `FAP_stem` (D1–D2), expansão 6–10× de `FAP_remod` e recuperação angiogênica de `EC`.
- **Violação de homeostase saudável (`Md = 0`) corrigida:** Em 28 dias sem lesão, a ODE publicada de 9 estados perde **`42,87 células/mm³`** de populações residentes (`N, M, M2` decaem a zero); a **ODE Multiescalar de 12 estados da Mesa Viva** preserva equilíbrio exato (**`drift = 0,0`**, invariante imposto estruturalmente, não descoberta empírica).

---

### 2. Validação Externa Retrospectiva (separação de ajuste e avaliação)
*Treino exclusivo em McKellar (2021, 20m fêmeas, D0–D7). Avaliação externa retrospectiva em De Micheli (2020, 4–7m, estratificado em `NON-FACS n=9` e `ALL n=14` para controlar o viés de Calcein FACS da Fig. S2). Os valores apresentados foram exportados pelo pipeline com seed `20261230`.*

Não há evidência de pré-registro ou lockbox; portanto não se alega cegamento. No transporte puro não se usa D0 alvo; na versão condicionada, D0 de De Micheli informa exclusivamente a condição inicial, não o ajuste dos parâmetros.

#### A. Espaço Completo de 10 Populações (`N, M, M1, M2, QSC, ASC, Mc, FAP_stem, FAP_remod, EC`)

| Coorte externa & regime | Modelo / Baseline | Mean NMAE ↓ | Log-RMSE ↓ | Simplex L1 ↓ *(livre escala)* | Simplex JS ↓ *(livre escala)* | Spearman ρ ↑ | Cobertura 90% | Skill vs Null ↑ |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **De Micheli Non-FACS (`n=9`)** · *Transporte Puro* | Null D0 (Constante) | 0.6047 | 3.5535 | 1.2244 | 0.4220 | 0.1566 | — | 0.0% |
| | Tendência Log-Quadrática | 0.4382 | 1.2602 | 0.8130 | 0.1700 | 0.7752 | — | +27.5% |
| | Interpolação Empírica McKellar | 0.3938 | 0.9039 | 0.4543 | 0.0677 | 0.8522 | — | +34.9% |
| | Mesa Viva 12-est. (Ablação Unidir.) | 0.3375 | 0.8947 | 0.3880 | **0.0522** | **0.8969** | 36.7% | +44.2% |
| | **Mesa Viva 12-est. (Bidirecional)** | **0.3359** | **0.8918** | **0.3849** | 0.0525 | 0.8902 | **50.0%** | **+44.5%** |
| **De Micheli ALL (`n=14`)** · *Condicionado em D0* | Interpolação Empírica McKellar | 0.2709 | 0.8802 | 0.4084 | 0.0569 | 0.8923 | — | +37.6% |
| | Mesa Viva 12-est. (Ablação Unidir.) | 0.2067 | **0.7794** | 0.3180 | 0.0342 | **0.9377** | 36.7% | +52.4% |
| | **Mesa Viva 12-est. (Bidirecional)** | **0.2018** | 0.7875 | **0.3119** | **0.0334** | 0.9253 | 36.7% | **+53.5%** |

#### B. Novo Compartimento Estromal & Vascular (`FAP_stem`, `FAP_remod`, `EC` — Ausente em Al-Ghazawi 2025)
- **De Micheli ALL (`D0-condicionado`):** Mesa Viva Bidirecional alcança **NMAE = `0.2908`** (vs. `0.3768` Interpolação Empírica), **Log-RMSE = `0.4903`**, **Simplex L1 = `0.2188`** (vs. `0.4804`), **JS = `0.0176`** e **Spearman ρ = `0.9500`**.
- **De Micheli Non-FACS (`Transporte Puro`):** Mesa Viva Bidirecional alcança **NMAE = `0.5490`** (vs. `0.5916` Interpolação), **Log-RMSE = `0.7275`**, **Simplex L1 = `0.2289`** (vs. `0.3660`), **JS = `0.0207`** e **Spearman ρ = `0.8500`**.

#### C. Espaço Compartilhado de 7 Populações (`blind_demicheli_non_facs`, *Transporte Puro*)
- **Al-Ghazawi 9-est. (Publicado Tabela 1):** NMAE `0.2992` | Log-RMSE `1.6426` | JS `0.0663` | Spearman `0.7717`
- **Al-Ghazawi 9-est. (Refit biblioteca invariante):** NMAE `0.2492` | Log-RMSE `0.9856` | JS `0.0559` | Cobertura 90% `14.3%`
- **Mesa Viva 12-est. (Bidirecional):** NMAE **`0.2446`** | Log-RMSE **`0.9622`** | JS **`0.0530`** | Cobertura 90% **`52.4%`**

---

### 3. Honestidade Científica: O que os Dados Realmente Mostraram (Incluindo Limitações)
1. **Observação isolada (D0–D7) não separa univocamente feedback unidirecional vs. bidirecional:** Embora a inclusão de `FAP_stem`, `FAP_remod` e `EC` com equilíbrio homeostático apresente ganhos em métricas específicas frente aos baselines e ao modelo de 9 estados, o bootstrap revelou que os **4 parâmetros de retroalimentação bidirecional** (`cMFAP`, `wFAPmyo`, `wECmyo`, `cECangMyo`) possuem `CV = 0.71–1.76` (*fracamente identificáveis* em trajetórias não perturbadas, enquanto 14 taxas centrais são fortemente identificáveis com `CV = 0.09–0.30`). Dados intervencionais (ex.: bloqueio de `Mdk`, `Ccl7` ou `Apln/Osm/Postn`) são necessários para quebrar essa colinearidade.
2. **Alavancagem cruzada detectada por PRCC (hipótese falsificável):** Na análise global LHS-PRCC (±30%, 180 amostras), `cASCpro` apresenta a maior associação de sensibilidade com a recuperação vascular no modelo no Dia 7 (`EC_D7_vascular`, `PRCC = +0.84`, `p = 1.6e-42`) no modelo bidirecional — uma associação de sensibilidade no modelo, não medição empírica nem evidência de causalidade biológica.
3. **Subcobertura externa e possíveis diferenças de domínio:** A cobertura empírica de `36,7%–52,4%` (abaixo de `90%`) mostra subcobertura externa; a diferença etária e o protocolo FACS são possíveis explicações, não causas isoladas demonstradas. Integrar **Walter/McKellar (2024, `PMC11645289`, 5m/20m/26m)** é a prioridade P0 da Fatia v2.
4. **Fronteira explícita de conhecimento:** **Nenhum dado de D8–D28, área de secção transversal (CSA), fibrose histológica, força, ATAC-seq pareado ou proteômica longitudinal está integrado na v1.0.** A interface bloqueia extrapolações além do Dia 7 e rotula qualquer simulação *in silico* da Aba 4 como `HIPÓTESE NÃO VERIFICADA`.

---

## Arquitetura do Repositório

```text
mesa-viva/
├── data/
│   ├── raw/S1_Data_AlGhazawi2025.xlsx       # Dado primário imutável (CC-BY 4.0, SHA-256 verificado)
│   ├── DATA_PROVENANCE.json                 # Linhagem completa, licenças e vieses documentados
│   └── processed/                           # Star-Schema CSV (Power BI / auditoria) + run_manifest.json (SHA-256)
├── src/mesa_viva/
│   ├── data/
│   │   ├── ingestion.py                     # Ingestão auditada, correção Mo/M & FACS, denominador invariante
│   │   └── registry.py                      # Ontologia das 9 escalas biológicas, 7 datasets verificados e 14 arestas
│   ├── models/
│   │   ├── baselines.py                     # Null D0, Tendência Log-Quadrática, Interpolação Empírica
│   │   ├── ode_unidirectional.py            # Reprodução fiel da ODE 9-estados (Al-Ghazawi 2025)
│   │   └── ode_multiscale_niche.py          # ODE 12-estados Bidirecional (homeostase exata + modo ablação)
│   ├── validation/
│   │   ├── calibration.py                   # TRF multi-start log-bounded (LSODA) + bootstrap por réplica biológica
│   │   ├── metrics.py                       # NMAE, Log-RMSE, Simplex L1/JS (livre de escala), cobertura 90%, skill
│   │   ├── sensitivity.py                   # LHS-PRCC global (±30%)
│   │   └── pipeline.py                      # Orquestração zero-leakage e verificação de invariantes (Radau)
│   ├── export/bundle.py                     # Exportação Star-Schema + manifesto SHA-256 + JSON do workbench
│   └── cli.py                               # CLI `mesa-viva audit` e `mesa-viva run`
├── web/index.html                           # Bancada científica interativa offline (4 abas + simulador RK4)
├── scripts/embed_workbench_data.py          # Injeta bundle JSON em web/index.html para uso offline sem CORS
├── tests/                                   # 24 testes Python automatizados e 1 contrato JavaScript (forense, homeostase, convergência, contratos)
├── docs/                                    # Documentação científica completa (Entregáveis 1–9)
│   ├── 01_AUDITORIA_CIENTIFICA.md
│   ├── 02_ARQUITETURA_MULTIESCALAR.md
│   ├── 03_MAPA_DATASETS_PUBLICOS.md
│   ├── 04_PLANO_VALIDACAO.md
│   ├── 05_PROBLEMAS_E_ROADMAP.md
│   └── data_dictionary.csv
└── .github/workflows/ci.yml                 # CI automatizada (Ruff + mesa-viva audit + Pytest)
```

---

## Reprodutibilidade em 3 Comandos

```bash
# 1. Instalar em modo editável (Python >= 3.11)
pip install -e ".[dev]"

# 2. Verificar integridade SHA-256 do dado primário e auditoria forense
mesa-viva audit

# 3. Reproduzir calibração sem vazamento, validação externa retrospectiva, PRCC, Star-Schema e bancada offline
mesa-viva run --n-boot 24 --n-prcc 180 --seed 20261230
python scripts/embed_workbench_data.py

# 4. Executar suite completa de invariantes científicos e contratos
ruff check src tests scripts
pytest -v
```

Para abrir a bancada com cálculo saturável via Python, execute `mesa-viva serve` e acesse o endereço local exibido. O painel 3D é um esquema didático, não uma reconstrução espacial.

---

## Documentação Científica Detalhada

- [01 — Auditoria Científica e Forense (Fase A)](docs/01_AUDITORIA_CIENTIFICA.md)
- [02 — Arquitetura Científica Multiescalar (9 Escalas) e Arquitetura Computacional (Fase B)](docs/02_ARQUITETURA_MULTIESCALAR.md)
- [03 — Mapa de Datasets Públicos Verificados e Compatibilidade (Fase B)](docs/03_MAPA_DATASETS_PUBLICOS.md)
- [04 — Plano de Validação Experimental, Computacional e Invariantes (Fase C/E)](docs/04_PLANO_VALIDACAO.md)
- [05 — Problemas Priorizados, Roadmap (v2/v3) e Relatório Antes vs. Depois](docs/05_PROBLEMAS_E_ROADMAP.md)
- [Dicionário de Dados Star-Schema (`docs/data_dictionary.csv`)](docs/data_dictionary.csv)

---

## Autor & Licença

Desenvolvido por **Caio Andrade Adão Farias** (Ciências Biológicas — Unicamp | Engenharia de Software, Bioinformática & Biologia de Sistemas).  
Código sob licença **MIT** ([`LICENSE`](LICENSE)). Dados primários suplementares sob licença **CC-BY 4.0** com atribuição integral em [`data/DATA_PROVENANCE.json`](data/DATA_PROVENANCE.json).
