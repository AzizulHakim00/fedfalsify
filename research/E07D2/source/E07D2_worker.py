"""E07-D2: matched development benchmark; frozen estimators and native BFSR."""
import hashlib
import json
import random
import sys
import time
import traceback
from pathlib import Path

import cloudpickle
import numpy as np
import pandas as pd

import E07D1_worker as old
import E07D1R_worker as replay
import E07D1R2_worker as domain
import E07C_worker as external

A, B, C = old.A, old.B, old.C
FIXED = ('adaptive_group', 'adaptive_group_blind', 'structured_group',
         'pooled_BIC', 'dsl_sample', 'dirty_sample')
OPEN = ('bfsr_original', 'bfsr_domain', 'central_gp')
SCREENED = ('bfsr_original_screened', 'bfsr_domain_screened')
METHODS = FIXED + OPEN + SCREENED


def require(test, message):
    if not test:
        raise RuntimeError(message)


def digest_array(x, y):
    return hashlib.sha256(np.column_stack([x, y]).tobytes()).hexdigest()


def data(case):
    f, g, packets, inner, revision, inference, tests, train = C.data_with_training(case)
    require(len(train) == case['K'], 'Unexpected client count')
    for x, y in train:
        np.testing.assert_allclose(A.phi(x[:, 1:4]), x)
    return f, g, packets, inner, inference, tests, train


def design(case, out):
    f, g, packets, inner, inference, tests, train = data(case)
    detail = dict(condition=case, feature_names=list(old.FEATURES),
                  dictionary=list(C.TERMS), assumption=A.ASSUMPTIONS[case['regime']],
                  train_sha256=[digest_array(x, y) for x, y in train],
                  shifted_sha256=[digest_array(x, y) for x, y, _, _ in tests],
                  common_sha256=[digest_array(x, y) for _, _, x, y in tests],
                  train_n=[len(y) for x, y in train],
                  inner_train_n=[s[0][3] for s in inner],
                  inner_validation_n=[s[1][3] for s in inner],
                  heldout_n=[len(y) for x, y, xc, yc in tests],
                  scope='60% noisy training; inner 75/25 tuning within training; independent noiseless tests; separate noisy targets for coverage')
    out.mkdir(parents=True, exist_ok=True)
    p = out / 'design.json'
    if p.exists():
        require(json.loads(p.read_text()) == detail, 'Regenerated design mismatch')
    else:
        old.write_json(p, detail)
    return f, g, packets, inner, inference, tests, train


def write_csv(path, rows, columns=None):
    pd.DataFrame(rows, columns=columns).to_csv(path, index=False)


def model_predictions(case, method, tests, predict, *, posterior=False):
    """No test outcomes passed to predictors. Predictions are evaluated only after selection."""
    predictions, coverage, pairs = [], [], []
    for client, (x, y, xc, yc) in enumerate(tests):
        pair = []
        for di, (xx, yy) in enumerate(((x, y), (xc, yc))):
            name = ('shifted', 'common')[di]
            z = np.asarray(predict(client, xx), dtype=float)
            intervals = None
            if posterior:
                require(z.ndim >= 2 and z.shape[-1] == len(yy), 'Wrong predictive draw shape')
                z = z.reshape(-1, len(yy))
                if not np.isfinite(z).all():
                    raise ValueError('Nonfinite posterior predictive draws')
                pp = z.mean(axis=0)
                intervals = np.quantile(z, [.025, .25, .75, .975], axis=0)
            else:
                pp = np.broadcast_to(z, yy.shape)
            if not np.isfinite(pp).all():
                raise ValueError('Nonfinite point predictions')
            noisy = old.noise_y(case, client, di, yy)
            pair.append(pp)
            if intervals is not None:
                lo, l50, h50, hi = intervals
                coverage.append(dict(client=client, domain=name,
                    coverage95_noisy=float(np.mean((noisy >= lo) & (noisy <= hi))),
                    coverage50_noisy=float(np.mean((noisy >= l50) & (noisy <= h50))),
                    width95=float(np.mean(hi-lo)), width50=float(np.mean(h50-l50))))
            for j in range(len(yy)):
                row = dict(condition=case['id'], method=method, client=client, domain=name,
                           row=j, y=float(yy[j]), y_noisy=float(noisy[j]), pred=float(pp[j]))
                if intervals is not None:
                    row.update(zip(('lo95', 'lo50', 'hi50', 'hi95'), map(float, intervals[:, j])))
                predictions.append(row)
        pairs.append(tuple(pair))
    metrics = old.metrics_rows(case, method, tests, pairs)
    return old.aggregate(metrics), metrics, predictions, coverage


def save_evaluation(folder, row, result=None, artifacts=None):
    folder.mkdir(parents=True, exist_ok=True)
    artifacts = list(artifacts or [])
    if result is not None:
        aggregate, clients, predictions, coverage = result
        row.update(aggregate, status='PASS')
        write_csv(folder / 'client_metrics.csv', clients)
        write_csv(folder / 'predictions.csv', predictions)
        write_csv(folder / 'coverage.csv', coverage,
                  ['client','domain','coverage95_noisy','coverage50_noisy','width95','width50'])
        artifacts.extend(folder / n for n in ('client_metrics.csv', 'predictions.csv', 'coverage.csv'))
    old.commit_files(folder / 'receipt.json', artifacts, {'row': row})
    print('EVALUATION', row['method'], row['status'], flush=True)


def fixed(case, case_dir, method):
    f, g, pk, inner, inference, tests, train = design(case, case_dir)
    folder = case_dir / 'evaluation' / method
    folder.mkdir(parents=True, exist_ok=True)
    st = [A.stats(x, y) for x, y in train]
    kind = A.ASSUMPTIONS[case['regime']]
    fit_kind = 'none' if method == 'adaptive_group_blind' else kind
    row = dict(condition=case['id'], method=method, status='FIT_FAILED',
               family='fixed_dictionary', supplied_regime_assumption=fit_kind if method in
               ('adaptive_group','adaptive_group_blind','structured_group') else 'not_used',
               structure_scope='declared recentered fixed-dictionary estimate')
    started = time.perf_counter()
    artifacts = []
    try:
        if method in ('adaptive_group', 'adaptive_group_blind'):
            b, info, records = C.tune_adaptive(inner, st, fit_kind)
            latent = None
        elif method == 'structured_group':
            b, info, records = B.tune(inner, st, fit_kind, method)
            latent = None
        elif method == 'pooled_BIC':
            gg, hh, yy, n = (sum(s[j] for s in st) for j in range(4))
            b = np.tile(A.bic_fit(gg, hh, yy, n), (len(st), 1))
            info, records, latent = dict(converged=True, fallback=False), [], None
        else:
            b, info, records, latent = external.tune_external(inner, st, method)
        old.write_json(folder / 'solver.json', info)
        write_csv(folder / 'tuning.csv', records)
        artifacts += [folder/'solver.json', folder/'tuning.csv']
        if b is None or not info.get('converged') or info.get('fallback'):
            raise ValueError('No certified optimizer fit; no substitute model')
        require(np.isfinite(b).all(), 'Nonfinite coefficients')
    except (ValueError, ArithmeticError, np.linalg.LinAlgError, RuntimeError) as exc:
        # Exact frozen external implementation raises RuntimeError for no certified fit.
        # Unexpected runtime errors are infrastructure failures, not scientific receipts.
        if isinstance(exc, RuntimeError) and not str(exc).startswith(('No certified fit','nonfinite external fit','Nonfinite')):
            raise
        row.update(error=repr(exc), fit_seconds=time.perf_counter()-started)
        (folder/'error.txt').write_text(traceback.format_exc())
        save_evaluation(folder, row, artifacts=artifacts+[folder/'error.txt'])
        return
    row['fit_seconds'] = time.perf_counter()-started
    row['theta_rmse'] = float(np.sqrt(np.mean((b-f-g)**2)))
    # Identifiability is evaluation-only. The blind fit is not given the regime.
    eligible = kind != 'none' and all(p['rank']==C.P and p['infer_rank']==C.P for p in pk)
    eligible = bool(eligible and all(np.all(B.hc3(x,y,list(range(C.P)))[2]) for x,y in inference))
    row['structure_eligible'] = eligible
    if eligible:
        s, d = A.decomposition(b, kind)
        truth = np.r_[f[None,:],g]
        row.update({'structure_'+k:v for k,v in A.metrics(np.r_[s[None,:],d],truth).items()})
    old.dump_pickle(dict(coefficients=b, latent=latent, solver=info), folder/'model.pkl')
    artifacts.append(folder/'model.pkl')
    try:
        result = model_predictions(case, method, tests, lambda i,x: x@b[i])
    except (ValueError, ArithmeticError) as exc:
        row.update(status='PREDICTION_FAILED',error=repr(exc))
        (folder/'error.txt').write_text(traceback.format_exc())
        save_evaluation(folder,row,artifacts=artifacts+[folder/'error.txt']); return
    save_evaluation(folder,row,result,artifacts)


def training_score(model, frames):
    """Training-only pooled GP BIC proxy, solely to cap candidate inventory."""
    rss, n = 0., 0
    for df in frames:
        with np.errstate(all='ignore'):
            pred = np.broadcast_to(np.asarray(model.program.evaluate(df),float), (len(df),))
            residual = df.target.to_numpy()-pred
            r = float(np.dot(residual,residual))
        if not np.isfinite(r):
            return None
        rss += r; n += len(df)
    return float(n*np.log(max(rss/n,1e-12))+int(model.complexity)*np.log(n))


def search(case, case_dir, topology, cfg):
    from symbolic_regression.SymbolicRegressor import SymbolicRegressor
    from symbolic_regression.operators import (OPERATOR_ADD, OPERATOR_SUB, OPERATOR_MUL,
        OPERATOR_DIV, OPERATOR_LOG, OPERATOR_EXP, OPERATOR_POW, OPERATOR_SQRT,
        OPERATOR_SIN, OPERATOR_COS)
    from symbolic_regression.multiobjective.fitness.Regression import FedWMSEBICScaled, WeightedMeanSquaredError
    from symbolic_regression.callbacks.CallbackStatistics import MOSRHistory, MOSRStatisticsComputation
    _,_,_,_,_,_,train = design(case, case_dir)
    frames = [old.frame(x,y) for x,y in train]
    pooled = pd.concat(frames,ignore_index=True)
    clients = frames if topology=='federated' else [pooled]
    folder = case_dir/'search'/topology; folder.mkdir(parents=True,exist_ok=True)
    seed = case['seed']*10 + A.REGIMES.index(case['regime'])
    random.seed(seed); np.random.seed(seed)
    # Same search grammar, population, generations, seed and operators. Native
    # federated vs pooled objectives differ by design; the centralized arm is not Bayesian.
    ops = [OPERATOR_ADD,OPERATOR_SUB,OPERATOR_MUL,OPERATOR_DIV,OPERATOR_LOG,
           OPERATOR_EXP,OPERATOR_POW,OPERATOR_SQRT,OPERATOR_SIN,OPERATOR_COS]
    conf = {'task':'regression:wmse'}
    fitness = [FedWMSEBICScaled(label='bicavg', data=clients, target='target', minimize=True,
                 constants_optimization='scipy',constants_optimization_conf=conf,n0=cfg['n0'])]
    fitness += [WeightedMeanSquaredError(label=f'mse_train_{i+1}',data=d,target='target',
                  minimize=False,hypervolume_reference=max(float(d.target.abs().max()),1e-6))
                for i,d in enumerate(clients)]
    sr = SymbolicRegressor(client_name='client', const_range=(-1,1), parsimony=.9,
             parsimony_decay=.95,population_size=cfg['population'],tournament_size=3,
             genetic_operators_frequency={k:1 for k in ['crossover','mutation','insert_node',
                 'delete_node','mutate_leaf','mutate_operator','simplification']},
             callbacks=[MOSRStatisticsComputation(statistics_computation_frequency=1,compute_hypervolume=True),
                        MOSRHistory(history_fpf_frequency=10)])
    started = time.perf_counter()
    # Unexpected GP/worker errors leave an unfinished stage rather than a fake completed fit.
    try:
        sr.fit(data=pooled,features=old.FEATURES,operations=ops,fitness_functions=fitness,
               generations_to_train=cfg['generations'],n_jobs=cfg['jobs'],verbose=1)
    except (FloatingPointError, OverflowError, ZeroDivisionError, np.linalg.LinAlgError) as exc:
        # Explicit numeric search failures are retained; no fallback search or extra budget.
        # Other errors (timeouts, API/environment issues) remain unfinished for investigation.
        old.dump_pickle([],folder/'stage1.pkl')
        write_csv(folder/'inventory.csv',[],['raw_index','expression','complexity','training_bic_proxy'])
        write_csv(folder/'selected.csv',[],['raw_index','expression','complexity','training_bic_proxy','candidate'])
        (folder/'error.txt').write_text(traceback.format_exc())
        row=dict(condition=case['id'],topology=topology,status='NUMERICAL_SEARCH_FAILED',
                 generation=int(getattr(sr,'generation',0) or 0),population=cfg['population'],
                 generation_budget=cfg['generations'],raw_candidates=0,candidate_n=0,
                 search_seconds=time.perf_counter()-started,seed=seed,error=repr(exc),
                 nominal_population_generation_slots=cfg['population']*cfg['generations'])
        old.commit_files(folder/'receipt.json',[folder/n for n in ['stage1.pkl','inventory.csv','selected.csv','error.txt']],{'row':row})
        print('SEARCH NUMERICAL FAILURE',row,flush=True);return
    require(sr.generation==cfg['generations'],'GP generations incomplete')
    raw_result = sr.get_delta_programs(6)
    raw = list(raw_result) if raw_result is not None else []
    inventory = []
    for i, m in enumerate(raw):
        try: score = training_score(m, frames)
        except (ValueError,ArithmeticError): score = None
        inventory.append(dict(raw_index=i, expression=str(m.program), complexity=int(m.complexity),
                              training_bic_proxy=score))
    ranked = sorted(inventory,key=lambda r:(r['training_bic_proxy'] is None,
                   r['training_bic_proxy'] if r['training_bic_proxy'] is not None else float('inf'),
                   r['complexity'],r['expression'],r['raw_index']))
    # Do not silently discard a nonfinite expression if there is room. Keep every raw candidate in inventory.
    selected = ranked[:cfg['candidate_cap']]
    for j,r in enumerate(selected): r['candidate'] = j
    chosen = [raw[r['raw_index']] for r in selected]
    old.dump_pickle(chosen,folder/'stage1.pkl')
    write_csv(folder/'inventory.csv',inventory, ['raw_index','expression','complexity','training_bic_proxy','candidate'])
    write_csv(folder/'selected.csv',selected, ['raw_index','expression','complexity','training_bic_proxy','candidate'])
    old.write_json(folder/'population_metadata.json',sr.metadata)
    row = dict(condition=case['id'],topology=topology,status='PASS' if chosen else 'NO_CANDIDATES',
               generation=int(sr.generation),generation_budget=cfg['generations'],population=cfg['population'],raw_candidates=len(raw),
               candidate_n=len(chosen),search_seconds=time.perf_counter()-started,seed=seed,
               nominal_population_generation_slots=cfg['population']*cfg['generations'])
    old.commit_files(folder/'receipt.json',[folder/n for n in ['stage1.pkl','inventory.csv','selected.csv','population_metadata.json']],{'row':row})
    print('SEARCH COMMIT', row, flush=True)


def load_search(case_dir, topology):
    folder=case_dir/'search'/topology
    rec=old.verify_marker(folder/'receipt.json')['row']
    with (folder/'stage1.pkl').open('rb') as f:
        models=cloudpickle.load(f)
    require(len(models)==rec['candidate_n'],'Search inventory mismatch')
    if models:
        selected=pd.read_csv(folder/'selected.csv',keep_default_na=False)
        require(len(selected)==len(models) and all(str(m.program)==r.expression for m,r in zip(models,selected.itertuples())),
                'Frozen expression mismatch')
    return models,rec


def configure(variant):
    if variant=='bfsr_original':
        replay.Program._num2symbols=replay.ORIGINAL_NUM
        replay.Program._get_lamb_expr=domain.NATIVE_LAMB
    elif variant=='bfsr_domain':
        domain.configure(domain.DOMAIN)
    else:
        raise ValueError(variant)


def diagnostic_gate(events, cfg, k):
    if len(events)!=k:
        return False
    for e in events:
        d=e.get('posterior_diagnostics',{}); names=e.get('posterior_variables',[])
        if e.get('sample_status')!='RETURNED' or e.get('chains')!=cfg['chains'] or e.get('draws')!=cfg['draws'] or not names:
            return False
        for key in ('r_hat','ess_bulk','ess_tail'):
            if len(d.get(key,[]))!=len(names): return False
            for value in d[key]:
                if value is None or not np.isfinite(value):return False
                if key=='r_hat' and value>cfg['rhat_max']:return False
                if key!='r_hat' and value<cfg['ess_min']:return False
    return True


def fit_candidate(case, case_dir, variant, index, cfg):
    # Both variants deserialize the same hash-verified stage1 candidate object.
    configure(variant)
    models,_=load_search(case_dir,'federated'); model=models[index]
    _,_,_,_,_,_,train=design(case,case_dir)
    clients=[old.frame(x,y) for x,y in train]
    require(len(model.fitness_functions)==len(clients)+1,'Unexpected fitness layout')
    for ff,df in zip(model.fitness_functions[1:],clients):
        pd.testing.assert_frame_equal(ff.data.reset_index(drop=True),df.reset_index(drop=True),check_exact=True)
    pooled=model.fitness_functions[0].data
    require(isinstance(pooled,(list,tuple)) and len(pooled)==len(clients),'Unexpected federated objective data')
    for a,b in zip(pooled,clients):pd.testing.assert_frame_equal(a.reset_index(drop=True),b.reset_index(drop=True),check_exact=True)
    folder=case_dir/'fits'/variant/f'candidate_{index:03d}';folder.mkdir(parents=True,exist_ok=True)
    row=dict(condition=case['id'],variant=variant,candidate=index,expression=str(model.program),
             status='FAIL',log_marginal=None,diagnostic_pass=False)
    events=[]; artifacts=[]; started=time.perf_counter()
    random.seed(cfg['sampling_seed']);np.random.seed(cfg['sampling_seed'])
    for j,ff in enumerate(model.fitness_functions):
        ff.minimize=j!=0;model.is_fitness_to_minimize[ff.label]=j!=0
        if j:
            ff.constants_optimization='scipy';ff.constants_optimization_conf={'task':'regression:wmse'}
    domain.install_client_diagnostics();replay.sample_instrumentation(events)
    try:
        model.compute_posterior_seq(n0=cfg['n0'],method='SMC',seed=cfg['sampling_seed'],
                                    draws=cfg['draws'],chains=cfg['chains'])
        ml=np.asarray(model.marginal_likelihood,dtype=float)
        if ml.shape!=(case['K'],) or not np.isfinite(ml).all():raise ValueError('Invalid marginal likelihoods')
        row.update(status='PASS',log_marginal=float(ml.sum()),client_log_marginals=ml.tolist(),
                   diagnostic_pass=diagnostic_gate(events,cfg,case['K']))
    except (MemoryError, OSError, ImportError, ModuleNotFoundError, AttributeError, TypeError, NameError):
        # Environment/API failures are not scientific candidate failures.
        raise
    except Exception as exc:
        row['error']=repr(exc);(folder/'error.txt').write_text(traceback.format_exc());artifacts.append(folder/'error.txt')
    finally:
        replay.restore_instrumentation()
    row['fit_seconds']=time.perf_counter()-started
    if row['status']=='PASS':old.save_posterior_artifacts(model,folder,artifacts,row)
    old.write_json(folder/'diagnostics.json',{'sample_events':events,'diagnostic_pass':row['diagnostic_pass'],
                  'scope':'per-client SMC summary; thresholds are screening, not proof of convergence'})
    artifacts.append(folder/'diagnostics.json')
    old.commit_files(folder/'receipt.json',artifacts,{'row':row})
    print('FIT COMMIT',variant,index,row['status'],'diagnostics',row['diagnostic_pass'],flush=True)


def evaluate_open(case, case_dir, method, cfg):
    _,_,_,_,_,tests,_=design(case,case_dir)
    folder=case_dir/'evaluation'/method
    folder.mkdir(parents=True,exist_ok=True)
    row=dict(condition=case['id'],method=method,status='ALL_CANDIDATES_FAILED',
             family='open_symbolic',structure_eligible=False,structure_scope='not comparable: no native shared/local decomposition')
    started=time.perf_counter();artifacts=[]
    if method=='central_gp':
        models,rec=load_search(case_dir,'centralized')
        row.update(raw_candidates=rec['raw_candidates'],candidate_n=len(models),
                   search_seconds=rec['search_seconds'],selection='training GP BIC proxy',posterior=False)
        if not models:
            row['status']='SEARCH_FAILED' if rec['status']=='NUMERICAL_SEARCH_FAILED' else 'NO_CANDIDATES';save_evaluation(folder,row);return
        sel=pd.read_csv(case_dir/'search'/'centralized'/'selected.csv')
        if not np.isfinite(float(sel.iloc[0].training_bic_proxy)):
            save_evaluation(folder,row);return
        winner=0; model=models[winner]
        row.update(candidate=winner,expression=str(model.program),complexity=int(model.complexity),
                   training_bic_proxy=float(sel.iloc[0].training_bic_proxy))
        old.dump_pickle(model,folder/'model.pkl');artifacts.append(folder/'model.pkl')
        predict=lambda i,x: model.program.evaluate(old.frame(x))
        posterior=False
    else:
        screened=method.endswith('_screened');variant=method.replace('_screened','');configure(variant)
        _,rec=load_search(case_dir,'federated')
        rows=[old.verify_marker(case_dir/'fits'/variant/f'candidate_{i:03d}'/'receipt.json')['row'] for i in range(rec['candidate_n'])]
        good=[r for r in rows if r['status']=='PASS']
        valid=[r for r in good if r['diagnostic_pass']]
        row.update(candidate_n=len(rows),successful_candidates=len(good),diagnostic_candidates=len(valid),
                   search_seconds=rec['search_seconds'],fit_seconds=sum(r['fit_seconds'] for r in rows),posterior=True,
                   selection='diagnostic-screened training marginal' if screened else 'native training marginal')
        eligible=valid if screened else good
        if not eligible:
            row['status']='SEARCH_FAILED' if rec['status']=='NUMERICAL_SEARCH_FAILED' else ('NO_DIAGNOSTIC_QUALIFIED' if good and screened else 'ALL_CANDIDATES_FAILED' if rows else 'NO_CANDIDATES')
            save_evaluation(folder,row);return
        best=max(eligible,key=lambda r:(r['log_marginal'],-r['candidate']))
        p=case_dir/'fits'/variant/f"candidate_{best['candidate']:03d}"/'model.pkl'
        with p.open('rb') as f:model=cloudpickle.load(f)
        row.update(candidate=best['candidate'],expression=best['expression'],complexity=int(model.complexity),
                   log_marginal=best['log_marginal'],winner_diagnostic_pass=best['diagnostic_pass'])
        def predict(i,x):
            return model.pps(old.frame(x),seed=42).predictions['out'].transpose('chain','draw',...).values
        posterior=True
    try:
        result=model_predictions(case,method,tests,predict,posterior=posterior)
    except (MemoryError,OSError,ImportError,AttributeError,TypeError,NameError):
        raise
    except Exception as exc:
        row.update(status='PREDICTION_FAILED',error=repr(exc),evaluation_seconds=time.perf_counter()-started)
        (folder/'error.txt').write_text(traceback.format_exc());save_evaluation(folder,row,artifacts=artifacts+[folder/'error.txt']);return
    row['evaluation_seconds']=time.perf_counter()-started
    save_evaluation(folder,row,result,artifacts)


def main():
    mode, case_json, directory, config_json, *extra = sys.argv[1:]
    case=json.loads(case_json);cfg=json.loads(config_json);out=Path(directory)
    if mode=='fixtures':
        out.mkdir(parents=True,exist_ok=True);domain.fixtures(out)
        # Freeze and recheck all 12 actual native operator matches, not just the eight patched nodes.
        table=pd.read_csv(out/'operator_consistency.csv');q=table[table.variant==domain.DOMAIN]
        require(len(q)==12 and q.numpy_equal.all() and q.tensor_equal.all(),'Expanded operator fixture mismatch')
        require(external.C_SOURCE == old.C_SOURCE, 'E07C and D1 frozen data/estimator sources differ')
        # E07C used a different numerical environment. Check its exact DSL/Dirty
        # solvers against its independent convex epigraph reference before benchmarking.
        rng=np.random.default_rng(64991);st=[]
        for i in range(3):
            x=np.c_[np.ones(40+8*i),rng.normal(size=(40+8*i,C.P-1))]
            y=x@np.r_[.5+i*.1,1.,-.4,0.,.2,0.,0.,0.,0.]+rng.normal(size=len(x))*.2
            st.append(A.stats(x,y))
        checks=[]
        for method in ('dsl_sample','dirty_sample'):
            _,info,_=external.external_fit(st,method,.6,1.5)
            ref=external.epigraph_reference(st,method,.6,1.5)
            gap=abs(info['objective']-ref)
            require(info['converged'] and gap<2e-5,'Independent external objective mismatch: '+method)
            checks.append(dict(method=method,objective=info['objective'],reference=ref,absolute_difference=gap,converged=info['converged']))
        write_csv(out/'external_solver_fixtures.csv',checks)
        print('NATIVE OPERATOR AND EXTERNAL SOLVER GATES PASS',flush=True)
    elif mode=='design':design(case,out)
    elif mode=='fixed':fixed(case,out,extra[0])
    elif mode=='search':search(case,out,extra[0],cfg)
    elif mode=='fit':fit_candidate(case,out,extra[0],int(extra[1]),cfg)
    elif mode=='evaluate':evaluate_open(case,out,extra[0],cfg)
    else:raise ValueError(mode)


if __name__=='__main__':
    main()
