# ========================================================================
# FEDFALSIFY-IS | E07-D2 | GENERATION-LEVEL RESUME
# ========================================================================
# CPU runtime. Use the SAME Google Drive and existing E07-D2 output directory.
# Run this entire cell again after a disconnection. Do not run two copies.
MAX_NEW_CONDITIONS = 1       # None: run every remaining condition
STAGE_TIMEOUT_SECONDS = 14400  # Four-hour per-invocation allowance

from google.colab import drive
from pathlib import Path
import hashlib
import zipfile

drive.mount('/content/drive')
ROOT = Path('/content/drive/MyDrive/FedFalsify')
OUT = ROOT / 'E07D2_expanded_matched_v1'
FROZEN_WORKER_SHA = '7ce401b997055bb4d675dd129f15e33350d13065b62b1bdccaf197ce7c10083e'

# Reuse the exact scientific worker already saved by your existing run.
# No escaped or compressed source text and no new scientific worker version.
worker_path = OUT / 'source' / 'E07D2_worker.py'
if worker_path.is_file():
    worker_bytes = worker_path.read_bytes()
else:
    # Recover the original worker from an existing verified E07-D2 export.
    archives = sorted(OUT.glob('FedFalsify_E07D2_*Tables.zip'))
    worker_bytes = None
    for archive in archives:
        with zipfile.ZipFile(archive) as z:
            candidate = z.read('source/E07D2_worker.py')
            if hashlib.sha256(candidate).hexdigest() == FROZEN_WORKER_SHA:
                worker_bytes = candidate
                break
    if worker_bytes is None:
        raise RuntimeError('Original E07-D2 worker missing. Restore source/E07D2_worker.py from your audited partial ZIP.')
if hashlib.sha256(worker_bytes).hexdigest() != FROZEN_WORKER_SHA:
    raise RuntimeError('Frozen scientific worker hash mismatch. Do not overwrite previous results.')
WORKER_SOURCE = worker_bytes.decode('utf-8')

# Readable recovery adapter; executed in the same pinned Python environment.
GP_RECOVERY_SOURCE = r'''"""Generation-boundary checkpoint adapter for the frozen E07-D2 worker.
Only search execution is wrapped. No native BFSR source is modified.
"""
import hashlib
import json
import os
import random
import runpy
import shutil
import sys
import time
from pathlib import Path

import cloudpickle
import numpy as np
from symbolic_regression.SymbolicRegressor import SymbolicRegressor
from symbolic_regression.callbacks.CallbackBase import MOSRCallbackBase

VERSION = 'E07D2-generation-recovery-v1'
KEEP = 3
WORKER_SHA = '7ce401b997055bb4d675dd129f15e33350d13065b62b1bdccaf197ce7c10083e'


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def atomic_json(path, value):
    path = Path(path)
    temp = path.with_suffix('.json.tmp')
    with temp.open('w') as f:
        json.dump(value, f, indent=2, allow_nan=False)
        f.flush()
        os.fsync(f.fileno())
    os.replace(temp, path)


class GenerationStore:
    def __init__(self, folder, identity, budget, population):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=True)
        self.identity = identity
        self.budget = budget
        self.population = population
        self.prior_seconds = 0.0
        self.started = time.perf_counter()
        self.history = []
        self.loaded_generation = None
        self.last_generation = None

    def markers(self):
        return sorted(self.folder.glob('generation_[0-9][0-9][0-9].json'), reverse=True)

    def validate_model(self, model, generation):
        require(0 <= generation <= self.budget, 'Generation outside frozen budget')
        require(model.generation == generation, 'Checkpoint generation mismatch')
        require(model.generations_to_train == self.budget, 'Checkpoint training budget mismatch')
        require(model.population_size == self.population, 'Checkpoint population budget mismatch')
        require(len(model.population) == self.population, 'Incomplete checkpoint population')
        require(not model.procs, 'Checkpoint contains live worker processes')
        require(not model._callback_terminate, 'Checkpoint marked as terminated')
        if generation:
            require(generation in model.times.index, 'Missing generation timing')
            require(generation in model._fpf_fitness_history, 'Missing Pareto history')

    def load(self):
        markers = self.markers()
        errors = []
        for marker in markers:
            try:
                meta = read(marker)
            except (ValueError, OSError) as exc:
                errors.append(f'{marker.name}: {exc}')
                continue
            # Never fall back across protocols, cases or adapter versions.
            require(meta.get('identity') == self.identity, 'Checkpoint identity mismatch: ' + str(marker))
            g = int(marker.stem.split('_')[-1])
            payload = marker.with_suffix('.pkl')
            try:
                require(meta['generation'] == g, 'Marker generation mismatch')
                require(payload.is_file() and sha(payload) == meta['sha256'], 'Missing or corrupt checkpoint payload')
                # Only load trusted, locally generated research checkpoints after hash verification.
                with payload.open('rb') as f:
                    state = cloudpickle.load(f)
                require(state['identity'] == self.identity, 'Payload identity mismatch')
                require(state['generation'] == g, 'Payload generation mismatch')
                self.validate_model(state['model'], g)
                require(state['history'] == meta['resume_history'], 'Recovery history mismatch')
                require(state['seconds'] == meta['committed_seconds'], 'Recovery timing mismatch')
            except Exception as exc:
                errors.append(f'{marker.name}: {exc}')
                continue
            self.prior_seconds = float(state['seconds'])
            self.history = list(state['history']) + [g]
            self.loaded_generation = self.last_generation = g
            print(f'[GP RESUME] Restored generation {g}/{self.budget}', flush=True)
            for error in errors:
                print('[GP RECOVERY WARNING]', error, flush=True)
            # Quarantine newer invalid pairs so a later commit cannot prune valid
            # older snapshots in favor of a known corrupt newer generation.
            for invalid in markers:
                if invalid <= marker:
                    continue
                quarantine = self.folder / 'corrupt' / str(time.time_ns())
                quarantine.mkdir(parents=True)
                for p in (invalid, invalid.with_suffix('.pkl')):
                    if p.exists():
                        shutil.move(str(p), str(quarantine / p.name))
            return state
        if markers:
            raise RuntimeError('No valid committed GP checkpoint; refusing silent restart: ' + '; '.join(errors))
        print(f'[GP START] No committed generation; start 0/{self.budget}', flush=True)
        return None

    def save(self, sr, callback):
        g = int(sr.generation)
        self.validate_model(sr, g)
        require(self.last_generation is None or g > self.last_generation, 'Non-increasing checkpoint generation')
        stem = self.folder / f'generation_{g:03d}'
        payload, marker = stem.with_suffix('.pkl'), stem.with_suffix('.json')
        temp = payload.with_suffix('.pkl.tmp')
        # The adapter callback holds the storage context; remove just that callback
        # from the serialized state. All original callbacks and histories remain.
        callbacks = sr._callbacks
        require(callbacks[-1] is callback, 'Recovery callback must be last')
        py_rng, np_rng = random.getstate(), np.random.get_state()
        seconds = self.prior_seconds + time.perf_counter() - self.started
        sr._callbacks = callbacks[:-1]
        try:
            state = dict(identity=self.identity, generation=g, model=sr,
                         python_rng=py_rng, numpy_rng=np_rng,
                         seconds=seconds, history=list(self.history))
            with temp.open('wb') as f:
                cloudpickle.dump(state, f)
                f.flush()
                os.fsync(f.fileno())
            digest = sha(temp)
            os.replace(temp, payload)
            require(sha(payload) == digest, 'Checkpoint write verification failed')
            # Marker is the commit point. A crash before this leaves prior markers valid.
            atomic_json(marker, dict(identity=self.identity, generation=g, sha256=digest,
                                     bytes=payload.stat().st_size, committed_seconds=seconds,
                                     resume_history=list(self.history)))
            self.last_generation = g
        finally:
            sr._callbacks = callbacks
            random.setstate(py_rng)
            np.random.set_state(np_rng)
        # Keep three recent committed snapshots; delete marker first so a crash cannot
        # expose a committed marker with a deliberately deleted payload.
        # Prune by generation only after the newest checkpoint is safely committed.
        for old in self.markers()[KEEP:]:
            old.unlink()
            old.with_suffix('.pkl').unlink(missing_ok=True)
        print(f'[GP CHECKPOINT] Generation {g}/{self.budget} saved | '
              f'{payload.stat().st_size / 1024**2:.1f} MB | '
              f'committed search {seconds/60:.1f} min', flush=True)


class RecoveryCallback(MOSRCallbackBase):
    def __init__(self, store, stop_after=None):
        self.store = store
        self.stop_after = stop_after
        self.test_stopped = False

    def checkpoint(self):
        try:
            self.store.save(self.sr, self)
        except BaseException as exc:
            # Native BFSR swallows callback exceptions. Terminate the search process
            # explicitly rather than continuing for hours without valid checkpoints.
            print('[GP CHECKPOINT FATAL]', repr(exc), flush=True)
            os._exit(74)
        if self.stop_after is not None and self.sr.generation == self.stop_after:
            self.test_stopped = True
            self.sr._callback_terminate = True

    def on_initialization_end(self, **kwargs):
        self.checkpoint()

    def on_generation_end(self, **kwargs):
        self.checkpoint()


def run():
    # Existing worker CLI plus explicit checkpoint location and optional test stop.
    worker, checkpoint_folder, protocol_file, test_stop, *args = sys.argv[1:]
    worker = Path(worker)
    require(sha(worker) == WORKER_SHA, 'Frozen worker source mismatch')
    require(args[0] == 'search' and len(args) == 5, 'Recovery wrapper only accepts search')
    _, case_text, case_dir, cfg_text, topology = args
    case, cfg = json.loads(case_text), json.loads(cfg_text)
    case_dir = Path(case_dir)
    protocol = read(protocol_file)
    require(protocol['source_hashes']['E07D2_worker.py'] == WORKER_SHA, 'Frozen protocol worker mismatch')
    require(topology in ('federated', 'centralized'), 'Unknown topology')
    require(test_stop in ('none', '1'), 'Invalid test stop')
    test = case['id'] == 'GP_RESUME_FIXTURE'
    if not test:
        require(test_stop == 'none' and case in protocol['cases'] and cfg == protocol['config'], 'Production protocol mismatch')
    identity = dict(version=VERSION, case=case, config=cfg, topology=topology,
                    protocol_sha256=sha(protocol_file), worker_sha256=sha(worker),
                    adapter_sha256=sha(__file__), bfsr_commit=protocol['bfsr_commit'])
    store = GenerationStore(checkpoint_folder, identity, cfg['generations'], cfg['population'])
    original_fit = SymbolicRegressor.fit
    import E07D1_worker as old
    original_commit = old.commit_files

    def fit_with_recovery(self, *a, **kw):
        # Frozen worker has regenerated and checked design.json by this point.
        store.identity['design_sha256'] = sha(case_dir/'design.json')
        state = store.load()
        store.started = time.perf_counter()
        if state is not None:
            saved = state['model']
            require(saved.n_jobs == cfg['jobs'], 'Worker count changed')
            # Restore the whole regressor, not just expressions or best candidates.
            self.__dict__.clear()
            self.__dict__.update(saved.__dict__)
            for cb in self._callbacks:
                cb.sr = self
            random.setstate(state['python_rng'])
            np.random.set_state(state['numpy_rng'])
        cb = RecoveryCallback(store, None if test_stop == 'none' else int(test_stop))
        cb.sr = self
        self._callbacks.append(cb)
        try:
            if state is None:
                result = original_fit(self, *a, **kw)
            else:
                # Avoid fit() resetting saved fitness objects and configuration.
                # _fit uses an existing full population without reinitializing it.
                require(not a and 'data' in kw, 'Unexpected native fit signature')
                before = time.perf_counter()
                if self.generation < cfg['generations']:
                    result = self._fit(data=kw['data'], val_data=kw.get('val_data'))
                else:
                    # A final-generation snapshot is already sufficient to export
                    # the candidate inventory. Complete native end callbacks.
                    for original in self._callbacks[:-1]:
                        original.on_training_completed()
                    result = None
                self.training_duration += time.perf_counter() - before
        finally:
            self._callbacks = [c for c in self._callbacks if c is not cb]
        if cb.test_stopped:
            # Native loop returned at a generation boundary. No search receipt.
            print('[GP FIXTURE] Simulated interruption after committed generation 1', flush=True)
            raise SystemExit(75)
        require(self.generation == cfg['generations'], 'Search stopped before final generation')
        return result

    def commit_with_recovery(marker, files, extra):
        marker = Path(marker)
        if marker == case_dir/'search'/topology/'receipt.json':
            row = dict(extra['row'])
            # Original worker measures only this invocation. Add committed earlier
            # segments; time lost inside an interrupted generation is not recoverable.
            row['search_seconds'] += store.prior_seconds
            row['gp_recovery_version'] = VERSION
            row['gp_resumed_from_generation'] = store.loaded_generation
            row['gp_resume_count'] = len(store.history)
            row['search_time_scope'] = 'committed segments plus final attempt; excludes abandoned work'
            summary = marker.parent/'gp_recovery_summary.json'
            atomic_json(summary, dict(identity=store.identity, resume_history=store.history,
                                      last_saved_generation=store.last_generation,
                                      final_generation=row['generation'],
                                      prior_committed_seconds=store.prior_seconds,
                                      search_seconds=row['search_seconds'],
                                      bitwise_replay_guaranteed=False))
            extra = dict(extra, row=row)
            files = list(files) + [summary]
        return original_commit(marker, files, extra)

    SymbolicRegressor.fit = fit_with_recovery
    old.commit_files = commit_with_recovery
    sys.argv = [str(worker), *args]
    try:
        runpy.run_path(str(worker), run_name='__main__')
    finally:
        SymbolicRegressor.fit = original_fit
        old.commit_files = original_commit


if __name__ == '__main__':
    run()
'''

# -------------------------- Resumable launcher --------------------------
"""Readable Colab orchestration. Worker is supplied as a separate multiline source."""
import csv
import hashlib
import io
import json
import os
import shutil
import signal
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

# Immutable inputs: actual audited archives, not regenerated versions.
INPUTS = {
    'D1': ('E07D1_bfsr_pilot_v1', 'FedFalsify_E07D1_Final_Tables*.zip',
           '04aabc7520456bcd3cc992c8cf856edafa3c6a3a8f6016691b8525b5c3cee4db'),
    'D1R': ('E07D1R_sqrt_replay_v1', 'FedFalsify_E07D1R_Final_Tables*.zip',
            'f68aab615fdd2bf4a6fc93d59273231e2187c6d63a41e4931b7940fb318e594d'),
    'D1R2': ('E07D1R2_domain_audit_v1', 'FedFalsify_E07D1R2_Final_Tables*.zip',
             '5ebfc1d443a3a19ef1d0150f12cabb5f2e9d31b9457ea0cd0188630563b6e4be'),
}
COMMIT = '111a153460c7df310b8ded05f6f25a58e0bff6a6'
E07C_SHA = 'c5029755c389e8d9766b3a01c0c1520e33bbdca8241279b5948c0d34db6e1414'
E07C_URL = ('https://raw.githubusercontent.com/AzizulHakim00/fedfalsify/'
            '98b6a90e3d1f1045393831532da18ce0371c54fa/research/E07C/source/FedFalsify_E07C_Worker.py')
REGIMES = ('covariate_only','minority_sparse','mean_centered','reference_anchor','unconstrained','rank_alias')
FIXED = ('adaptive_group','adaptive_group_blind','structured_group','pooled_BIC','dsl_sample','dirty_sample')
BAYES = ('bfsr_original','bfsr_domain')
PRIMARY = FIXED + BAYES + ('central_gp',)
SENSITIVITY = tuple(m+'_screened' for m in BAYES)
METHODS = PRIMARY + SENSITIVITY


def require(test, msg):
    if not test: raise RuntimeError(msg)


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()


def sha_bytes(data): return hashlib.sha256(data).hexdigest()


def read(path): return json.loads(Path(path).read_text())


def write(path, value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(path.suffix+'.tmp')
    temp.write_text(json.dumps(value,indent=2,allow_nan=False))
    os.replace(temp,path)


def csv_write(path, rows, default=('condition','method','status')):
    rows=list(rows);keys=list(dict.fromkeys(k for r in rows for k in r)) or list(default)
    temp=path.with_suffix('.tmp')
    with temp.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
    os.replace(temp,path)


def case_plan():
    # Fresh development clusters, not protected confirmation seeds. Three seeds are
    # deliberately a small descriptive benchmark, not a powered inferential study.
    cases=[]
    for i,seed in enumerate((64901,64902,64903)):
        for j,regime in enumerate(REGIMES):
            cases.append(dict(id=f'D2_{i+1:02d}_{j+1:02d}',seed=seed,regime=regime,K=4,
                              balance='balanced',overlap='shifted' if i!=2 else 'common',
                              noise=.3 if (i+j)%2 else .1,
                              strength='weak' if regime in REGIMES[1:4] and i!=2 else 'standard'))
    # Begin with the weak heterogeneous, high-noise condition; no results used to order.
    return [cases[1]] + [c for c in cases if c['id']!=cases[1]['id']]


def settings():
    return dict(population=100,generations=50,jobs=2,candidate_cap=8,n0=96,
                draws=500,chains=4,sampling_seed=1,rhat_max=1.01,ess_min=400,
                grammar=['+','-','*','/','log','exp','pow','sqrt','sin','cos'])


def locate(root, sub, pattern, expected):
    for folder in (root/sub,root):
        for p in sorted(folder.glob(pattern)):
            if p.is_file() and sha(p)==expected: return p
    raise RuntimeError(f'Missing exact audited {pattern}. Restore it in {root/sub}. Do not regenerate old experiments.')


def audited_zip(path, expected):
    require(sha(path)==expected,'Archive fingerprint mismatch')
    with zipfile.ZipFile(path) as z:
        names=z.namelist();require(len(names)==len(set(names)) and z.testzip() is None,'Corrupt/duplicate archive')
        manifest=json.loads(z.read('evidence_sha256.json'))
        data={}
        for name in names:
            require(not name.startswith('/') and '..' not in Path(name).parts and not name.endswith('/'),'Unsafe ZIP member')
            b=z.read(name)
            if name!='evidence_sha256.json':require(sha_bytes(b)==manifest.get(name),'Evidence mismatch '+name)
            data[name]=b
    return data,dict(filename=path.name,sha256=expected,included_verified=len(data)-1,omitted=len(manifest)-len(data)+1)


def get_e07c(root):
    # Prefer the exact frozen file already on Drive; alternatively read from a verified archive
    # or the pinned GitHub snapshot. No access token is embedded or requested by the notebook.
    for name in ('FedFalsify_E07C_Worker.py','E07C_worker.py'):
        for p in [root/name, *sorted(root.glob('**/'+name))]:
            if p.is_file() and sha(p)==E07C_SHA:return p.read_bytes(),str(p)
    for p in sorted(root.glob('**/FedFalsify_E07C*Tables*.zip')):
        try:
            with zipfile.ZipFile(p) as z:
                for n in z.namelist():
                    if n.endswith('.py'):
                        b=z.read(n)
                        if sha_bytes(b)==E07C_SHA:return b,str(p)+'::'+n
        except zipfile.BadZipFile:continue
    try:
        with urllib.request.urlopen(E07C_URL,timeout=30) as h:b=h.read()
        require(sha_bytes(b)==E07C_SHA,'E07C source hash mismatch')
        return b,E07C_URL
    except Exception as e:
        raise RuntimeError('Exact E07C worker not found. Download research/E07C/source/FedFalsify_E07C_Worker.py from your GitHub repository into MyDrive/FedFalsify/ and rerun. Source hash must match the frozen protocol.') from e


def command(args, logdir, label, timeout, **kwargs):
    progress_folder = kwargs.pop('progress_folder', None)
    expected_exit = kwargs.pop('expected_exit', 0)
    args=list(map(str,args));logdir.mkdir(parents=True,exist_ok=True)
    p=logdir/f'{time.time_ns()}_{label.split()[0]}.log';start=time.monotonic()
    print('[RUN]',label,flush=True)
    with p.open('w') as f:
        f.write('COMMAND: '+repr(args)+'\n');f.flush()
        with subprocess.Popen(args,stdout=f,stderr=subprocess.STDOUT,start_new_session=True,**kwargs) as proc:
            try:
                while True:
                    elapsed=time.monotonic()-start
                    if elapsed>=timeout and proc.poll() is None:raise subprocess.TimeoutExpired(args,timeout)
                    try:code=proc.wait(timeout=min(20,max(.01,timeout-elapsed)));break
                    except subprocess.TimeoutExpired:
                        elapsed = time.monotonic() - start
                        if progress_folder is None:
                            print(f'      Working | {elapsed:.0f}s elapsed', flush=True)
                        else:
                            markers = sorted(Path(progress_folder).glob('generation_[0-9][0-9][0-9].json'))
                            if markers:
                                try:
                                    last = read(markers[-1])
                                    g = last['generation']
                                    total = last['identity']['config']['generations']
                                    print(f'      GP saved {g}/{total} | session {elapsed:.0f}s', flush=True)
                                except (OSError, ValueError, KeyError):
                                    print(f'      GP checkpoint updating | session {elapsed:.0f}s', flush=True)
                            else:
                                print(f'      GP initializing | session {elapsed:.0f}s', flush=True)
            except BaseException:
                if proc.poll() is None:
                    try:os.killpg(proc.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                    proc.wait()
                print('[STOP]',label,'| log:',p,flush=True);raise
    if code != expected_exit:
        # A fatal checkpoint callback may leave native child processes behind.
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        from collections import deque
        with p.open(errors='replace') as f: print(''.join(deque(f,maxlen=18)),flush=True)
        raise RuntimeError(f'Worker stopped: {label}. Full log: {p}. Incomplete stage will resume; do not delete checkpoints.')
    if expected_exit:
        print(f'[TEST STOP] {label} | expected exit {expected_exit}', flush=True)
    else:
        print(f'[DONE] {label} | {time.monotonic()-start:.1f}s', flush=True)


def prepare(root,out,runtime,worker_source,timeout):
    runtime.mkdir(parents=True,exist_ok=True);(out/'source').mkdir(parents=True,exist_ok=True)
    frozen={};audit={}
    for key,(sub,pattern,expected) in INPUTS.items():
        p=locate(root,sub,pattern,expected);frozen[key],audit[key]=audited_zip(p,expected)
        print(f"[PASS] {key}: {audit[key]['included_verified']} evidence files verified",flush=True)
    d1,d1r,d1r2=(frozen[k] for k in ('D1','D1R','D1R2'))
    p1=json.loads(d1['protocol.json']);p2=json.loads(d1r2['protocol.json']);s2=json.loads(d1r2['status.json'])
    require(p1['commit']==p2['bfsr_commit']==COMMIT,'Pinned source mismatch')
    require(s2['state']=='COMPLETE_DIAGNOSTIC' and s2['matched_attempts']==s2['matched_pass']==38 and s2['strong_attempts']==s2['evaluations']==s2['stress_conditions']==6,'D1R2 incomplete')
    require(all(s2[k] for k in ('native_fixture_gate','no_sampling_regression','unchanged_likelihood_gate','predictive_evaluation_gate','stress_execution_gate','strong_diagnostics_gate')),'D1R2 gates failed')
    require(p2['d1_sha256']==INPUTS['D1'][2] and p2['d1r_sha256']==INPUTS['D1R'][2],'Frozen linkage mismatch')
    sources={'E07D1_worker.py':d1['E07D1_worker.py'],'E07D1R_worker.py':d1r['E07D1R_worker.py'],
             'E07D1R2_worker.py':d1r2['E07D1R2_worker.py'],'environment_lock.txt':d1['environment_lock.txt'],
             'E07D2_worker.py':worker_source.encode()}
    for name,key in (('E07D1_worker.py','original_worker_sha256'),('E07D1R_worker.py','prior_worker_sha256'),('E07D1R2_worker.py','worker_sha256'),('environment_lock.txt','environment_sha256')):
        require(sha_bytes(sources[name])==p2[key],'Frozen source mismatch '+name)
    sources['E07C_worker.py'],where=get_e07c(root);audit['E07C']={'sha256':E07C_SHA,'source':where}
    hashes={n:sha_bytes(b) for n,b in sources.items()}
    for n,b in sources.items():
        target=out/'source'/n
        if target.exists():require(sha(target)==hashes[n],'Output source changed: '+n)
        else:target.write_bytes(b)
        (runtime/n).write_bytes(b)
    cfg=settings();cases=case_plan()
    protocol=dict(build='E07-D2-expanded-matched-v1',development_only=True,confirmation_seeds_used=False,
                  source_hashes=hashes,frozen_archives={k:v[2] for k,v in INPUTS.items()},bfsr_commit=COMMIT,
                  cases=cases,config=cfg,primary_methods=list(PRIMARY),sensitivity_methods=list(SENSITIVITY),
                  search='same federated stage1 for both BFSR variants; central GP separate matched nominal budget; training BIC proxy cap; no test selection',
                  reporting='native marginal winner primary; diagnostic-qualified sensitivity; failed predictions remain missing; common-success paired comparisons',
                  fixed_dictionary='exact frozen E07C estimators, same training partition; regime assumptions supplied to Adaptive/Structured; blind Adaptive control',
                  budget='nominal GP population x generations, not exact fitness evaluations, wall-clock parity or equal Bayesian work across method families',
                  uncertainty='noiseless mechanism NMSE; noisy predictive coverage only for Bayesian arms; no fixed-dictionary interval claims')
    p=out/'protocol.json'
    if p.exists():require(read(p)==protocol,'Frozen D2 protocol changed; use a separate version directory')
    else:write(p,protocol)
    if not (out/'input_audit.json').exists():write(out/'input_audit.json',audit)
    repo=runtime/'BFSR';logs=out/'run_logs'
    if not (repo/'.git').exists():command(['git','clone','--no-checkout','https://github.com/mattiabilla/BFSR.git',repo],logs,'Restore native BFSR',timeout)
    command(['git','-C',repo,'checkout','--detach',COMMIT],logs,'Verify pinned revision',timeout)
    require(subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()==COMMIT,'Incorrect checkout')
    for n,h in json.loads(d1['source_manifest.json']).items():require((repo/n).is_file() and sha(repo/n)==h,'Native source changed '+n)
    uv=shutil.which('uv')
    if not uv:
        command([sys.executable,'-m','pip','install','uv'],logs,'Install environment manager',timeout);uv=shutil.which('uv')
    require(uv,'uv unavailable');venv=runtime/'venv';py=venv/'bin/python'
    if not py.exists():
        command([uv,'python','install','3.11.11'],logs,'Restore Python',timeout)
        command([uv,'venv','--python','3.11.11',venv],logs,'Create environment',timeout)
    command([uv,'pip','sync','--python',py,runtime/'environment_lock.txt'],logs,'Restore locked dependencies',timeout)
    command([uv,'pip','check','--python',py],logs,'Check dependencies',timeout)
    require(subprocess.check_output([str(py),'-c','import platform;print(platform.python_version())'],text=True).strip()=='3.11.11','Wrong Python version')
    env=dict(os.environ,PYTHONPATH=str(repo)+os.pathsep+str(runtime),PYTHONDONTWRITEBYTECODE='1',PYTHONHASHSEED='0',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
    return protocol,py,repo,env


class Ledger:
    """Verified receipts; only committed artifacts enter scientific summaries."""
    def __init__(self,out,protocol):
        self.out=out;self.protocol=protocol;self.rows={};self.files={}
        for p in sorted((out/'cases').glob('**/receipt.json')):self.add(p)
        if (out/'fixtures'/'receipt.json').exists():self.add(out/'fixtures'/'receipt.json')
        self.validate()

    def add(self,p):
        p=Path(p);r=read(p);rel=p.relative_to(self.out).as_posix()
        require(isinstance(r.get('row'),dict) and isinstance(r.get('files'),dict),'Malformed receipt '+rel)
        for name,h in r['files'].items():
            require(Path(name).name==name and (p.parent/name).is_file() and sha(p.parent/name)==h,'Checkpoint corrupted '+str(p.parent/name))
            self.files[(p.parent/name).relative_to(self.out).as_posix()]=h
        self.files[rel]=sha(p);self.rows[rel]=r['row'];return r['row']

    def get(self,p):return self.rows.get(Path(p).relative_to(self.out).as_posix())

    def validate(self):
        cases={c['id']:c for c in self.protocol['cases']}
        for rel,r in self.rows.items():
            parts=Path(rel).parts
            if parts==('fixtures','receipt.json'):continue
            require(parts[0]=='cases' and parts[1] in cases,'Unexpected receipt path '+rel)
            cid=parts[1];require(r.get('condition')==cid,'Receipt condition mismatch '+rel)
            if parts[2]=='design':require(len(parts)==4,'Design receipt path')
            elif parts[2]=='search':
                require(len(parts)==5 and parts[3] in ('federated','centralized') and r.get('topology')==parts[3],'Search receipt identity')
                budget=self.protocol['config']['generations']
                require(0<=r['candidate_n']<=self.protocol['config']['candidate_cap'],'Search candidate budget mismatch')
                if r['status']=='NUMERICAL_SEARCH_FAILED':require(0<=r['generation']<=budget and r['candidate_n']==0,'Failed search receipt mismatch')
                else:require(r['status'] in ('PASS','NO_CANDIDATES') and r['generation']==budget,'Search generation budget mismatch')
            elif parts[2]=='fits':
                require(len(parts)==6 and parts[3] in BAYES and parts[4]==f"candidate_{r['candidate']:03d}" and r['variant']==parts[3],'Fit identity mismatch')
                sr=self.get(self.out/'cases'/cid/'search'/'federated'/'receipt.json')
                require(sr is not None and 0<=r['candidate']<sr['candidate_n'],'Fit outside search inventory')
            elif parts[2]=='evaluation':require(len(parts)==5 and parts[3] in METHODS and r['method']==parts[3],'Evaluation identity mismatch')
            else:raise RuntimeError('Unexpected receipt '+rel)

    def case_complete(self,c):
        p=self.out/'cases'/c['id']
        if not self.get(p/'design'/'receipt.json'):return False
        sr=self.get(p/'search'/'federated'/'receipt.json')
        if sr is None or self.get(p/'search'/'centralized'/'receipt.json') is None:return False
        return (all(self.get(p/'fits'/m/f'candidate_{i:03d}'/'receipt.json') is not None for m in BAYES for i in range(sr['candidate_n']))
                and all(self.get(p/'evaluation'/m/'receipt.json') is not None for m in METHODS))

    def status(self):
        self.validate();ev=[r for k,r in self.rows.items() if '/evaluation/' in k];fits=[r for k,r in self.rows.items() if '/fits/' in k]
        searches=[r for k,r in self.rows.items() if '/search/' in k]
        done=sum(self.case_complete(c) for c in self.protocol['cases'])
        primary=[r for r in ev if r['method'] in PRIMARY]
        s=dict(state='COMPLETE_DEVELOPMENT' if done==len(self.protocol['cases']) else 'PARTIAL',
               conditions_committed=done,conditions_total=len(self.protocol['cases']),
               primary_evaluations_committed=len(primary),primary_evaluations_total=len(PRIMARY)*len(self.protocol['cases']),
               primary_successes=sum(r['status']=='PASS' for r in primary),sensitivity_evaluations=len(ev)-len(primary),
               search_committed=len(searches),search_total=2*len(self.protocol['cases']),
               bayesian_fits_committed=len(fits),bayesian_fits_planned_for_committed_searches=2*sum(r['candidate_n'] for r in searches if r['topology']=='federated'),
               bayesian_fits_maximum=2*self.protocol['config']['candidate_cap']*len(self.protocol['cases']),
               bayesian_fit_pass=sum(r['status']=='PASS' for r in fits),diagnostic_pass=sum(bool(r['diagnostic_pass']) for r in fits),
               development_only=True,confirmation_seeds_used=False)
        write(self.out/'status.json',s);return s

    def export(self):
        # Full hash verification on resume and on final export; no repeated hashing of all
        # binary traces after each new candidate. CSV/status are written from verified receipts.
        status=self.status();ev=[r for k,r in self.rows.items() if '/evaluation/' in k];fits=[r for k,r in self.rows.items() if '/fits/' in k];searches=[r for k,r in self.rows.items() if '/search/' in k]
        case_map={c['id']:c for c in self.protocol['cases']}
        ev=[dict(case_map[r['condition']],**r) for r in ev];fits=[dict(case_map[r['condition']],**r) for r in fits]
        csv_write(self.out/'metrics_all.csv',ev);csv_write(self.out/'candidate_fits.csv',fits);csv_write(self.out/'search_cost.csv',searches)
        # Explicit denominator: summaries on successful evaluations only; report failure counts.
        summaries=[];pair=[]
        for m in METHODS:
            rows=[r for r in ev if r['method']==m];good=[r for r in rows if r['status']=='PASS']
            summaries.append(dict(method=m,planned=len(case_map),committed=len(rows),success=len(good),fail=len(rows)-len(good),
                                  mean_nmse=sum(r['nmse'] for r in good)/len(good) if good else None,
                                  mean_common_nmse=sum(r['common_nmse'] for r in good)/len(good) if good else None,
                                  mean_worst_client_mse=sum(r['worst_client_mse'] for r in good)/len(good) if good else None))
            if m=='adaptive_group':continue
            a={r['condition']:r for r in ev if r['method']=='adaptive_group' and r['status']=='PASS'}
            b={r['condition']:r for r in good};keys=sorted(a.keys()&b.keys())
            for cid in keys:
                pair.append(dict(condition=cid,seed=case_map[cid]['seed'],regime=case_map[cid]['regime'],method=m,
                                 reference='adaptive_group',nmse_delta=b[cid]['nmse']-a[cid]['nmse'],
                                 common_nmse_delta=b[cid]['common_nmse']-a[cid]['common_nmse'],
                                 worst_client_mse_delta=b[cid]['worst_client_mse']-a[cid]['worst_client_mse']))
        csv_write(self.out/'method_summary.csv',summaries);csv_write(self.out/'paired_common_success.csv',pair)
        grouped=[]
        for m in METHODS:
            for regime in REGIMES:
                rr=[r for r in ev if r['method']==m and r['regime']==regime];ok=[r for r in rr if r['status']=='PASS']
                grouped.append(dict(method=m,regime=regime,planned=sum(c['regime']==regime for c in case_map.values()),committed=len(rr),success=len(ok),fail=len(rr)-len(ok),
                                    mean_nmse=sum(r['nmse'] for r in ok)/len(ok) if ok else None,
                                    mean_common_nmse=sum(r['common_nmse'] for r in ok)/len(ok) if ok else None))
        csv_write(self.out/'method_by_regime.csv',grouped)
        seedrows=[]
        for m in METHODS:
            for seed in sorted({c['seed'] for c in case_map.values()}):
                pp=[r for r in pair if r['method']==m and r['seed']==seed]
                if pp:seedrows.append(dict(method=m,seed=seed,paired_conditions=len(pp),mean_nmse_delta=sum(r['nmse_delta'] for r in pp)/len(pp),mean_common_nmse_delta=sum(r['common_nmse_delta'] for r in pp)/len(pp)))
        csv_write(self.out/'paired_seed_summary.csv',seedrows)
        paired=[];by={(r['condition'],r['candidate'],r['variant']):r for r in fits}
        for cid,i,v in sorted(by):
            if v!=BAYES[0] or (cid,i,BAYES[1]) not in by:continue
            a,b=by[cid,i,BAYES[0]],by[cid,i,BAYES[1]];require(a['expression']==b['expression'],'Matched expression mismatch')
            paired.append(dict(condition=cid,candidate=i,original=a['status'],domain=b['status'],
                               original_diagnostic=a['diagnostic_pass'],domain_diagnostic=b['diagnostic_pass'],
                               log_marginal_delta=b['log_marginal']-a['log_marginal'] if a['status']==b['status']=='PASS' else None))
        csv_write(self.out/'paired_candidate_transitions.csv',paired)
        manifest=dict(self.files)
        extras=['protocol.json','input_audit.json','status.json','metrics_all.csv','candidate_fits.csv','search_cost.csv','method_summary.csv','paired_common_success.csv','paired_candidate_transitions.csv','method_by_regime.csv','paired_seed_summary.csv']
        for n in extras:manifest[n]=sha(self.out/n)
        for p in sorted((self.out/'source').iterdir()):
            if p.is_file():
                h=sha(p); require(h==self.protocol.get('source_hashes',{}).get(p.name,h),'Source changed '+p.name);manifest[p.relative_to(self.out).as_posix()]=h
        final=status['state']=='COMPLETE_DEVELOPMENT'
        if final:
            for n,h in manifest.items():require(sha(self.out/n)==h,'Final hash mismatch '+n)
        write(self.out/'evidence_sha256.json',manifest)
        target=self.out/('FedFalsify_E07D2_Final_Tables.zip' if final else 'FedFalsify_E07D2_Partial_Tables.zip')
        tmp=target.with_suffix('.tmp')
        with zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED) as z:
            for n in sorted(manifest):
                if Path(n).suffix.lower() in ('.csv','.json','.txt','.py','.log'):z.write(self.out/n,n)
            z.write(self.out/'evidence_sha256.json','evidence_sha256.json')
        os.replace(tmp,target);write(self.out/'archive_export.json',dict(filename=target.name,sha256=sha(target),state=status['state']))
        print(f"[EXPORT] {target.name} | conditions {status['conditions_committed']}/{status['conditions_total']} | primary {status['primary_evaluations_committed']}/{status['primary_evaluations_total']}",flush=True)
        return status


def preserve_interrupted(folder,out):
    # Preserve incomplete work separately; no completed receipt is ever overwritten.
    if folder.exists() and any(folder.iterdir()) and not (folder/'receipt.json').exists():
        dest=out/'_interrupted'/folder.relative_to(out)/str(time.time_ns())
        dest.parent.mkdir(parents=True,exist_ok=True);shutil.move(str(folder),str(dest))



# ========================================================================
# GENERATION-LEVEL RECOVERY | operational extension of frozen E07-D2
# ========================================================================
def register_recovery(out, runtime, protocol):
    name = 'E07D2_gp_recovery.py'
    content = GP_RECOVERY_SOURCE.encode()
    adapter_hash = sha_bytes(content)
    source = out / 'source' / name
    if source.exists():
        require(sha(source) == adapter_hash, 'Recovery adapter changed; do not mix versions')
    else:
        source.write_bytes(content)
    (runtime / name).write_bytes(content)
    recovery_protocol = {
        'build': 'E07D2-generation-recovery-v1',
        'original_protocol_sha256': sha(out / 'protocol.json'),
        'original_worker_sha256': protocol['source_hashes']['E07D2_worker.py'],
        'adapter_sha256': adapter_hash,
        'checkpoint_boundary': 'population initialization and each completed generation',
        'keep_recent_generations': 3,
        'native_source_modified': False,
        'parent_rng_saved': True,
        'bitwise_replay_guaranteed': False,
        'search_time_scope': 'committed segments plus final attempt; abandoned work excluded',
    }
    marker = out / 'source' / 'gp_recovery_protocol.json'
    if marker.exists():
        require(read(marker) == recovery_protocol, 'Recovery protocol mismatch')
    else:
        write(marker, recovery_protocol)
    print('[PASS] Generation recovery adapter registered; original protocol unchanged', flush=True)
    return runtime / name


def run_recovery_test(out, runtime, py, repo, env, adapter, cfg, timeout):
    # This is a separate engineering case, not one of the 18 development conditions.
    # A short native run is stopped at generation 1, then restored in another process.
    test_root = out / 'gp_recovery' / 'native_fixture'
    test_root.mkdir(parents=True, exist_ok=True)
    report = out / 'source' / 'gp_recovery_native_test.json'
    case = dict(id='GP_RESUME_FIXTURE', seed=64991, regime='covariate_only',
                K=4, balance='balanced', overlap='shifted', noise=.1,
                strength='standard')
    small = dict(cfg, population=12, generations=2, candidate_cap=2)
    case_dir = test_root / 'case'
    checkpoints = test_root / 'checkpoints'
    receipt = case_dir / 'search' / 'federated' / 'receipt.json'
    protocol_path = out / 'protocol.json'
    if report.exists():
        r = read(report)
        require(r['status'] == 'PASS' and r['adapter_sha256'] == sha(adapter)
                and r['protocol_sha256'] == sha(protocol_path), 'Native recovery test provenance mismatch')
        print('[REUSE] Native two-generation recovery test PASS', flush=True)
        return
    def test_run(stop, expected):
        command([py, '-u', '-B', adapter, runtime/'E07D2_worker.py', checkpoints,
                 protocol_path, stop, 'search', json.dumps(case), case_dir,
                 json.dumps(small), 'federated'], out/'run_logs',
                'GP_RECOVERY_TEST ' + ('interrupt' if stop == '1' else 'resume'),
                min(timeout, 3600), cwd=repo, env=env,
                progress_folder=checkpoints, expected_exit=expected)
    if not receipt.exists():
        if not (checkpoints/'generation_001.json').exists() and not (checkpoints/'generation_002.json').exists():
            test_run('1', 75)
        test_run('none', 0)
    r = read(receipt)
    for name, digest in r['files'].items():
        require(Path(name).name == name and sha(receipt.parent/name) == digest, 'Fixture receipt corrupted')
    s = read(receipt.parent/'gp_recovery_summary.json')
    require(r['row']['generation'] == 2 and r['row']['status'] in ('PASS','NO_CANDIDATES'), 'Native test did not complete two generations')
    require(1 in s['resume_history'] and s['last_saved_generation'] == 2, 'Native test did not restore generation 1')
    write(report, dict(status='PASS', adapter_sha256=sha(adapter),
                       protocol_sha256=sha(protocol_path), resumed_generations=s['resume_history'],
                       final_generation=2, population=12, engineering_only=True,
                       scope='native callback serialization and separate-process restoration; not bitwise replay'))
    print('[PASS] Native GP recovery test: generation 1 restored, generation 2 completed', flush=True)


def run_experiment(root,worker_source,max_new,timeout):
    root=Path(root);out=root/'E07D2_expanded_matched_v1';runtime=Path('/content/FedFalsify_E07D2_runtime')
    out.mkdir(parents=True,exist_ok=True);(out/'cases').mkdir(exist_ok=True)
    print('='*72+'\nFEDFALSIFY-IS | E07-D2 | EXPANDED MATCHED BENCHMARK\nCPU | 18 development conditions | no confirmation seeds\n'+'='*72,flush=True)
    protocol,py,repo,env=prepare(root,out,runtime,worker_source,timeout);cfg=protocol['config'];ledger=Ledger(out,protocol)
    print('[PASS] Existing checkpoint receipts and binary hashes verified:',len(ledger.rows),flush=True)
    adapter = register_recovery(out, runtime, protocol)

    def run(mode, c, d, *extra):
        label = ' '.join([mode.upper(), c.get('id',''), *map(str,extra)])
        if mode == 'search':
            # Kept OUTSIDE cases/.../search, so preserve_interrupted never moves it.
            cp = out / 'gp_recovery' / c['id'] / extra[0]
            command([py, '-u', '-B', adapter, runtime/'E07D2_worker.py', cp,
                     out/'protocol.json', 'none', mode, json.dumps(c), d,
                     json.dumps(cfg), *extra], out/'run_logs', label, timeout,
                    cwd=repo, env=env, progress_folder=cp)
        else:
            command([py, '-u', '-B', runtime/'E07D2_worker.py', mode,
                     json.dumps(c), d, json.dumps(cfg), *extra], out/'run_logs',
                    label, timeout, cwd=repo, env=env)
    def commit_local(folder,files,row):
        write(folder/'receipt.json',dict(row=row,files={p.name:sha(p) for p in files}));ledger.add(folder/'receipt.json')
    def stage(folder,mode,c,d,*extra):
        p=folder/'receipt.json'
        if ledger.get(p) is not None:
            row=ledger.get(p);print('[REUSE]',c['id'],mode,*extra,row.get('status','PASS'),flush=True);return row
        preserve_interrupted(folder,out)
        run(mode,c,d,*extra);require(p.exists(),'Worker returned without receipt '+str(p));row=ledger.add(p)
        status=ledger.status();print('[RESULT]',c['id'],mode,*extra,row.get('status','PASS'),
              f"| fits {status['bayesian_fits_committed']} | primary {status['primary_evaluations_committed']}/{status['primary_evaluations_total']}",flush=True)
        return row
    try:
        fixture=out/'fixtures'
        if ledger.get(fixture/'receipt.json') is None:
            preserve_interrupted(fixture,out);run('fixtures',{},fixture)
            commit_local(fixture,[fixture/'operator_consistency.csv',fixture/'fixture_status.json',fixture/'external_solver_fixtures.csv'],{'status':'PASS'})
        ledger.export()
        if any(not ledger.case_complete(c) for c in protocol['cases']):
            run_recovery_test(out, runtime, py, repo, env, adapter, cfg, timeout)
        ledger.export()
        new = 0
        for c in protocol['cases']:
            if ledger.case_complete(c):print('[REUSE] Complete condition',c['id'],flush=True);continue
            if max_new is not None and new>=max_new:break
            d=out/'cases'/c['id'];d.mkdir(parents=True,exist_ok=True)
            print('\n'+'-'*72+'\nCONDITION '+c['id']+' | '+c['regime']+' | '+c['strength']+' | noise '+str(c['noise'])+'\n'+'-'*72,flush=True)
            designfolder=d/'design';dp=designfolder/'receipt.json'
            if ledger.get(dp) is None:
                run('design',c,d);designfolder.mkdir(exist_ok=True)
                # keep design receipt adjacent to a copied design manifest; worker independently checks d/design.json
                shutil.copyfile(d/'design.json',designfolder/'design.json')
                commit_local(designfolder,[designfolder/'design.json'],{'condition':c['id'],'status':'PASS'})
            else:require(sha(d/'design.json')==sha(designfolder/'design.json'),'Case design differs from receipt')
            for m in FIXED:stage(d/'evaluation'/m,'fixed',c,d,m)
            ledger.export()
            fed=stage(d/'search'/'federated','search',c,d,'federated')
            stage(d/'search'/'centralized','search',c,d,'centralized')
            stage(d/'evaluation'/'central_gp','evaluate',c,d,'central_gp')
            ledger.export()
            for i in range(fed['candidate_n']):
                for m in BAYES:stage(d/'fits'/m/f'candidate_{i:03d}','fit',c,d,m,i)
            for m in BAYES+SENSITIVITY:stage(d/'evaluation'/m,'evaluate',c,d,m)
            require(ledger.case_complete(c),'Condition incomplete after planned actions');new+=1;ledger.export()
    except BaseException:
        # Save every committed receipt even if a later subprocess stops. Hard VM shutdown
        # can prevent this export; receipts on Drive remain the source of truth on resume.
        ledger.export();raise
    status=ledger.export();print('\nFINAL STATUS:',status['state'],'\nResults folder:',out,flush=True)
    print('Scientific success is not the same as computational completion. Inspect all failures and diagnostic flags.',flush=True)
    return status

# Execute or resume.
run_experiment(ROOT, WORKER_SOURCE, MAX_NEW_CONDITIONS, STAGE_TIMEOUT_SECONDS)
