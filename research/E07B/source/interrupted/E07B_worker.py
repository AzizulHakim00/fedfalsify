"""E07-B wrapper for original BFSR example. No replacement SR algorithm."""
import os, sys, json, time, hashlib, random, traceback, csv
from pathlib import Path

def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def write_json(p,obj):
    p=Path(p); tmp=p.with_suffix(p.suffix+'.tmp'); tmp.write_text(json.dumps(obj,indent=2,allow_nan=False,default=str)); os.replace(tmp,p)

def commit_files(marker, files, extra):
    write_json(marker,dict(extra, files={str(p.name):sha(p) for p in files}))

def verify_marker(marker):
    r=json.loads(marker.read_text())
    for name,digest in r['files'].items():
        p=marker.parent/name
        if not p.is_file() or sha(p)!=digest: raise RuntimeError(f'Corrupted artifact {p}')
    return r

def run(repo, out, profile, jobs, seed):
    import numpy as np
    import pandas as pd
    import cloudpickle
    from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
    repo=Path(repo).resolve(); out=Path(out).resolve(); out.mkdir(parents=True,exist_ok=True)
    os.chdir(repo/'examples'); sys.path.insert(0,str(repo)); os.environ['SLURM_PROCID']='0'; os.environ['SLURM_ARRAY_TASK_ID']='0'
    import pymc as pm
    from pymc_experimental.utils.prior import prior_from_idata, _flatten, _parse_args
    print('IMPORT PREFLIGHT PASS',pm.__version__,flush=True)
    nb=json.loads((repo/'examples/BFSR.ipynb').read_text()); ns={'__name__':'__main__','np':np}
    # Execute verified author cells, not stale output. Only output directory, compute budget, RNG and jobs change.
    for i in [0,1,3,5,7,8,10,11,13,15,16,18]:
        src=''.join(nb['cells'][i]['source'])
        if i==18:
            old="file_name = f'./results/houses_federated_bic_{task}_hom_{arr_id}'"
            assert src.count(old)==1
            src=src.replace(old,'file_name = '+repr(str(out/'author_checkpoint')))
            if profile=='smoke':
                assert src.count('POPULATION_SIZE = 100')==1
                src=src.replace('POPULATION_SIZE = 100','POPULATION_SIZE = 12')
        exec(compile(src,f'author_cell_{i}','exec'),ns)
    data,train,test=ns['data'],ns['train_data'],ns['test_data']; clients=[ns[f'data_c{i}'] for i in range(1,4)]
    if not np.isfinite(data.to_numpy(dtype=float)).all(): raise RuntimeError('Nonfinite source-example preprocessing; no silent imputation')
    pd.DataFrame([{'partition':p,'row_id':str(idx),'position':i} for p,d in [('train',train),('test',test)]+[(f'client_{i+1}',d) for i,d in enumerate(clients)] for i,idx in enumerate(d.index)]).to_csv(out/'partitions.csv',index=False)
    write_json(out/'partition_diagnostics.json',{'train_n':len(train),'test_n':len(test),'client_n':[len(d) for d in clients], 'client_unique_n':[int(d.index.nunique()) for d in clients], 'pairwise_client_overlap':{f'{i+1}_{j+1}':len(set(clients[i].index)&set(clients[j].index)) for i in range(3) for j in range(i+1,3)},'train_test_overlap':len(set(train.index)&set(test.index)),'preprocessing':'author whole-dataset transforms; not held-out-clean','client_sampling':'author replacement sampling; overlap permitted'})
    generations=2 if profile=='smoke' else 100; draws=100 if profile=='smoke' else 1000
    config={'profile':profile,'population':12 if profile=='smoke' else 100,'generations':generations,'smc_draws':draws,'chains':2,'jobs':jobs,'rng_seed':seed,'author_smc_seed':1,'author_prediction_seed':42,'candidate_delta':6,'n0':200,'task':0,'arr_id':0,'source_notebook_sha256':sha(repo/'examples/BFSR.ipynb'),'worker_sha256':sha(Path(__file__).resolve()),'environment_sha256':os.environ['E07_ENV_SHA']}
    cp=out/'config.json'
    if cp.exists() and json.loads(cp.read_text())!=config: raise RuntimeError('Run config changed; use a new run directory')
    write_json(cp,config)
    def dump(obj,path):
        tmp=path.with_suffix(path.suffix+'.tmp')
        with open(tmp,'wb') as f: cloudpickle.dump(obj,f)
        os.replace(tmp,path)
    stage=out/'stage1.pkl'; stage_marker=out/'stage1.json'
    if stage_marker.exists():
        receipt=verify_marker(stage_marker)
        with open(stage,'rb') as f: models=cloudpickle.load(f)
        assert len(models)==receipt['candidate_n']; print('RESUME completed stage 1',len(models),flush=True)
    else:
        random.seed(seed); np.random.seed(seed); start=time.perf_counter(); sr=ns['sr']
        # Same author fit call. The smoke profile deliberately reduces search budget.
        sr.fit(data=data,features=ns['features'],operations=ns['operations'],fitness_functions=ns['fitness_functions'],generations_to_train=generations,n_jobs=jobs,verbose=2)
        if sr.generation<generations: raise RuntimeError(f'Incomplete GP: {sr.generation}/{generations}')
        models=sr.get_delta_programs(6)
        if not models: raise RuntimeError('Author delta selection returned no candidates')
        dump(models,stage); commit_files(stage_marker,[stage],{'candidate_n':len(models),'generation':int(sr.generation),'seconds':time.perf_counter()-start})
    print('STAGE 2:',len(models),'candidates',flush=True)
    rows=[]
    for i,mod in enumerate(models):
        d=out/f'candidate_{i:04d}'; d.mkdir(exist_ok=True); marker=d/'receipt.json'
        if marker.exists(): rows.append(verify_marker(marker)['row']); continue
        t=time.perf_counter(); expression=str(mod.program); row={'candidate':i,'expression':expression,'status':'FAIL','log_marginal':None,'seconds':None,'error':None}; artifacts=[]
        try:
            # Mirrors author cell 26, except the smoke-only draw count and explicit error handling.
            mod.is_fitness_to_minimize[mod.fitness_functions[0].label]=False
            mod.fitness_functions[0].minimize=False
            for j in range(1,4):
                f=mod.fitness_functions[j]; mod.is_fitness_to_minimize[f.label]=True; f.minimize=True; f.constants_optimization='scipy'; f.constants_optimization_conf={'task':'regression:wmse'}
            mod.compute_posterior_seq(n0=200,method='SMC',seed=1,draws=draws,chains=2)
            marginal=np.asarray(mod.marginal_likelihood,dtype=float)
            if marginal.shape!=(3,) or not np.isfinite(marginal).all(): raise RuntimeError(f'Invalid author marginal likelihood: {marginal}')
            mod.trace.to_netcdf(str(d/'posterior.nc')); artifacts.append(d/'posterior.nc')
            dump(mod,d/'model.pkl'); artifacts.append(d/'model.pkl')
            row.update(status='PASS',log_marginal=float(marginal.sum()),client_log_marginals=marginal.tolist())
        except Exception as e:
            row['error']=repr(e); (d/'error.txt').write_text(traceback.format_exc()); artifacts.append(d/'error.txt')
        row['seconds']=time.perf_counter()-t; commit_files(marker,artifacts,{'row':row}); rows.append(row); print(f'SMC {i+1}/{len(models)} {row["status"]}',flush=True)
        pd.DataFrame(rows).to_csv(out/'candidate_results.csv',index=False)
    pd.DataFrame(rows).to_csv(out/'candidate_results.csv',index=False)
    good=[r for r in rows if r['status']=='PASS']
    if not good: raise RuntimeError('All original BFSR posterior candidates failed; no substitute model')
    winner=max(good,key=lambda r:r['log_marginal']); d=out/f'candidate_{winner["candidate"]:04d}'; verify_marker(d/'receipt.json')
    marker=out/'final_receipt.json'
    if marker.exists(): print('RESUME completed result',verify_marker(marker)['metrics'],flush=True); return
    with open(d/'model.pkl','rb') as f: model=cloudpickle.load(f)
    pps=model.pps(test,seed=42); arr=np.asarray(pps.predictions['out'].transpose('chain','draw',...).values)
    if arr.shape[-1]!=len(test) or not np.isfinite(arr).all(): raise RuntimeError(f'Invalid posterior predictions {arr.shape}')
    samples=arr.reshape(-1,len(test)); y=test[ns['target']].to_numpy(); pred=samples.mean(0); q=np.quantile(samples,[.025,.25,.75,.975],axis=0)
    pd.DataFrame({'row_id':test.index,'y':y,'pred':pred,'lo95':q[0],'lo50':q[1],'hi50':q[2],'hi95':q[3]}).to_csv(out/'predictions.csv',index=False)
    np.savez_compressed(out/'predictions.npz',y=y,pred=pred,quantiles=q,samples=samples)
    dump(model,out/'selected_model.pkl')
    metrics={'profile':profile,'status':'PASS' if len(good)==len(rows) else 'PARTIAL_CANDIDATE_SUCCESS','selected_candidate':winner['candidate'],'expression':winner['expression'],'complexity':int(model.complexity),'mse':float(mean_squared_error(y,pred)),'rmse':float(np.sqrt(mean_squared_error(y,pred))),'nmse':float(mean_squared_error(y,pred)/np.var(y)),'mae':float(mean_absolute_error(y,pred)),'r2':float(r2_score(y,pred)),'coverage50':float(np.mean((y>=q[1])&(y<=q[2]))),'coverage95':float(np.mean((y>=q[0])&(y<=q[3]))),'mean_width95':float(np.mean(q[3]-q[0])),'n_test':len(y),'candidate_n':len(rows),'successful_candidate_n':len(good),'failed_candidate_n':len(rows)-len(good),'native_example_not_clean_benchmark':True}
    write_json(out/'metrics.json',metrics); pd.DataFrame([metrics]).to_csv(out/'metrics.csv',index=False)
    commit_files(marker,[out/x for x in ['metrics.json','metrics.csv','predictions.csv','predictions.npz','selected_model.pkl','candidate_results.csv','partitions.csv','partition_diagnostics.json']],{'metrics':metrics}); print(json.dumps(metrics,indent=2),flush=True)

if __name__=='__main__': run(sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4]),int(sys.argv[5]))
