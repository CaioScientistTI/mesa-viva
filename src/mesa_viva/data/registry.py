"""Scientific ontology of the 9 multiscale biological layers, verified datasets,
bidirectional feedback edges, and epistemological evidence tiers.

Every external citation, DOI, PMID, and GEO/Dryad accession listed here was
individually verified against primary literature records.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from enum import StrEnum
from typing import Any


class EpistemicTier(StrEnum):
    """Strict separation of epistemic status required across all Mesa Viva outputs."""

    OBSERVED = "observed"
    DERIVED = "derived"
    INFERRED = "inferred"
    PREDICTED = "predicted"
    HYPOTHESIS = "hypothesis"


@dataclass(frozen=True)
class BiologicalLayer:
    layer_id: str
    order_index: int
    name_pt: str
    name_en: str
    key_entities: list[str]
    current_data_status: str
    epistemic_tier_in_v1: str
    bidirectional_couplings: list[str]
    verified_sources: list[str]
    missing_for_full_prediction: str


@dataclass(frozen=True)
class VerifiedDataset:
    dataset_id: str
    citation: str
    doi_or_accession: str
    species_muscle_injury: str
    timepoints_dpi: str
    modalities: list[str]
    cell_or_feature_scale: str
    license_or_access: str
    integrated_in_v1: bool
    role: str
    key_limitations: str


@dataclass(frozen=True)
class RegulatoryEdge:
    edge_id: str
    source: str
    target: str
    source_layer: str
    target_layer: str
    direction: str  # "activating", "inhibiting", "bidirectional", "differentiating"
    mechanism: str
    modeled_in_ode_v1: bool
    epistemic_tier: str
    verified_reference: str


MULTISCALE_LAYERS: list[BiologicalLayer] = [
    BiologicalLayer(
        layer_id="L1_physical_mechanical",
        order_index=1,
        name_pt="Sinais Físicos e Mecânicos do Microambiente",
        name_en="Physical & Mechanical Microenvironment",
        key_entities=["Rigidez da matriz (kPa)", "Tensão de cisalhamento", "Integridade da lâmina basal", "Perfusão / O2"],
        current_data_status="gap_no_paired_longitudinal_scrna",
        epistemic_tier_in_v1=EpistemicTier.HYPOTHESIS.value,
        bidirectional_couplings=[
            "FAPs remodelam rigidez/cross-linking da ECM (L2 -> L1)",
            "Rigidez ativa Piezo1/YAP-TAZ em MuSCs e FAPs (L1 -> L3)",
            "Angiogênese endotelial restaura perfusão/O2 (L7 -> L1)",
        ],
        verified_sources=[
            "Wohlgemuth et al., Am J Physiol Cell Physiol 2023 (DOI: 10.1152/ajpcell.00287.2023)",
            "Jacobsen, Morton & Segal, Skeletal Muscle 2023 (DOI: 10.1186/s13395-023-00313-3)",
        ],
        missing_for_full_prediction="Medições longitudinais pareadas de módulo elástico (AFM/reometria) e perfusão intravital nos mesmos dias da scRNA-seq (D0-D28).",
    ),
    BiologicalLayer(
        layer_id="L2_ecm_stroma",
        order_index=2,
        name_pt="Matriz Extracelular (ECM) e Nicho Estromal (FAPs)",
        name_en="Extracellular Matrix & Stromal Niche (FAPs)",
        key_entities=["FAPs (Stem)", "FAPs (Pro-remodeling)", "Col1a1/Col3a1", "Fibronectina", "Tenascina-C", "Periostina (Postn)"],
        current_data_status="observed_cellular_proxies_d0_d7",
        epistemic_tier_in_v1=EpistemicTier.OBSERVED.value,
        bidirectional_couplings=[
            "M1 (TNF-a) depura FAPs pró-remodelamento; M2 (TGF-b) expande FAPs (L4 <-> L2)",
            "FAPs pró-remodelamento secretam Midkine/IL-6/ECM para MuSCs (L2 -> L4 -> L7)",
            "36% das interações FAP-MuSC em McKellar 2021 são ECM-Receptor (L2 <-> L3)",
        ],
        verified_sources=[
            "McKellar et al., Commun Biol 2021 (DOI: 10.1038/s42003-021-02810-x)",
            "De Micheli et al., Cell Rep 2020 (DOI: 10.1016/j.celrep.2020.02.067)",
            "Loomis et al., Am J Physiol Cell Physiol 2023 (DOI: 10.1152/ajpcell.00245.2023)",
        ],
        missing_for_full_prediction="Quantificação direta de cross-linking (LOX), alinhamento de fibras de colágeno e área fibrótica histológica pareada além do dia 7.",
    ),
    BiologicalLayer(
        layer_id="L3_mechanotransduction",
        order_index=3,
        name_pt="Mecanotransdução",
        name_en="Mechanotransduction",
        key_entities=["Piezo1 (Ca2+)", "Integrinas (Itgb1/Itga7)", "RhoA/ROCK", "YAP/TAZ nuclear", "Syndecans (Sdc1-4)"],
        current_data_status="mechanistic_literature_partial_rna",
        epistemic_tier_in_v1=EpistemicTier.HYPOTHESIS.value,
        bidirectional_couplings=[
            "TNF-a/IL-1b (M1) + TGF-b (M2) + LPA convergem com rigidez em Rho/ROCK e YAP/TAZ em FAPs (L1 + L4 -> L3)",
            "YAP/TAZ transcreve CTGF/PAI-1 e reforça rigidez fibrótica (L3 -> L2 -> L1)",
            "Syndecan-1/2/4 modulam resposta de MuSCs a FGF2, TGF-b1 e RSPO3 (L3 <-> L4)",
        ],
        verified_sources=[
            "PMC12900751 (Jan 2026) — Molecular mechanisms of skeletal muscle fibrosis (YAP/TAZ hub)",
            "De Micheli et al., Cell Rep 2020 (DOI: 10.1016/j.celrep.2020.02.067) — Syndecans via scRNA-seq + CyTOF",
            "Piezo1 mechanotransduction in skeletal muscle, MDPI IJMS 2026 (27(16):7084)",
        ],
        missing_for_full_prediction="Séries temporais de translocação nuclear YAP/TAZ e influxo de Ca2+ via Piezo1 pareadas à dinâmica de populações in vivo.",
    ),
    BiologicalLayer(
        layer_id="L4_cell_signaling",
        order_index=4,
        name_pt="Sinalização Celular e Comunicação Intercelular",
        name_en="Intercellular & Paracrine Signaling",
        key_entities=["Midkine (Mdk->Ncl/Lrp1/Sdc4)", "Ccl7/Cxcl1/Cxcl5", "Apln/Osm/Postn", "TNF-a/IL-6/IL-10", "TGF-b1/IGF-1/VEGF"],
        current_data_status="inferred_from_scrna_and_ode_couplings",
        epistemic_tier_in_v1=EpistemicTier.INFERRED.value,
        bidirectional_couplings=[
            "FAPs expressam Ccl7/Cxcl1/Cxcl5 no D2 atraindo monócitos/neutrófilos (L2 -> L4 -> L7)",
            "Macrófagos M2 via OSM estimulam acoplamento Endotelial <-> MuSC (L7 <-> L4 <-> L7)",
            "Sinalização de debris (Md/Nd) retém macrófagos em M1 até resolução da fagocitose (L7 -> L4)",
        ],
        verified_sources=[
            "McKellar et al., Commun Biol 2021 (CellChat + Visium Mdk-Ncl/Lrp1)",
            "De Micheli et al., Cell Rep 2020 (158 pares ligante-receptor pós-lesão)",
            "Latroche et al., Cell Rep 2017 (DOI: 10.1016/j.celrep.2017.11.104; GSE103684)",
            "Haase et al., eLife 2024 (DOI: 10.7554/eLife.91924)",
        ],
        missing_for_full_prediction="Concentrações proteicas intersticiais absolutas (ELISA/Olink/secretoma longitudinal) para desacoplar mRNA de ligante bioativo.",
    ),
    BiologicalLayer(
        layer_id="L5_epigenetics_chromatin",
        order_index=5,
        name_pt="Regulação Epigenética e Acessibilidade de Cromatina",
        name_en="Epigenetics & Chromatin Accessibility",
        key_entities=["ATAC-seq acessibilidade", "H3K27ac / p300/CBP", "Smarca5", "Metilação de DNA (CpG)", "E-box / MyoD/Pax7 enhancers"],
        current_data_status="unpaired_public_studies_only",
        epistemic_tier_in_v1=EpistemicTier.HYPOTHESIS.value,
        bidirectional_couplings=[
            "lncMREF recruta Smarca5 + p300/CBP para abrir cromatina em loci miogênicos (L6 -> L5 -> L7)",
            "Sinais do nicho jovem reprogramam assinatura epigenética de MuSCs envelhecidas (L4 -> L5)",
            "LMOD1 interage fisicamente com SIRT1 (desacetilase) alterando expressão-alvo (L8 -> L5)",
        ],
        verified_sources=[
            "Patsalos et al., JCI 2024 (173858; ATAC-seq GEO: GSE129393, GSE262945)",
            "Lv et al., Nucleic Acids Res 2022 (50(18):10733 — lncMREF/Smarca5/p300)",
            "Organoid idSC epigenomics, PMC12091575",
        ],
        missing_for_full_prediction="Multioma longitudinal (scRNA+scATAC na mesma célula) cobrindo D0-D14 com réplicas biológicas pareadas ao modelo de lesão por notexina/CTX.",
    ),
    BiologicalLayer(
        layer_id="L6_noncoding_rna",
        order_index=6,
        name_pt="RNA Não Codificante e Redes Regulatórias Pós-Transcripcionais",
        name_en="Non-Coding RNA & Regulatory Networks",
        key_entities=["myomiRs (miR-1, miR-133a/b, miR-206)", "miR-29b (antifibrótico)", "lncMREF", "GPRC5D-AS1", "Micropeptídeos de lncRNA"],
        current_data_status="gap_not_captured_by_3prime_scrna",
        epistemic_tier_in_v1=EpistemicTier.HYPOTHESIS.value,
        bidirectional_couplings=[
            "MyoD/MyoG induzem miR-206, que reprime Pax7 para consolidar comprometimento (L7 -> L6 -> L7)",
            "lncMREF modula remodelamento de cromatina na diferenciação (L6 -> L5)",
            "miR-29b regula deposição de colágeno e fibrose (L6 -> L2)",
        ],
        verified_sources=[
            "Lv et al., Nucleic Acids Res 2022 (50(18):10733 — lncMREF)",
            "Frontiers in Cell Dev Biol 2025 (DOI: 10.3389/fcell.2025.1639123 — RNA signaling)",
            "Impact of microRNAs and lncRNAs in skeletal muscle, PMC13215702",
        ],
        missing_for_full_prediction="scRNA-seq 3' padrão (10x Chromium) não captura miRNAs maduros (~22 nt) e subamostra lncRNAs nucleares (McKellar 2021 mostrou viés scRNA vs snRNA para lncRNAs como Meg3).",
    ),
    BiologicalLayer(
        layer_id="L7_transcriptomics_cell_states",
        order_index=7,
        name_pt="Transcriptômica e Dinâmica de Estados Celulares (Âncora Empírica v1)",
        name_en="Transcriptomics & Cellular State Dynamics (v1 Empirical Anchor)",
        key_entities=["Neutrófilos (N)", "Monócitos (M)", "Macrófagos M1/M2", "QSC/ASC/Miócitos (Mc)", "FAP_stem/FAP_remod", "Endoteliais (EC)"],
        current_data_status="observed_longitudinal_two_independent_studies",
        epistemic_tier_in_v1=EpistemicTier.OBSERVED.value,
        bidirectional_couplings=[
            "Camada com 154.616 perfis celulares agregados em 35 réplicas (McKellar treino + De Micheli avaliação retrospectiva); células não independentes",
            "Mionúcleos maduros e células mortas (Md, Nd) são invisíveis em scRNA-seq de célula inteira",
        ],
        verified_sources=[
            "McKellar et al., Commun Biol 2021 (89.382 células pós-QC no subset analisado)",
            "De Micheli et al., Cell Rep 2020 (65.234 células pós-QC no subset analisado)",
            "Al-Ghazawi et al., PLOS Comput Biol 2025 (DOI: 10.1371/journal.pcbi.1013575)",
        ],
        missing_for_full_prediction="Resolução além de D7 (D10, D14, D21, D28) combinando snRNA-seq (mionúcleos) + scRNA-seq + Visium espacial.",
    ),
    BiologicalLayer(
        layer_id="L8_proteomics_activity",
        order_index=8,
        name_pt="Expressão, Abundância e Atividade Proteica",
        name_en="Protein Abundance, Localization & Activity",
        key_entities=["CyTOF 35 marcadores (Sdc1-4, Pax7, Cyclin-B1)", "LMOD1 -> SIRT1", "Fluxo de citometria (Martinez 2010)", "Fosforilação/PTMs"],
        current_data_status="partial_validation_and_scaling_anchor",
        epistemic_tier_in_v1=EpistemicTier.DERIVED.value,
        bidirectional_couplings=[
            "CyTOF (D5) confirmou heterogeneidade proteica de Syndecans prevista pelo scRNA-seq (De Micheli 2020)",
            "Dinâmica proteômica temporal revelou LMOD1 controlando localização de SIRT1 (PMC13436964, ago 2026)",
            "Citometria de fluxo (Martinez 2010) ancora a conversão proporção -> células/mm3 (suposição auditada)",
        ],
        verified_sources=[
            "De Micheli et al., Cell Rep 2020 (CyTOF D5, 19.028 células, 35 anticorpos)",
            "Proteome dynamics reveal LMOD1 as regulator of myogenic differentiation, PMC13436964 (ago 2026)",
        ],
        missing_for_full_prediction="Proteômica espacial/quantitativa longitudinal in vivo (D0-D28) e fosforilação de vias (SMAD2/3, STAT3, AKT/mTOR) pareadas à transcriptômica.",
    ),
    BiologicalLayer(
        layer_id="L9_functional_phenotypes",
        order_index=9,
        name_pt="Fenótipos Funcionais do Tecido (CSA, Fibrose, Força, JNM)",
        name_en="Tissue-Scale Functional Phenotypes",
        key_entities=["CSA da fibra (D14-D28)", "Área fibrótica (colágeno)", "Densidade capilar perfundida", "Torque / força específica", "Ocupação sináptica JNM"],
        current_data_status="gap_not_observed_in_v1_datasets",
        epistemic_tier_in_v1=EpistemicTier.HYPOTHESIS.value,
        bidirectional_couplings=[
            "CSA e fibrose emergem da integração cumulativa de miogênese (Mc), FAP_remod e angiogênese (EC) após D7",
            "Contração funcional e reinervação retroalimentam mecanotransdução (L9 -> L1 -> L3)",
        ],
        verified_sources=[
            "Latroche et al., Cell Rep 2017 (CSA e capilarização sob bloqueio de Apln/Osm/Postn)",
            "Fard et al., Aging and Disease 2024 (DOI: 10.14336/AD.2023.0801 — JNM/semaforinas)",
            "You, Barai & Chen, Physiol Rep 2023 (DOI: 10.14814/phy2.15791 — diferenças sexuais em CSA/força)",
        ],
        missing_for_full_prediction="NÃO PREVISÍVEL com rigor na v1 sem série temporal pareada de CSA, fibrose histológica e torque em D7/D14/D21/D28. O software proíbe extrapolar D7 scRNA-seq para eficácia clínica ou força.",
    ),
]


VERIFIED_DATASETS: list[VerifiedDataset] = [
    VerifiedDataset(
        dataset_id="al_ghazawi_2025_s1",
        citation="Al-Ghazawi R, Lezzeik H, Shao X, Perkins TJ (2025). PLOS Comput Biol 21(10): e1013575.",
        doi_or_accession="DOI: 10.1371/journal.pcbi.1013575 | PMCID: PMC12533972",
        species_muscle_injury="Mus musculus (C57BL/6J), Tibialis anterior, Notexin",
        timepoints_dpi="McKellar: D0, D1, D2, D3.5, D5, D7 | De Micheli: D0, D2, D5, D7",
        modalities=["Contagens harmonizadas scRNA-seq (Seurat v5, 19 rótulos celulares)", "Calibração Martinez 2010"],
        cell_or_feature_scale="154.616 células pós-QC (35 réplicas biológicas em 2 estudos independentes)",
        license_or_access="CC-BY 4.0 (Open Access, incorporado na v1 com SHA-256)",
        integrated_in_v1=True,
        role="Fonte empírica primária da Fatia v1 (treino McKellar + avaliação externa retrospectiva De Micheli + auditoria de 10 populações incluindo FAPs e EC).",
        key_limitations="Termina em D7; mistura réplicas FACS/non-FACS em De Micheli; bug tipográfico Mo/M vs M0/M corrigido na Mesa Viva; calibração absoluta depende de 4 pontos de citometria (Martinez 2010).",
    ),
    VerifiedDataset(
        dataset_id="mckellar_2021_scmuscle",
        citation="McKellar DW et al. (2021). Commun Biol 4:1280.",
        doi_or_accession="DOI: 10.1038/s42003-021-02810-x | Dryad: 10.5061/dryad.t4b8gtj34 | PMCID: PMC8589952",
        species_muscle_injury="Mus musculus (C57BL/6J), hindlimb/TA, Notexin & CTX (subset novo: 20m fêmeas NTX)",
        timepoints_dpi="Compêndio: 0-21 dpi (111 amostras) | Subset novo: D0, D1, D2, D3.5, D5, D7 | Visium ST: D2, D5, D7",
        modalities=["scRNA-seq", "snRNA-seq", "Spatial Transcriptomics (10x Visium)", "CellChat L-R"],
        cell_or_feature_scale="365.011 células/núcleos no compêndio; 89.382 células no subset longitudinal usado na v1",
        license_or_access="CC-BY 4.0 / Dryad aberto",
        integrated_in_v1=True,
        role="Coorte de treino na v1 (subset notexina 20m) e referência de interação espacial FAP-MuSC (Midkine/ECM).",
        key_limitations="Subset longitudinal novo é de fêmeas idosas (20 meses); compêndio completo combina preparações heterogêneas (scRNA vs snRNA com vieses de detecção de lncRNAs e mionúcleos).",
    ),
    VerifiedDataset(
        dataset_id="demicheli_2020_cellrep",
        citation="De Micheli AJ et al. (2020). Cell Rep 30(10):3583-3595.e5.",
        doi_or_accession="DOI: 10.1016/j.celrep.2020.02.067 | PMCID: PMC7091476",
        species_muscle_injury="Mus musculus (C57BL/6), Tibialis anterior, adultas 4-7 meses, Notexin",
        timepoints_dpi="D0, D2, D5, D7 (scRNA-seq) + D5 (CyTOF 35 anticorpos)",
        modalities=["scRNA-seq (10x Chromium)", "CyTOF proteômico (D5)", "Rede ligante-receptor (Syndecans)"],
        cell_or_feature_scale="65.234 células no reprocessamento Seurat v5 (14 réplicas: 9 whole-muscle + 5 Calcein FACS)",
        license_or_access="Open Access / PMC",
        integrated_in_v1=True,
        role="Coorte de validação externa retrospectiva na v1 (avaliada tanto em ALL n=14 quanto em NON-FACS n=9 para controlar viés de Calcein).",
        key_limitations="Sem D1 nem D3.5; inclui 5 réplicas FACS que sub-representam MuSCs e macrófagos M2; sem D14-D28 nem histologia CSA pareada.",
    ),
    VerifiedDataset(
        dataset_id="walter_mckellar_2024_aging",
        citation="Walter LD, McKellar DW et al. (2024). Nature Aging (PMCID: PMC11645289 / preprint PMC10245980).",
        doi_or_accession="PMCID: PMC11645289 | bioRxiv: 10.1101/2023.05.25.542370",
        species_muscle_injury="Mus musculus, jovens (~5m), idosos (~20m) e geriátricos (~26m), miotoxina",
        timepoints_dpi="6 timepoints pós-lesão",
        modalities=["scRNA-seq longitudinal multi-idade", "Assinatura de senescência"],
        cell_or_feature_scale="273.923 células (65 amostras)",
        license_or_access="Acesso público (repositório acadêmico)",
        integrated_in_v1=False,
        role="Candidato prioritário da Fatia v2 para testar o efeito explícito da idade (5m vs 20m vs 26m) e senescência de MuSCs sem inventar parâmetros etários.",
        key_limitations="Requer re-anotação harmonizada de clusters com o mesmo pipeline e validação do efeito de sexo.",
    ),
    VerifiedDataset(
        dataset_id="latroche_chazaud_2017_gse103684",
        citation="Latroche C et al. (2017). Cell Rep 21(13):3932-3945.",
        doi_or_accession="DOI: 10.1016/j.celrep.2017.11.104 | GEO: GSE103684 | PMCID: PMC5785732",
        species_muscle_injury="Mus musculus (CTX TA) + cocultura 3D humana (MPCs + HUVECs + macrófagos)",
        timepoints_dpi="D0, D2, D4, D8 (expressão cinética) + histologia CSA/capilares",
        modalities=["Transcriptômica de células sorted (MuSC + Endotelial)", "Perturbação funcional Apln/Osm/Postn", "CSA e capilarização"],
        cell_or_feature_scale="Populações purificadas + validação funcional in vivo",
        license_or_access="GEO público (NCBI)",
        integrated_in_v1=False,
        role="Evidência da literatura para hipótese de acoplamento bidirecional Endotelial <-> MuSC (Apelin/OSM/Periostin) na v1; candidato da Fatia v2 para observação de CSA sob perturbação.",
        key_limitations="Transcriptômica bulk de populações sorted (não mede proporções celulares totais diretamente; exige modelo de observação dedicado).",
    ),
    VerifiedDataset(
        dataset_id="patsalos_2024_jci_spatial_atac",
        citation="Patsalos A et al. (2024). Spatiotemporal transcriptomic mapping of regenerative inflammation. JCI 134:173858.",
        doi_or_accession="JCI: 173858 | PMCID: PMC11473166 | ATAC-seq GEO: GSE129393, GSE262945",
        species_muscle_injury="Mus musculus TA, Cardiotoxina (CTX) e modelo distrófico D2.mdx",
        timepoints_dpi="scRNA-seq CD45+ D1, D2, D4 | Visium ST D4 | ATAC-seq cromatina",
        modalities=["scRNA-seq mieloide", "Visium Spatial Transcriptomics", "ATAC-seq"],
        cell_or_feature_scale="Subtipos mieloides (GFEMs GPNMB+ expressando IGF1/GDF3/GDF15) + zonas espaciais",
        license_or_access="Open Access / GEO público",
        integrated_in_v1=False,
        role="Candidato da Fatia v2/v3 para integrar a camada epigenética (L5 ATAC-seq) e subtipos espaciais de macrófagos além do binário M1/M2.",
        key_limitations="Focado no compartimento CD45+ e D1-D4; lesão por CTX (não notexina), exigindo controle de protocolo.",
    ),
    VerifiedDataset(
        dataset_id="lmod1_proteomics_2026",
        citation="Proteome dynamics reveal Leiomodin 1 as a key regulator of myogenic differentiation (Aug 2026).",
        doi_or_accession="PMCID: PMC13436964",
        species_muscle_injury="Mioblastos primários murinos (5 dias in vitro) + validação in vivo TA CTX (D0-D7+)",
        timepoints_dpi="5 dias diferenciação proteômica LC-MS/MS + validação CTX D5/D7",
        modalities=["Proteômica quantitativa (>6.000 proteínas)", "Interação LMOD1-SIRT1"],
        cell_or_feature_scale=">6.000 proteínas quantificadas em 5 réplicas biológicas",
        license_or_access="Open Access PMC",
        integrated_in_v1=False,
        role="Evidência empírica da camada L8 (proteômica temporal) e retroalimentação proteica sobre desacetilação epigenética (SIRT1 -> L5).",
        key_limitations="Série temporal proteômica principal é in vitro (mioblastos primários), não tecido inteiro heterotípico.",
    ),
]


REGULATORY_EDGES: list[RegulatoryEdge] = [
    RegulatoryEdge("E01", "Md", "N", "L7_transcriptomics_cell_states", "L7_transcriptomics_cell_states", "activating", "Quimiotaxia de neutrófilos por sinais de dano/necrose", True, EpistemicTier.INFERRED.value, "Al-Ghazawi et al., PLOS Comput Biol 2025"),
    RegulatoryEdge("E02", "N", "Md", "L7_transcriptomics_cell_states", "L7_transcriptomics_cell_states", "inhibiting", "Fagocitose de mionúcleos mortos gerando neutrófilos apoptóticos (Nd)", True, EpistemicTier.INFERRED.value, "Al-Ghazawi et al., PLOS Comput Biol 2025"),
    RegulatoryEdge("E03", "N", "M", "L7_transcriptomics_cell_states", "L7_transcriptomics_cell_states", "activating", "Recrutamento de monócitos circulantes via quimiocinas neutrofílicas", True, EpistemicTier.INFERRED.value, "Al-Ghazawi et al., PLOS Comput Biol 2025"),
    RegulatoryEdge("E04", "FAP_remod", "M", "L2_ecm_stroma", "L7_transcriptomics_cell_states", "activating", "Retroalimentação estromal->imune: FAPs ativadas secretam Ccl7, Cxcl1, Cxcl5 no D2 recrutando monócitos", True, EpistemicTier.INFERRED.value, "De Micheli et al., Cell Rep 2020 (Fig. 2C/3)"),
    RegulatoryEdge("E05", "M1", "M2", "L7_transcriptomics_cell_states", "L7_transcriptomics_cell_states", "differentiating", "Transição fenotípica M1->M2 reprimida por debris residual (Md + Nd)", True, EpistemicTier.INFERRED.value, "Al-Ghazawi et al., 2025; Haase et al., eLife 2024"),
    RegulatoryEdge("E06", "M1", "FAP_remod", "L4_cell_signaling", "L2_ecm_stroma", "inhibiting", "Macrófagos M1 (TNF-a) induzem apoptose e contêm expansão excessiva de FAPs pró-remodelamento", True, EpistemicTier.INFERRED.value, "Loomis et al., 2023; Joe et al., 2010"),
    RegulatoryEdge("E07", "M2", "FAP_remod", "L4_cell_signaling", "L2_ecm_stroma", "activating", "Macrófagos M2 (TGF-b1/IGF-1) promovem expansão de FAPs remodeladoras e deposição transitória de ECM", True, EpistemicTier.INFERRED.value, "Loomis et al., 2023; PMC12900751 (2026)"),
    RegulatoryEdge("E08", "FAP_remod", "ASC", "L2_ecm_stroma", "L7_transcriptomics_cell_states", "activating", "Acoplamento FAP->MuSC via Midkine (Mdk->Ncl/Lrp1/Sdc4), IL-6 e fibronectina/ECM sustentando proliferação", True, EpistemicTier.INFERRED.value, "McKellar et al., Commun Biol 2021 (Fig. 5); De Micheli et al., 2020"),
    RegulatoryEdge("E09", "M2", "QSC", "L4_cell_signaling", "L7_transcriptomics_cell_states", "activating", "Sinais de M2 + nicho de ECM promovem retorno de ASCs à quiescência (autorrenovação de QSC)", True, EpistemicTier.INFERRED.value, "Al-Ghazawi et al., PLOS Comput Biol 2025"),
    RegulatoryEdge("E10", "EC", "Mc", "L4_cell_signaling", "L7_transcriptomics_cell_states", "bidirectional", "Acoplamento bidirecional mio-angiogênico (EC <-> ASC/Mc) via Apelin, Oncostatin M e Periostina", True, EpistemicTier.INFERRED.value, "Latroche & Chazaud, Cell Rep 2017 (PMC5785732)"),
    RegulatoryEdge("E11", "M2", "EC", "L4_cell_signaling", "L7_transcriptomics_cell_states", "activating", "Macrófagos reparativos estimulam angiogênese endotelial (VEGF/OSM)", True, EpistemicTier.INFERRED.value, "Latroche et al., 2017; Jacobsen et al., Skeletal Muscle 2023"),
    RegulatoryEdge("E12", "L1_rigidez", "L3_YAP_TAZ", "L1_physical_mechanical", "L3_mechanotransduction", "bidirectional", "Rigidez da ECM + sinalização TNF-a/TGF-b convergem em Rho/ROCK, Piezo1 e YAP/TAZ reforçando fibrose", False, EpistemicTier.HYPOTHESIS.value, "PMC12900751 (2026); Wohlgemuth et al., 2023"),
    RegulatoryEdge("E13", "L6_lncMREF", "L5_cromatina", "L6_noncoding_rna", "L5_epigenetics_chromatin", "activating", "lncMREF recruta Smarca5 + p300/CBP elevando acessibilidade H3K27ac para diferenciação miogênica", False, EpistemicTier.HYPOTHESIS.value, "Lv et al., Nucleic Acids Res 2022"),
    RegulatoryEdge("E14", "L8_LMOD1", "L5_SIRT1", "L8_proteomics_activity", "L5_epigenetics_chromatin", "bidirectional", "LMOD1 (proteoma citoesquelético) modula localização subcelular da desacetilase SIRT1 na miogênese", False, EpistemicTier.HYPOTHESIS.value, "PMC13436964 (Aug 2026)"),
]


def export_ontology_payload() -> dict[str, Any]:
    """Return serializable dictionary of multiscale layers, verified datasets, and regulatory graph."""
    return {
        "epistemic_tiers": [tier.value for tier in EpistemicTier],
        "multiscale_layers": [asdict(layer) for layer in MULTISCALE_LAYERS],
        "verified_datasets": [asdict(ds) for ds in VERIFIED_DATASETS],
        "regulatory_edges": [asdict(edge) for edge in REGULATORY_EDGES],
    }
