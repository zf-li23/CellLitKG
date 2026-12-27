from blib import *
# title, year, venue, conf, kind, platform, tissue, disease, landmark_type
G = {
"spatial omics / landmark reviews and perspectives": [
("Spatially resolved transcriptomics and beyond",2015,"Nature Reviews Genetics",0.85,"review",None,None,None,"review"),
("Spatially Resolved Transcriptomes-Next Generation Tools for Tissue Exploration",2020,"BioEssays",0.7,"review",None,None,None,"review"),
("Method of the Year: spatially resolved transcriptomics",2021,"Nature Methods",0.95,"review",None,None,None,"editorial"),
("Museum of spatial transcriptomics",2022,"Nature Methods",0.95,"review",None,None,None,"review"),
("Exploring tissue architecture using spatial transcriptomics",2021,"Nature",0.9,"review",None,None,None,"review"),
("Spatially resolved transcriptomics adds a new dimension to genomics",2021,"Nature Methods",0.85,"review",None,None,None,"review"),
("Advances in spatial transcriptomic data analysis",2021,"Genome Research",0.8,"review",None,None,None,"review"),
("Spatial components of molecular tissue biology",2022,"Nature Biotechnology",0.85,"review",None,None,None,"review"),
("Spatial omics and multiplexed imaging to explore cancer biology",2021,"Nature Methods",0.85,"review",None,None,None,"review"),
("The dawn of spatial omics",2023,"Science",0.8,"review",None,None,None,"review"),
("The expanding vistas of spatial transcriptomics",2023,"Nature Biotechnology",0.8,"review",None,None,None,"review"),
("Spatially resolved single-cell genomics and transcriptomics by imaging",2021,"Nature Methods",0.8,"review",None,None,None,"review"),
("Integrating single-cell and spatial transcriptomics to elucidate intercellular tissue dynamics",2021,"Nature Reviews Genetics",0.8,"review",None,None,None,"review"),
("Deciphering cell-cell interactions and communication from gene expression",2021,"Nature Reviews Genetics",0.85,"review",None,None,None,"review"),
("Methods and applications for single-cell and spatial multi-omics",2023,"Nature Reviews Genetics",0.8,"review",None,None,None,"review"),
("Best practices for single-cell analysis across modalities",2023,"Nature Reviews Genetics",0.85,"review",None,None,None,"review"),
("Spatial proteomics: a powerful discovery tool for cell biology",2019,"Nature Reviews Molecular Cell Biology",0.8,"review",None,None,None,"review"),
("Multiplexed Epitope-Based Tissue Imaging for Discovery and Healthcare Applications",2016,"Cell Systems",0.75,"review",None,None,None,"review"),
("Spatial mapping of protein composition and tissue organization: a primer for multiplexed antibody-based imaging",2022,"Nature Methods",0.8,"review",None,None,None,"review"),
("Method of the Year 2024: spatial proteomics",2024,"Nature Methods",0.8,"review",None,None,None,"editorial"),
("Spatial Metabolomics and Imaging Mass Spectrometry in the Age of Artificial Intelligence",2020,"Annual Review of Biomedical Data Science",0.6,"review",None,None,None,"review"),
("How to build the virtual cell with artificial intelligence: Priorities and opportunities",2024,"Cell",0.8,"review",None,None,None,"perspective"),
("Spatiotemporal omics for biology and medicine",2024,"Cell",0.5,"review",None,None,None,"review"),
("Statistical and machine learning methods for spatially resolved transcriptomics data analysis",2022,"Genome Biology",0.45,"review",None,None,None,"review"),
("Computational methods and biological applications of spatial transcriptomics",2023,None,0.25,"review",None,None,None,"review"),
],
"spatial omics / landmark biological discoveries": [
("Single-cell spatial reconstruction reveals global division of labour in the mammalian liver",2017,"Nature",0.9,"dataset",None,"liver",None,"biology"),
("Spatial Reconstruction of Single Enterocytes Uncovers Broad Zonation along the Intestinal Villus Axis",2018,"Cell",0.85,"dataset",None,"intestinal villus",None,"biology"),
("Single-cell reconstruction of the early maternal-fetal interface in humans",2018,"Nature",0.9,"dataset",None,"placenta",None,"biology"),
("Spatiotemporal dynamics of molecular pathology in amyotrophic lateral sclerosis",2019,"Science",0.85,"dataset","Spatial Transcriptomics (ST)","spinal cord","amyotrophic lateral sclerosis","biology"),
("Spatial Transcriptomics and In Situ Sequencing to Study Alzheimer's Disease",2020,"Cell",0.85,"dataset","Spatial Transcriptomics (ST)","brain","Alzheimer disease","biology"),
("Molecular atlas of the adult mouse brain",2020,"Science Advances",0.75,"dataset","Spatial Transcriptomics (ST)","brain",None,"biology"),
("Spatiotemporal analysis of human intestinal development at single-cell resolution",2021,"Cell",0.75,"dataset","Visium","intestine",None,"biology"),
("The spatial landscape of lung pathology during COVID-19 progression",2021,"Nature",0.75,"dataset","IMC","lung","COVID-19","biology"),
("Immune cell topography predicts response to PD-1 blockade in cutaneous T cell lymphoma",2021,"Nature Communications",0.65,"dataset","CODEX",None,"cutaneous T-cell lymphoma","biology"),
("Transition to invasive breast cancer is associated with progressive changes in the structure and composition of tumor stroma",2022,"Cell",0.75,"dataset","MIBI-TOF",None,"ductal carcinoma in situ","biology"),
("Breast tumor microenvironment structures are associated with genomic features and clinical outcome",2022,"Nature Genetics",0.7,"dataset","IMC",None,"breast cancer","biology"),
("Cancer cell states recur across tumor types and form specific interactions with the tumor microenvironment",2022,"Nature Genetics",0.65,"dataset","Visium",None,"cancer","biology"),
("Single-cell spatial landscapes of the lung tumour immune microenvironment",2023,"Nature",0.75,"dataset","IMC",None,"lung adenocarcinoma","biology"),
("Multiplexed 3D atlas of state transitions and immune interaction in colorectal cancer",2023,"Cell",0.7,"dataset","CyCIF",None,"colorectal cancer","biology"),
("An atlas of healthy and injured cell states and niches in the human kidney",2023,"Nature",0.75,"dataset","Slide-seqV2","kidney",None,"biology"),
("Spatial atlas of the mouse central nervous system at molecular resolution",2023,"Nature",0.7,"dataset","STARmap PLUS","central nervous system",None,"biology"),
("The molecular cytoarchitecture of the adult mouse brain",2023,"Nature",0.75,"dataset","Slide-seqV2","brain",None,"biology"),
("Integrative spatial analysis reveals a multi-layered organization of glioblastoma",2024,"Cell",0.6,"dataset","Visium",None,"glioblastoma","biology"),
("Spatial transcriptomics reveals distinct and conserved tumor core and edge architectures that predict survival and targeted therapy response",2023,"Nature Communications",0.6,"dataset","Visium",None,"oral squamous cell carcinoma","biology"),
("Spatially resolved transcriptomics reveals the architecture of the tumor-microenvironment interface",2021,"Nature Communications",0.55,"dataset","Visium",None,"melanoma","biology"),
("Mapping the developing human immune system across organs",2022,"Science",0.65,"dataset","Visium",None,None,"biology"),
("A Map of Human Type 1 Diabetes Progression by Imaging Mass Cytometry",2019,"Cell Metabolism",0.75,"dataset","IMC","pancreas","type 1 diabetes mellitus","biology"),
("Spatial multi-omic map of human myocardial infarction",2022,"Nature",0.85,"dataset","Visium","heart","myocardial infarction","biology"),
("A Structured Tumor-Immune Microenvironment in Triple Negative Breast Cancer Revealed by Multiplexed Ion Beam Imaging",2018,"Cell",0.95,"dataset","MIBI-TOF",None,"triple-negative breast cancer","biology"),
],
"spatial omics / landmark technology first reports (cross-reference to platforms.jsonl)": [
("Visualization and analysis of gene expression in tissue sections by spatial transcriptomics",2016,"Science",0.95,"platform","Spatial Transcriptomics (ST)","olfactory bulb",None,"technology"),
("Spatially resolved, highly multiplexed RNA profiling in single cells",2015,"Science",0.95,"platform","MERFISH",None,None,"technology"),
("Slide-seq: A scalable technology for measuring genome-wide expression at high spatial resolution",2019,"Science",0.95,"platform","Slide-seq","brain",None,"technology"),
("Transcriptome-scale super-resolved imaging in tissues by RNA seqFISH+",2019,"Nature",0.95,"platform","seqFISH+","brain",None,"technology"),
("Three-dimensional intact-tissue sequencing of single-cell transcriptional states",2018,"Science",0.95,"platform","STARmap","visual cortex",None,"technology"),
("Highly multiplexed imaging of tumor tissues with subcellular resolution by mass cytometry",2014,"Nature Methods",0.95,"platform","IMC",None,"breast cancer","technology"),
("Deep Profiling of Mouse Splenic Architecture with CODEX Multiplexed Imaging",2018,"Cell",0.95,"platform","CODEX","spleen",None,"technology"),
("Spatiotemporal transcriptomic atlas of mouse organogenesis using DNA nanoball-patterned arrays",2022,"Cell",0.9,"platform","Stereo-seq","embryo",None,"technology"),
("High-Spatial-Resolution Multi-Omics Sequencing via Deterministic Barcoding in Tissue",2020,"Cell",0.9,"platform","DBiT-seq","embryo",None,"technology"),
("Deep Visual Proteomics defines single-cell identity and heterogeneity",2022,"Nature Biotechnology",0.85,"platform","Deep Visual Proteomics",None,"melanoma","technology"),
("Single-cell in situ RNA profiling by sequential hybridization",2014,"Nature Methods",0.9,"platform","seqFISH",None,None,"technology"),
("In situ sequencing for RNA analysis in preserved tissue and cells",2013,"Nature Methods",0.9,"platform","ISS",None,"breast cancer","technology"),
],
}
PMOD = {"IMC": "SP", "CODEX": "SP", "MIBI-TOF": "SP", "CyCIF": "SP", "Deep Visual Proteomics": "SP", "DBiT-seq": "MO"}
first = True
for scope, rows in G.items():
    r = Rec(scope)
    for (title, year, venue, conf, kind, plat, tissue, dis, ltype) in rows:
        pid = r.paper(title, year, kind, conf, venue)
        r.papers[-1]["landmark_type"] = ltype
        c = cl(conf)
        if plat:
            e = r.ent("Platform", plat, {"modality": MOD[PMOD.get(plat, "ST")]})
            r.rel("PROPOSES" if ltype == "technology" else "USES_PLATFORM", pid, e, c)
        if tissue:
            r.rel("STUDIES", pid, r.ent("Tissue", tissue), c)
        if dis:
            r.rel("STUDIES", pid, r.ent("Disease", dis), c)
    r.dump("papers_landmark.jsonl", "w" if first else "a")
    first = False
