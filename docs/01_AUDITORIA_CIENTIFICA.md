# 01 — Auditoria Científica e Forense do Projeto Mesa Viva (Fase A)

> **Escopo:** Diagnóstico integral do estado anterior do projeto (Blueprint v0.4 + pacote de prompts + inventário GitHub/workspace) e auditoria forense dos dados públicos primários (`S1_Data.xlsx` e `S1_Code.py`, Al-Ghazawi et al., *PLOS Comput Biol* 2025).
> **Regra de integridade:** Nenhum arquivo, dataset, resultado experimental ou referência foi inventado. Onde faltam arquivos ou evidências, a ausência é declarada explicitamente.

---

## 1. Inventário Real do Repositório e Artefatos Anteriores

A inspeção completa dos workspaces locais e dos 15 repositórios da conta GitHub `CaioScientistTI` na data da auditoria constatou:

| Componente | Estado encontrado na auditoria (Antes da v1.0) | Classificação |
|---|---|---|
| Código-fonte da Mesa Viva (local ou GitHub) | **Inexistente** (`CaioScientistTI/mesa-viva` não existia; repositórios presentes eram `Aplicativo-AbbaLog`, `aegis-local-ai`, `dashboard-logistica-fretes`, `CaioScientistTI`) | Sem implementação |
| `blueprint-laboratorio-virtual-v0.4.pdf` (23 págs.) | Documento conceitual e arquitetural declarando explicitamente que *"nenhum software foi construído ainda"* e que *"todos os parâmetros são 100% sintéticos"* | Conceitual / Sintético |
| `pacote-prompts-outras-ias.md` (+ PDFs) | Prompts de prototipagem visual com rejeição explícita do usuário ao estilo visual anterior ("Fibra & Fluxo", cards roxos genéricos de IA) | Diretriz de UX |
| `Tela_3_simulação_desktop.png` / `mobile.png` | Mockups estáticos de interface rejeitados para produção | Representação visual |
| Documentos citados no Blueprint (`especificacao-mvp-v0.2.md`, `interacao-phet.md`, `fundacao-do-projeto.md`, `Mesa_Viva_Blueprint_v0_3_1_ebook_0_ituu.pdf`) | **Ausentes** no ambiente local e no GitHub | Lacuna documental |

**Conclusão operacional:** Não havia código funcional anterior a preservar ou migrar; a Fatia v1.0 constrói o primeiro núcleo científico auditável do zero, incorporando integralmente as restrições metodológicas e visuais decididas pelo autor.

---

## 2. Classificação Epistemológica do Blueprint v0.4 (O que era real vs. sintético)

| Elemento do Blueprint v0.4 | Classificação real | Diagnóstico crítico |
|---|---|---|
| Modelo ODE de 9 estados citado (Al-Ghazawi et al., 2025) | **Modelo matemático real publicado**, mas não implementado nem verificado na v0.4 | Unidirecional (imune → MuSC); ignora FAPs/ECM e células endoteliais; viola homeostase saudável (`Md = 0`). |
| Parâmetros de idade, sexo, exercício, IL-6, TNF-α, miostatina, fibrose e CSA até 28 dias | **Simulação 100% sintética / Hipótese não demonstrada** | Sem calibração em dados primários, sem validação fora da amostra e sem intervalo de incerteza. |
| Visualização espacial de fibras musculares (Tela 3) | **Representação visual decorativa** | Risco de induzir falsa impressão de microscopia real quando deriva apenas de ODE espacialmente homogênea (0D). |
| Alegação de "capacidade preditiva" sobre recuperação muscular | **Não demonstrada** | Sem separação treino/teste, sem comparação contra baselines nulos/estatísticos e sem verificação de cobertura empírica. |

---

## 3. Premissas Biológicas Não Demonstradas Identificadas na v0.4

1. **Unidirecionalidade estrita (Imune → Miogênese):** Assume que células satélites, FAPs e endotélio são receptores passivos de sinais de neutrófilos/macrófagos, contradizendo evidências diretas de retroalimentação:
   - FAPs ativadas secretam quimiocinas (`Ccl7`, `Cxcl1`, `Cxcl5`) no D2 recrutando monócitos/neutrófilos (De Micheli et al., *Cell Rep* 2020).
   - FAPs exercem a maior força de sinalização ligante-receptor sobre MuSCs em McKellar et al. (*Commun Biol* 2021 — 58% secretada como *Midkine* `Mdk → Ncl/Lrp1/Sdc4` e 36% ECM-receptor).
   - Células endoteliais (EC) e progenitores miogênicos formam circuito bidirecional via Apelin, Oncostatin M e Periostina (Latroche & Chazaud, *Cell Rep* 2017).
2. **Violações de homeostase em músculo saudável (`Md = 0`):** Na formulação publicada de Al-Ghazawi et al. (2025), os termos `-cNout*N`, `-cMout*M` e `-cM2out*M2` não possuem taxa basal de manutenção. Em consequência, na ausência total de lesão (`Md = 0`), neutrófilos, monócitos e macrófagos M2 residentes decaem exponencialmente para zero — violando o equilíbrio fisiológico do tecido intacto.
3. **Salto não justificado de proporções scRNA-seq (D0–D7) para fenótipos funcionais (D14–D28, CSA, fibrose, força):** Os datasets longitudinais primários (McKellar subset NTX e De Micheli) terminam no **Dia 7**. A área de secção transversal (CSA), a deposição/cross-linking permanente de colágeno e a recuperação de torque emergem entre D14 e D28 e não estão medidos nessas tabelas.
4. **Invisibilidade de mionúcleos e células mortas na scRNA-seq de célula inteira:** `Md` (mionúcleos necrosados) e `Nd` (neutrófilos apoptóticos) são variáveis **latentes não observadas**; além disso, a digestão enzimática em scRNA-seq sub-representa fibras multinucleadas maduras e apresenta vieses frente à snRNA-seq (McKellar et al., 2021).
5. **Dependência oculta da ancoragem de fluxo (Martinez et al., 2010):** Converter proporções relativas de scRNA-seq em densidades absolutas (`células/mm³`) pressupõe que o total `M + M1 + M2` de todos os estudos (inclusive camundongos idosos de 20 meses vs. adultos de 4–7 meses) siga exatamente os 4 pontos experimentais de Martinez et al. (2010), com interpolação linear em D2 e D5.

---

## 4. Auditoria Forense dos Dados Primários Publicados (`S1_Data.xlsx` e `S1_Code.py`)

Ao inspecionar diretamente os arquivos abertos CC-BY 4.0 de Al-Ghazawi et al. (2025, `DOI: 10.1371/journal.pcbi.1013575`, SHA-256 `e97033572083b2a81005e871c3d7851c6c19286d16cbb95951406cc5dd6b8d62`), descobrimos **cinco achados empíricos verificáveis** (cobertos por testes automatizados em [`tests/test_ingestion_and_audit.py`](../tests/test_ingestion_and_audit.py)):

1. **Bug silencioso #1 em `S1_Code.py` (linha 50) — erro tipográfico `M0/M` vs `Mo/M`:**
   - Na planilha `A` (McKellar), o rótulo é `'M0/M Monocytes'` (dígito zero, 8.669 células).
   - Na planilha `B` (De Micheli), o rótulo é `'Mo/M Monocytes'` (letra `o`, **59 células**).
   - O script publicado mapeou apenas `'M0/M Monocytes'`, descartando silenciosamente todas as 59 células `'Mo/M Monocytes'` em De Micheli. A Mesa Viva recupera e contabiliza explicitamente essas 59 células (preservando uma flag `fix_mom_monocytes_typo=False` apenas para reprodução forense).

2. **Bug silencioso #2 em `S1_Code.py` (linha 106) — colisão de nomes `D0_FACS_01` e `D0_FACS_02`:**
   - `S1_Code.py` divide o identificador de réplica por `_` e guarda apenas os dois primeiros segmentos (`Temp[0], Temp[1]`), colapsando `D0_FACS_01` (106 células modeladas) e `D0_FACS_02` (116 células modeladas) na mesma chave `('D0', 'FACS')`.
   - Em `CellTypePropsPerDR` (linhas 139–142), cada uma das duas réplicas teve suas contagens divididas pela **soma combinada de ambas (222 células)**, reduzindo pela metade suas proporções (`0.477` e `0.523` em vez de `1.000`). Como resultado, as proporções médias do Dia 0 em De Micheli na planilha `F` publicada somam **`0.750` em vez de `1.000`**.
   - A Mesa Viva corrige integralmente o parser preservando cada identificador completo de réplica e valida em CI que toda réplica soma `1.000000` no simplex.

3. **Artefato estatístico #3 — viés de renormalização por subconjunto (`subset` vs `total_library`):**
   - Descartar ~37% dos perfis celulares agregados (57.154/154.616) (FAPs, Endoteliais, etc.) antes de calcular proporções por réplica cria instabilidade severa quando uma réplica possui poucas células imunes/miogênicas (ex.: no Dia 7 de De Micheli non-FACS, a estimativa de `QSC` dobra artificialmente de `1.894,6` para `4.067,2 células/mm³` ao renormalizar apenas sobre 7 estados).
   - Adotar o denominador da **biblioteca total sequenciada por réplica (`denominator="total_library"`)** reflete a verdadeira composição tecidual e garante **invariância matemática exata** entre benchmarks de 7 estados e de 10 estados.

4. **Fatores de confusão ocultos entre coortes (Idade e Calcein FACS):**
   - Todas as 21 réplicas do subset longitudinal de McKellar são fêmeas **idosas (20 meses)** (`Old_D0_A`..`Old_D7_C`).
   - Das 14 réplicas de De Micheli (adultas de 4–7 meses), **5 réplicas** (`D0_FACS_01`, `D0_FACS_02`, `D2_FACS`, `D5_FACS`, `D7_FACS`) sofreram *sorting* de viabilidade por Calcein FACS — que os próprios autores (De Micheli et al., 2020, Fig. S2) provaram depletar MuSCs e macrófagos M2.
   - A Mesa Viva estratifica obrigatoriamente a avaliação externa retrospectiva em **`ALL (n=14)`** e **`NON-FACS (n=9)`**.

5. **Cerca de 37% dos perfis celulares agregados do nicho regenerativo (57.154/154.616) foram descartadas apesar de estarem presentes nos dados brutos:**
   - As planilhas `A` e `B` já contêm séries longitudinais densas e consistentes de `FAPs (Stem)` (1.029 McK / 4.847 DeM), `FAPs (Pro-remodeling)` (12.148 McK / 14.271 DeM) e `Endothelial` (15.012 McK / 9.847 DeM).
   - Ambos os estudos reproduzem independentemente o mesmo padrão biológico: queda abrupta (~95%) de `FAP_stem` em D1–D2, expansão de 6–10× de `FAP_remod` até D5–D7 e perda transitória de `EC` seguida de recuperação angiogênica.

---

## 5. Veredito da Fase A: Primeiro Incremento de Maior Valor Científico

A arquitetura anterior não existia como código e misturava simulações sintéticas com promessas clínicas sem lastro. O primeiro incremento de maior valor científico e técnico escolhido para a **Fatia v1.0** é:

1. Construir um pipeline Python reproduzível sob ambiente e dependências registrados e auditado por SHA-256 sobre os **154.616 perfis celulares agregados, N = 35 réplicas biológicas** (21 McKellar + 14 De Micheli; células não independentes e dados resumidos por dia), corrigindo os dois bugs forenses e expondo tanto a escala proporcional pura (`observed`) quanto a escala calibrada (`derived`).
2. Estender a ODE unidirecional de 9 estados para a **ODE Multiescalar Bidirecional de 12 estados da Mesa Viva**, reincorporando `FAP_stem`, `FAP_remod` e `EC`, impondo equilíbrio homeostático exato em músculo saudável (`||dy/dt|| = 0`) e incluindo um modo explícito de **ablação** (`bidirectional=False`) para testar objetivamente a hipótese central do usuário.
3. Submeter todos os modelos a **validação externa retrospectiva sem ajuste na coorte alvo** (treino estrito em McKellar → avaliação em De Micheli `ALL` e `NON-FACS`), contra baselines não mecanísticos (Null D0, Tendência Log-Quadrática e Interpolação Empírica), com bootstrap por réplica biológica, identificabilidade prática e sensibilidade global LHS-PRCC.
4. Entregar uma bancada científica interativa (`web/index.html`) com separação visual rígida entre os 5 níveis epistemológicos e recusa explícita de previsões fora do horizonte observado (D8–D28 / CSA / fibrose histológica).
