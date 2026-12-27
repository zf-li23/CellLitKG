import json,sys
INP='/home/zf-li23/BioLitKG/annotations/bronze/title_probe/input_part2.jsonl'
OUT='/home/zf-li23/BioLitKG/annotations/bronze/title_probe/title_part2.jsonl'
src={}
for l in open(INP):
    d=json.loads(l); src[d['pmid']]=d
MOD={'st':'Spatial Transcriptomics','sp':'Spatial Proteomics','sm':'Spatial Metabolomics','se':'Spatial Epigenomics',
 'sc':'scRNA-seq','sa':'scATAC-seq','hi':'Histology / Image','mo':'Multi-omics','pe':'Perturbation','tx':'Text'}
TASK={'SDI':'Spatial Domain Identification','SVG':'Spatially Variable Genes','DEC':'Cell-Type Deconvolution',
 'ANN':'Cell Type Annotation & Phenotyping','CCC':'Cell-Cell Communication & Interaction','NIC':'Niche & Microenvironment',
 'STAT':'Spatial Statistics','TRAJ':'Spatial Trajectory Inference','ALN':'Spatial Alignment & Integration',
 'MOI':'Multi-Omics Integration','XMP':'Cross-Modal Prediction','IMP':'Gene Imputation & Resolution Enhancement',
 'GRN':'Gene Regulation & Co-Expression','SEG':'Cell Segmentation','IMG':'Image Processing & Feature Extraction',
 '3D':'3D Reconstruction','MET':'Metabolic Mapping','BIO':'Biomarker & Prognosis','CLIN':'Clinical Response Prediction',
 'PANEL':'Antibody Panel Design & Validation','QC':'Preprocessing & QC','SIM':'Data Simulation','DE':'Differential Expression & Pathway Analysis'}
ORG={'H':'Homo sapiens','M':'Mus musculus','R':'Rattus norvegicus','Z':'Danio rerio','A':'Arabidopsis thaliana','D':'Drosophila melanogaster','Mm':'Macaca mulatta','Mf':'Macaca fascicularis','S':'Sus scrofa'}
CAT={'R':'Research','T':'Technology','B':'Benchmark','V':'Review','D':'Data Resource','Pr':'Protocol'}
SC={'c':'core','a':'applied','p':'peripheral'}
CF={'h':'high','m':'medium','l':'low'}
done=set()
try:
    for l in open(OUT):
        if l.strip(): done.add(json.loads(l)['pmid'])
except FileNotFoundError: pass
out=open(OUT,'a')
for line in open(sys.argv[1]):
    line=line.strip()
    if not line or line.startswith('#'): continue
    f=line.split('|')
    pmid,fam,cat,sc,orgs,nd=f[:6]; items=f[6] if len(f)>6 else ''
    if pmid in done: continue
    s=src[pmid]
    ents=[];rels=[]
    if sc!='p':
      for it in [x for x in items.split(';') if x.strip()]:
        p=it.split(':'); k=p[0]; eid=f'e{len(ents)+1}'
        if k=='p':
            ents.append({'id':eid,'type':'Platform','mention':p[1],'norm':p[1],'attrs':{'modality':MOD[p[2]]}})
            rels.append({'type':'PROPOSES' if len(p)>4 and p[4]=='pr' else 'USES_PLATFORM','head':'P','tail':eid,'evidence':None,'confidence':CF[p[3]]})
        elif k=='m':
            mods=[MOD[x] for x in p[3].split(',') if x]
            ents.append({'id':eid,'type':'Method','mention':p[1],'norm':p[1],'attrs':{'kind':{'sw':'software','md':'model','fm':'foundation_model','pl':'pipeline','mc':'method_class'}[p[2]],'modalities':mods}})
            rels.append({'type':'PROPOSES' if p[5]=='pr' else 'USES_METHOD','head':'P','tail':eid,'evidence':None,'confidence':CF[p[4]]})
        elif k=='t':
            n=TASK.get(p[1],p[1].replace('~','OTHER:',1))
            ents.append({'id':eid,'type':'AnalysisTask','mention':n,'norm':n})
            rels.append({'type':'PERFORMS_TASK','head':'P','tail':eid,'evidence':None,'confidence':CF[p[2]]})
        elif k in('ti','d'):
            ents.append({'id':eid,'type':'Tissue' if k=='ti' else 'Disease','mention':p[1],'norm':p[1]})
            rels.append({'type':'STUDIES','head':'P','tail':eid,'evidence':None,'confidence':CF[p[2]]})
        elif k=='ds':
            ents.append({'id':eid,'type':'Dataset','mention':p[1],'norm':p[1]})
            rels.append({'type':'PRODUCES_DATASET' if p[3]=='pr' else 'USES_DATASET','head':'P','tail':eid,'evidence':None,'confidence':CF[p[2]]})
        else: raise SystemExit('bad item '+it+' in '+pmid)
    rec={'record_type':'paper','schema_version':'v1','evidence_level':'title',
     'annotator':{'model':'claude-opus-5-5','prompt_version':'title-probe-v1','date':'2026-12-28'},
     'pmid':pmid,'doi':None,'title':s['title'],'pub_year':s['pub_year'],'pub_date':None,
     'category':CAT[cat],'in_scope':SC[sc],'organisms':[ORG.get(o,o).lstrip('~') for o in orgs.split(',') if o],
     'new_data':{'1':True,'0':False,'n':None}[nd],'familiarity':int(fam),'entities':ents,'relations':rels,
     'gold_priority':None,'gold_priority_detail':None}
    out.write(json.dumps(rec,ensure_ascii=False)+'\n'); done.add(pmid)
out.close()
