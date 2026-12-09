"""Generation-boundary checkpoint adapter for the frozen E07-D2 worker.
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
