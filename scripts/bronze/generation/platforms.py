from blib import *
# name, year, vendor/inventor, resolution, modality, readout, title, venue, conf, parents[(name, subtype, conf)]
GROUPS = {
"spatial transcriptomics / sequencing-based platforms": [
("Spatial Transcriptomics (ST)",2016,"Stahl, Lundeberg, Frisen (KTH/Karolinska); Spatial Transcriptomics AB","spot (100 um)","ST","sequencing","Visualization and analysis of gene expression in tissue sections by spatial transcriptomics","Science",0.95,[]),
("Visium",2019,"10x Genomics","spot (55 um)","ST","sequencing",None,None,0,[("Spatial Transcriptomics (ST)","extends","high")]),
("Visium HD",2024,"10x Genomics","subcellular bins (2 um)","ST","sequencing","High-definition spatial transcriptomic profiling of immune cell populations in colorectal cancer","Nature Genetics",0.55,[("Visium","extends","high")]),
("Slide-seq",2019,"Rodriques, Macosko, Chen (Broad Institute)","near-cellular beads (10 um)","ST","sequencing","Slide-seq: A scalable technology for measuring genome-wide expression at high spatial resolution","Science",0.95,[]),
("Slide-seqV2",2021,"Stickels, Macosko, Chen (Broad Institute)","near-cellular beads (10 um)","ST","sequencing","Highly sensitive spatial transcriptomics at near-cellular resolution with Slide-seqV2","Nature Biotechnology",0.9,[("Slide-seq","extends","high")]),
("Curio Seeker",2022,"Curio Bioscience","near-cellular beads (10 um)","ST","sequencing",None,None,0,[("Slide-seqV2","reimplements","medium")]),
("HDST",2019,"Vickovic, Regev, Stahl (Broad/KTH)","subcellular beads (2 um)","ST","sequencing","High-definition spatial transcriptomics for in situ tissue profiling","Nature Methods",0.9,[("Spatial Transcriptomics (ST)","adopts_component","low")]),
("DBiT-seq",2020,"Liu, Fan (Yale)","pixel (10-50 um)","MO","sequencing","High-Spatial-Resolution Multi-Omics Sequencing via Deterministic Barcoding in Tissue","Cell",0.9,[]),
("Stereo-seq",2022,"Chen A, Liao S, Xu X et al. (BGI); STOmics","subcellular DNB (~0.5 um centre-to-centre)","ST","sequencing","Spatiotemporal transcriptomic atlas of mouse organogenesis using DNA nanoball-patterned arrays","Cell",0.9,[]),
("Seq-Scope",2021,"Cho, Lee JH (University of Michigan)","subcellular (~0.6 um)","ST","sequencing","Microscopic examination of spatial transcriptome using Seq-Scope","Cell",0.85,[]),
("Pixel-seq",2022,"Fu X, Sun L, ... Lin X (Westlake?)","subcellular (~1 um)","ST","sequencing","Polony gels enable amplifiable DNA stamping and spatial transcriptomics of chronic pain","Cell",0.65,[]),
("sci-Space",2021,"Srivatsan, Trapnell, Shendure (UW)","single-cell (spatial barcode grid)","ST","sequencing","Embryo-scale, single-cell spatial transcriptomics","Science",0.75,[]),
("Slide-tags",2024,"Russell, Chen, Macosko (Broad)","single-nucleus","MO","sequencing","Slide-tags enables single-nucleus barcoding for multimodal spatial genomics","Nature",0.85,[("Slide-seqV2","adopts_component","medium")]),
("XYZeq",2021,"Lee Y, ... Ye CJ (UCSF)","single-cell (well grid ~500 um)","ST","sequencing","XYZeq: Spatially resolved single-cell RNA sequencing reveals expression heterogeneity in the tumor microenvironment","Science Advances",0.7,[]),
("GeoMx DSP",2019,"NanoString Technologies","region of interest","ST","sequencing","Multiplex digital spatial profiling of proteins and RNA in fixed tissue","Nature Biotechnology",0.85,[]),
("Tomo-seq",2014,"Junker, van Oudenaarden (Hubrecht)","section slices","ST","sequencing","Genome-wide RNA Tomography in the zebrafish embryo","Cell",0.85,[]),
("Geo-seq",2017,"Chen J, Jing N et al. (SIBCB)","LCM region","ST","sequencing","Spatial transcriptomic analysis of cryosectioned tissue samples with Geo-seq","Nature Protocols",0.7,[]),
("NICHE-seq",2017,"Medaglia, Amit (Weizmann)","photoactivated niche","RNA","sequencing","Spatial reconstruction of immune niches by combining photoactivatable reporters and scRNA-seq","Science",0.75,[]),
("ZipSeq",2020,"Hu KH, Krummel MF (UCSF)","user-defined regions","RNA","sequencing","ZipSeq: barcoding for real-time mapping of single cell transcriptomes","Nature Methods",0.55,[]),
("Open-ST",2024,"Schott, Rajewsky et al. (MDC Berlin)","subcellular (~0.6 um)","ST","sequencing","Open-ST: High-resolution spatial transcriptomics in 3D","Cell",0.55,[("Seq-Scope","adopts_component","low")]),
("SM-Omics",2022,"Vickovic et al. (NYGC/KTH)","spot","MO","sequencing","SM-Omics is an automated platform for high-throughput spatial multi-omics","Nature Communications",0.55,[("Spatial Transcriptomics (ST)","extends","medium")]),
("Light-Seq",2022,"Kishi, Yin P (Wyss)","light-selected cells","ST","sequencing","Light-Seq: light-directed in situ barcoding of biomolecules in tissue sections","Nature Methods",0.55,[]),
("Slide-seq 3D / Curio Trekker",2024,"Curio Bioscience","single-nucleus","ST","sequencing",None,None,0,[("Slide-tags","reimplements","low")]),
],
"spatial transcriptomics / imaging-based platforms": [
("smFISH",2008,"Raj, van Oudenaarden (MIT); earlier Femino/Singer 1998","subcellular (single molecule)","ST","imaging","Imaging individual mRNA molecules using multiple singly labeled probes","Nature Methods",0.9,[]),
("RNAscope",2012,"Advanced Cell Diagnostics (Bio-Techne)","subcellular","ST","imaging","RNAscope: a novel in situ RNA analysis platform for formalin-fixed, paraffin-embedded tissues","Journal of Molecular Diagnostics",0.85,[]),
("osmFISH",2018,"Codeluppi, Linnarsson (Karolinska)","subcellular","ST","imaging","Spatial organization of the somatosensory cortex revealed by osmFISH","Nature Methods",0.9,[("smFISH","extends","medium")]),
("seqFISH",2014,"Lubeck, Cai (Caltech)","subcellular","ST","imaging","Single-cell in situ RNA profiling by sequential hybridization","Nature Methods",0.9,[("smFISH","extends","medium")]),
("seqFISH+",2019,"Eng, Cai (Caltech)","subcellular (super-resolved)","ST","imaging","Transcriptome-scale super-resolved imaging in tissues by RNA seqFISH+","Nature",0.95,[("seqFISH","extends","high")]),
("MERFISH",2015,"Chen KH, Zhuang X (Harvard)","subcellular","ST","imaging","Spatially resolved, highly multiplexed RNA profiling in single cells","Science",0.95,[("smFISH","extends","medium")]),
("MERSCOPE",2021,"Vizgen","subcellular","ST","imaging",None,None,0,[("MERFISH","reimplements","high")]),
("ISS",2013,"Ke, Nilsson (Stockholm University)","subcellular","ST","imaging","In situ sequencing for RNA analysis in preserved tissue and cells","Nature Methods",0.9,[]),
("HybISS",2020,"Gyllborg, Nilsson (SciLifeLab)","subcellular","ST","imaging","Hybridization-based in situ sequencing (HybISS) for spatially resolved transcriptomics in human and mouse brain tissue","Nucleic Acids Research",0.75,[("ISS","extends","high")]),
("FISSEQ",2014,"Lee JH, Church GM (Harvard)","subcellular","ST","imaging","Highly multiplexed subcellular RNA sequencing in situ","Science",0.9,[]),
("BaristaSeq",2018,"Chen X, Zador A (CSHL)","subcellular","ST","imaging","Efficient in situ barcode sequencing using padlock probe-based BaristaSeq","Nucleic Acids Research",0.6,[("ISS","adopts_component","medium")]),
("STARmap",2018,"Wang X, Deisseroth K (Stanford)","subcellular (3D)","ST","imaging","Three-dimensional intact-tissue sequencing of single-cell transcriptional states","Science",0.95,[]),
("STARmap PLUS",2023,"Zeng H, Wang X (Broad)","subcellular","ST","imaging","Integrative in situ mapping of single-cell transcriptional states and tissue histopathology in a mouse model of Alzheimer's disease","Nature Neuroscience",0.7,[("STARmap","extends","high")]),
("RIBOmap",2023,"Zeng H, Wang X (Broad)","subcellular","ST","imaging","Spatially resolved single-cell translatomics at molecular resolution","Science",0.7,[("STARmap","adopts_component","high")]),
("ExSeq",2021,"Alon, Boyden ES (MIT)","nanoscale (expansion)","ST","imaging","Expansion sequencing: Spatially precise in situ transcriptomics in intact biological systems","Science",0.85,[("FISSEQ","adopts_component","medium")]),
("SABER-FISH",2019,"Kishi, Yin P (Wyss)","subcellular","ST","imaging","SABER amplifies FISH: enhanced multiplexed imaging of RNA and DNA in cells and tissues","Nature Methods",0.85,[]),
("split-FISH",2020,"Goh, Yeo, Shapiro? (A*STAR)","subcellular","ST","imaging","Highly specific multiplexed RNA imaging in tissues with split-FISH","Nature Methods",0.65,[]),
("EEL FISH",2023,"Borm, Linnarsson (Karolinska)","subcellular (2D projected)","ST","imaging","Scalable in situ single-cell profiling by electrophoretic capture of mRNA using EEL FISH","Nature Biotechnology",0.6,[]),
("Xenium",2023,"10x Genomics","subcellular","ST","imaging","High resolution mapping of the tumor microenvironment using integrated single-cell, spatial and in situ analysis","Nature Communications",0.75,[("ISS","adopts_component","low")]),
("CosMx SMI",2022,"NanoString Technologies (Bruker)","subcellular","MO","imaging","High-plex imaging of RNA and proteins at subcellular resolution in fixed tissue by spatial molecular imaging","Nature Biotechnology",0.85,[]),
("Molecular Cartography",2021,"Resolve Biosciences","subcellular","ST","imaging",None,None,0,[]),
("DNA microscopy",2019,"Weinstein, Regev, Zhang F (Broad)","optics-free inferred","ST","sequencing","DNA Microscopy: Optics-free Spatio-genetic Imaging by a Stand-Alone Chemical Reaction","Cell",0.8,[]),
("Stereo-seq (single-cell, STOmics C04)",2023,"BGI STOmics","subcellular","ST","sequencing",None,None,0,[("Stereo-seq","extends","low")]),
("CARTANA",2018,"CARTANA (acquired by 10x Genomics 2020)","subcellular","ST","imaging",None,None,0,[("ISS","reimplements","medium")]),
],
"spatial proteomics / imaging and mass-spectrometry platforms": [
("IMC",2014,"Giesen, Bodenmiller B (ETH/UZH); Fluidigm Hyperion (Standard BioTools)","subcellular (1 um)","SP","mass_spec","Highly multiplexed imaging of tumor tissues with subcellular resolution by mass cytometry","Nature Methods",0.95,[]),
("MIBI",2014,"Angelo, Bendall, Nolan (Stanford)","subcellular","SP","mass_spec","Multiplexed ion beam imaging of human breast tumors","Nature Medicine",0.9,[]),
("MIBI-TOF",2019,"Keren, Angelo (Stanford); Ionpath","subcellular","SP","mass_spec","MIBI-TOF: A multiplexed imaging platform relates cellular phenotypes and tissue structure","Science Advances",0.75,[("MIBI","extends","high")]),
("CODEX",2018,"Goltsev, Nolan GP (Stanford)","subcellular","SP","imaging","Deep Profiling of Mouse Splenic Architecture with CODEX Multiplexed Imaging","Cell",0.95,[]),
("PhenoCycler",2021,"Akoya Biosciences","subcellular","SP","imaging",None,None,0,[("CODEX","reimplements","high")]),
("CyCIF",2018,"Lin JR, Sorger PK (Harvard LSP)","subcellular","SP","imaging","Highly multiplexed immunofluorescence imaging of human tissues and tumors using t-CyCIF and conventional optical microscopes","eLife",0.85,[]),
("MxIF",2013,"Gerdes et al. (GE Global Research)","subcellular","SP","imaging","Highly multiplexed single-cell analysis of formalin-fixed, paraffin-embedded cancer tissue","PNAS",0.85,[]),
("Cell DIVE",2019,"GE Healthcare / Leica Microsystems","subcellular","SP","imaging",None,None,0,[("MxIF","reimplements","high")]),
("4i",2018,"Gut, Pelkmans L (UZH)","subcellular","SP","imaging","Multiplexed protein maps link subcellular organization to cellular states","Science",0.85,[]),
("Immuno-SABER",2019,"Saka, Yin P (Wyss)","subcellular","SP","imaging","Immuno-SABER enables highly multiplexed and amplified protein imaging in tissues","Nature Biotechnology",0.8,[("SABER-FISH","adopts_component","high")]),
("IBEX",2020,"Radtke, Germain RN (NIH)","subcellular","SP","imaging","IBEX: A versatile multiplex optical imaging approach for deep phenotyping and spatial analysis of cells in complex tissues","PNAS",0.8,[]),
("MICSSS",2017,"Remark, Gnjatic S (Mount Sinai)","single-cell (chromogenic)","SP","imaging","In-depth tissue profiling using multiplexed immunohistochemical consecutive staining on single slide","Science Immunology",0.7,[]),
("Opal multiplex IHC (Vectra/PhenoImager)",2014,"PerkinElmer / Akoya Biosciences","single-cell","SP","imaging",None,None,0,[]),
("COMET",2022,"Lunaphore Technologies","subcellular","SP","imaging",None,None,0,[]),
("MACSima (MICS)",2021,"Miltenyi Biotec","subcellular","SP","imaging",None,None,0,[]),
("Orion",2023,"RareCyte; Lin JR, Sorger PK","subcellular","SP","imaging","High-plex immunofluorescence imaging and traditional histology of the same tissue section for discovering image-based biomarkers","Nature Cancer",0.6,[]),
("Deep Visual Proteomics",2022,"Mund, Mann M (MPI Biochemistry)","single-cell (laser microdissected)","SP","mass_spec","Deep Visual Proteomics defines single-cell identity and heterogeneity","Nature Biotechnology",0.85,[]),
("MALDI-MSI",1997,"Caprioli RM (Vanderbilt); Bruker etc.","pixel (5-100 um)","SM","mass_spec","Molecular imaging of biological samples: localization of peptides and proteins using MALDI-TOF MS","Analytical Chemistry",0.85,[]),
("MALDI-2",2015,"Soltwisch, Dreisewerd K (Munster)","pixel (~5 um)","SM","mass_spec","Mass spectrometry imaging with laser-induced postionization","Science",0.75,[("MALDI-MSI","extends","high")]),
("DESI-MSI",2004,"Takats, Cooks RG (Purdue)","pixel (~50-200 um)","SM","mass_spec","Mass spectrometry sampling under ambient conditions with desorption electrospray ionization","Science",0.85,[]),
("SIMS imaging (NanoSIMS/ToF-SIMS)",2000,"various (Cameca, IONTOF)","subcellular","SM","mass_spec",None,None,0,[]),
("GeoMx DSP (protein)",2019,"NanoString Technologies","region of interest","SP","imaging",None,None,0,[("GeoMx DSP","extends","medium")]),
],
"spatial epigenomics and spatial multi-omics platforms": [
("spatial-ATAC-seq",2022,"Deng Y, Fan R (Yale)","pixel (20 um)","SE","sequencing","Spatial profiling of chromatin accessibility in mouse and human tissues","Nature",0.85,[("DBiT-seq","adopts_component","high")]),
("spatial-CUT&Tag",2022,"Deng Y, Fan R, Castelo-Branco G","pixel (20 um)","SE","sequencing","Spatial-CUT&Tag: Spatially resolved chromatin modification profiling at the cellular level","Science",0.85,[("DBiT-seq","adopts_component","high")]),
("spatial ATAC-RNA-seq / spatial CUT&Tag-RNA-seq",2023,"Zhang D, Fan R (Yale)","pixel (20 um)","MO","sequencing","Spatial epigenome-transcriptome co-profiling of mammalian tissues","Nature",0.7,[("spatial-ATAC-seq","extends","high")]),
("Spatial ATAC (solid-phase)",2023,"Llorens-Bobadilla, Frisen J (Karolinska)","spot","SE","sequencing","Solid-phase capture and profiling of open chromatin by spatial ATAC","Nature Biotechnology",0.6,[("Visium","adopts_component","medium")]),
("MISAR-seq",2023,"Jiang F, Peng G et al.","pixel","MO","sequencing","Simultaneous profiling of spatial gene expression and chromatin accessibility during mouse brain development","Nature Methods",0.55,[("DBiT-seq","adopts_component","medium")]),
("spatial CITE-seq",2023,"Liu Y, Fan R (Yale)","pixel (25 um)","MO","sequencing","High-plex protein and whole transcriptome co-mapping at cellular resolution with spatial CITE-seq","Nature Biotechnology",0.7,[("DBiT-seq","adopts_component","high")]),
("SPOTS",2023,"Ben-Chetrit, Landau DA (NYGC/Weill Cornell)","spot (55 um)","MO","sequencing","Integration of whole transcriptome spatial profiling with protein markers","Nature Biotechnology",0.65,[("Visium","adopts_component","high")]),
("DNA seqFISH+",2021,"Takei, Cai L (Caltech)","subcellular","SE","imaging","Integrated spatial genomics reveals global architecture of single nuclei","Nature",0.75,[("seqFISH+","adopts_component","high")]),
("Slide-DNA-seq",2021,"Zhao T, Chen F (Broad)","near-cellular","SE","sequencing","Spatial genomics enables multi-modal study of clonal heterogeneity in tissues","Nature",0.6,[("Slide-seq","adopts_component","high")]),
("Stereo-CITE-seq",2023,"BGI STOmics","subcellular","MO","sequencing",None,None,0,[("Stereo-seq","extends","low")]),
("Spatial transcriptomics + MALDI (SMA)",2023,"Vicari, Lundeberg J et al.","spot","MO","sequencing","Spatial multimodal analysis of transcriptomes and metabolomes in tissues","Nature Biotechnology",0.55,[("Visium","adopts_component","medium"),("MALDI-MSI","adopts_component","medium")]),
],
}
first = True
for scope, rows in GROUPS.items():
    r = Rec(scope)
    for (name, year, vendor, res, mod, readout, title, venue, conf, parents) in rows:
        eid = r.ent("Platform", name, {"modality": MOD[mod], "year": year, "vendor": vendor, "resolution": res, "readout": readout})
        if title:
            pid = r.paper(title, year, "platform", conf, venue)
            r.rel("PROPOSES", pid, eid, cl(conf))
        for pn, st, pc in parents:
            pe = r.ent("Platform", pn, {"modality": MOD[mod], "stub": True} if ("Platform", pn) not in r.emap else None)
            r.rel("DERIVED_FROM", eid, pe, pc, {"subtype": st})
    r.dump("platforms.jsonl", "w" if first else "a")
    first = False
