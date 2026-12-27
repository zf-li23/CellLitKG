from blib import *
# dataset name, year, platform, organism, tissue, disease, paper title|None, venue, conf, kind(dataset|review)
GROUPS = {
"spatial omics / benchmark-style public datasets (transcriptomics)": [
("LIBD human DLPFC Visium (12 sections)",2021,"Visium","Homo sapiens","dorsolateral prefrontal cortex",None,"Transcriptome-scale spatial gene expression in the human dorsolateral prefrontal cortex","Nature Neuroscience",0.95),
("spatialDLPFC",2024,"Visium","Homo sapiens","dorsolateral prefrontal cortex",None,"A data-driven single-cell and spatial transcriptomic map of the human prefrontal cortex","Science",0.6),
("10x Visium mouse brain sagittal/coronal demo",2019,"Visium","Mus musculus","brain",None,None,None,0),
("10x Visium human breast cancer demo",2020,"Visium","Homo sapiens",None,"breast cancer",None,None,0),
("10x Xenium FFPE human breast cancer",2023,"Xenium","Homo sapiens",None,"breast cancer","High resolution mapping of the tumor microenvironment using integrated single-cell, spatial and in situ analysis","Nature Communications",0.75),
("Mouse olfactory bulb ST",2016,"Spatial Transcriptomics (ST)","Mus musculus","olfactory bulb",None,"Visualization and analysis of gene expression in tissue sections by spatial transcriptomics","Science",0.95),
("MERFISH mouse hypothalamic preoptic region",2018,"MERFISH","Mus musculus","preoptic area",None,"Molecular, spatial, and functional single-cell profiling of the hypothalamic preoptic region","Science",0.95),
("MERFISH mouse primary motor cortex",2021,"MERFISH","Mus musculus","primary motor cortex",None,"Spatially resolved cell atlas of the mouse primary motor cortex by MERFISH","Nature",0.85),
("osmFISH mouse somatosensory cortex",2018,"osmFISH","Mus musculus","somatosensory cortex",None,"Spatial organization of the somatosensory cortex revealed by osmFISH","Nature Methods",0.9),
("seqFISH+ mouse cortex and olfactory bulb",2019,"seqFISH+","Mus musculus","cerebral cortex",None,"Transcriptome-scale super-resolved imaging in tissues by RNA seqFISH+","Nature",0.95),
("seqFISH mouse embryo (8-12 somite)",2022,"seqFISH","Mus musculus","embryo",None,"Integration of spatial and single-cell transcriptomic data elucidates mouse organogenesis","Nature Biotechnology",0.85),
("STARmap mouse visual cortex",2018,"STARmap","Mus musculus","visual cortex",None,"Three-dimensional intact-tissue sequencing of single-cell transcriptional states","Science",0.95),
("Slide-seqV2 mouse hippocampus",2021,"Slide-seqV2","Mus musculus","hippocampus",None,"Highly sensitive spatial transcriptomics at near-cellular resolution with Slide-seqV2","Nature Biotechnology",0.9),
("Slide-seq mouse cerebellum",2019,"Slide-seq","Mus musculus","cerebellum",None,"Slide-seq: A scalable technology for measuring genome-wide expression at high spatial resolution","Science",0.95),
("MOSTA (Mouse Organogenesis Spatiotemporal Transcriptomic Atlas)",2022,"Stereo-seq","Mus musculus","embryo",None,"Spatiotemporal transcriptomic atlas of mouse organogenesis using DNA nanoball-patterned arrays","Cell",0.9),
("Axolotl telencephalon regeneration Stereo-seq",2022,"Stereo-seq","Ambystoma mexicanum","telencephalon",None,"Single-cell Stereo-seq reveals induced progenitor cells involved in axolotl brain regeneration","Science",0.7),
("Drosophila embryo/larva 3D Stereo-seq",2022,"Stereo-seq","Drosophila melanogaster","embryo",None,"High-resolution 3D spatiotemporal transcriptomic maps of developing Drosophila embryos and larvae","Developmental Cell",0.6),
("HER2+ breast cancer ST cohort",2021,"Spatial Transcriptomics (ST)","Homo sapiens",None,"HER2-positive breast cancer","Spatial deconvolution of HER2-positive breast cancer reveals common mechanisms","Nature Communications",0.85),
("Breast cancer ST (ST-Net training data)",2020,"Spatial Transcriptomics (ST)","Homo sapiens",None,"breast cancer","Integrating spatial gene expression and breast tumour morphology via deep learning","Nature Biomedical Engineering",0.85),
("Developing human heart ST atlas",2019,"Spatial Transcriptomics (ST)","Homo sapiens","heart",None,"A Spatiotemporal Organ-Wide Gene Expression and Cell Atlas of the Developing Human Heart","Cell",0.9),
("Human myocardial infarction spatial multi-omic map",2022,"Visium","Homo sapiens","heart","myocardial infarction","Spatial multi-omic map of human myocardial infarction","Nature",0.85),
("Human cutaneous SCC Visium/ST",2020,"Spatial Transcriptomics (ST)","Homo sapiens",None,"cutaneous squamous cell carcinoma","Multimodal Analysis of Composition and Spatial Architecture in Human Squamous Cell Carcinoma","Cell",0.9),
("PDAC ST + scRNA-seq",2020,"Spatial Transcriptomics (ST)","Homo sapiens",None,"pancreatic ductal adenocarcinoma","Integrating microarray-based spatial transcriptomics and single-cell RNA-seq reveals tissue architecture in pancreatic ductal adenocarcinomas","Nature Biotechnology",0.85),
("Human breast cancer single-cell and Visium atlas",2021,"Visium","Homo sapiens",None,"breast cancer","A single-cell and spatially resolved atlas of human breast cancers","Nature Genetics",0.85),
("Glioblastoma spatial multi-omics",2022,"Visium","Homo sapiens",None,"glioblastoma","Spatially resolved multi-omics deciphers bidirectional tumor-host interdependence in glioblastoma","Cancer Cell",0.7),
("Allen whole mouse brain MERFISH atlas (ABC atlas)",2023,"MERFISH","Mus musculus","brain",None,"A high-resolution transcriptomic and spatial atlas of cell types in the whole mouse brain","Nature",0.85),
("Whole mouse brain MERFISH (Zhuang lab)",2023,"MERFISH","Mus musculus","brain",None,"Molecularly defined and spatially resolved cell atlas of the whole mouse brain","Nature",0.8),
("Visium HD colorectal cancer",2025,"Visium HD","Homo sapiens",None,"colorectal cancer","High-definition spatial transcriptomic profiling of immune cell populations in colorectal cancer","Nature Genetics",0.55),
("Human lymph node Visium (cell2location)",2022,"Visium","Homo sapiens","lymph node",None,"Cell2location maps fine-grained cell types in spatial transcriptomics","Nature Biotechnology",0.8),
("Mouse brain Visium (cell2location)",2022,"Visium","Mus musculus","brain",None,None,None,0),
("NSCLC CosMx",2022,"CosMx SMI","Homo sapiens",None,"non-small cell lung carcinoma","High-plex imaging of RNA and proteins at subcellular resolution in fixed tissue by spatial molecular imaging","Nature Biotechnology",0.8),
],
"spatial proteomics / landmark public datasets": [
("Keren TNBC MIBI-TOF cohort",2018,"MIBI-TOF","Homo sapiens",None,"triple-negative breast cancer","A Structured Tumor-Immune Microenvironment in Triple Negative Breast Cancer Revealed by Multiplexed Ion Beam Imaging","Cell",0.95),
("Jackson breast cancer IMC cohort (Basel/Zurich)",2020,"IMC","Homo sapiens",None,"breast cancer","The single-cell pathology landscape of breast cancer","Nature",0.9),
("METABRIC IMC",2020,"IMC","Homo sapiens",None,"breast cancer","Imaging mass cytometry and multiplatform genomics define the phenogenomic landscape of breast cancer","Nature Cancer",0.8),
("CRC invasive front CODEX (Schurch)",2020,"CODEX","Homo sapiens",None,"colorectal cancer","Coordinated Cellular Neighborhoods Orchestrate Antitumoral Immunity at the Colorectal Cancer Invasive Front","Cell",0.95),
("Human intestine CODEX atlas (HuBMAP)",2023,"CODEX","Homo sapiens","intestine",None,"Organization of the human intestine at single-cell resolution","Nature",0.75),
("Mouse spleen CODEX",2018,"CODEX","Mus musculus","spleen",None,"Deep Profiling of Mouse Splenic Architecture with CODEX Multiplexed Imaging","Cell",0.95),
("Type 1 diabetes pancreas IMC",2019,"IMC","Homo sapiens","pancreas","type 1 diabetes mellitus","A Map of Human Type 1 Diabetes Progression by Imaging Mass Cytometry","Cell Metabolism",0.75),
("TissueNet (segmentation training data)",2022,"Multiplexed imaging (unspecified)","Homo sapiens",None,None,"Whole-cell segmentation of tissue images with human-level performance using large-scale data annotation and deep learning","Nature Biotechnology",0.9),
],
"spatial omics / atlases, consortia and databases": [
("HuBMAP",2019,None,"Homo sapiens",None,None,"The human body at cellular resolution: the NIH Human Biomolecular Atlas Program","Nature",0.85),
("HTAN (Human Tumor Atlas Network)",2020,None,"Homo sapiens",None,"cancer","The Human Tumor Atlas Network: Charting Tumor Transitions across Space and Time at Single-Cell Resolution","Cell",0.85),
("Human Cell Atlas",2017,None,"Homo sapiens",None,None,"The Human Cell Atlas","eLife",0.85),
("Tabula Sapiens",2022,None,"Homo sapiens",None,None,"The Tabula Sapiens: A multiple-organ, single-cell transcriptomic atlas of humans","Science",0.95),
("SpatialDB",2020,None,None,None,None,"SpatialDB: a database for spatially resolved transcriptomes","Nucleic Acids Research",0.6),
("SODB (Spatial Omics DataBase)",2023,None,None,None,None,"SODB facilitates comprehensive exploration of spatial omics data","Nature Methods",0.75),
("STOmicsDB",2024,"Stereo-seq",None,None,None,"STOmicsDB: a comprehensive database for spatial transcriptomics data sharing, analysis and visualization","Nucleic Acids Research",0.45),
("SPASCER",2023,None,None,None,None,"SPASCER: spatial transcriptomics annotation at single-cell resolution","Nucleic Acids Research",0.35),
("Aquila",2022,None,None,None,None,"Aquila: a spatial omics database and analysis platform","Nucleic Acids Research",0.35),
("HEST-1k",2024,None,"Homo sapiens",None,None,"HEST-1k: A Dataset for Spatial Transcriptomics and Histology Image Analysis","NeurIPS Datasets and Benchmarks",0.75),
("STimage-1K4M",2024,None,"Homo sapiens",None,None,"STimage-1K4M: A histopathology image-gene expression dataset for spatial transcriptomics","NeurIPS Datasets and Benchmarks",0.45),
("CELLxGENE Census",2024,None,"Homo sapiens",None,None,"CZ CELLxGENE Discover: a single-cell data platform for scalable exploration, analysis and modeling of aggregated data","Nucleic Acids Research",0.6),
("Allen Brain Cell (ABC) Atlas",2023,"MERFISH","Mus musculus","brain",None,None,None,0),
("Human Protein Atlas (tissue/subcellular)",2015,None,"Homo sapiens",None,None,"Tissue-based map of the human proteome","Science",0.9),
("CellChatDB / CellPhoneDB ligand-receptor database",2021,None,"Homo sapiens",None,None,None,None,0),
("Mouse Brain Atlas (Allen CCF v3)",2020,None,"Mus musculus","brain",None,"The Allen Mouse Brain Common Coordinate Framework: A 3D Reference Atlas","Cell",0.85),
],
}
first = True
for scope, rows in GROUPS.items():
    r = Rec(scope)
    for (name, year, plat, org, tissue, dis, title, venue, conf) in rows:
        attrs = {"year": year, "organism": org}
        did = r.ent("Dataset", name, attrs)
        if title:
            pid = r.paper(title, year, "dataset", conf, venue)
            c = cl(conf)
            r.rel("PRODUCES_DATASET", pid, did, c)
            if plat:
                mod = MOD["SP"] if scope.startswith("spatial proteomics") else MOD["ST"]
                r.rel("USES_PLATFORM", pid, r.ent("Platform", plat, {"modality": mod}), c)
            if tissue:
                r.rel("STUDIES", pid, r.ent("Tissue", tissue), c)
            if dis:
                r.rel("STUDIES", pid, r.ent("Disease", dis), c)
    r.dump("datasets.jsonl", "w" if first else "a")
    first = False
