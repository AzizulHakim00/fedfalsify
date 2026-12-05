"""FedFalsify E06A: genuine client heterogeneity / identification benchmark.
All learner inputs are generated observations or local sufficient statistics.
Truth is reserved for generation and evaluation; assumption labels are declared estimands.
"""
import argparse, hashlib, json, os, pickle, platform, sys, zipfile, tempfile, io
from pathlib import Path
from itertools import product
import numpy as np
import pandas as pd
from scipy.stats import norm
from importlib.metadata import version

BUILD='E06A-IDENTIFICATION-V1'
PRIOR_SHA='ba96808ace176f40ba456ecd8f4851851d1ec259310deec48ba529605eab1ffa'
PACKAGES={'numpy':'2.1.3','pandas':'2.2.3','scipy':'1.16.3','python-dateutil':'2.9.0.post0','pytz':'2025.2','tzdata':'2025.2','six':'1.17.0'}
SEEDS=list(range(55001,55013)); REGIMES=['covariate_only','minority_sparse','mean_centered','reference_anchor','unconstrained','rank_alias']
TERMS=['1','x1','x2','x3','x1^2','x2^2','x1*x2','sin(x1)','cos(x2)']
P=len(TERMS); MARGIN=.05; ALPHA=.05; RANK_RTOL=1e-9; N=320
METHODS=['pooled_BIC','pooled_full','local_BIC','local_full','R0_gain_revision']
DECOMP=['mean','median','reference0','declared_guard']
ASSUMPTIONS={'covariate_only':'median','minority_sparse':'median','mean_centered':'mean','reference_anchor':'reference0','unconstrained':'none','rank_alias':'mean'}

def sha(b): return hashlib.sha256(b).hexdigest()
def canonical(x): return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def require(x,msg):
    if not x: raise RuntimeError(msg)
def atomic(p,b):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix=p.name+'.',dir=p.parent)
    try:
        with os.fdopen(fd,'wb') as f: f.write(b);f.flush();os.fsync(f.fileno())
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def js(p,obj):atomic(p,canonical(obj))
def read(p):return json.loads(Path(p).read_bytes())
def lock(p,obj):
    if p.exists():require(read(p)==obj,'Frozen file differs: '+str(p))
    else:js(p,obj)
def verify_archive(path):
    b=Path(path).read_bytes();require(sha(b)==PRIOR_SHA,'Wrong E05-E archive SHA256')
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        names=z.namelist();require(len(names)==len(set(names)) and z.testzip() is None,'Bad ZIP')
        man=json.loads(z.read('evidence_sha256.json'));present=[n for n in names if n!='evidence_sha256.json']
        require(len(present)==138 and len(man)==725,'Unexpected manifest counts')
        require(all(n in man and sha(z.read(n))==man[n] for n in present),'Prior evidence member mismatch')
        st=json.loads(z.read('logs/status.json'));require(st['state']=='COMPLETE' and st['E05E_completed']==192 and st['result_rows']==3072 and st['engineering_pass'],'Prior incomplete')
        old=set()
        for n in names:
            if n.endswith('protocols/conditions.json'):
                data=json.loads(z.read(n))
                if isinstance(data,list):old.update(int(x['seed']) for x in data if isinstance(x,dict) and 'seed' in x)
        require(not old.intersection(SEEDS+[55991,55992,55993,55994,55995,55996]),'Seed collision')
        return {'archive_sha256':sha(b),'included_verified':len(present),'manifest_entries':len(man),'omitted':len(man)-len(present),'previous_seeds':sorted(old),'status':st}
def conditions():
    out=[]
    for i,s in enumerate(SEEDS):
        for j,r in enumerate(REGIMES):
            for overlap,noise in product(['common','shifted'],[.10,.30]):
                # paired overlap/noise within seed and regime; balanced across seed clusters
                c={'seed':s,'regime':r,'overlap':overlap,'noise':noise,'K':[4,8,16][(i+j)%3],'balance':['balanced','imbalanced'][(i+j)%2]}
                c['id']='E06_'+sha(canonical(c))[:20];out.append(c)
    return out

def phi(x):
    a,b,c=x.T
    return np.column_stack([np.ones(len(x)),a,b,c,a*a,b*b,a*b,np.sin(a),np.cos(b)])
def make_truth(c,rng):
    k=c['K'];r=c['regime'];f=np.array([.3,1.1,0.,-.65,0.,.5,.65,0.,.75]);g=np.zeros((k,P))
    if r in ('minority_sparse','unconstrained','rank_alias'):
        for t in [1,2,4,7,8]:
            ids=rng.choice(k,size=max(1,k//2-1),replace=False)
            g[ids,t]=rng.choice([-1.,1.],len(ids))*rng.uniform(.35,.85,len(ids))
        if r=='rank_alias':g-=g.mean(axis=0)
    elif r=='mean_centered':
        for t in [1,2,4,7]:
            vals=rng.uniform(.35,.85,k//2);g[:,t]=rng.permutation(np.r_[vals,-vals])
    elif r=='reference_anchor':
        for t in [1,2,4,7]:g[1:,t]=rng.uniform(.35,.85,k-1)
    return f,g

def stats(X,y):return X.T@X,X.T@y,float(y@y),len(y)
def solve(G,h):return np.linalg.lstsq(G,h,rcond=RANK_RTOL**2)[0]
def design_rank(X):
    s=np.linalg.svd(X,compute_uv=False);return int(np.sum(s>s[0]*RANK_RTOL)),float(s[0]/s[-1]) if s[-1]>s[0]*RANK_RTOL else None

def bic_fit(G,h,yy,n):
    # deterministic forward BIC using only sufficient statistics, intercept forced
    def fit(cols):
        q=G[np.ix_(cols,cols)];v=h[cols];b=np.linalg.pinv(q,rcond=1e-12)@v
        s=max(yy-2*b@v+b@q@b,1e-12);return n*np.log(s/n)+len(cols)*np.log(n),b
    cols=[0];score,b=fit(cols)
    while len(cols)<P:
        options=[(fit(cols+[j])[0],j) for j in range(1,P) if j not in cols]
        best,j=min(options)
        if best>=score-1e-10:break
        cols.append(j);score,b=fit(cols)
    out=np.zeros(P);out[cols]=b;return out

def local_packet(X,y,Xi,yi):
    # client-side only: raw observations stay in this function's local simulation
    G,h,yy,n=stats(X,y);rank,cond=design_rank(X)
    b=np.linalg.lstsq(X,y,rcond=RANK_RTOL)[0];s= np.linalg.lstsq(Xi,yi,rcond=RANK_RTOL)[0]
    ri,ci=design_rank(Xi);se=None
    if ri==P:
        inv=np.linalg.inv(Xi.T@Xi);lev=np.einsum('ij,jk,ik->i',Xi,inv,Xi)
        if np.max(lev)<1-1e-8:
            w=((yi-Xi@s)/(1-lev))**2;cov=inv@(Xi.T@(Xi*w[:,None]))@inv
            se=np.sqrt(np.maximum(np.diag(cov),0))
    return {'G':G,'h':h,'yy':yy,'n':n,'full':b,'bic':bic_fit(G,h,yy,n),'rank':rank,'cond':cond,'infer':s,'infer_rank':ri,'infer_cond':ci,'se':se}

def data_for(c):
    # Independent random streams: no noise rescaling based on pooled outcomes.
    seed=np.random.SeedSequence([c['seed'],REGIMES.index(c['regime'])])
    rng=np.random.default_rng(seed.spawn(1)[0]);f,g=make_truth(c,rng);k=c['K'];theta=f+g
    packs=[];rev=[];tests=[];alt_error=0.;alt=np.zeros(P);alt[2]=.6;alt[7]=-.4
    for i,ss in enumerate(seed.spawn(k)):
        rr=np.random.default_rng(ss);n=N if c['balance']=='balanced' else [160,240,400,480][i%4]
        mu=np.zeros(3) if c['overlap']=='common' else np.array([1.1*np.cos(2*np.pi*i/k),1.1*np.sin(2*np.pi*i/k),.4*(-1)**i])
        def design(n,common=False):
            x=rr.normal(size=(n,3))*.9+(0 if common else mu)
            if c['regime']=='rank_alias' and i==0 and not common:x[:,1]=x[:,0]
            return phi(x)
        X=design(n);truth=X@theta[i];y=truth+rr.normal(size=n)*c['noise']*2.0
        nt=int(.6*n);nv=int(.2*n);p=local_packet(X[:nt],y[:nt],X[nt+nv:],y[nt+nv:]);packs.append(p)
        rev.append((X[nt:nt+nv],y[nt:nt+nv]));Xt=design(256);Xc=design(256,True);tests.append((Xt,Xt@theta[i],Xc,Xc@theta[i]))
        if c['regime']=='unconstrained':
            alt_error=max(alt_error,float(np.max(np.abs(X@(f+alt+g[i]-alt)-truth))))
    return f,g,packs,rev,tests,alt_error

def revision(pooled,local,rev):
    # C0-inspired extension, NOT the frozen E05 C0 algorithm: same gain threshold,
    # paired normal lower bound, no structural complexity cap, no client guard.
    ds=[];sse0=0.;sse1=0.;worst=-1e100;vv=0.;nt=0
    for i,(X,y) in enumerate(rev):
        a=(y-X@pooled[i])**2;b=(y-X@local[i])**2;d=.99*a-b
        ds.append(float(d.sum()));vv+=len(d)*float(np.var(d,ddof=1));nt+=len(d)
        sse0+=float(a.sum());sse1+=float(b.sum());worst=max(worst,float((b.sum()-a.sum())/max(a.sum(),1e-12)))
    gain=(sse0-sse1)/max(sse0,1e-12);lcb=(sum(ds)-norm.ppf(.95)*np.sqrt(vv))/nt
    return {'accepted':bool(gain>=.01 and lcb>0),'gain':float(gain),'lcb':float(lcb),'worst_client_loss':float(worst)}
def decomposition(b,kind):
    s={'mean':lambda:np.mean(b,axis=0),'median':lambda:np.median(b,axis=0),'reference0':lambda:b[0].copy()}[kind]()
    return s,b-s

def propagated(lo,hi,kind):
    # simultaneous client coefficient intervals imply simultaneous bounds for
    # these fixed deterministic functionals, conditional on local CI validity.
    if kind=='mean':
        sl=lo.mean(axis=0);sh=hi.mean(axis=0);k=len(lo)
        dl=(1-1/k)*lo-(hi.sum(axis=0)-hi)/k;dh=(1-1/k)*hi-(lo.sum(axis=0)-lo)/k
    elif kind=='reference0':
        sl=lo[0];sh=hi[0];dl=lo-sh;dh=hi-sl;dl[0]=0;dh[0]=0
    else:
        sl=np.median(lo,axis=0);sh=np.median(hi,axis=0);dl=lo-sh;dh=hi-sl
    return np.r_[sl[None,:],dl],np.r_[sh[None,:],dh]
def support(v):return np.abs(v)>MARGIN

def metrics(pred,t):
    a=support(pred[...,1:]);b=support(t[...,1:]);tp=int(np.sum(a&b));fp=int(np.sum(a&~b));fn=int(np.sum(~a&b))
    return {'exact':int(np.array_equal(a,b)),'tp':tp,'fp':fp,'fn':fn,'coef_rmse':float(np.sqrt(np.mean((pred-t)**2)))}
def certificate(lo,hi,t):
    a=(lo[...,1:]>MARGIN)|(hi[...,1:]< -MARGIN);zero=(lo[...,1:]>=-MARGIN)&(hi[...,1:]<=MARGIN);b=support(t[...,1:])
    return {'cert_tp':int(np.sum(a&b)),'cert_fp':int(np.sum(a&~b)),'cert_fn':int(np.sum(~a&b)),'cert_set_exact':int(np.array_equal(a,b)),'resolved_all':int(np.all(a|zero)),'strict_exact':int(np.array_equal(a,b) and np.all(a|zero)),'coverage_all':int(np.all((lo<=t+1e-10)&(hi>=t-1e-10))),'unresolved':int(np.sum(~(a|zero)))}

def run(c):
    f,g,pk,rev,tests,ae=data_for(c);k=c['K'];r=c['regime'];theta=f+g;T=np.r_[f[None,:],g];base=dict(c)
    G=sum(p['G'] for p in pk);h=sum(p['h'] for p in pk);yy=sum(p['yy'] for p in pk);n=sum(p['n'] for p in pk)
    PB=np.tile(bic_fit(G,h,yy,n),(k,1));PF=np.tile(solve(G,h),(k,1));LB=np.stack([p['bic'] for p in pk]);LF=np.stack([p['full'] for p in pk]);rv=revision(PB,LB,rev)
    preds=[PB,PF,LB,LF,LB if rv['accepted'] else PB];pr=[];arr={};rank_ok=all(p['rank']==P and p['infer_rank']==P and p['se'] is not None for p in pk)
    for method,b in zip(METHODS,preds):
        ep=[];ec=[];ref=[];refc=[]
        for i,(X,y,Xc,yc) in enumerate(tests):
            yp=X@b[i];ypc=Xc@b[i];ep.append(float(np.mean((yp-y)**2)));ec.append(float(np.mean((ypc-yc)**2)));ref.append(float(np.var(y)));refc.append(float(np.var(yc)));arr[method+'_client_'+str(i)]=yp;arr[method+'_common_'+str(i)]=ypc
        pr.append(dict(base,method=method,mse=float(np.mean(ep)),common_mse=float(np.mean(ec)),nmse=float(np.sum(ep)/max(sum(ref),1e-12)),common_nmse=float(np.sum(ec)/max(sum(refc),1e-12)),worst_client_mse=max(ep),theta_rmse=float(np.sqrt(np.mean((b-theta)**2))),**rv))
    B=np.stack([p['infer'] for p in pk]);Lo=Hi=None;hetero=None;local_cover=None
    if rank_ok:
        z=norm.ppf(1-ALPHA/(2*k*P));se=np.stack([p['se'] for p in pk]);Lo=B-z*se;Hi=B+z*se
        # pairwise coefficient contrasts, conservative interval subtraction
        hetero=bool(np.any((Lo[:,None,:]-Hi[None,:,:]>MARGIN)|(Hi[:,None,:]-Lo[None,:,:]<-MARGIN)))
        local_cover=int(np.all((Lo<=theta)&(Hi>=theta)))
    rr=[];terms=[]
    for method in DECOMP:
        kind=ASSUMPTIONS[r] if method=='declared_guard' else method
        abstain=kind=='none' or (method=='declared_guard' and not rank_ok)
        identified=(r not in ['unconstrained','rank_alias'])
        assumption_valid=(kind==ASSUMPTIONS[r] or r=='covariate_only') and identified
        row=dict(base,method=method,estimand=kind,assumption_valid=bool(assumption_valid),identified=identified,rank_ok=rank_ok,abstain=abstain)
        if not abstain:
            s,d=decomposition(LF,kind);est=np.r_[s[None,:],d]
            # compare alternative conventions against generating truth ONLY in identifiable regimes;
            # also evaluate each convention against its own explicitly defined target.
            if identified:
                row.update(metrics(est,T));row['shared_exact']=metrics(est[0],T[0])['exact'];row['deviation_exact']=metrics(est[1:],T[1:])['exact']
            if r!='rank_alias':
                own_s,own_d=decomposition(theta,kind);own=np.r_[own_s[None,:],own_d];row.update({'own_'+a:v for a,v in metrics(est,own).items()})
            if rank_ok:
                l,u=propagated(Lo,Hi,kind)
                if identified:row.update(certificate(l,u,T))
                if r!='rank_alias':row.update({'own_'+a:v for a,v in certificate(l,u,own).items()})
                si,di=decomposition(B,kind);infer_est=np.r_[si[None,:],di]
                for i in range(k+1):
                    for j,t in enumerate(TERMS):
                        terms.append(dict(base,method=method,estimand=kind,component='shared' if i==0 else 'client_'+str(i-1),term=t,training_estimate=float(est[i,j]),inference_estimate=float(infer_est[i,j]),lower=float(l[i,j]),upper=float(u[i,j]),truth=float(T[i,j]),truth_eligible=identified,declared='supported' if l[i,j]>MARGIN or u[i,j]<-MARGIN else 'negligible' if l[i,j]>=-MARGIN and u[i,j]<=MARGIN else 'unresolved'))
        rr.append(row)
    # Truth only in evaluation: rank deficiency / assumption not inferred from labels.
    meta=dict(base,declared_assumption=ASSUMPTIONS[r],all_local_full_rank=rank_ok,rank_min=min(p['rank'] for p in pk),inference_rank_min=min(p['infer_rank'] for p in pk),max_finite_condition=max((p['cond'] or 0) for p in pk),heterogeneity_detected=hetero,heterogeneity_truth=bool(np.any(np.ptp(theta,axis=0)>MARGIN)),local_simultaneous_coverage=local_cover,ambiguity_prediction_difference=ae if r=='unconstrained' else None,ambiguity_shared_shift=.6 if r=='unconstrained' else None,ambiguity_alternative_shared_support_changes=int(np.sum(support(f)!=support(f+np.array([0.,0.,.6,0.,0.,0.,0.,-.4,0.])))) if r=='unconstrained' else None,**rv)
    # Numerical payload accounting for Gram, RHS, y'y, n, coefficient estimates and SE;
    # not actual network traffic or a privacy guarantee.
    meta['illustrative_summary_bytes']=int(k*8*(P*P+P+2+P+P+P))
    bundle={'condition':c,'terms':TERMS,'prediction_coefficients':dict(zip(METHODS,preds)),'local_train':LF,'local_inference':B,'local_ci_low':Lo,'local_ci_high':Hi,'truth_shared_eval_only':f,'truth_deviation_eval_only':g}
    return {'prediction':pr,'decomposition':rr,'intervals':terms,'diagnostic':meta},bundle,arr

def encode_model(x):return pickle.dumps(x,protocol=5)
def encode_npz(x):
    b=io.BytesIO();np.savez_compressed(b,**x);return b.getvalue()
def commit(root,c,rows,bundle,arr):
    cid=c['id'];mp=root/'models'/f'{cid}.pkl';ap=root/'predictions'/f'{cid}.npz';cp=root/'checkpoints'/f'{cid}.json'
    require(not cp.exists(),'Refusing overwrite committed checkpoint')
    atomic(mp,encode_model(bundle));atomic(ap,encode_npz(arr));js(cp,{'condition':c,'rows':rows,'model_sha':sha(mp.read_bytes()),'pred_sha':sha(ap.read_bytes()),'protocol_sha':sha((root/'protocols/protocol.json').read_bytes())})
def restore(root,c):
    cid=c['id'];p=root/'checkpoints'/f'{cid}.json';d=read(p)
    require(d['condition']==c and d['protocol_sha']==sha((root/'protocols/protocol.json').read_bytes()),'Checkpoint provenance mismatch '+cid)
    require(sha((root/'models'/f'{cid}.pkl').read_bytes())==d['model_sha'] and sha((root/'predictions'/f'{cid}.npz').read_bytes())==d['pred_sha'],'Corrupt checkpoint payload '+cid)
    require(len(d['rows']['prediction'])==5 and len(d['rows']['decomposition'])==4,'Incomplete checkpoint '+cid)
    return d['rows']
def compare(a,b):
    if isinstance(a,dict):return isinstance(b,dict) and a.keys()==b.keys() and all(compare(a[k],b[k]) for k in a)
    if isinstance(a,list):return isinstance(b,list) and len(a)==len(b) and all(compare(x,y) for x,y in zip(a,b))
    if isinstance(a,float):return isinstance(b,(float,int)) and np.isclose(a,b,rtol=1e-8,atol=1e-10)
    return a==b

def replay(root,cs,done):
    selected=[c for c in cs if c['id'] in done][:4];checks=[]
    for c in selected:
        rows,_,arr=run(c);require(compare(rows,done[c['id']]),'Replay metric mismatch '+c['id'])
        with np.load(root/'predictions'/f"{c['id']}.npz",allow_pickle=False) as z:
            require(set(z.files)==set(arr) and all(np.allclose(z[n],arr[n],rtol=1e-8,atol=1e-10) for n in arr),'Replay prediction mismatch')
        checks.append(c['id'])
    js(root/'logs/replay_latest.json',{'state':'PASS','conditions':checks,'rtol':1e-8,'atol':1e-10})

def preflight():
    # Actual simulator/learner smoke on six independent engineering seeds.
    tests={};cs=conditions();require(len(cs)==288 and len({c['id'] for c in cs})==288,'matrix');tests['matrix']='PASS'
    require(not set(SEEDS)&set(range(11001,12000)),'protected');tests['protected']='PASS'
    for i,r in enumerate(REGIMES):
        c=dict(seed=55991+i,regime=r,overlap='shifted',noise=.3,K=4,balance='balanced',id='engineering_'+r)
        f,g,pk,_,_,ae=data_for(c);theta=f+g
        if r=='minority_sparse':require(np.allclose(np.median(theta,axis=0),f),'median assumption')
        if r in ['mean_centered','rank_alias']:require(np.allclose(theta.mean(axis=0),f),'mean assumption')
        if r=='reference_anchor':require(np.allclose(theta[0],f),'reference assumption')
        if r=='covariate_only':require(np.allclose(g,0),'covariate-only')
        if r=='unconstrained':require(ae<1e-12,'counterexample')
        rows,b,arr=run(c);guard=rows['decomposition'][-1]
        require(guard['abstain']==(r in ['unconstrained','rank_alias']),'guard expected '+r)
        if r=='rank_alias':require(not rows['diagnostic']['all_local_full_rank'],'alias rank')
        require(all(np.isfinite(x).all() for x in arr.values()),'finite predictions')
        require(len(rows['prediction'])==5 and len(rows['decomposition'])==4,'record count')
        tests['scenario_'+r]='PASS'
    # bound propagation encloses deterministic functionals of any coefficient vector in box
    rng=np.random.default_rng(19);lo=rng.normal(size=(4,P));hi=lo+rng.uniform(.1,2,size=lo.shape)
    for kind in DECOMP[:-1]:
        l,u=propagated(lo,hi,kind)
        for j in range(30):
            b=rng.uniform(lo,hi);s,d=decomposition(b,kind);v=np.r_[s[None,:],d];require(np.all(l<=v+1e-12) and np.all(v<=u+1e-12),'propagation')
    tests['interval_propagation']='PASS'
    # noiseless exact local fit and BIC with sufficient statistics
    X=phi(rng.normal(size=(320,3)));b=np.zeros(P);b[[0,1,6]]=[.5,1.2,.8];y=X@b
    p=local_packet(X[:192],y[:192],X[192:],y[192:]);require(np.allclose(p['full'],b,atol=1e-8) and np.allclose(p['bic'],b,atol=1e-8),'local fit');tests['sufficient_statistics']='PASS'
    return tests

def render(root,done,state):
    vals=list(done.values());p=pd.DataFrame([x for v in vals for x in v['prediction']]);d=pd.DataFrame([x for v in vals for x in v['decomposition']]);q=pd.DataFrame([v['diagnostic'] for v in vals]);t=pd.DataFrame([x for v in vals for x in v['intervals']]);tables=root/'tables'
    for name,df in [('prediction_cases',p),('decomposition_cases',d),('diagnostic_cases',q),('coefficient_intervals',t)]:atomic(tables/(name+'.csv'),df.to_csv(index=False).encode())
    html=f'<h2>{BUILD} | {state}</h2><p>{len(done)}/288 conditions committed</p>'
    if len(p):
        ps=p.groupby(['regime','method'],sort=True).agg(n=('id','size'),mean_NMSE=('nmse','mean'),common_NMSE=('common_nmse','mean'),worst_client_MSE=('worst_client_mse','mean'),theta_RMSE=('theta_rmse','mean')).reset_index()
        # Explicit denominators: unconditional declaration coverage vs conditional coverage.
        summaries=[]
        for (regime,method),a in d.groupby(['regime','method']):
            row={'regime':regime,'method':method,'n':len(a),'abstain_n':int(a.abstain.sum()),'rank_ok_n':int(a.rank_ok.sum()),'assumption_valid_n':int(a.assumption_valid.sum())}
            for key in ['exact','shared_exact','deviation_exact','own_exact','cert_set_exact','strict_exact','coverage_all','own_coverage_all','own_cert_set_exact']:
                if key in a:row[key+'_n']=int(a[key].count());row[key+'_pct']=float(a[key].mean()*100) if a[key].count() else None
            for key in ['tp','fp','fn','cert_tp','cert_fp','cert_fn','unresolved']:
                if key in a:row[key]=int(a[key].sum())
            if 'cert_tp' in row:
                row['cert_precision']=100*row['cert_tp']/max(row['cert_tp']+row['cert_fp'],1) if row['cert_tp']+row['cert_fp'] else None
                row['cert_recall']=100*row['cert_tp']/max(row['cert_tp']+row['cert_fn'],1) if row['cert_tp']+row['cert_fn'] else None
            summaries.append(row)
        ds=pd.DataFrame(summaries)
        qs=q.groupby('regime').agg(n=('id','size'),rank_ok_n=('all_local_full_rank','sum'),hetero_estimable=('heterogeneity_detected','count'),hetero_detected=('heterogeneity_detected','sum'),hetero_truth=('heterogeneity_truth','sum'),coverage_n=('local_simultaneous_coverage','sum'),coverage_estimable=('local_simultaneous_coverage','count'),max_ambiguity_error=('ambiguity_prediction_difference','max')).reset_index()
        strata=p.groupby(['regime','overlap','noise','method']).agg(n=('id','size'),mean_NMSE=('nmse','mean'),common_NMSE=('common_nmse','mean'),worst_client_MSE=('worst_client_mse','mean')).reset_index()
        for name,df in [('prediction_summary',ps),('prediction_strata',strata),('decomposition_summary',ds),('diagnostic_summary',qs)]:atomic(tables/(name+'.csv'),df.to_csv(index=False).encode())
        # Paired bootstrap over seed clusters, descriptive only; equal conditions per seed when complete.
        contrasts=[];rng=np.random.default_rng(550099)
        for r,a in p.groupby('regime'):
            for endpoint in ['nmse','common_nmse','worst_client_mse']:
                w=a.pivot(index=['seed','id'],columns='method',values=endpoint)
                for method in METHODS[1:]:
                    delta=w[method]-w['pooled_BIC'];cluster=delta.groupby(level=0).mean().to_numpy();ci=[None,None]
                    if len(cluster)>=2:
                        boot=cluster[rng.integers(0,len(cluster),(10000,len(cluster)))].mean(axis=1);ci=np.quantile(boot,[.025,.975]).tolist()
                    contrasts.append({'regime':r,'endpoint':endpoint,'contrast':method+' - pooled_BIC','n':len(delta),'seed_clusters':len(cluster),'delta':float(delta.mean()),'ci_low':ci[0],'ci_high':ci[1]})
        atomic(tables/'paired_prediction_contrasts.csv',pd.DataFrame(contrasts).to_csv(index=False).encode())
        dc=[]
        if 'exact' in d:
            for r,a in d[d.identified].groupby('regime'):
                for endpoint in ['exact','shared_exact','deviation_exact','coef_rmse','cert_set_exact','coverage_all']:
                    if endpoint not in a:continue
                    w=a.pivot(index=['seed','id'],columns='method',values=endpoint)
                    for method in ['median','reference0','declared_guard']:
                        if method not in w or 'mean' not in w:continue
                        delta=(w[method]-w['mean']).dropna();cl=delta.groupby(level=0).mean().to_numpy();ci=[None,None]
                        if len(cl)>=2:ci=np.quantile(cl[rng.integers(0,len(cl),(10000,len(cl)))].mean(axis=1),[.025,.975]).tolist()
                        if len(delta):dc.append({'regime':r,'endpoint':endpoint,'contrast':method+' - mean','n':len(delta),'seed_clusters':len(cl),'delta':float(delta.mean()),'ci_low':ci[0],'ci_high':ci[1]})
        atomic(tables/'paired_decomposition_contrasts.csv',pd.DataFrame(dc).to_csv(index=False).encode())
        html+='<h3>Predictive results</h3>'+ps.round(5).to_html(index=False)+'<h3>Identification and ambiguity</h3>'+qs.round(8).to_html(index=False)+'<h3>Declared-estimand results (eligible denominators)</h3>'+ds[ds.method=='declared_guard'].round(3).to_html(index=False)
    html+='<p>Development only. New simulator, not a rerun of frozen C0. Declared assumptions are not learned from data. HC3 normal/Bonferroni intervals approximate; no causal/privacy guarantee.</p>'
    atomic(root/'logs/live.html',html.encode());live=os.environ.get('E06_LIVE');
    if live:atomic(Path(live),html.encode())
    print(f'{state}: {len(done)}/288',flush=True)

def export(root):
    # Manifest all scientific files, compact ZIP excludes large model/prediction/checkpoint files and original archive.
    fs=[p for p in root.rglob('*') if p.is_file() and p.relative_to(root).parts[0] in ['models','predictions','checkpoints','protocols','source','tables','logs','engineering_preflight'] and not p.name.endswith('.tmp')]
    man={str(p.relative_to(root)):sha(p.read_bytes()) for p in fs};js(root/'evidence_sha256.json',man)
    out=root/'FedFalsify_E06A_Final_Tables.zip';tmp=root/'FedFalsify_E06A_Final_Tables.zip.tmp'
    with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for p in sorted(fs):
            if p.relative_to(root).parts[0] not in ['models','predictions','checkpoints']:z.write(p,str(p.relative_to(root)))
        z.write(root/'evidence_sha256.json','evidence_sha256.json')
    with zipfile.ZipFile(tmp) as z:
        require(z.testzip() is None and all(sha(z.read(n))==man[n] for n in z.namelist() if n!='evidence_sha256.json'),'export mismatch')
    os.replace(tmp,out);print('Export complete:',out,flush=True)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',required=True);ap.add_argument('--archive',required=True);ap.add_argument('--limit',type=int);ap.add_argument('--preflight-only',action='store_true');args=ap.parse_args();root=Path(args.root);root.mkdir(parents=True,exist_ok=True)
    require(args.limit is None or args.limit>0,'limit');require(platform.python_version()=='3.13.16' and all(version(k)==v for k,v in PACKAGES.items()),'Pinned environment mismatch')
    source=Path(__file__).read_bytes();require(sha(source)==os.environ.get('E06_SOURCE_SHA'),'Worker fingerprint mismatch')
    cs=conditions();prior=verify_archive(args.archive);lock(root/'protocols/prior_archive.json',prior);lock(root/'protocols/conditions.json',cs)
    lock(root/'protocols/protocol.json',{'build':BUILD,'source_sha':sha(source),'prior_sha':PRIOR_SHA,'conditions_sha':sha(canonical(cs)),'terms':TERMS,'margin':MARGIN,'alpha':ALPHA,'rank_rtol':RANK_RTOL,'nominal_n':N,'methods':METHODS,'decompositions':DECOMP,'assumptions':ASSUMPTIONS,'environment':{'python':platform.python_version(),'packages':PACKAGES,'machine':platform.machine()},'bootstrap':10000,'support_excludes_intercept':True,'split':[.6,.2,.2]});atomic(root/'source/executed_worker.py',source)
    tests=preflight();lock(root/'engineering_preflight/PASS.json',tests);print('E00 PASS',tests,flush=True)
    done={};ids={c['id'] for c in cs};require(all(p.stem in ids for p in (root/'checkpoints').glob('*.json')),'Unexpected checkpoint')
    for c in cs:
        if (root/'checkpoints'/f"{c['id']}.json").exists():done[c['id']]=restore(root,c)
    if done:replay(root,cs,done)
    if args.preflight_only:render(root,done,'PREFLIGHT_ONLY');return
    new=0
    for c in cs:
        if c['id'] in done:continue
        if args.limit is not None and new>=args.limit:break
        rows,b,arr=run(c);commit(root,c,rows,b,arr);done[c['id']]=restore(root,c);new+=1
        if len(done)==4:replay(root,cs,done)
        if new%8==0 or new==1:render(root,done,'RUNNING')
    state='COMPLETE' if len(done)==len(cs) else 'PAUSED';render(root,done,state);js(root/'logs/status.json',{'state':state,'completed':len(done),'total':len(cs),'prediction_rows':5*len(done),'decomposition_rows':4*len(done),'engineering_pass':True})
    if state=='COMPLETE':export(root)
if __name__=='__main__':main()
