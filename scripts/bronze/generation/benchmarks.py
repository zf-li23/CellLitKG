from blib import *
# (title, year, venue, conf, tasks, methods(evaluated), top(list), compare_conf, note, kind:'Method'|'Platform', explicit pairs)
B = [
("Benchmarking spatial and single-cell transcriptomics integration methods for transcript distribution prediction and cell type deconvolution",2022,"Nature Methods",0.9,[DEC,IMP],
 ["cell2location","SpatialDWLS","RCTD","Stereoscope","SPOTlight","DestVI","STRIDE","Seurat v3","DSTG","Tangram","gimVI","SpaGE","LIGER","novoSpaRc","SpaOTsc","stPlus"],
 [],"medium","Deconvolution: cell2location, SpatialDWLS, RCTD ranked top; prediction of unmeasured genes: Tangram, gimVI, SpaGE ranked top.","Method",
 [("cell2location","Stereoscope","head_better"),("cell2location","SPOTlight","head_better"),("cell2location","DSTG","head_better"),("RCTD","SPOTlight","head_better"),("SpatialDWLS","SPOTlight","head_better"),
  ("Tangram","novoSpaRc","head_better"),("Tangram","SpaOTsc","head_better"),("gimVI","LIGER","head_better"),("SpaGE","LIGER","head_better"),("Tangram","Seurat v3","head_better")]),
("A comprehensive benchmarking with practical guidelines for cellular deconvolution of spatial transcriptomics",2023,"Nature Communications",0.6,[DEC],
 ["CARD","cell2location","Tangram","RCTD","SpatialDWLS","SPOTlight","Stereoscope","DestVI","STRIDE","DSTG","SpatialDecon","Seurat v3","Redeconve"],
 ["CARD","cell2location","Tangram"],"low","Reported CARD, cell2location and Tangram as overall top performers (recollection uncertain).","Method",[]),
("Spotless, a reproducible pipeline for benchmarking cell type deconvolution in spatial transcriptomics",2024,"eLife",0.65,[DEC],
 ["RCTD","cell2location","SpatialDWLS","Stereoscope","SPOTlight","DestVI","STRIDE","Tangram","Seurat v3","MuSiC","STdeconvolve","CARD"],
 ["RCTD","cell2location"],"medium","RCTD and cell2location most consistent; a simple NNLS baseline outperformed several methods; reference-free STdeconvolve not directly comparable.","Method",[]),
("A comprehensive comparison on cell-type composition inference for spatial transcriptomics data",2022,"Briefings in Bioinformatics",0.45,[DEC],
 ["CARD","cell2location","RCTD","SPOTlight","Stereoscope","SpatialDWLS","DestVI","STdeconvolve"],
 [],"low","Comparison of many deconvolution methods; I do not recall a clear ranking.","Method",[]),
("Benchmarking spatial clustering methods with spatially resolved transcriptomics data",2024,"Nature Methods",0.7,[DOM],
 ["BayesSpace","SpaGCN","STAGATE","GraphST","SEDR","CCST","DeepST","conST","SpaceFlow","stLearn","BASS","SpatialPCA","DR-SC","PRECAST","Giotto","Louvain/Leiden clustering"],
 [],"low","No single method best across datasets; graph-based deep learning (GraphST, STAGATE) and statistical (BASS, BayesSpace) methods often competitive; DLPFC ARI used widely.","Method",
 [("GraphST","CCST","head_better"),("STAGATE","stLearn","head_better"),("BayesSpace","Louvain/Leiden clustering","head_better"),("BASS","SpaGCN","mixed")]),
("Benchmarking clustering, alignment, and integration methods for spatial transcriptomics",2024,"Genome Biology",0.55,[DOM,ALIGN],
 ["GraphST","STAGATE","SpaGCN","BayesSpace","SEDR","PASTE","PASTE2","STAligner","SPIRAL","GPSA","PRECAST","DeepST","Harmony"],
 [],"low","Alignment: PASTE family strong on consecutive slices; integration: STAligner/GraphST competitive; results dataset-dependent.","Method",
 [("STAligner","Harmony","head_better"),("PASTE2","PASTE","mixed")]),
("Benchmarking cell-type clustering methods for spatially resolved transcriptomics data",2023,"Briefings in Bioinformatics",0.4,[DOM,ANN_T],
 ["BayesSpace","SpaGCN","STAGATE","BASS","Giotto","Louvain/Leiden clustering"],[],"low","Recollection very vague.","Method",[]),
("Evaluating spatially variable gene detection methods for spatial transcriptomics data",2024,"Genome Biology",0.55,[SVG],
 ["SpatialDE","SPARK","SPARK-X","nnSVG","SOMDE","sepal","MERINGUE","Moran's I","SpaGCN","scGCO","trendsceek","Giotto"],
 [],"low","Methods disagree substantially; SPARK-X and nnSVG scalable and reasonably accurate; Moran's I a strong simple baseline.","Method",
 [("SPARK-X","trendsceek","head_better"),("nnSVG","SpatialDE","head_better"),("Moran's I","SpatialDE","comparable")]),
("Disparities in spatially variable gene calling highlight the need for benchmarking spatial transcriptomics methods",2023,"Genome Biology",0.5,[SVG],
 ["SpatialDE","SPARK","SPARK-X","nnSVG","SOMDE","Giotto","Moran's I"],[],"low","Low overlap between SVG sets called by different methods.","Method",
 [("SPARK-X","SpatialDE","mixed")]),
("Comparison of methods and resources for cell-cell communication inference from single-cell RNA-Seq data",2022,"Nature Communications",0.85,[CCC],
 ["CellPhoneDB","CellChat","SingleCellSignalR","Connectome","NicheNet","iTALK","LIANA","CytoTalk"],
 [],"medium","Methods and ligand-receptor resources strongly influence predictions; low agreement between methods; motivates consensus (LIANA).","Method",
 [("CellPhoneDB","CellChat","mixed"),("CellChat","SingleCellSignalR","mixed"),("Connectome","iTALK","mixed")]),
("Evaluation of cell-cell interaction methods by integrating single-cell RNA sequencing data with spatial information",2022,"Genome Biology",0.7,[CCC],
 ["CellChat","CellPhoneDB","NicheNet","SingleCellSignalR","iTALK","Connectome","CytoTalk"],
 ["CellChat","CellPhoneDB","NicheNet"],"low","Using spatial co-localization as proxy truth, CellChat, CellPhoneDB, NicheNet and ICELLNET were recommended.","Method",[]),
("A comparison of single-cell trajectory inference methods",2019,"Nature Biotechnology",0.95,[TRAJ],
 ["Slingshot","PAGA","Monocle","Monocle 3","Diffusion pseudotime (DPT)"],
 ["Slingshot","PAGA"],"medium","dynverse: Slingshot, TSCAN, PAGA, Monocle among top depending on topology; no method best for all trajectories.","Method",[]),
("Benchmarking atlas-level data integration in single-cell genomics",2022,"Nature Methods",0.95,[ALIGN],
 ["scANVI","Scanorama","scVI","Harmony","Seurat v3","LIGER","BBKNN","MNN (fastMNN)"],
 ["scANVI","Scanorama","scVI"],"medium","scANVI, Scanorama, scVI and scGen performed well on complex tasks; Harmony good on simpler batch effects.","Method",
 [("scANVI","Seurat v3","head_better"),("scVI","LIGER","head_better"),("Harmony","Scanorama","mixed")]),
("A benchmark of batch-effect correction methods for single-cell RNA sequencing data",2020,"Genome Biology",0.9,[ALIGN],
 ["Harmony","LIGER","Seurat v3","Scanorama","MNN (fastMNN)","BBKNN","scVI"],
 ["Harmony","LIGER","Seurat v3"],"medium","Recommended Harmony (first, fast), LIGER and Seurat 3.","Method",[]),
("Zero-shot evaluation reveals limitations of single-cell foundation models",2025,"Genome Biology",0.55,["OTHER:Foundation Model Pretraining / Representation Learning",ANN_T],
 ["scGPT","Geneformer","scVI","Harmony"],[],"low","In zero-shot settings scGPT and Geneformer embeddings often underperform HVG selection, Harmony and scVI baselines.","Method",
 [("scVI","scGPT","head_better"),("scVI","Geneformer","head_better"),("Harmony","Geneformer","head_better")]),
("Nucleus segmentation across imaging experiments: the 2018 Data Science Bowl",2019,"Nature Methods",0.8,[SEG],
 ["U-Net"],[],"low","Kaggle competition; top solutions were U-Net / Mask R-CNN style deep networks.","Method",[]),
("Cellpose: a generalist algorithm for cellular segmentation",2021,"Nature Methods",0.95,[SEG],
 ["Cellpose","StarDist"],[],"high","Method paper with comparison: Cellpose outperformed StarDist and Mask R-CNN on generalist dataset.","Method",
 [("Cellpose","StarDist","head_better")]),
("Whole-cell segmentation of tissue images with human-level performance using large-scale data annotation and deep learning",2022,"Nature Biotechnology",0.9,[SEG],
 ["Mesmer (DeepCell)","Cellpose","StarDist","CellProfiler","ilastik"],[],"medium","Mesmer trained on TissueNet outperformed prior generalist models on tissue whole-cell segmentation.","Method",
 [("Mesmer (DeepCell)","Cellpose","head_better"),("Mesmer (DeepCell)","StarDist","head_better")]),
("Cell segmentation in imaging-based spatial transcriptomics",2022,"Nature Biotechnology",0.85,[SEG],
 ["Baysor","pciSeq","Cellpose","Watershed segmentation"],[],"medium","Baysor (molecule-based) improves over image/nucleus-based segmentation.","Method",
 [("Baysor","Watershed segmentation","head_better"),("Baysor","pciSeq","head_better")]),
("HEST-1k: A Dataset for Spatial Transcriptomics and Histology Image Analysis",2024,"NeurIPS Datasets and Benchmarks",0.7,[XMOD],
 ["UNI","CONCH","CTransPath","Phikon","Prov-GigaPath","Virchow","PLIP"],[],"low","HEST-Benchmark: pathology foundation models (UNI, Virchow, GigaPath) outperform older encoders (CTransPath) in predicting gene expression from H&E patches.","Method",
 [("UNI","CTransPath","head_better"),("Prov-GigaPath","PLIP","head_better")]),
("Systematic comparison of sequencing-based spatial transcriptomic methods",2024,"Nature Methods",0.5,[QC],
 ["Visium","Stereo-seq","Slide-seqV2","DBiT-seq","Seq-Scope","HDST"],[],"low","Platform comparison on standardized tissues (sensitivity, diffusion, resolution); trade-offs, no single winner.","Platform",
 [("Stereo-seq","Visium","mixed"),("Slide-seqV2","Visium","mixed")]),
("Systematic benchmarking of imaging spatial transcriptomics platforms in FFPE tissues",2025,"Nature Communications",0.35,[QC],
 ["Xenium","CosMx SMI","MERSCOPE"],[],"low","Commercial iST platforms compared on matched FFPE TMAs; Xenium generally higher transcript counts/specificity (low confidence).","Platform",
 [("Xenium","CosMx SMI","head_better"),("Xenium","MERSCOPE","mixed")]),
("Benchmarking of spatial transcriptomics platforms across six cancer types",2024,"bioRxiv",0.25,[QC],
 ["Xenium","CosMx SMI","Visium HD","Stereo-seq"],[],"low","Very uncertain recollection of a multi-platform cancer benchmark.","Platform",[]),
("Deep-learning-based gene perturbation effect prediction does not yet outperform simple linear baselines",2025,"Nature Methods",0.6,["OTHER:Perturbation Prediction"],
 ["scGPT","GEARS","scFoundation","Geneformer"],[],"low","Deep models (scGPT, GEARS, scFoundation) did not beat simple additive/linear baselines; baselines unnamed so no COMPARES edges.","Method",[]),
("Benchmarking computational integration methods for spatial transcriptomics data",2022,"Genome Biology",0.3,[ALIGN,IMP],
 ["Tangram","gimVI","SpaGE","Seurat v3","LIGER","novoSpaRc"],[],"low","Possibly a duplicate memory of the Li et al. 2022 Nat Methods benchmark.","Method",[]),
("Benchmarking cross-modal histology-to-gene-expression prediction methods",2025,None,0.2,[XMOD],
 ["ST-Net","HisToGene","Hist2ST","BLEEP","THItoGene"],[],"low","Title reconstructed; existence uncertain. Recollection: simple models often competitive; generalization across patients poor.","Method",[]),
]
first = True
MODMAP = {"Method": None}
for (title, year, venue, conf, tasks, meths, top, cc, note, et, pairs) in B:
    r = Rec("benchmark / " + " + ".join(tasks) + " / " + title[:60])
    pid = r.paper(title, year, "benchmark", conf, venue)
    r.papers[-1]["note"] = note
    tids = [r.task(t) for t in tasks]
    for t in tids:
        r.rel("PERFORMS_TASK", pid, t, cl(conf))
    ids = {}
    for m in meths:
        if et == "Method":
            ids[m] = r.ent("Method", m, {"kind": "software", "modalities": []})
            r.rel("USES_METHOD", pid, ids[m], cl(conf))
        else:
            ids[m] = r.ent("Platform", m, {"modality": MOD["ST"]})
            r.rel("USES_PLATFORM", pid, ids[m], cl(conf))
    for h in top:
        for t in meths:
            if t not in top:
                r.rel("COMPARES", ids[h], ids[t], cc, {"outcome": "head_better", "metric": None, "dataset": None, "task": tids[0], "source_paper": pid})
    for h, t, o in pairs:
        r.rel("COMPARES", ids[h], ids[t], cc, {"outcome": o, "metric": None, "dataset": None, "task": tids[0], "source_paper": pid})
    r.dump("benchmarks.jsonl", "w" if first else "a")
    first = False
