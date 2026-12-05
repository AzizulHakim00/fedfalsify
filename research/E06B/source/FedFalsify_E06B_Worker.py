A_SOURCE = '"""FedFalsify E06A: genuine client heterogeneity / identification benchmark.\nAll learner inputs are generated observations or local sufficient statistics.\nTruth is reserved for generation and evaluation; assumption labels are declared estimands.\n"""\nimport argparse, hashlib, json, os, pickle, platform, sys, zipfile, tempfile, io\nfrom pathlib import Path\nfrom itertools import product\nimport numpy as np\nimport pandas as pd\nfrom scipy.stats import norm\nfrom importlib.metadata import version\n\nBUILD=\'E06A-IDENTIFICATION-V1\'\nPRIOR_SHA=\'ba96808ace176f40ba456ecd8f4851851d1ec259310deec48ba529605eab1ffa\'\nPACKAGES={\'numpy\':\'2.1.3\',\'pandas\':\'2.2.3\',\'scipy\':\'1.16.3\',\'python-dateutil\':\'2.9.0.post0\',\'pytz\':\'2025.2\',\'tzdata\':\'2025.2\',\'six\':\'1.17.0\'}\nSEEDS=list(range(55001,55013)); REGIMES=[\'covariate_only\',\'minority_sparse\',\'mean_centered\',\'reference_anchor\',\'unconstrained\',\'rank_alias\']\nTERMS=[\'1\',\'x1\',\'x2\',\'x3\',\'x1^2\',\'x2^2\',\'x1*x2\',\'sin(x1)\',\'cos(x2)\']\nP=len(TERMS); MARGIN=.05; ALPHA=.05; RANK_RTOL=1e-9; N=320\nMETHODS=[\'pooled_BIC\',\'pooled_full\',\'local_BIC\',\'local_full\',\'R0_gain_revision\']\nDECOMP=[\'mean\',\'median\',\'reference0\',\'declared_guard\']\nASSUMPTIONS={\'covariate_only\':\'median\',\'minority_sparse\':\'median\',\'mean_centered\':\'mean\',\'reference_anchor\':\'reference0\',\'unconstrained\':\'none\',\'rank_alias\':\'mean\'}\n\ndef sha(b): return hashlib.sha256(b).hexdigest()\ndef canonical(x): return json.dumps(x,sort_keys=True,separators=(\',\',\':\'),allow_nan=False).encode()\ndef require(x,msg):\n    if not x: raise RuntimeError(msg)\ndef atomic(p,b):\n    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)\n    fd,tmp=tempfile.mkstemp(prefix=p.name+\'.\',dir=p.parent)\n    try:\n        with os.fdopen(fd,\'wb\') as f: f.write(b);f.flush();os.fsync(f.fileno())\n        os.replace(tmp,p)\n    finally:\n        if os.path.exists(tmp):os.unlink(tmp)\ndef js(p,obj):atomic(p,canonical(obj))\ndef read(p):return json.loads(Path(p).read_bytes())\ndef lock(p,obj):\n    if p.exists():require(read(p)==obj,\'Frozen file differs: \'+str(p))\n    else:js(p,obj)\ndef verify_archive(path):\n    b=Path(path).read_bytes();require(sha(b)==PRIOR_SHA,\'Wrong E05-E archive SHA256\')\n    with zipfile.ZipFile(io.BytesIO(b)) as z:\n        names=z.namelist();require(len(names)==len(set(names)) and z.testzip() is None,\'Bad ZIP\')\n        man=json.loads(z.read(\'evidence_sha256.json\'));present=[n for n in names if n!=\'evidence_sha256.json\']\n        require(len(present)==138 and len(man)==725,\'Unexpected manifest counts\')\n        require(all(n in man and sha(z.read(n))==man[n] for n in present),\'Prior evidence member mismatch\')\n        st=json.loads(z.read(\'logs/status.json\'));require(st[\'state\']==\'COMPLETE\' and st[\'E05E_completed\']==192 and st[\'result_rows\']==3072 and st[\'engineering_pass\'],\'Prior incomplete\')\n        old=set()\n        for n in names:\n            if n.endswith(\'protocols/conditions.json\'):\n                data=json.loads(z.read(n))\n                if isinstance(data,list):old.update(int(x[\'seed\']) for x in data if isinstance(x,dict) and \'seed\' in x)\n        require(not old.intersection(SEEDS+[55991,55992,55993,55994,55995,55996]),\'Seed collision\')\n        return {\'archive_sha256\':sha(b),\'included_verified\':len(present),\'manifest_entries\':len(man),\'omitted\':len(man)-len(present),\'previous_seeds\':sorted(old),\'status\':st}\ndef conditions():\n    out=[]\n    for i,s in enumerate(SEEDS):\n        for j,r in enumerate(REGIMES):\n            for overlap,noise in product([\'common\',\'shifted\'],[.10,.30]):\n                # paired overlap/noise within seed and regime; balanced across seed clusters\n                c={\'seed\':s,\'regime\':r,\'overlap\':overlap,\'noise\':noise,\'K\':[4,8,16][(i+j)%3],\'balance\':[\'balanced\',\'imbalanced\'][(i+j)%2]}\n                c[\'id\']=\'E06_\'+sha(canonical(c))[:20];out.append(c)\n    return out\n\ndef phi(x):\n    a,b,c=x.T\n    return np.column_stack([np.ones(len(x)),a,b,c,a*a,b*b,a*b,np.sin(a),np.cos(b)])\ndef make_truth(c,rng):\n    k=c[\'K\'];r=c[\'regime\'];f=np.array([.3,1.1,0.,-.65,0.,.5,.65,0.,.75]);g=np.zeros((k,P))\n    if r in (\'minority_sparse\',\'unconstrained\',\'rank_alias\'):\n        for t in [1,2,4,7,8]:\n            ids=rng.choice(k,size=max(1,k//2-1),replace=False)\n            g[ids,t]=rng.choice([-1.,1.],len(ids))*rng.uniform(.35,.85,len(ids))\n        if r==\'rank_alias\':g-=g.mean(axis=0)\n    elif r==\'mean_centered\':\n        for t in [1,2,4,7]:\n            vals=rng.uniform(.35,.85,k//2);g[:,t]=rng.permutation(np.r_[vals,-vals])\n    elif r==\'reference_anchor\':\n        for t in [1,2,4,7]:g[1:,t]=rng.uniform(.35,.85,k-1)\n    return f,g\n\ndef stats(X,y):return X.T@X,X.T@y,float(y@y),len(y)\ndef solve(G,h):return np.linalg.lstsq(G,h,rcond=RANK_RTOL**2)[0]\ndef design_rank(X):\n    s=np.linalg.svd(X,compute_uv=False);return int(np.sum(s>s[0]*RANK_RTOL)),float(s[0]/s[-1]) if s[-1]>s[0]*RANK_RTOL else None\n\ndef bic_fit(G,h,yy,n):\n    # deterministic forward BIC using only sufficient statistics, intercept forced\n    def fit(cols):\n        q=G[np.ix_(cols,cols)];v=h[cols];b=np.linalg.pinv(q,rcond=1e-12)@v\n        s=max(yy-2*b@v+b@q@b,1e-12);return n*np.log(s/n)+len(cols)*np.log(n),b\n    cols=[0];score,b=fit(cols)\n    while len(cols)<P:\n        options=[(fit(cols+[j])[0],j) for j in range(1,P) if j not in cols]\n        best,j=min(options)\n        if best>=score-1e-10:break\n        cols.append(j);score,b=fit(cols)\n    out=np.zeros(P);out[cols]=b;return out\n\ndef local_packet(X,y,Xi,yi):\n    # client-side only: raw observations stay in this function\'s local simulation\n    G,h,yy,n=stats(X,y);rank,cond=design_rank(X)\n    b=np.linalg.lstsq(X,y,rcond=RANK_RTOL)[0];s= np.linalg.lstsq(Xi,yi,rcond=RANK_RTOL)[0]\n    ri,ci=design_rank(Xi);se=None\n    if ri==P:\n        inv=np.linalg.inv(Xi.T@Xi);lev=np.einsum(\'ij,jk,ik->i\',Xi,inv,Xi)\n        if np.max(lev)<1-1e-8:\n            w=((yi-Xi@s)/(1-lev))**2;cov=inv@(Xi.T@(Xi*w[:,None]))@inv\n            se=np.sqrt(np.maximum(np.diag(cov),0))\n    return {\'G\':G,\'h\':h,\'yy\':yy,\'n\':n,\'full\':b,\'bic\':bic_fit(G,h,yy,n),\'rank\':rank,\'cond\':cond,\'infer\':s,\'infer_rank\':ri,\'infer_cond\':ci,\'se\':se}\n\ndef data_for(c):\n    # Independent random streams: no noise rescaling based on pooled outcomes.\n    seed=np.random.SeedSequence([c[\'seed\'],REGIMES.index(c[\'regime\'])])\n    rng=np.random.default_rng(seed.spawn(1)[0]);f,g=make_truth(c,rng);k=c[\'K\'];theta=f+g\n    packs=[];rev=[];tests=[];alt_error=0.;alt=np.zeros(P);alt[2]=.6;alt[7]=-.4\n    for i,ss in enumerate(seed.spawn(k)):\n        rr=np.random.default_rng(ss);n=N if c[\'balance\']==\'balanced\' else [160,240,400,480][i%4]\n        mu=np.zeros(3) if c[\'overlap\']==\'common\' else np.array([1.1*np.cos(2*np.pi*i/k),1.1*np.sin(2*np.pi*i/k),.4*(-1)**i])\n        def design(n,common=False):\n            x=rr.normal(size=(n,3))*.9+(0 if common else mu)\n            if c[\'regime\']==\'rank_alias\' and i==0 and not common:x[:,1]=x[:,0]\n            return phi(x)\n        X=design(n);truth=X@theta[i];y=truth+rr.normal(size=n)*c[\'noise\']*2.0\n        nt=int(.6*n);nv=int(.2*n);p=local_packet(X[:nt],y[:nt],X[nt+nv:],y[nt+nv:]);packs.append(p)\n        rev.append((X[nt:nt+nv],y[nt:nt+nv]));Xt=design(256);Xc=design(256,True);tests.append((Xt,Xt@theta[i],Xc,Xc@theta[i]))\n        if c[\'regime\']==\'unconstrained\':\n            alt_error=max(alt_error,float(np.max(np.abs(X@(f+alt+g[i]-alt)-truth))))\n    return f,g,packs,rev,tests,alt_error\n\ndef revision(pooled,local,rev):\n    # C0-inspired extension, NOT the frozen E05 C0 algorithm: same gain threshold,\n    # paired normal lower bound, no structural complexity cap, no client guard.\n    ds=[];sse0=0.;sse1=0.;worst=-1e100;vv=0.;nt=0\n    for i,(X,y) in enumerate(rev):\n        a=(y-X@pooled[i])**2;b=(y-X@local[i])**2;d=.99*a-b\n        ds.append(float(d.sum()));vv+=len(d)*float(np.var(d,ddof=1));nt+=len(d)\n        sse0+=float(a.sum());sse1+=float(b.sum());worst=max(worst,float((b.sum()-a.sum())/max(a.sum(),1e-12)))\n    gain=(sse0-sse1)/max(sse0,1e-12);lcb=(sum(ds)-norm.ppf(.95)*np.sqrt(vv))/nt\n    return {\'accepted\':bool(gain>=.01 and lcb>0),\'gain\':float(gain),\'lcb\':float(lcb),\'worst_client_loss\':float(worst)}\ndef decomposition(b,kind):\n    s={\'mean\':lambda:np.mean(b,axis=0),\'median\':lambda:np.median(b,axis=0),\'reference0\':lambda:b[0].copy()}[kind]()\n    return s,b-s\n\ndef propagated(lo,hi,kind):\n    # simultaneous client coefficient intervals imply simultaneous bounds for\n    # these fixed deterministic functionals, conditional on local CI validity.\n    if kind==\'mean\':\n        sl=lo.mean(axis=0);sh=hi.mean(axis=0);k=len(lo)\n        dl=(1-1/k)*lo-(hi.sum(axis=0)-hi)/k;dh=(1-1/k)*hi-(lo.sum(axis=0)-lo)/k\n    elif kind==\'reference0\':\n        sl=lo[0];sh=hi[0];dl=lo-sh;dh=hi-sl;dl[0]=0;dh[0]=0\n    else:\n        sl=np.median(lo,axis=0);sh=np.median(hi,axis=0);dl=lo-sh;dh=hi-sl\n    return np.r_[sl[None,:],dl],np.r_[sh[None,:],dh]\ndef support(v):return np.abs(v)>MARGIN\n\ndef metrics(pred,t):\n    a=support(pred[...,1:]);b=support(t[...,1:]);tp=int(np.sum(a&b));fp=int(np.sum(a&~b));fn=int(np.sum(~a&b))\n    return {\'exact\':int(np.array_equal(a,b)),\'tp\':tp,\'fp\':fp,\'fn\':fn,\'coef_rmse\':float(np.sqrt(np.mean((pred-t)**2)))}\ndef certificate(lo,hi,t):\n    a=(lo[...,1:]>MARGIN)|(hi[...,1:]< -MARGIN);zero=(lo[...,1:]>=-MARGIN)&(hi[...,1:]<=MARGIN);b=support(t[...,1:])\n    return {\'cert_tp\':int(np.sum(a&b)),\'cert_fp\':int(np.sum(a&~b)),\'cert_fn\':int(np.sum(~a&b)),\'cert_set_exact\':int(np.array_equal(a,b)),\'resolved_all\':int(np.all(a|zero)),\'strict_exact\':int(np.array_equal(a,b) and np.all(a|zero)),\'coverage_all\':int(np.all((lo<=t+1e-10)&(hi>=t-1e-10))),\'unresolved\':int(np.sum(~(a|zero)))}\n\ndef run(c):\n    f,g,pk,rev,tests,ae=data_for(c);k=c[\'K\'];r=c[\'regime\'];theta=f+g;T=np.r_[f[None,:],g];base=dict(c)\n    G=sum(p[\'G\'] for p in pk);h=sum(p[\'h\'] for p in pk);yy=sum(p[\'yy\'] for p in pk);n=sum(p[\'n\'] for p in pk)\n    PB=np.tile(bic_fit(G,h,yy,n),(k,1));PF=np.tile(solve(G,h),(k,1));LB=np.stack([p[\'bic\'] for p in pk]);LF=np.stack([p[\'full\'] for p in pk]);rv=revision(PB,LB,rev)\n    preds=[PB,PF,LB,LF,LB if rv[\'accepted\'] else PB];pr=[];arr={};rank_ok=all(p[\'rank\']==P and p[\'infer_rank\']==P and p[\'se\'] is not None for p in pk)\n    for method,b in zip(METHODS,preds):\n        ep=[];ec=[];ref=[];refc=[]\n        for i,(X,y,Xc,yc) in enumerate(tests):\n            yp=X@b[i];ypc=Xc@b[i];ep.append(float(np.mean((yp-y)**2)));ec.append(float(np.mean((ypc-yc)**2)));ref.append(float(np.var(y)));refc.append(float(np.var(yc)));arr[method+\'_client_\'+str(i)]=yp;arr[method+\'_common_\'+str(i)]=ypc\n        pr.append(dict(base,method=method,mse=float(np.mean(ep)),common_mse=float(np.mean(ec)),nmse=float(np.sum(ep)/max(sum(ref),1e-12)),common_nmse=float(np.sum(ec)/max(sum(refc),1e-12)),worst_client_mse=max(ep),theta_rmse=float(np.sqrt(np.mean((b-theta)**2))),**rv))\n    B=np.stack([p[\'infer\'] for p in pk]);Lo=Hi=None;hetero=None;local_cover=None\n    if rank_ok:\n        z=norm.ppf(1-ALPHA/(2*k*P));se=np.stack([p[\'se\'] for p in pk]);Lo=B-z*se;Hi=B+z*se\n        # pairwise coefficient contrasts, conservative interval subtraction\n        hetero=bool(np.any((Lo[:,None,:]-Hi[None,:,:]>MARGIN)|(Hi[:,None,:]-Lo[None,:,:]<-MARGIN)))\n        local_cover=int(np.all((Lo<=theta)&(Hi>=theta)))\n    rr=[];terms=[]\n    for method in DECOMP:\n        kind=ASSUMPTIONS[r] if method==\'declared_guard\' else method\n        abstain=kind==\'none\' or (method==\'declared_guard\' and not rank_ok)\n        identified=(r not in [\'unconstrained\',\'rank_alias\'])\n        assumption_valid=(kind==ASSUMPTIONS[r] or r==\'covariate_only\') and identified\n        row=dict(base,method=method,estimand=kind,assumption_valid=bool(assumption_valid),identified=identified,rank_ok=rank_ok,abstain=abstain)\n        if not abstain:\n            s,d=decomposition(LF,kind);est=np.r_[s[None,:],d]\n            # compare alternative conventions against generating truth ONLY in identifiable regimes;\n            # also evaluate each convention against its own explicitly defined target.\n            if identified:\n                row.update(metrics(est,T));row[\'shared_exact\']=metrics(est[0],T[0])[\'exact\'];row[\'deviation_exact\']=metrics(est[1:],T[1:])[\'exact\']\n            if r!=\'rank_alias\':\n                own_s,own_d=decomposition(theta,kind);own=np.r_[own_s[None,:],own_d];row.update({\'own_\'+a:v for a,v in metrics(est,own).items()})\n            if rank_ok:\n                l,u=propagated(Lo,Hi,kind)\n                if identified:row.update(certificate(l,u,T))\n                if r!=\'rank_alias\':row.update({\'own_\'+a:v for a,v in certificate(l,u,own).items()})\n                si,di=decomposition(B,kind);infer_est=np.r_[si[None,:],di]\n                for i in range(k+1):\n                    for j,t in enumerate(TERMS):\n                        terms.append(dict(base,method=method,estimand=kind,component=\'shared\' if i==0 else \'client_\'+str(i-1),term=t,training_estimate=float(est[i,j]),inference_estimate=float(infer_est[i,j]),lower=float(l[i,j]),upper=float(u[i,j]),truth=float(T[i,j]),truth_eligible=identified,declared=\'supported\' if l[i,j]>MARGIN or u[i,j]<-MARGIN else \'negligible\' if l[i,j]>=-MARGIN and u[i,j]<=MARGIN else \'unresolved\'))\n        rr.append(row)\n    # Truth only in evaluation: rank deficiency / assumption not inferred from labels.\n    meta=dict(base,declared_assumption=ASSUMPTIONS[r],all_local_full_rank=rank_ok,rank_min=min(p[\'rank\'] for p in pk),inference_rank_min=min(p[\'infer_rank\'] for p in pk),max_finite_condition=max((p[\'cond\'] or 0) for p in pk),heterogeneity_detected=hetero,heterogeneity_truth=bool(np.any(np.ptp(theta,axis=0)>MARGIN)),local_simultaneous_coverage=local_cover,ambiguity_prediction_difference=ae if r==\'unconstrained\' else None,ambiguity_shared_shift=.6 if r==\'unconstrained\' else None,ambiguity_alternative_shared_support_changes=int(np.sum(support(f)!=support(f+np.array([0.,0.,.6,0.,0.,0.,0.,-.4,0.])))) if r==\'unconstrained\' else None,**rv)\n    # Numerical payload accounting for Gram, RHS, y\'y, n, coefficient estimates and SE;\n    # not actual network traffic or a privacy guarantee.\n    meta[\'illustrative_summary_bytes\']=int(k*8*(P*P+P+2+P+P+P))\n    bundle={\'condition\':c,\'terms\':TERMS,\'prediction_coefficients\':dict(zip(METHODS,preds)),\'local_train\':LF,\'local_inference\':B,\'local_ci_low\':Lo,\'local_ci_high\':Hi,\'truth_shared_eval_only\':f,\'truth_deviation_eval_only\':g}\n    return {\'prediction\':pr,\'decomposition\':rr,\'intervals\':terms,\'diagnostic\':meta},bundle,arr\n\ndef encode_model(x):return pickle.dumps(x,protocol=5)\ndef encode_npz(x):\n    b=io.BytesIO();np.savez_compressed(b,**x);return b.getvalue()\ndef commit(root,c,rows,bundle,arr):\n    cid=c[\'id\'];mp=root/\'models\'/f\'{cid}.pkl\';ap=root/\'predictions\'/f\'{cid}.npz\';cp=root/\'checkpoints\'/f\'{cid}.json\'\n    require(not cp.exists(),\'Refusing overwrite committed checkpoint\')\n    atomic(mp,encode_model(bundle));atomic(ap,encode_npz(arr));js(cp,{\'condition\':c,\'rows\':rows,\'model_sha\':sha(mp.read_bytes()),\'pred_sha\':sha(ap.read_bytes()),\'protocol_sha\':sha((root/\'protocols/protocol.json\').read_bytes())})\ndef restore(root,c):\n    cid=c[\'id\'];p=root/\'checkpoints\'/f\'{cid}.json\';d=read(p)\n    require(d[\'condition\']==c and d[\'protocol_sha\']==sha((root/\'protocols/protocol.json\').read_bytes()),\'Checkpoint provenance mismatch \'+cid)\n    require(sha((root/\'models\'/f\'{cid}.pkl\').read_bytes())==d[\'model_sha\'] and sha((root/\'predictions\'/f\'{cid}.npz\').read_bytes())==d[\'pred_sha\'],\'Corrupt checkpoint payload \'+cid)\n    require(len(d[\'rows\'][\'prediction\'])==5 and len(d[\'rows\'][\'decomposition\'])==4,\'Incomplete checkpoint \'+cid)\n    return d[\'rows\']\ndef compare(a,b):\n    if isinstance(a,dict):return isinstance(b,dict) and a.keys()==b.keys() and all(compare(a[k],b[k]) for k in a)\n    if isinstance(a,list):return isinstance(b,list) and len(a)==len(b) and all(compare(x,y) for x,y in zip(a,b))\n    if isinstance(a,float):return isinstance(b,(float,int)) and np.isclose(a,b,rtol=1e-8,atol=1e-10)\n    return a==b\n\ndef replay(root,cs,done):\n    selected=[c for c in cs if c[\'id\'] in done][:4];checks=[]\n    for c in selected:\n        rows,_,arr=run(c);require(compare(rows,done[c[\'id\']]),\'Replay metric mismatch \'+c[\'id\'])\n        with np.load(root/\'predictions\'/f"{c[\'id\']}.npz",allow_pickle=False) as z:\n            require(set(z.files)==set(arr) and all(np.allclose(z[n],arr[n],rtol=1e-8,atol=1e-10) for n in arr),\'Replay prediction mismatch\')\n        checks.append(c[\'id\'])\n    js(root/\'logs/replay_latest.json\',{\'state\':\'PASS\',\'conditions\':checks,\'rtol\':1e-8,\'atol\':1e-10})\n\ndef preflight():\n    # Actual simulator/learner smoke on six independent engineering seeds.\n    tests={};cs=conditions();require(len(cs)==288 and len({c[\'id\'] for c in cs})==288,\'matrix\');tests[\'matrix\']=\'PASS\'\n    require(not set(SEEDS)&set(range(11001,12000)),\'protected\');tests[\'protected\']=\'PASS\'\n    for i,r in enumerate(REGIMES):\n        c=dict(seed=55991+i,regime=r,overlap=\'shifted\',noise=.3,K=4,balance=\'balanced\',id=\'engineering_\'+r)\n        f,g,pk,_,_,ae=data_for(c);theta=f+g\n        if r==\'minority_sparse\':require(np.allclose(np.median(theta,axis=0),f),\'median assumption\')\n        if r in [\'mean_centered\',\'rank_alias\']:require(np.allclose(theta.mean(axis=0),f),\'mean assumption\')\n        if r==\'reference_anchor\':require(np.allclose(theta[0],f),\'reference assumption\')\n        if r==\'covariate_only\':require(np.allclose(g,0),\'covariate-only\')\n        if r==\'unconstrained\':require(ae<1e-12,\'counterexample\')\n        rows,b,arr=run(c);guard=rows[\'decomposition\'][-1]\n        require(guard[\'abstain\']==(r in [\'unconstrained\',\'rank_alias\']),\'guard expected \'+r)\n        if r==\'rank_alias\':require(not rows[\'diagnostic\'][\'all_local_full_rank\'],\'alias rank\')\n        require(all(np.isfinite(x).all() for x in arr.values()),\'finite predictions\')\n        require(len(rows[\'prediction\'])==5 and len(rows[\'decomposition\'])==4,\'record count\')\n        tests[\'scenario_\'+r]=\'PASS\'\n    # bound propagation encloses deterministic functionals of any coefficient vector in box\n    rng=np.random.default_rng(19);lo=rng.normal(size=(4,P));hi=lo+rng.uniform(.1,2,size=lo.shape)\n    for kind in DECOMP[:-1]:\n        l,u=propagated(lo,hi,kind)\n        for j in range(30):\n            b=rng.uniform(lo,hi);s,d=decomposition(b,kind);v=np.r_[s[None,:],d];require(np.all(l<=v+1e-12) and np.all(v<=u+1e-12),\'propagation\')\n    tests[\'interval_propagation\']=\'PASS\'\n    # noiseless exact local fit and BIC with sufficient statistics\n    X=phi(rng.normal(size=(320,3)));b=np.zeros(P);b[[0,1,6]]=[.5,1.2,.8];y=X@b\n    p=local_packet(X[:192],y[:192],X[192:],y[192:]);require(np.allclose(p[\'full\'],b,atol=1e-8) and np.allclose(p[\'bic\'],b,atol=1e-8),\'local fit\');tests[\'sufficient_statistics\']=\'PASS\'\n    return tests\n\ndef render(root,done,state):\n    vals=list(done.values());p=pd.DataFrame([x for v in vals for x in v[\'prediction\']]);d=pd.DataFrame([x for v in vals for x in v[\'decomposition\']]);q=pd.DataFrame([v[\'diagnostic\'] for v in vals]);t=pd.DataFrame([x for v in vals for x in v[\'intervals\']]);tables=root/\'tables\'\n    for name,df in [(\'prediction_cases\',p),(\'decomposition_cases\',d),(\'diagnostic_cases\',q),(\'coefficient_intervals\',t)]:atomic(tables/(name+\'.csv\'),df.to_csv(index=False).encode())\n    html=f\'<h2>{BUILD} | {state}</h2><p>{len(done)}/288 conditions committed</p>\'\n    if len(p):\n        ps=p.groupby([\'regime\',\'method\'],sort=True).agg(n=(\'id\',\'size\'),mean_NMSE=(\'nmse\',\'mean\'),common_NMSE=(\'common_nmse\',\'mean\'),worst_client_MSE=(\'worst_client_mse\',\'mean\'),theta_RMSE=(\'theta_rmse\',\'mean\')).reset_index()\n        # Explicit denominators: unconditional declaration coverage vs conditional coverage.\n        summaries=[]\n        for (regime,method),a in d.groupby([\'regime\',\'method\']):\n            row={\'regime\':regime,\'method\':method,\'n\':len(a),\'abstain_n\':int(a.abstain.sum()),\'rank_ok_n\':int(a.rank_ok.sum()),\'assumption_valid_n\':int(a.assumption_valid.sum())}\n            for key in [\'exact\',\'shared_exact\',\'deviation_exact\',\'own_exact\',\'cert_set_exact\',\'strict_exact\',\'coverage_all\',\'own_coverage_all\',\'own_cert_set_exact\']:\n                if key in a:row[key+\'_n\']=int(a[key].count());row[key+\'_pct\']=float(a[key].mean()*100) if a[key].count() else None\n            for key in [\'tp\',\'fp\',\'fn\',\'cert_tp\',\'cert_fp\',\'cert_fn\',\'unresolved\']:\n                if key in a:row[key]=int(a[key].sum())\n            if \'cert_tp\' in row:\n                row[\'cert_precision\']=100*row[\'cert_tp\']/max(row[\'cert_tp\']+row[\'cert_fp\'],1) if row[\'cert_tp\']+row[\'cert_fp\'] else None\n                row[\'cert_recall\']=100*row[\'cert_tp\']/max(row[\'cert_tp\']+row[\'cert_fn\'],1) if row[\'cert_tp\']+row[\'cert_fn\'] else None\n            summaries.append(row)\n        ds=pd.DataFrame(summaries)\n        qs=q.groupby(\'regime\').agg(n=(\'id\',\'size\'),rank_ok_n=(\'all_local_full_rank\',\'sum\'),hetero_estimable=(\'heterogeneity_detected\',\'count\'),hetero_detected=(\'heterogeneity_detected\',\'sum\'),hetero_truth=(\'heterogeneity_truth\',\'sum\'),coverage_n=(\'local_simultaneous_coverage\',\'sum\'),coverage_estimable=(\'local_simultaneous_coverage\',\'count\'),max_ambiguity_error=(\'ambiguity_prediction_difference\',\'max\')).reset_index()\n        strata=p.groupby([\'regime\',\'overlap\',\'noise\',\'method\']).agg(n=(\'id\',\'size\'),mean_NMSE=(\'nmse\',\'mean\'),common_NMSE=(\'common_nmse\',\'mean\'),worst_client_MSE=(\'worst_client_mse\',\'mean\')).reset_index()\n        for name,df in [(\'prediction_summary\',ps),(\'prediction_strata\',strata),(\'decomposition_summary\',ds),(\'diagnostic_summary\',qs)]:atomic(tables/(name+\'.csv\'),df.to_csv(index=False).encode())\n        # Paired bootstrap over seed clusters, descriptive only; equal conditions per seed when complete.\n        contrasts=[];rng=np.random.default_rng(550099)\n        for r,a in p.groupby(\'regime\'):\n            for endpoint in [\'nmse\',\'common_nmse\',\'worst_client_mse\']:\n                w=a.pivot(index=[\'seed\',\'id\'],columns=\'method\',values=endpoint)\n                for method in METHODS[1:]:\n                    delta=w[method]-w[\'pooled_BIC\'];cluster=delta.groupby(level=0).mean().to_numpy();ci=[None,None]\n                    if len(cluster)>=2:\n                        boot=cluster[rng.integers(0,len(cluster),(10000,len(cluster)))].mean(axis=1);ci=np.quantile(boot,[.025,.975]).tolist()\n                    contrasts.append({\'regime\':r,\'endpoint\':endpoint,\'contrast\':method+\' - pooled_BIC\',\'n\':len(delta),\'seed_clusters\':len(cluster),\'delta\':float(delta.mean()),\'ci_low\':ci[0],\'ci_high\':ci[1]})\n        atomic(tables/\'paired_prediction_contrasts.csv\',pd.DataFrame(contrasts).to_csv(index=False).encode())\n        dc=[]\n        if \'exact\' in d:\n            for r,a in d[d.identified].groupby(\'regime\'):\n                for endpoint in [\'exact\',\'shared_exact\',\'deviation_exact\',\'coef_rmse\',\'cert_set_exact\',\'coverage_all\']:\n                    if endpoint not in a:continue\n                    w=a.pivot(index=[\'seed\',\'id\'],columns=\'method\',values=endpoint)\n                    for method in [\'median\',\'reference0\',\'declared_guard\']:\n                        if method not in w or \'mean\' not in w:continue\n                        delta=(w[method]-w[\'mean\']).dropna();cl=delta.groupby(level=0).mean().to_numpy();ci=[None,None]\n                        if len(cl)>=2:ci=np.quantile(cl[rng.integers(0,len(cl),(10000,len(cl)))].mean(axis=1),[.025,.975]).tolist()\n                        if len(delta):dc.append({\'regime\':r,\'endpoint\':endpoint,\'contrast\':method+\' - mean\',\'n\':len(delta),\'seed_clusters\':len(cl),\'delta\':float(delta.mean()),\'ci_low\':ci[0],\'ci_high\':ci[1]})\n        atomic(tables/\'paired_decomposition_contrasts.csv\',pd.DataFrame(dc).to_csv(index=False).encode())\n        html+=\'<h3>Predictive results</h3>\'+ps.round(5).to_html(index=False)+\'<h3>Identification and ambiguity</h3>\'+qs.round(8).to_html(index=False)+\'<h3>Declared-estimand results (eligible denominators)</h3>\'+ds[ds.method==\'declared_guard\'].round(3).to_html(index=False)\n    html+=\'<p>Development only. New simulator, not a rerun of frozen C0. Declared assumptions are not learned from data. HC3 normal/Bonferroni intervals approximate; no causal/privacy guarantee.</p>\'\n    atomic(root/\'logs/live.html\',html.encode());live=os.environ.get(\'E06_LIVE\');\n    if live:atomic(Path(live),html.encode())\n    print(f\'{state}: {len(done)}/288\',flush=True)\n\ndef export(root):\n    # Manifest all scientific files, compact ZIP excludes large model/prediction/checkpoint files and original archive.\n    fs=[p for p in root.rglob(\'*\') if p.is_file() and p.relative_to(root).parts[0] in [\'models\',\'predictions\',\'checkpoints\',\'protocols\',\'source\',\'tables\',\'logs\',\'engineering_preflight\'] and not p.name.endswith(\'.tmp\')]\n    man={str(p.relative_to(root)):sha(p.read_bytes()) for p in fs};js(root/\'evidence_sha256.json\',man)\n    out=root/\'FedFalsify_E06A_Final_Tables.zip\';tmp=root/\'FedFalsify_E06A_Final_Tables.zip.tmp\'\n    with zipfile.ZipFile(tmp,\'w\',zipfile.ZIP_DEFLATED,compresslevel=5) as z:\n        for p in sorted(fs):\n            if p.relative_to(root).parts[0] not in [\'models\',\'predictions\',\'checkpoints\']:z.write(p,str(p.relative_to(root)))\n        z.write(root/\'evidence_sha256.json\',\'evidence_sha256.json\')\n    with zipfile.ZipFile(tmp) as z:\n        require(z.testzip() is None and all(sha(z.read(n))==man[n] for n in z.namelist() if n!=\'evidence_sha256.json\'),\'export mismatch\')\n    os.replace(tmp,out);print(\'Export complete:\',out,flush=True)\n\ndef main():\n    ap=argparse.ArgumentParser();ap.add_argument(\'--root\',required=True);ap.add_argument(\'--archive\',required=True);ap.add_argument(\'--limit\',type=int);ap.add_argument(\'--preflight-only\',action=\'store_true\');args=ap.parse_args();root=Path(args.root);root.mkdir(parents=True,exist_ok=True)\n    require(args.limit is None or args.limit>0,\'limit\');require(platform.python_version()==\'3.13.16\' and all(version(k)==v for k,v in PACKAGES.items()),\'Pinned environment mismatch\')\n    source=Path(__file__).read_bytes();require(sha(source)==os.environ.get(\'E06_SOURCE_SHA\'),\'Worker fingerprint mismatch\')\n    cs=conditions();prior=verify_archive(args.archive);lock(root/\'protocols/prior_archive.json\',prior);lock(root/\'protocols/conditions.json\',cs)\n    lock(root/\'protocols/protocol.json\',{\'build\':BUILD,\'source_sha\':sha(source),\'prior_sha\':PRIOR_SHA,\'conditions_sha\':sha(canonical(cs)),\'terms\':TERMS,\'margin\':MARGIN,\'alpha\':ALPHA,\'rank_rtol\':RANK_RTOL,\'nominal_n\':N,\'methods\':METHODS,\'decompositions\':DECOMP,\'assumptions\':ASSUMPTIONS,\'environment\':{\'python\':platform.python_version(),\'packages\':PACKAGES,\'machine\':platform.machine()},\'bootstrap\':10000,\'support_excludes_intercept\':True,\'split\':[.6,.2,.2]});atomic(root/\'source/executed_worker.py\',source)\n    tests=preflight();lock(root/\'engineering_preflight/PASS.json\',tests);print(\'E00 PASS\',tests,flush=True)\n    done={};ids={c[\'id\'] for c in cs};require(all(p.stem in ids for p in (root/\'checkpoints\').glob(\'*.json\')),\'Unexpected checkpoint\')\n    for c in cs:\n        if (root/\'checkpoints\'/f"{c[\'id\']}.json").exists():done[c[\'id\']]=restore(root,c)\n    if done:replay(root,cs,done)\n    if args.preflight_only:render(root,done,\'PREFLIGHT_ONLY\');return\n    new=0\n    for c in cs:\n        if c[\'id\'] in done:continue\n        if args.limit is not None and new>=args.limit:break\n        rows,b,arr=run(c);commit(root,c,rows,b,arr);done[c[\'id\']]=restore(root,c);new+=1\n        if len(done)==4:replay(root,cs,done)\n        if new%8==0 or new==1:render(root,done,\'RUNNING\')\n    state=\'COMPLETE\' if len(done)==len(cs) else \'PAUSED\';render(root,done,state);js(root/\'logs/status.json\',{\'state\':state,\'completed\':len(done),\'total\':len(cs),\'prediction_rows\':5*len(done),\'decomposition_rows\':4*len(done),\'engineering_pass\':True})\n    if state==\'COMPLETE\':export(root)\nif __name__==\'__main__\':main()\n'
"""E06-B: development comparison of structured regression and declared-estimand inference.
No simulator truth is used in training, tuning, screening, or inference.
"""
import argparse, hashlib, json, os, sys, platform, pickle, zipfile, io, types
from pathlib import Path
from itertools import product
import numpy as np
import pandas as pd
from scipy.linalg import cho_factor, cho_solve
from scipy.stats import norm, f as fdist
from importlib.metadata import version
# A_SOURCE is embedded by the builder; exact archived worker, not a reimplementation.
A=types.ModuleType('frozen_e06a');exec(compile(A_SOURCE,'frozen_e06a.py','exec'),A.__dict__)
sha=A.sha;canonical=A.canonical;require=A.require;atomic=A.atomic;js=A.js;read=A.read;lock=A.lock
P=A.P;TERMS=A.TERMS;M=A.MARGIN;ALPHA=A.ALPHA;PACKAGES=A.PACKAGES
BUILD='E06B-STRUCTURED-V1';PRIOR_SHA='6af880bc7ad257f78fe9c28cc68a79b9eedf1c65dd177d3c5a41b6cdfb352e21'
SEEDS=list(range(57001,57013));ENG=list(range(57991,57997))
METHODS=A.METHODS+['partial_pool_ridge','shared_local_lasso','structured_group','group_revision','group_client_revision']
STRUCT=['A_full_decomp','pooled_BIC','local_BIC','partial_pool_ridge','shared_local_lasso','structured_group','group_revision','group_client_revision']
INFER=['full_propagated','full_direct','reduced_direct','guarded_direct']
GRID=[.05,.2,.6,1.5];RIDGE=[.01,.1,1.,10.];MAX_ITER=2000;ATOL=2e-6;RTOL=2e-5

def verify_archive(path):
    b=Path(path).read_bytes();require(sha(b)==PRIOR_SHA,'Wrong E06-A archive checksum')
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        names=z.namelist();require(len(names)==len(set(names)) and z.testzip() is None,'Invalid ZIP')
        man=json.loads(z.read('evidence_sha256.json'));present=[n for n in names if n!='evidence_sha256.json']
        require(len(present)==18 and len(man)==882 and all(sha(z.read(n))==man[n] for n in present),'Historical manifest mismatch')
        require(z.read('source/executed_worker.py')==A_SOURCE.encode(),'Frozen A source mismatch')
        status=json.loads(z.read('logs/status.json'));require(status['state']=='COMPLETE' and status['completed']==288 and status['prediction_rows']==1440,'Prior incomplete')
        old=json.loads(z.read('protocols/conditions.json'));require(not set(x['seed'] for x in old)&set(SEEDS+ENG),'Seed collision')
        return {'archive_sha':sha(b),'included_verified':len(present),'manifest_entries':len(man),'prior_status':status,'prior_source_sha':sha(A_SOURCE.encode())}

def conditions():
    out=[]
    for i,s in enumerate(SEEDS):
        for j,r in enumerate(A.REGIMES):
            strengths=['standard','weak'] if r in ['minority_sparse','mean_centered','reference_anchor'] else ['standard']
            for overlap,noise,strength in product(['common','shifted'],[.1,.3],strengths):
                c=dict(seed=s,regime=r,overlap=overlap,noise=noise,K=[4,8,16][(i+j)%3],balance=['balanced','imbalanced'][(i+j)%2],strength=strength)
                c['id']='E06B_'+sha(canonical(c))[:20];out.append(c)
    return out
TOTAL=432

def data_for(c):
    # Exact A generation order for standard cases; weak deviations multiply by .25.
    seed=np.random.SeedSequence([c['seed'],A.REGIMES.index(c['regime'])]);rng=np.random.default_rng(seed.spawn(1)[0]);f,g=A.make_truth(c,rng)
    if c['strength']=='weak':g*=.25
    theta=f+g;k=c['K'];packs=[];rev=[];tests=[];inner=[];infer=[]
    for i,ss in enumerate(seed.spawn(k)):
        rr=np.random.default_rng(ss);n=A.N if c['balance']=='balanced' else [160,240,400,480][i%4]
        mu=np.zeros(3) if c['overlap']=='common' else np.array([1.1*np.cos(2*np.pi*i/k),1.1*np.sin(2*np.pi*i/k),.4*(-1)**i])
        def design(n,common=False):
            x=rr.normal(size=(n,3))*.9+(0 if common else mu)
            if c['regime']=='rank_alias' and i==0 and not common:x[:,1]=x[:,0]
            return A.phi(x)
        X=design(n);truth=X@theta[i];y=truth+rr.normal(size=n)*c['noise']*2.;nt=int(.6*n);nv=int(.2*n);m=int(.75*nt)
        packs.append(A.local_packet(X[:nt],y[:nt],X[nt+nv:],y[nt+nv:]));inner.append((A.stats(X[:m],y[:m]),A.stats(X[m:nt],y[m:nt])));rev.append((X[nt:nt+nv],y[nt:nt+nv]));infer.append((X[nt+nv:],y[nt+nv:]));Xt=design(256);Xc=design(256,True);tests.append((Xt,Xt@theta[i],Xc,Xc@theta[i]))
    return f,g,packs,inner,rev,infer,tests

def packets_stats(pk):return [(p['G'],p['h'],p['yy'],p['n']) for p in pk]
def rss(st,b):
    G,h,yy,n=st;return max(0.,float(yy-2*b@h+b@G@b))
def scale_of(st):return np.sqrt(np.maximum(sum(s[0].diagonal() for s in st)/sum(s[3] for s in st),1e-10))
def sigma_of(st):
    a=[];df=0
    for G,h,yy,n in st:
        b=np.linalg.pinv(G,rcond=1e-10)@h;a.append(rss((G,h,yy,n),b));df+=n-np.linalg.matrix_rank(G,tol=np.max(np.linalg.eigvalsh(G))*1e-10)
    return max(.001,np.sqrt(sum(a)/max(df,1)))

def system(st,kind):
    # beta, gamma_1,...,gamma_K in standardized coefficient coordinates.
    k=len(st);p=P;d=(k+1)*p;scale=scale_of(st);H=np.zeros((d,d));q=np.zeros(d)
    for i,(G,h,yy,n) in enumerate(st):
        j=slice((i+1)*p,(i+2)*p);Q=G/np.outer(scale,scale)/n;v=h/scale/n
        H[:p,:p]+=Q;H[j,j]+=Q;H[:p,j]+=Q;H[j,:p]+=Q;q[:p]+=v;q[j]+=v
    C=np.zeros((p,d)) if kind in ['mean','reference0'] else np.zeros((0,d))
    if kind=='mean':
        for i in range(k):C[:,(i+1)*p:(i+2)*p]=np.eye(p)
    if kind=='reference0':C[:,p:2*p]=np.eye(p)
    return H,q,C,scale

def constrained_solve(H,q,C):
    F=cho_factor(H,check_finite=False);v=cho_solve(F,q,check_finite=False)
    if len(C):
        W=cho_solve(F,C.T,check_finite=False);v-=W@np.linalg.solve(C@W,C@v)
    return v

def estimator(st,kind,method,value):
    k=len(st);H,q,C,sc=system(st,kind);d=len(q)
    if method=='partial_pool_ridge':
        diag=np.r_[np.full(P,1e-8),np.full(k*P,value)];x=constrained_solve(H+np.diag(diag),q,C);info={'converged':True,'iterations':1,'primal_residual':0.,'dual_residual':0.,'constraint_residual':float(np.max(np.abs(C@x))) if len(C) else 0.,'lambda_local':float(value)}
    else:
        # Convex latent center for median/none; linear constraints for mean/reference.
        # Sparse-group prox: L1 followed by group shrinkage on deviations.
        rho=1.
        def inverse(rho):
            F=cho_factor(H+rho*np.eye(d),check_finite=False);inv=cho_solve(F,np.eye(d),check_finite=False)
            if len(C):
                W=inv@C.T;inv-=W@np.linalg.solve(C@W,W.T)
            return inv
        inv=inverse(rho)
        lam=value*sigma_of(st)*np.sqrt(np.log(k*P)/np.median([s[3] for s in st]));shared=.5*lam*np.sqrt(k);group=.5*lam*np.sqrt(k) if method=='structured_group' else 0.
        penalties=np.r_[0.,np.full(P-1,shared),np.full(k*P,lam)]
        z=np.zeros(d);u=np.zeros(d);pr=du=np.inf;converged=False
        for it in range(1,MAX_ITER+1):
            x=inv@(q+rho*(z-u));v=x+u;prev=z;z=np.sign(v)*np.maximum(np.abs(v)-penalties/rho,0.)
            if group:
                gg=z[P:].reshape(k,P);nn=np.linalg.norm(gg,axis=0);gg*=np.maximum(0.,1-group/rho/np.maximum(nn,1e-30))
            u+=x-z;pr=float(np.linalg.norm(x-z));du=float(rho*np.linalg.norm(z-prev))
            if pr<=np.sqrt(d)*ATOL+RTOL*max(np.linalg.norm(x),np.linalg.norm(z)) and du<=np.sqrt(d)*ATOL+RTOL*rho*np.linalg.norm(u):converged=True;break
            if it%25==0:
                newrho=min(100.,rho*2) if pr>10*du else max(.001,rho/2) if du>10*pr else rho
                if newrho!=rho:u*=rho/newrho;rho=newrho;inv=inverse(rho)
        # x meets equality constraints, z meets prox; x used for estimates.
        info={'converged':converged,'iterations':it,'primal_residual':pr,'dual_residual':du,'constraint_residual':float(np.max(np.abs(C@x))) if len(C) else 0.,'lambda_local':float(lam)}
    b=x.reshape(k+1,P)/sc;theta=b[0]+b[1:];require(np.isfinite(theta).all(),'Nonfinite structured estimate')
    return theta,info

def tune(inner,full,kind,method):
    tr=[x[0] for x in inner];va=[x[1] for x in inner];grid=RIDGE if method=='partial_pool_ridge' else GRID;records=[];valid=[]
    for a in grid:
        b,inf=estimator(tr,kind,method,a);loss=float(np.mean([rss(s,t)/s[3] for s,t in zip(va,b)]));records.append(dict(value=a,validation_loss=loss,**inf))
        if inf['converged']:valid.append((loss,-a,a))
    # Fail closed, not silently accept unconverged optimizer. Retain local full baseline if none converge.
    for _,_,a in sorted(valid):
        b,inf=estimator(full,kind,method,a)
        if inf['converged']:return b,dict(chosen=a,fallback=False,**inf),records
    b=np.stack([np.linalg.pinv(s[0],rcond=1e-10)@s[1] for s in full]);return b,dict(chosen=None,fallback=True,converged=False,iterations=0,primal_residual=None,dual_residual=None,constraint_residual=None,lambda_local=None),records

def hc3(X,y,cols):
    # In rank-deficient designs, a coordinate is estimable only if it is in row space.
    D=X[:,cols];u,s,v=np.linalg.svd(D,full_matrices=False);rank=int(np.sum(s>s[0]*A.RANK_RTOL));U=u[:,:rank];V=v[:rank].T;pinv=(V/s[:rank])@U.T;b=pinv@y;lev=np.sum(U*U,axis=1);ok=np.linalg.norm(np.eye(len(cols))-V@V.T,axis=0)<1e-7
    B=np.zeros(P);B[cols]=b;se=np.zeros(P);valid=np.ones(P,dtype=bool)
    if np.max(lev)>=1-1e-8:ok[:]=False
    else:
        w=((y-D@b)/(1-lev))**2;se[cols]=np.sqrt(np.maximum(np.sum(pinv**2*w[None,:],axis=1),0.))
    valid[cols]=ok;included=np.zeros(P,dtype=bool);included[cols]=True
    return B,se,valid,included,rank

def screen(X,y,cols,k):
    # Classical partial F, conditional on homoskedastic independent errors. Rank failure -> full fallback.
    full=list(range(P));Df=X[:,full];Dr=X[:,cols];rf=A.design_rank(Df)[0];rr=A.design_rank(Dr)[0];n=len(y)
    if rf<P or rr<len(cols) or n<=rf:return True,None,'rank_or_df'
    if len(cols)==P:return False,1.,'already_full'
    s0=float(np.sum((y-Dr@np.linalg.lstsq(Dr,y,rcond=A.RANK_RTOL)[0])**2));s1=float(np.sum((y-Df@np.linalg.lstsq(Df,y,rcond=A.RANK_RTOL)[0])**2));q=rf-rr
    F=max(0.,(s0-s1)/q)/max(s1/(n-rf),1e-30);p=float(fdist.sf(F,q,n-rf));return p<ALPHA/k,p,'partial_F'

def intervals(fits,kind,direct):
    B=np.stack([x[0] for x in fits]);se=np.stack([x[1] for x in fits]);ok=np.stack([x[2] for x in fits]);k=len(B)
    center,dev=A.decomposition(B,kind);est=np.r_[center[None,:],dev];low=np.zeros_like(est);high=np.zeros_like(est);valid=np.zeros_like(est,dtype=bool)
    if kind=='median' or not direct:
        z=norm.ppf(1-ALPHA/(2*k*P));lo=B-z*se;hi=B+z*se;low,high=A.propagated(lo,hi,kind)
        if kind=='reference0':valid[0]=ok[0];valid[1:]=ok&ok[0];valid[1]=True
        else:valid[:]=ok.all(axis=0)
    else:
        # Direct linear contrasts; cross-client independence assumed. Bonferroni over all components.
        w=np.ones(k)/k if kind=='mean' else np.eye(k)[0];L=np.r_[w[None,:],np.eye(k)-w[None,:]];z=norm.ppf(1-ALPHA/(2*(k+1)*P));sd=np.sqrt((L**2)@(se**2));low=est-z*sd;high=est+z*sd
        for i,l in enumerate(L):valid[i]=np.all(ok[np.abs(l)>1e-12],axis=0) if np.any(np.abs(l)>1e-12) else True
    return est,low,high,valid

def evaluate(c):
    f,g,pk,inner,rev,infer,tests=data_for(c);k=c['K'];kind=A.ASSUMPTIONS[c['regime']];st=packets_stats(pk);theta=f+g;truth=np.r_[f[None,:],g]
    G=sum(s[0] for s in st);h=sum(s[1] for s in st);yy=sum(s[2] for s in st);n=sum(s[3] for s in st)
    pb=np.tile(A.bic_fit(G,h,yy,n),(k,1));pf=np.tile(A.solve(G,h),(k,1));lb=np.stack([p['bic'] for p in pk]);lf=np.stack([p['full'] for p in pk]);rv=A.revision(pb,lb,rev)
    preds=dict(zip(A.METHODS,[pb,pf,lb,lf,lb if rv['accepted'] else pb]));tuning=[];solver=[]
    for method in METHODS[5:8]:
        b,info,records=tune(inner,st,kind,method);preds[method]=b;solver.append(dict(c,method=method,**info));tuning.extend(dict(c,method=method,**row) for row in records)
    # Fixed candidate, independently evaluated on revision partition. No truth in decisions.
    gr=A.revision(pb,preds['structured_group'],rev);preds['group_revision']=preds['structured_group'] if gr['accepted'] else pb
    protect=gr['accepted'] and gr['worst_client_loss']<=.05;preds['group_client_revision']=preds['structured_group'] if protect else pb
    pr=[];arrays={}
    for method,b in preds.items():
        ep=[];ec=[];ref=[];refc=[]
        for i,(X,y,Xc,yc) in enumerate(tests):
            yp=X@b[i];ypc=Xc@b[i];ep.append(float(np.mean((yp-y)**2)));ec.append(float(np.mean((ypc-yc)**2)));ref.append(float(np.var(y)));refc.append(float(np.var(yc)));arrays[method+'_client_'+str(i)]=yp;arrays[method+'_common_'+str(i)]=ypc
        pr.append(dict(c,method=method,nmse=float(sum(ep)/max(sum(ref),1e-12)),common_nmse=float(sum(ec)/max(sum(refc),1e-12)),worst_client_mse=max(ep),theta_rmse=float(np.sqrt(np.mean((b-theta)**2)))))
    # Full design rank / partial coordinate estimability determined from observations.
    full=[hc3(X,y,list(range(P))) for X,y in infer];fullok=all(np.all(x[2]) for x in full) and all(p['rank']==P for p in pk)
    eligible=kind!='none' and fullok;partial=kind!='none' and not fullok
    drows=[];irows=[];termrows=[];srows=[]
    if kind!='none':
        # No point-structure claims for rank aliases; point metrics only when fully identified.
        for method in STRUCT:
            b=lf if method=='A_full_decomp' else preds[method];s,d=A.decomposition(b,kind);est=np.r_[s[None,:],d]
            row=dict(c,method=method,estimand=kind,eligible=eligible,abstain=not eligible)
            if eligible:row.update(A.metrics(est,truth),shared_exact=A.metrics(est[0],truth[0])['exact'],deviation_exact=A.metrics(est[1:],truth[1:])['exact'])
            drows.append(row)
        # Use training-only selected structured-group local equations, revision residual screen,
        # final independent inference. Reduced zeros are model assumptions, not established absences.
        red=[];guard=[]
        for i,(X,y) in enumerate(infer):
            cols=[0]+[j for j in range(1,P) if abs(preds['structured_group'][i,j])>M]
            flagged,p,reason=screen(*rev[i],cols,k);fit=hc3(X,y,cols);red.append(fit);guard.append(full[i] if flagged else fit)
            srows.append(dict(c,client=i,cols=';'.join(TERMS[j] for j in cols),screen_flag=bool(flagged),p_value=p,reason=reason,omitted_truth_eval_only=int(np.sum((np.abs(theta[i])>M)&~fit[3])),reduced_rank=fit[4],full_rank=full[i][4]))
        for mode,fits,direct in [('full_propagated',full,False),('full_direct',full,True),('reduced_direct',red,True),('guarded_direct',guard,True)]:
            est,lo,hi,valid=intervals(fits,kind,direct);conditional=mode in ['reduced_direct','guarded_direct'];inc=np.stack([x[3] for x in fits]);omitted=int(np.sum((np.abs(theta)>M)&~inc));omitted_nonzero=int(np.sum((np.abs(theta)>1e-10)&~inc))
            dependent=np.zeros((k+1,P),dtype=bool)
            if conditional:
                if kind=='reference0':dependent[0]=~inc[0];dependent[1:]=~(inc&inc[0]);dependent[1]=False
                else:dependent[:]=~inc.all(axis=0)
            # For reduced methods, each contrast can be conditional on omitted coefficients. Label separately.
            # For rank alias, reduced methods are withheld entirely: do not assume rank restored implies identification.
            if partial and conditional:valid[:]=False
            # Full-propagated intentionally reproduces A's whole-condition abstention under rank failure.
            if partial and mode=='full_propagated':valid[:]=False
            # Training rank insufficiency is not in itself evidence about inference rank, but all claims use inference row space.
            target=truth;valid_no=valid[:,1:];a=valid_no&((lo[:,1:]>M)|(hi[:,1:]< -M));zero=valid_no&~dependent[:,1:]&(lo[:,1:]>=-M)&(hi[:,1:]<=M);t=np.abs(target[:,1:])>M
            covered=valid&(lo<=target+1e-10)&(hi>=target-1e-10)
            # Coverage of generating truth evaluated only for full identifiable cases; partial coordinate stats separate.
            row=dict(c,mode=mode,estimand=kind,eligible=eligible,partial=partial,conditional_reduced=conditional,estimable_n=int(valid_no.sum()),total_n=int(valid_no.size),supported_n=int(a.sum()),negligible_n=int(zero.sum()),unresolved=int((~(a|zero)).sum()),omitted_local_truth_eval_only=omitted,omitted_nonzero_eval_only=omitted_nonzero,conditional_contrasts_n=int((valid_no&dependent[:,1:]).sum()),screen_fallback_n=sum(x['screen_flag'] for x in srows) if mode=='guarded_direct' else 0)
            if eligible:
                row.update(cert_tp=int((a&t).sum()),cert_fp=int((a&~t).sum()),cert_fn=int((~a&t).sum()),cert_set_exact=int(np.array_equal(a,t)),strict_exact=int(np.array_equal(a,t) and np.all(a|zero)) if not conditional else None,coverage_all=int(covered.all()),coverage_estimable_n=int(covered.sum()),coverage_denominator=int(valid.sum()))
            elif partial and mode=='full_direct':
                row.update(partial_tp=int((a&t).sum()),partial_fp=int((a&~t).sum()),partial_fn=int((~a&t&valid_no).sum()),partial_covered=int((covered[:,1:]&valid_no).sum()))
            irows.append(row)
            for i in range(k+1):
                for j in range(P):
                    ok=bool(valid[i,j]);termrows.append(dict(c,mode=mode,component='shared' if i==0 else 'client_'+str(i-1),term=TERMS[j],eligible=eligible,partial=partial,conditional_reduced=conditional,depends_on_omitted=bool(dependent[i,j]),estimable=ok,estimate=float(est[i,j]) if ok else None,lower=float(lo[i,j]) if ok else None,upper=float(hi[i,j]) if ok else None,truth_eval_only=float(target[i,j]),state='supported' if ok and (lo[i,j]>M or hi[i,j]<-M) else 'negligible' if ok and not dependent[i,j] and lo[i,j]>=-M and hi[i,j]<=M else 'unresolved'))
    else:
        drows=[dict(c,method=m,estimand=kind,eligible=False,abstain=True) for m in STRUCT];irows=[dict(c,mode=m,estimand=kind,eligible=False,partial=False,conditional_reduced=m in ['reduced_direct','guarded_direct'],estimable_n=0,total_n=(k+1)*(P-1),supported_n=0,negligible_n=0,unresolved=(k+1)*(P-1),omitted_local_truth_eval_only=None,screen_fallback_n=0) for m in INFER]
    # Pairwise independent-client contrasts; full rank condition mirrors A for a fair comparison.
    het_old=het_direct=None
    if fullok:
        B=np.stack([x[0] for x in full]);se=np.stack([x[1] for x in full]);z0=norm.ppf(1-ALPHA/(2*k*P));z1=norm.ppf(1-ALPHA/(2*(k*(k-1)//2)*P));diff=np.abs(B[:,None,:]-B[None,:,:]);het_old=bool(np.any(diff-z0*(se[:,None,:]+se[None,:,:])>M));het_direct=bool(np.any(diff-z1*np.sqrt(se[:,None,:]**2+se[None,:,:]**2)>M))
    diag=dict(c,heterogeneity_truth=bool(np.any(np.ptp(theta,axis=0)>M)),heterogeneity_propagated=het_old,heterogeneity_direct=het_direct,kind=kind,full_rank=fullok,eligible=eligible,partial=partial,unconstrained=kind=='none',r0_accepted=rv['accepted'],r0_gain=rv['gain'],r0_worst=rv['worst_client_loss'],group_accepted=gr['accepted'],group_gain=gr['gain'],group_lcb=gr['lcb'],group_worst=gr['worst_client_loss'],protected_accepted=protect,group_client_violation=bool(gr['accepted'] and gr['worst_client_loss']>.05))
    bundle={'condition':c,'terms':TERMS,'prediction_coefficients':preds,'truth_eval_only':truth,'local_inference_full':full,'solver':solver}
    return dict(prediction=pr,structure=drows,inference=irows,terms=termrows,screen=srows,tuning=tuning,solver=solver,diagnostic=[diag]),bundle,arrays

def commit(root,c,rows,bundle,arr):
    cid=c['id'];mp=root/'models'/f'{cid}.pkl';ap=root/'predictions'/f'{cid}.npz';cp=root/'checkpoints'/f'{cid}.json'
    require(not cp.exists(),'Refusing overwrite committed checkpoint')
    atomic(mp,A.encode_model(bundle));atomic(ap,A.encode_npz(arr));js(cp,dict(condition=c,rows=rows,rows_sha=sha(canonical(rows)),model_sha=sha(mp.read_bytes()),pred_sha=sha(ap.read_bytes()),protocol_sha=sha((root/'protocols/protocol.json').read_bytes())))

def restore(root,c):
    cid=c['id'];d=read(root/'checkpoints'/f'{cid}.json');require(d['condition']==c and d['protocol_sha']==sha((root/'protocols/protocol.json').read_bytes()),'Checkpoint provenance mismatch '+cid)
    require(sha((root/'models'/f'{cid}.pkl').read_bytes())==d['model_sha'] and sha((root/'predictions'/f'{cid}.npz').read_bytes())==d['pred_sha'],'Corrupt checkpoint payload '+cid)
    rows=d['rows'];require(sha(canonical(rows))==d['rows_sha'],'Checkpoint rows checksum mismatch '+cid);require(len(rows['prediction'])==len(METHODS) and len(rows['structure'])==len(STRUCT) and len(rows['inference'])==len(INFER) and len(rows['solver'])==3,'Incomplete checkpoint '+cid);return rows

def replay(root,cs,done):
    selected=[c for c in cs if c['id'] in done][:4]
    for c in selected:
        rows,_,arr=evaluate(c);require(A.compare(rows,done[c['id']]),'Replay metrics mismatch '+c['id'])
        with np.load(root/'predictions'/f"{c['id']}.npz",allow_pickle=False) as z:require(set(z.files)==set(arr) and all(np.allclose(z[n],arr[n],rtol=1e-8,atol=1e-10) for n in arr),'Replay prediction mismatch')
    js(root/'logs/replay_latest.json',{'state':'PASS','conditions':[c['id'] for c in selected]})

def preflight():
    checks={};cs=conditions();require(len(cs)==TOTAL and len(set(c['id'] for c in cs))==TOTAL,'matrix');require(not set(SEEDS+ENG)&set(range(11001,12000)),'protected');checks['matrix_and_seeds']='PASS'
    rng=np.random.default_rng(120);st=[]
    for i in range(4):
        X=A.phi(rng.normal(size=(128,3)));b=np.zeros(P);b[[0,1,3]]=[.3,1.,-.6];st.append(A.stats(X,X@b))
    for kind in ['mean','reference0','median']:
        for method in METHODS[5:8]:
            b,info=estimator(st,kind,method,.2);require(info['converged'] and info['constraint_residual']<1e-8,'optimizer/constraint');require(np.max(np.abs(b[:,1]-1))<.03,'noiseless fit')
    checks['optimizer_constraints_noiseless']='PASS'
    X=A.phi(rng.normal(size=(128,3)));X[:,2]=X[:,1];X[:,5]=X[:,4];X[:,6]=X[:,4];y=X@np.arange(P);fit=hc3(X,y,list(range(P)));require(not fit[2][1] and not fit[2][2] and fit[2][3] and fit[4]==6,'rank partial');checks['partial_rank']='PASS'
    X=A.phi(rng.normal(size=(200,3)));y=2*X[:,3]+rng.normal(size=200)*.05;require(screen(X,y,[0,1],4)[0],'omitted screen');checks['omitted_screen']='PASS'
    f=[(np.arange(P,dtype=float),np.ones(P),np.ones(P,dtype=bool),np.ones(P,dtype=bool),P) for _ in range(4)]
    _,l,u,v=intervals(f,'mean',True);require(v.all() and np.allclose(u[0]-l[0],norm.ppf(1-ALPHA/(2*5*P))),'direct mean variance');_,l,u,v=intervals(f,'reference0',True);require(np.all(l[1]==0) and np.all(u[1]==0),'reference contrast');checks['direct_contrasts']='PASS'
    for i,r in enumerate(A.REGIMES):
        c=dict(seed=ENG[i],regime=r,overlap='shifted',noise=.3,K=4,balance='balanced',strength='standard',id='engineering_'+r)
        f,g,pk,_,rev,_,tests=data_for(c);fa,ga,pa,ra,ta,_=A.data_for(c);require(np.array_equal(f,fa) and np.array_equal(g,ga) and all(np.array_equal(p['G'],a['G']) and np.array_equal(p['h'],a['h']) for p,a in zip(pk,pa)),'frozen A generation');require(all(np.array_equal(a[1],b[1]) for a,b in zip(rev,ra)),'revision identity')
        rows,_,arr=evaluate(c);require(all(np.isfinite(x).all() for x in arr.values()),'finite prediction');require(len(rows['prediction'])==10 and len(rows['inference'])==4,'record count')
        if r=='unconstrained':require(all(x['abstain'] for x in rows['structure']) and all(x['estimable_n']==0 for x in rows['inference']),'ambiguity abstain')
        if r=='rank_alias':require(rows['inference'][1]['estimable_n']>0 and rows['inference'][1]['estimable_n']<rows['inference'][1]['total_n'],'partial abstain')
        # Compare original A predictions to exact archived algorithm on same engineering input.
        ar,_,aa=A.run(c);require(all(np.allclose(arr[n],v,rtol=1e-8,atol=1e-10) for n,v in aa.items()),'A baseline mismatch')
        checks['scenario_'+r]='PASS'
    return checks

def table(root,name,df):atomic(root/'tables'/(name+'.csv'),df.to_csv(index=False).encode())
def summary(df,keys,typ):
    rows=[]
    for group,a in df.groupby(keys,dropna=False):
        if not isinstance(group,tuple):group=(group,)
        r=dict(zip(keys,group),n=len(a))
        if typ=='prediction':
            for t in ['nmse','common_nmse','worst_client_mse','theta_rmse']:r[t]=a[t].mean()
        elif typ=='structure':
            r['eligible_n']=int(a.eligible.sum());r['abstain_n']=int(a.abstain.sum());b=a[a.eligible]
            if len(b):
                for t in ['exact','shared_exact','deviation_exact']:r[t+'_pct']=100*b[t].mean()
                for t in ['tp','fp','fn']:r[t]=int(b[t].sum())
                r['precision']=100*r['tp']/(r['tp']+r['fp']) if r['tp']+r['fp'] else None;r['recall']=100*r['tp']/(r['tp']+r['fn']) if r['tp']+r['fn'] else None
        else:
            r['eligible_n']=int(a.eligible.sum());r['partial_n']=int(a.partial.sum());r['estimable_n']=int(a.estimable_n.sum());r['total_n']=int(a.total_n.sum());r['unresolved']=int(a.unresolved.sum());b=a[a.eligible]
            for t in ['partial_tp','partial_fp','partial_fn','partial_covered','conditional_contrasts_n']:
                if t in a:r[t]=int(a[t].sum())
            if len(b):
                for t in ['cert_tp','cert_fp','cert_fn','omitted_local_truth_eval_only','omitted_nonzero_eval_only','screen_fallback_n']:r[t]=int(b[t].sum())
                r['precision']=100*r['cert_tp']/(r['cert_tp']+r['cert_fp']) if r['cert_tp']+r['cert_fp'] else None;r['recall']=100*r['cert_tp']/(r['cert_tp']+r['cert_fn']) if r['cert_tp']+r['cert_fn'] else None;r['exact_pct']=100*b.cert_set_exact.mean();r['coverage_all_pct']=100*b.coverage_all.mean()
                r['strict_pct']=100*b.strict_exact.mean() if b.strict_exact.count() else None
        rows.append(r)
    return pd.DataFrame(rows)

def contrasts(df,methodcol,endpoints,refs,groupkeys):
    out=[];rng=np.random.default_rng(570099)
    for group,a in df.groupby(groupkeys):
        if not isinstance(group,tuple):group=(group,)
        for endpoint in endpoints:
            if endpoint not in a:continue
            w=a.pivot(index=['seed','id'],columns=methodcol,values=endpoint)
            for ref in refs:
                if ref not in w:continue
                for m in w.columns:
                    if m==ref:continue
                    d=(w[m]-w[ref]).dropna();cl=d.groupby(level=0).mean().to_numpy()
                    if not len(d):continue
                    ci=np.quantile(cl[rng.integers(0,len(cl),(10000,len(cl)))].mean(axis=1),[.025,.975]) if len(cl)>=2 else [None,None]
                    out.append(dict(zip(groupkeys,group),endpoint=endpoint,contrast=m+' - '+ref,n=len(d),seed_clusters=len(cl),delta=d.mean(),ci_low=ci[0],ci_high=ci[1]))
    return pd.DataFrame(out)

def render(root,done,state,final=False):
    vals=list(done.values());keys=['prediction','structure','inference','solver','diagnostic','screen'];keys+=['terms','tuning'] if final else [];frames={key:pd.DataFrame([x for v in vals for x in v[key]]) for key in keys}
    html=f'<h2>{BUILD} | {state}</h2><p>{len(done)}/{TOTAL} conditions committed</p>'
    if vals:
        p,d,i,s,q=map(frames.get,['prediction','structure','inference','solver','diagnostic']);ps=summary(p,['strength','method'],'prediction');ds=summary(d,['strength','method'],'structure');ins=summary(i,['strength','mode'],'inference');sol=s.groupby('method').agg(n=('id','size'),converged=('converged','sum'),fallback=('fallback','sum'),median_iterations=('iterations','median')).reset_index()
        qs=q.groupby(['regime','strength']).agg(n=('id','size'),hetero_truth=('heterogeneity_truth','sum'),hetero_estimable=('heterogeneity_direct','count'),hetero_propagated=('heterogeneity_propagated','sum'),hetero_direct=('heterogeneity_direct','sum'),group_accepted=('group_accepted','sum'),client_violations=('group_client_violation','sum'),protected_accepted=('protected_accepted','sum')).reset_index()
        scr=frames['screen'];ss=pd.DataFrame()
        if len(scr):
            scr=scr.assign(omitted=scr.omitted_truth_eval_only>0);ss=scr.groupby(['strength','noise','omitted']).agg(n=('id','size'),flagged=('screen_flag','sum')).reset_index()
        for name,df in [('prediction_summary',ps),('structure_summary',ds),('inference_summary',ins),('solver_summary',sol),('diagnostic_summary',qs),('screen_summary',ss)]:table(root,name,df)
        html+='<h3>Prediction (all regimes)</h3>'+ps.round(5).to_html(index=False)+'<h3>Structure (eligible conditions)</h3>'+ds.round(3).to_html(index=False)+'<h3>Inference (eligible metrics; partial estimability separately)</h3>'+ins.round(3).to_html(index=False)+'<h3>Solver diagnostics</h3>'+sol.to_html(index=False)+'<h3>Heterogeneity and client protection</h3>'+qs.to_html(index=False)+'<h3>Omission screening (truth used for evaluation only)</h3>'+ss.to_html(index=False)
        if final:
            for key,df in frames.items():table(root,key+'_cases' if key!='terms' else 'coefficient_intervals',df)
            for name,df in [('prediction_summary',ps),('structure_summary',ds),('inference_summary',ins),('solver_summary',sol),('prediction_strata',summary(p,['regime','strength','noise','overlap','method'],'prediction')),('structure_strata',summary(d,['regime','strength','noise','overlap','method'],'structure')),('inference_strata',summary(i,['regime','strength','noise','overlap','mode'],'inference'))]:table(root,name,df)
            table(root,'paired_prediction_contrasts',contrasts(p,'method',['nmse','common_nmse','worst_client_mse'],['R0_gain_revision','local_full','shared_local_lasso'],['strength','regime']))
            table(root,'paired_structure_contrasts',contrasts(d[d.eligible],'method',['exact','fp','fn','coef_rmse'],['A_full_decomp','shared_local_lasso'],['strength','regime']))
            table(root,'paired_inference_contrasts',contrasts(i[i.eligible],'mode',['cert_tp','cert_fp','cert_fn','cert_set_exact','coverage_all'],['full_propagated','full_direct','reduced_direct'],['strength','regime']))
            # Frozen descriptive development criteria on standard eligible regimes, not confirmatory tests.
            b=ds[(ds.strength=='standard')&(ds.method=='structured_group')].iloc[0];a=ds[(ds.strength=='standard')&(ds.method=='A_full_decomp')].iloc[0];ii=ins[(ins.strength=='standard')&(ins['mode']=='guarded_direct')].iloc[0];pp=ps[(ps.strength=='standard')&(ps.method=='structured_group')].iloc[0];base=ps[(ps.strength=='standard')&(ps.method=='local_full')].iloc[0]
            checks={'point_precision_ge90':bool(b.precision>=90),'point_recall_ge90':bool(b.recall>=90),'false_active_reduction_ge80':bool(b.fp<=.2*a.fp),'exact_recovery_improves':bool(b.exact_pct>a.exact_pct),'guarded_recall_ge60':bool(ii.recall>=60),'guarded_precision_ge99':bool(pd.notna(ii.precision) and ii.precision>=99),'guarded_coverage_ge95':bool(ii.coverage_all_pct>=95),'common_nmse_beats_local_full':bool(pp.common_nmse<base.common_nmse),'solver_no_fallback':bool(not s.fallback.any())}
            ll=ds[(ds.strength=='standard')&(ds.method=='shared_local_lasso')].iloc[0];lp=ps[(ps.strength=='standard')&(ps.method=='shared_local_lasso')].iloc[0];incremental={'fewer_false_effects':bool(b.fp<ll.fp),'recall_not_lower':bool(b.recall>=ll.recall),'common_nmse_not_higher':bool(pp.common_nmse<=lp.common_nmse)}
            js(root/'tables/development_decision.json',{'checks':checks,'decision':'GO' if all(checks.values()) else 'HOLD','group_vs_lasso_descriptive':incremental,'group_incremental_all':all(incremental.values()),'note':'Descriptive development criteria; not statistical guarantees. Group penalty contribution requires separate comparison.'});html+='<h3>Frozen development criteria</h3>'+pd.DataFrame(list(checks.items()),columns=['criterion','pass']).to_html(index=False)
    html+='<p>Development only. E06A baselines frozen; structured methods new. Median latent center is not a hard majority constraint; recentering defines the declared estimand. Reduced inference is conditional on included dictionaries; screening non-rejection does not establish completeness. Rank-alias effects only declared by full direct inference where individually estimable. HC3 normal/Bonferroni approximate. No privacy or causal guarantee.</p>'
    atomic(root/'logs/live.html',html.encode());live=os.environ.get('E06_LIVE');
    if live:atomic(live,html.encode())
    print(f'{state}: {len(done)}/{TOTAL}',flush=True)

def export(root):
    fs=[p for p in root.rglob('*') if p.is_file() and p.relative_to(root).parts[0] in ['models','predictions','checkpoints','protocols','source','tables','logs','engineering_preflight']];man={str(p.relative_to(root)):sha(p.read_bytes()) for p in fs};js(root/'evidence_sha256.json',man)
    out=root/'FedFalsify_E06B_Final_Tables.zip';tmp=out.with_suffix('.tmp')
    with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for p in sorted(fs):
            if p.relative_to(root).parts[0] not in ['models','predictions','checkpoints']:z.write(p,str(p.relative_to(root)))
        z.write(root/'evidence_sha256.json','evidence_sha256.json')
    with zipfile.ZipFile(tmp) as z:require(z.testzip() is None and all(sha(z.read(n))==man[n] for n in z.namelist() if n!='evidence_sha256.json'),'export mismatch')
    os.replace(tmp,out);print('Export complete:',out,flush=True)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--root',required=True);ap.add_argument('--archive',required=True);ap.add_argument('--limit',type=int);ap.add_argument('--preflight-only',action='store_true');args=ap.parse_args();root=Path(args.root);root.mkdir(parents=True,exist_ok=True)
    require(args.limit is None or args.limit>0,'limit');require(platform.python_version()=='3.13.16' and all(version(k)==v for k,v in PACKAGES.items()),'Pinned environment mismatch');source=Path(__file__).read_bytes();require(sha(source)==os.environ.get('E06_SOURCE_SHA'),'Worker fingerprint mismatch')
    cs=conditions();prior=verify_archive(args.archive);lock(root/'protocols/prior_archive.json',prior);lock(root/'protocols/conditions.json',cs);lock(root/'protocols/protocol.json',dict(build=BUILD,source_sha=sha(source),conditions_sha=sha(canonical(cs)),prior_sha=PRIOR_SHA,terms=TERMS,margin=M,alpha=ALPHA,grid=GRID,ridge=RIDGE,max_iter=MAX_ITER,atol=ATOL,rtol=RTOL,methods=METHODS,structure=STRUCT,inference=INFER,weak_scale=.25,bootstrap=10000,development_targets={'point_precision':90,'point_recall':90,'false_active_reduction':.8,'guarded_recall':60,'guarded_precision':99,'guarded_coverage':95,'exact_recovery':'greater than matched A_full_decomp','common_nmse':'less than local_full','solver':'no fallback'},environment=dict(python=platform.python_version(),packages=PACKAGES,machine=platform.machine()),splits=[.6,.2,.2],training_inner_fraction=.75))
    atomic(root/'source/executed_worker.py',source);atomic(root/'source/frozen_e06a.py',A_SOURCE.encode());tests=preflight();lock(root/'engineering_preflight/PASS.json',tests);print('E00 PASS',tests,flush=True)
    done={};ids={c['id'] for c in cs};require(all(p.stem in ids for p in (root/'checkpoints').glob('*.json')),'Unexpected checkpoint')
    for c in cs:
        if (root/'checkpoints'/f"{c['id']}.json").exists():done[c['id']]=restore(root,c)
    if done:replay(root,cs,done)
    if args.preflight_only:render(root,done,'PREFLIGHT_ONLY');return
    new=0
    for c in cs:
        if c['id'] in done:continue
        if args.limit is not None and new>=args.limit:break
        rows,b,arr=evaluate(c);commit(root,c,rows,b,arr);done[c['id']]=restore(root,c);new+=1
        if len(done)==4:replay(root,cs,done)
        if new%8==0 or new==1:render(root,done,'RUNNING')
    state='COMPLETE' if len(done)==TOTAL else 'PAUSED';render(root,done,state,final=state=='COMPLETE');js(root/'logs/status.json',dict(state=state,completed=len(done),total=TOTAL,prediction_rows=len(METHODS)*len(done),structure_rows=len(STRUCT)*len(done),inference_rows=len(INFER)*len(done),engineering_pass=True))
    if state=='COMPLETE':export(root)
if __name__=='__main__':main()
