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


LEGACY_WORKER_SHA = "381adca5a0da0dfc991ffc8bdd4580cc19e7bde1a47c695e3ee671056a2453ca"

def dump_pickle(obj, path):
    import cloudpickle
    tmp=path.with_suffix(path.suffix+'.tmp')
    with open(tmp,'wb') as f: cloudpickle.dump(obj,f)
    os.replace(tmp,path)

def migrate_config(cp, config):
    if not cp.exists():
        write_json(cp,config); return
    previous=json.loads(cp.read_text())
    if previous==config: return
    expected=dict(config,worker_sha256=LEGACY_WORKER_SHA)
    if previous!=expected: raise RuntimeError('Scientific configuration changed; refuse checkpoint migration')
    stage=cp.parent/'stage1.json'
    if stage.exists(): verify_marker(stage)
    backup=cp.parent/'config_v1.json'
    if backup.exists() and json.loads(backup.read_text())!=previous: raise RuntimeError('Conflicting legacy config backup')
    if not backup.exists(): write_json(backup,previous)
    write_json(cp.parent/'recovery_migration.json',{'previous_worker_sha256':LEGACY_WORKER_SHA,'new_worker_sha256':config['worker_sha256'],'stage1_verified':stage.exists(),'scientific_settings_unchanged':True})
    write_json(cp,config)
    print('RECOVERY: validated v1 configuration; original preserved',flush=True)

def retry_directory(d):
    # Only retry failed candidates; archive the entire attempt, including partial output.
    marker=d/'receipt.json'
    if not marker.exists(): return None
    row=verify_marker(marker)['row']
    if row['status']=='PASS': return row
    if row['status']!='FAIL': raise RuntimeError('Unexpected candidate status')
    history=d.parent/'retry_history'/d.name; history.mkdir(parents=True,exist_ok=True)
    k=1
    while (history/f'attempt_{k:03d}').exists(): k+=1
    os.replace(d,history/f'attempt_{k:03d}'); d.mkdir()
    print('RECOVERY: preserved and retrying failed candidate',d.name,flush=True)
    return None

def save_posterior_artifacts(mod, d, artifacts, row, engine='h5netcdf'):
    # Author's original fitted model and full unmodified InferenceData are primary evidence.
    # NetCDF is an optional numeric posterior projection, NOT the complete SMC trace.
    import numpy as np
    import cloudpickle
    dump_pickle(mod.trace,d/'trace_full.pkl'); artifacts.append(d/'trace_full.pkl')
    dump_pickle(mod,d/'model.pkl'); artifacts.append(d/'model.pkl')
    with open(d/'model.pkl','rb') as f: restored=cloudpickle.load(f)
    if not hasattr(restored,'trace') or not hasattr(restored,'pps'): raise RuntimeError('Reloaded model missing trace/predictive method')
    del restored
    info={'format':'full raw InferenceData in trace_full.pkl and model.pkl','netcdf_scope':'posterior group only; original SMC sample_stats retained in full pickle','netcdf_status':'FAIL','trace_groups':list(mod.trace.groups()),'dropped_posterior_variables':[]}
    tmp=d/'posterior_numeric.tmp.nc'
    try:
        post=mod.trace.posterior.copy(deep=True)
        bad=[str(k) for k in post.variables if post[k].dtype.kind not in 'biufc']
        info['dropped_posterior_variables']=bad
        post=post.drop_vars(bad)
        if not post.data_vars: raise RuntimeError('No numeric posterior variables')
        # Avoid attribute-encoding failures without touching the raw trace.
        post.attrs={}
        for k in post.variables: post[k].attrs={}; post[k].encoding={}
        post.to_netcdf(str(tmp),engine=engine)
        import xarray as xr
        with xr.open_dataset(tmp,engine=engine) as check:
            if set(check.data_vars)!=set(post.data_vars): raise RuntimeError('NetCDF projection variable mismatch')
            for k in post.data_vars: np.testing.assert_allclose(check[k].values,post[k].values,equal_nan=True)
        os.replace(tmp,d/'posterior_numeric.nc'); artifacts.append(d/'posterior_numeric.nc'); info['netcdf_status']='PASS'
    except Exception as exc:
        info['netcdf_error']=repr(exc); (d/'netcdf_error.txt').write_text(traceback.format_exc()); artifacts.append(d/'netcdf_error.txt')
        if tmp.exists(): tmp.unlink()
        print('OPTIONAL NETCDF EXPORT FAILED; RAW TRACE AND MODEL SAVED:',repr(exc),flush=True)
    write_json(d/'posterior_export.json',info); artifacts.append(d/'posterior_export.json')
    row['netcdf_status']=info['netcdf_status']
    try:
        import arviz as az
        summary=az.summary(mod.trace,kind='diagnostics')
        summary.to_csv(d/'posterior_diagnostics.csv'); artifacts.append(d/'posterior_diagnostics.csv')
        row['diagnostics_status']='AVAILABLE_NOT_CONVERGENCE_GUARANTEE'
    except Exception as exc:
        (d/'diagnostics_error.txt').write_text(traceback.format_exc()); artifacts.append(d/'diagnostics_error.txt'); row['diagnostics_status']='UNAVAILABLE'; print('Diagnostic summary unavailable:',repr(exc),flush=True)


# Recovery is specifically bound to the user's observed generation-75 artifact.
ORIGINAL_SHA = 'b896dc2e62211b6b5ed87b17bbffb44de7f2b672b8e9bb6145a80ae2ed518b89'
V2_SHA = 'b23dbc6fb0edb74e45042cb94bbc7fa1dec71475f367a8e4ea0ca7890202e3cd'
ENV_SHA = '791026c84142efdbb8c5d8941a892e0c2d8f265f97dbc3cf64be4e2277033c13'
NOTEBOOK_SHA = 'a9b42454555cf8b3449d0599b8148ed51cba5865a3c19911730e9cfaa2dfbe10'

def require(ok, msg):
    if not ok: raise RuntimeError(msg)

def original_native(out):
    return out.parent.parent/'native'

def verify_original(out, config):
    src=original_native(out); cfg=json.loads((src/'config.json').read_text())
    require(cfg==dict(config,worker_sha256=V2_SHA),'Original configuration mismatch; no restart')
    require(config['environment_sha256']==ENV_SHA and config['source_notebook_sha256']==NOTEBOOK_SHA,'Frozen environment/source mismatch')
    ck=src/'author_checkpoint.client.sr'; meta=json.loads((src/'author_checkpoint.client.sr.metadata.json').read_text())
    require(meta['generation']==75 and meta['generations_to_train']==100 and meta['population_size']==100,'Original metadata mismatch')
    require(sha(ck)==ORIGINAL_SHA,'Original checkpoint fingerprint mismatch; no restart')
    return ck

def committed_checkpoints(folder):
    return sorted(folder.glob('gen_*/receipt.json'),key=lambda p:int(p.parent.name.split('_')[-1]))

def choose_checkpoint(out, original):
    records=committed_checkpoints(out/'generation_checkpoints')
    if not records: return original,75,None
    # Do not silently roll back a corrupted committed checkpoint.
    m=records[-1]; r=verify_marker(m); g=int(m.parent.name.split('_')[-1]);
    require(76<=g<=100 and r['generation']==g and r['original_sha256']==ORIGINAL_SHA,'Invalid checkpoint receipt')
    require(set(r['files'])=={'population.sr','population.sr.metadata.json','population.sr.summary.csv','rng.pkl'},'Incomplete checkpoint receipt')
    return m.parent/'population.sr',g,m.parent/'rng.pkl'

def validate_loaded(sr, ns, generation):
    import pandas as pd
    require(sr.generation==generation and sr.generations_to_train==100,'Restored generation/target mismatch')
    require(sr.population_size==100 and len(sr.population)==100,'Restored population mismatch')
    ref=ns['sr']
    for k in ['client_name','tournament_size','parsimony','parsimony_decay','genetic_algorithm','genetic_operators_frequency','const_range']:
        require(getattr(sr,k)==getattr(ref,k),f'Restored setting mismatch: {k}')
    require(list(sr.features)==list(ns['features']),'Feature mismatch')
    require([x['symbol'] for x in sr.operations]==[x['symbol'] for x in ns['operations']],'Operator mismatch')
    a,b=sr.fitness_functions,ns['fitness_functions']; require(len(a)==len(b)==5,'Fitness count mismatch')
    for x,y in zip(a,b):
        require(type(x)==type(y) and x.label==y.label and x.target==y.target and x.minimize==y.minimize,'Fitness definition mismatch')
        require(x.constants_optimization==y.constants_optimization and x.constants_optimization_conf==y.constants_optimization_conf,'Optimizer mismatch')
        if isinstance(y.data,list):
            require(isinstance(x.data,list) and len(x.data)==len(y.data),'Client count mismatch')
            for xx,yy in zip(x.data,y.data): pd.testing.assert_frame_equal(xx,yy,check_exact=True)
        else: pd.testing.assert_frame_equal(x.data,y.data,check_exact=True)
    require(getattr(a[0],'n0',None)==getattr(b[0],'n0',None),'n0 mismatch')

def resume_population(ns, out, config):
    import numpy as np, cloudpickle, shutil, tempfile
    from symbolic_regression.callbacks.CallbackBase import MOSRCallbackBase
    source=verify_original(out,config)
    path,g,rng=choose_checkpoint(out,source)
    print('RESTORING GENERATION',g,'FROM',path,flush=True)
    # Only load the user's own SHA-verified checkpoint or our receipt-verified descendant.
    sr=ns['sr'].load_model(str(path)); validate_loaded(sr,ns,g)
    if rng is None:
        random.seed(config['rng_seed']); np.random.seed(config['rng_seed'])
    else:
        with open(rng,'rb') as f: states=cloudpickle.load(f)
        random.setstate(states[0]); np.random.set_state(states[1])
    sr._callback_terminate=False
    write_json(out/'continuation.json',{'original_generation':75,'original_sha256':ORIGINAL_SHA,'loaded_generation':g,'loaded_checkpoint':str(path),'population':len(sr.population),'rng':'parent RNG restored for V3 receipts; generation-75 original RNG unavailable; multiprocessing schedule not guaranteed','exact_replay':False})
    print(f'RESTORE PASS: {g}/100; {len(sr.population)} individuals; original preserved',flush=True)
    class RecoveryCheckpoint(MOSRCallbackBase):
        def on_generation_end(self):
            try:
                generation=int(self.sr.generation); dest=out/'generation_checkpoints'/f'gen_{generation:03d}'
                dest.mkdir(parents=True,exist_ok=True)
                # Author save_model uses its own compression format; local staging protects committed Drive snapshots.
                with tempfile.TemporaryDirectory(prefix='bf_checkpoint_',dir='/content') as tmp:
                    base=Path(tmp)/'population'; self.sr.save_model(str(base),checkpoint_overwrite=True)
                    files=[]
                    for name in ['population.sr','population.sr.metadata.json','population.sr.summary.csv']:
                        src=Path(tmp)/name; target=dest/name; partial=dest/(name+'.tmp')
                        shutil.copyfile(src,partial); require(sha(src)==sha(partial),'Checkpoint transfer hash mismatch'); os.replace(partial,target); files.append(target)
                    dump_pickle((random.getstate(),np.random.get_state()),dest/'rng.pkl'); files.append(dest/'rng.pkl')
                    require(json.loads((dest/'population.sr.metadata.json').read_text())['generation']==generation,'Checkpoint generation mismatch')
                    commit_files(dest/'receipt.json',files,{'generation':generation,'original_sha256':ORIGINAL_SHA})
                write_json(out/'progress.json',{'generation':generation,'target':100,'checkpoint_receipt':str(dest/'receipt.json'),'original_generation':75,'exact_replay':False})
                print(f'CHECKPOINT VERIFIED: {generation}/100',flush=True)
                # Retain two most recent committed descendants, plus the immutable generation-75 original.
                for marker in committed_checkpoints(dest.parent)[:-2]: shutil.rmtree(marker.parent)
            except Exception:
                (out/'checkpoint_error.txt').write_text(traceback.format_exc()); print(traceback.format_exc(),flush=True)
                self.sr._callback_terminate=True
                raise
    # Replace only the save callback, never write to the original native folder.
    sr.callbacks=list(ns['sr'].callbacks[1:])+[RecoveryCheckpoint()]
    return sr,g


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
    require(profile=='native','V3 is native recovery only')
    verify_original(out,config)
    if cp.exists(): require(json.loads(cp.read_text())==config,'V3 configuration mismatch')
    else: write_json(cp,config)
    def dump(obj,path):
        tmp=path.with_suffix(path.suffix+'.tmp')
        with open(tmp,'wb') as f: cloudpickle.dump(obj,f)
        os.replace(tmp,path)
    final=out/'final_receipt.json'
    if final.exists(): print('RESUME completed result',verify_marker(final)['metrics'],flush=True); return
    stage=out/'stage1.pkl'; stage_marker=out/'stage1.json'
    if stage_marker.exists():
        receipt=verify_marker(stage_marker)
        with open(stage,'rb') as f: models=cloudpickle.load(f)
        assert len(models)==receipt['candidate_n']; print('RESUME completed stage 1',len(models),flush=True)
    else:
        start=time.perf_counter(); sr,loaded_generation=resume_population(ns,out,config)
        # Same author fit call. The smoke profile deliberately reduces search budget.
        if sr.generation<generations:
            sr.fit(data=data,features=ns['features'],operations=ns['operations'],fitness_functions=ns['fitness_functions'],generations_to_train=generations,n_jobs=jobs,verbose=1)
        require(sr.generation==100 and not sr._callback_terminate,'Recovery interrupted or checkpoint failed; re-run V3 only')
        require(choose_checkpoint(out,original_native(out)/'author_checkpoint.client.sr')[1]==100,'Missing generation-100 receipt')
        if sr.generation<generations: raise RuntimeError(f'Incomplete GP: {sr.generation}/{generations}')
        models=sr.get_delta_programs(6)
        if not models: raise RuntimeError('Author delta selection returned no candidates')
        dump(models,stage); commit_files(stage_marker,[stage],{'candidate_n':len(models),'generation':int(sr.generation),'seconds':time.perf_counter()-start,'resumed_from':loaded_generation,'original_generation':75,'exact_replay':False})
    final=out/'final_receipt.json'
    if final.exists(): print('RESUME completed result',verify_marker(final)['metrics'],flush=True); return
    print('STAGE 2:',len(models),'candidates',flush=True)
    rows=[]
    for i,mod in enumerate(models):
        d=out/f'candidate_{i:04d}'; d.mkdir(exist_ok=True); marker=d/'receipt.json'
        previous=retry_directory(d)
        if previous is not None: rows.append(previous); continue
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
            row['sampling_status']='FINITE_MARGINALS'
            row['client_log_marginals']=marginal.tolist()
            save_posterior_artifacts(mod,d,artifacts,row)
            row.update(status='PASS',log_marginal=float(marginal.sum()),client_log_marginals=marginal.tolist())
        except Exception as e:
            row['error']=repr(e); (d/'error.txt').write_text(traceback.format_exc()); artifacts.append(d/'error.txt'); print(traceback.format_exc(),flush=True)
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
