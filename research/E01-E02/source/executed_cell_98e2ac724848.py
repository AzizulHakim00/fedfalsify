# FedFalsify V3 | E00 engineering, E01 reproduction, E02 diagnostics
# One Colab code cell. Run on CPU. All evidence is saved to Google Drive.
# Use one active runtime per RUN_ROOT; concurrent writers are not supported.
# This is a diagnostic study, NOT a new validated symbolic-discovery method.

# =====================================================================
# 01. USER SETTINGS
# =====================================================================

RUN_ROOT = '/content/drive/MyDrive/FedFalsify/E01_E02_diagnostic_v3'
MAX_CONDITIONS_THIS_RUN = None # None = finish all; e.g. 2 = quick preflight
UPDATE_EVERY = 5               # Dashboard refresh interval (conditions)
PREFLIGHT_ONLY = False           # First run: E00 only. Set False after PASS.
# A failed completed checkpoint is never silently discarded.
# Set True ONLY after inspecting its error and retaining its provenance.
QUARANTINE_CORRUPT_CHECKPOINTS = False

# Do not change the scientific settings below during an existing run.
SOURCE_REPO = 'AzizulHakim00/fedfalsify'
SOURCE_PIN = 'e58ff85a93a7498a6220a3032d153c02290de352'
V11_BLOB_SHA = '2704a9447ad19964a9eb1847c4ad081732494b6f'
REFERENCE_SHA256 = (
    'a7bf6240cd41a8ba0167f6263903aa3ee75b842535135ae31f7de4946a2b6197'
)
HISTORICAL_ARCHIVE_SHA256 = (
    '1e88f4da4bbdaadcca2c0bf4b8a0ab435514a6d0bcd6b4c7a5572f740d288909'
)
HISTORICAL_PYTHON = '3.13.15'
# Exact historical numerical packages, independently pinned test dependencies.
PINNED_PACKAGES = (
    'numpy==2.1.3',
    'pandas==2.2.3',
    'scipy==1.16.3',
    'pytest==8.3.5',
    'python-dateutil==2.9.0.post0',
    'pytz==2025.2',
    'tzdata==2025.2',
    'six==1.17.0',
    'pluggy==1.5.0',
    'iniconfig==2.1.0',
    'packaging==24.2',
)
PREFLIGHT_CONDITIONS = (
    ('quadratic_role_v10', 4, 'balanced', 'single', 0.10, 41991),
    ('dual_role_v10', 8, 'imbalanced', 'quarter', 0.30, 41992),
    ('anchor_contamination_null_v10', 8, 'balanced', 'none', 0.30, 41993),
)
DECLARING_ARMS = ('A_v11', 'R_predicted_core_refit', 'B_oracle_core')


HISTORICAL_SEEDS = tuple(range(29101, 29106))
DIAGNOSTIC_SEEDS = tuple(range(41001, 41013))
ARMS = (
    'A_v11',
    'R_predicted_core_refit',
    'B_oracle_core',
    'C_oracle_local_refit',
    'D_oracle_both_refit',
)
KEY_COLUMNS = (
    'family', 'noise_ratio', 'num_clients',
    'balance_profile', 'role_profile', 'seed',
)
COUNTERS = (
    'shared_tp', 'shared_fp', 'shared_fn',
    'deviation_tp', 'deviation_fp', 'deviation_fn',
)

# =====================================================================
# 02. IMPORTS AND INTEGRITY UTILITIES
# =====================================================================

import datetime
import errno
import hashlib
import inspect
import io
import json
import math
import os
import pickle
import platform
import shutil
import uuid
import importlib.metadata
import subprocess
import sys
import tempfile
import textwrap
import time
import traceback
import types
import urllib.request
import zipfile
from dataclasses import asdict
from html import escape
from pathlib import Path


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def canonical(data):
    return json.dumps(
        data, sort_keys=True, separators=(',', ':'), allow_nan=False,
    ).encode('utf-8')


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def atomic_write(path, data):
    """Write a unique temporary file, then verify the committed bytes."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=f'.{path.name}.', suffix='.tmp',
                                dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            try:
                os.fsync(stream.fileno())
            except OSError as exc:
                # Some mounted filesystems do not support fsync.
                if exc.errno not in (errno.EINVAL, errno.ENOTSUP, errno.ENOSYS):
                    raise
        os.replace(temporary, path)
        require(sha256(path.read_bytes()) == sha256(data),
                f'Write verification failed: {path}')
    finally:
        temporary.unlink(missing_ok=True)


def save_json(path, data):
    atomic_write(path, canonical(data))


def lock_json(path, data):
    """An existing protocol may be read, but not silently changed."""
    expected = canonical(data)
    if path.exists():
        require(path.read_bytes() == expected,
                f'Immutable run metadata mismatch: {path}. '
                'Restore the original settings or use a new RUN_ROOT.')
    else:
        atomic_write(path, expected)


def condition_fields(condition):
    family, clients, balance, role, noise, seed = condition
    return {
        'family': str(family),
        'noise_ratio': float(noise),
        'num_clients': int(clients),
        'balance_profile': str(balance),
        'role_profile': str(role),
        'seed': int(seed),
    }


def condition_key(record):
    return tuple(record[column] for column in KEY_COLUMNS)


def condition_id(stage, condition):
    return stage + '_' + sha256(canonical(condition_fields(condition)))[:24]


def expected_arms(stage):
    require(stage in ('E00', 'E01', 'E02'), f'Unknown stage: {stage}')
    return {'A_v11'} if stage == 'E01' else set(ARMS)


# =====================================================================
# 03. DURABLE CHECKPOINTS
# =====================================================================

class CheckpointStore:
    def __init__(self, root, protocol_hash):
        self.root = Path(root)
        self.protocol_hash = protocol_hash

    def paths(self, stage, condition):
        identifier = condition_id(stage, condition)
        return (
            self.root / 'checkpoints' / f'{identifier}.json',
            self.root / 'models' / f'{identifier}.pkl',
            self.root / 'predictions' / f'{identifier}.npz',
        )

    def validate_rows(self, stage, condition, rows):
        require(isinstance(rows, list), 'Checkpoint rows must be a list.')
        require(len(rows) == len(expected_arms(stage)), 'Wrong row count.')
        require({row['method'] for row in rows} == expected_arms(stage),
                'Missing or duplicate diagnostic arm.')
        for row in rows:
            require(row['stage'] == stage, 'Wrong checkpoint stage.')
            require(row['condition_id'] == condition_id(stage, condition),
                    'Wrong condition identifier.')
            require(condition_key(row) == condition_key(condition_fields(condition)),
                    'Wrong condition parameters.')
            for metric in ('exact_recovery', 'shared_exact', 'local_exact'):
                require(row[metric] in (0, 1), f'Invalid {metric}.')
            for metric in ('test_nmse', 'test_rmse', 'test_mae'):
                require(math.isfinite(row[metric]) and row[metric] >= 0,
                        f'Invalid {metric}.')
            require(row['scope_available'] == int(row['method'] in DECLARING_ARMS),
                    'Scope availability inconsistent with arm.')
            if row['scope_available']:
                for metric in ('scope_exact', 'joint_term_scope_exact'):
                    require(row[metric] in (0, 1), f'Invalid {metric}.')
                for metric in ('scope_tp', 'scope_fp', 'scope_fn'):
                    require(isinstance(row[metric], int) and row[metric] >= 0,
                            f'Invalid {metric}.')
                require(0 <= row['scope_jaccard'] <= 1, 'Invalid scope Jaccard.')
            else:
                require(all(row[name] is None for name in (
                    'scope_exact', 'scope_tp', 'scope_fp', 'scope_fn',
                    'scope_jaccard', 'joint_term_scope_exact')),
                    'Oracle substitution must not report predicted scope.')

            if stage == 'E01':
                require(row['reference_match'] in (0, 1), 'Missing E01 check.')

    def commit(self, stage, condition, rows, models, predictions):
        self.validate_rows(stage, condition, rows)
        arms = expected_arms(stage)
        require(set(models) == arms, 'Model bundle is incomplete.')
        require(set(predictions) == arms | {'x_test', 'y_true'},
                'Prediction bundle is incomplete.')
        checkpoint, model_path, prediction_path = self.paths(stage, condition)
        require(not checkpoint.exists(), f'Completed checkpoint already exists: {checkpoint}')
        model_bytes = pickle.dumps({
            'protocol_sha256': self.protocol_hash,
            'condition': condition_fields(condition),
            'models': models,
        }, protocol=4)
        buffer = io.BytesIO()
        np.savez_compressed(buffer, **predictions)
        prediction_bytes = buffer.getvalue()
        require(np.asarray(predictions['x_test']).shape[0] ==
                np.asarray(predictions['y_true']).shape[0], 'Test size mismatch.')
        for arm in arms:
            require(np.asarray(predictions[arm]).shape ==
                    np.asarray(predictions['y_true']).shape, 'Prediction shape mismatch.')
        # A crash before the final JSON leaves only uncommitted artifacts.
        atomic_write(model_path, model_bytes)
        atomic_write(prediction_path, prediction_bytes)
        save_json(checkpoint, {
            'protocol_sha256': self.protocol_hash,
            'condition': condition_fields(condition),
            'rows': rows,
            'rows_sha256': sha256(canonical(rows)),
            'pkl_sha256': sha256(model_bytes),
            'prediction_sha256': sha256(prediction_bytes),
        })

    def read(self, stage, condition):
        checkpoint, model_path, prediction_path = self.paths(stage, condition)
        if not checkpoint.exists():
            return None
        try:
            record = json.loads(checkpoint.read_text(encoding='utf-8'))
            rows = record['rows']
            require(record['protocol_sha256'] == self.protocol_hash,
                    'Protocol hash mismatch.')
            require(record['condition'] == condition_fields(condition),
                    'Condition metadata mismatch.')
            self.validate_rows(stage, condition, rows)
            require(record['rows_sha256'] == sha256(canonical(rows)),
                    'Result-row hash mismatch.')
            for path, field in ((model_path, 'pkl_sha256'),
                                (prediction_path, 'prediction_sha256')):
                require(path.is_file(), f'Missing artifact: {path.name}')
                require(record[field] == sha256(path.read_bytes()),
                        f'Artifact hash mismatch: {path.name}')
            return rows
        except Exception as exc:
            raise RuntimeError(
                f'Invalid completed checkpoint {checkpoint}. '
                'Preserve the files; do not silently overwrite them.'
            ) from exc


def restore_condition(store, stage, condition):
    try:
        return store.read(stage, condition)
    except RuntimeError:
        if not QUARANTINE_CORRUPT_CHECKPOINTS:
            raise
        checkpoint, _, _ = store.paths(stage, condition)
        # Do not treat a valid checkpoint from another scientific protocol as
        # ordinary corruption. Require manual investigation instead.
        try:
            metadata = json.loads(checkpoint.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            metadata = {}
        if isinstance(metadata, dict) and 'protocol_sha256' in metadata:
            require(metadata['protocol_sha256'] == store.protocol_hash,
                    'Foreign protocol checkpoint; manual investigation required.')
        folder = (store.root / 'quarantine' /
                  f'{condition_id(stage, condition)}_{uuid.uuid4().hex[:12]}')
        folder.mkdir(parents=True, exist_ok=False)
        save_json(folder / 'reason.json', {
            'utc': utc_now(), 'condition': condition_fields(condition),
            'error': traceback.format_exc(),
        })
        # Copy/verify artifacts first, then remove only the completion marker.
        # Existing PKL/NPZ can be safely replaced by a fresh commit.
        for path in store.paths(stage, condition):
            if path.is_file():
                atomic_write(folder / path.name, path.read_bytes())
        checkpoint.unlink()
        return None


# =====================================================================
# 04. PINNED SOURCE AND ENVIRONMENT
# =====================================================================

def run_command(args, cwd, log_path, timeout=600):
    environment = os.environ.copy()
    environment['PYTHONPATH'] = str(cwd / 'src')
    try:
        result = subprocess.run(
            args, cwd=cwd, env=environment, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            timeout=timeout, check=False,
        )
        atomic_write(log_path, result.stdout.encode('utf-8'))
        require(result.returncode == 0,
                f'Command failed: {log_path.name}\n{result.stdout[-2000:]}')
    except subprocess.TimeoutExpired as exc:
        output = exc.stdout or b''
        if isinstance(output, str):
            output = output.encode('utf-8')
        atomic_write(log_path, output + b'\nCOMMAND TIMEOUT\n')
        raise


def validate_zip(data):
    require(sha256(data) == HISTORICAL_ARCHIVE_SHA256,
            'Source archive differs from the recorded historical ZIP. '
            'Use the original archive; do not bypass the provenance check. '
            'GitHub may have repackaged the same commit.')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        require(archive.testzip() is None, 'Source ZIP CRC verification failed.')
        prefix = f'fedfalsify-{SOURCE_PIN}/'
        names = archive.namelist()
        require(len(names) == len(set(names)), 'Duplicate ZIP entries.')
        for member in archive.infolist():
            name = member.filename
            require(name.startswith(prefix) and '..' not in Path(name).parts
                    and '\\' not in name and not Path(name).is_absolute(),
                    f'Unsafe or unexpected ZIP path: {name}')
            require((member.external_attr >> 16) & 0o170000 != 0o120000,
                    f'Symlink in source archive: {name}')
        source_file = prefix + 'src/fedfalsify/scsv_v11.py'
        raw = archive.read(source_file)
        blob = hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()
        require(blob == V11_BLOB_SHA, 'Frozen v11 Git blob mismatch.')
    return data


def fetch_source(root, notify):
    archive_path = root / 'source' / f'{SOURCE_PIN}.zip'
    previous = root.parent / 'E01_E02_diagnostic_v2' / 'source' / archive_path.name
    if not archive_path.exists() and previous.is_file():
        old_data = previous.read_bytes()
        if sha256(old_data) == HISTORICAL_ARCHIVE_SHA256:
            atomic_write(archive_path, validate_zip(old_data))
    if archive_path.exists():
        data = validate_zip(archive_path.read_bytes())
    else:
        url = f'https://codeload.github.com/{SOURCE_REPO}/zip/{SOURCE_PIN}'
        last_error = None
        for attempt in range(1, 4):
            try:
                notify(f'Downloading pinned source (attempt {attempt}/3)')
                request = urllib.request.Request(
                    url, headers={'User-Agent': 'FedFalsify-diagnostic-v3'},
                )
                with urllib.request.urlopen(request, timeout=90) as response:
                    data = validate_zip(response.read())
                atomic_write(archive_path, data)
                break
            except Exception as exc:
                last_error = exc
                if attempt < 3:
                    time.sleep(2 * attempt)
        else:
            raise RuntimeError(
                'Cannot obtain the pinned source. Check internet/repository access, '
                f'or place the exact commit ZIP at {archive_path}.'
            ) from last_error
    lock_json(root / 'source' / 'archive_hash.json', {'sha256': sha256(data)})
    # Stable source path within a session prevents stale editable-install imports.
    work = Path(tempfile.mkdtemp(prefix='fedfalsify_v3_source_'))
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        archive.extractall(work)
    source = work / f'fedfalsify-{SOURCE_PIN}'
    require((source / 'src/fedfalsify/scsv_v11.py').is_file(),
            'Pinned source layout is missing.')
    # Verify the extracted file contents, not just the archive CRC.
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for member in archive.infolist():
            if not member.is_dir():
                require((work / member.filename).read_bytes() == archive.read(member),
                        f'Extracted source mismatch: {member.filename}')
    return source


def load_science(root, source, notify):
    global np, pd, v11, catalog, generate_benchmark, generate_test
    global scientific_conditions, packet, fit_packets, ordered_terms, refit
    global partition_clients, deviation_terms
    import numpy as np
    import pandas as pd
    import scipy
    installed = {
        spec.split('==')[0]: importlib.metadata.version(spec.split('==')[0])
        for spec in PINNED_PACKAGES
    }
    require(all(installed[spec.split('==')[0]] == spec.split('==')[1]
                for spec in PINNED_PACKAGES),
            'Isolated dependency versions do not match the protocol.')
    environment = {
        'python': platform.python_version(),
        'historical_python': HISTORICAL_PYTHON,
        'historical_python_exact': platform.python_version() == HISTORICAL_PYTHON,
        'numpy': np.__version__,
        'pandas': pd.__version__,
        'scipy': scipy.__version__,
        'dependencies': installed,
        'machine': platform.machine(),
        'threads': 1,
        'python_hash_seed': os.environ.get('PYTHONHASHSEED'),
    }
    lock_json(root / 'protocols' / 'environment.json', environment)
    source_package = source / 'src' / 'fedfalsify'
    for name, module in list(sys.modules.items()):
        if name == 'fedfalsify' or name.startswith('fedfalsify.'):
            origin = getattr(module, '__file__', None)
            require(origin is not None and Path(origin).resolve().is_relative_to(
                source_package.resolve()),
                'Another FedFalsify source is already imported. Restart runtime.')
    source_path = str(source / 'src')
    if source_path in sys.path:
        sys.path.remove(source_path)
    sys.path.insert(0, source_path)
    import fedfalsify.scsv_v11 as v11
    from fedfalsify.scsv_v10_benchmarks import (
        V10_DEVIATIONS, generate_v10_benchmark, generate_v10_global_test_data,
        v10_catalog,
    )
    from fedfalsify.scsv_v11_study import _scientific_conditions
    from fedfalsify.scsv_diagnostic import _fit_from_packets, _packet
    from fedfalsify.crossfit_redesign import _ordered_terms, _refit, partition_clients
    require(Path(v11.__file__).resolve() == source_package / 'scsv_v11.py',
            'Unexpected v11 import location.')
    catalog = v10_catalog()
    generate_benchmark = generate_v10_benchmark
    generate_test = generate_v10_global_test_data
    scientific_conditions = _scientific_conditions
    packet, fit_packets = _packet, _fit_from_packets
    ordered_terms, refit = _ordered_terms, _refit
    deviation_terms = set(V10_DEVIATIONS)
    notify('Running original v11 unit tests')
    run_command([sys.executable, '-m', 'pytest', '-q', 'tests/test_scsv_v11.py'],
                source, root / 'logs' / 'source_v11_tests.txt', timeout=900)
    run_command([sys.executable, '-m', 'pip', 'freeze'], source,
                root / 'logs' / 'pip_freeze.txt')
    return environment


# =====================================================================
# 05. ORACLE INTERVENTION (SEPARATE FROM FROZEN V11)
# =====================================================================

def replace_once(source, old, new):
    require(source.count(old) == 1, f'Source patch anchor mismatch: {old!r}')
    return source.replace(old, new, 1)


def build_intervention(source):
    """Create a separate function; never mutate the imported v11 method."""
    source = textwrap.dedent(source)
    edits = [
        ('def scsv_elrc_v11_method(', 'def diagnostic_core_intervention('),
        ('    quarantine_anchor: bool = True,',
         '    quarantine_anchor: bool = True,\n    diagnostic_core_terms=None,'),
        ('    core_anchor = _core_anchor_candidate(anchor, catalog)',
         '''    # Same discovery-only coefficient estimator in R and B.
    if diagnostic_core_terms is not None:
        ordinary_anchor = _ordered_terms(catalog, set(diagnostic_core_terms) - {"1"})
    ordinary_anchor = tuple(ordinary_anchor)
    _core_parts = partition_clients(datasets, seed=seed, validation_fraction=0.30)
    _core_packets = tuple(_packet(p.discovery, catalog, ordinary_anchor)
                          for p in _core_parts)
    core_anchor = _diagnostic_fit(
        _core_packets, ordinary_anchor, ordinary_anchor,
        candidate_id="diagnostic-discovery-core",
    )
    _core_bytes = sum(p.communication_bytes for p in _core_packets)'''),
        ('    extra_communication = 0', '    extra_communication = int(_core_bytes)'),
        ('                + tuple(anchor.bank.candidate_terms)',
         '                + tuple(anchor.bank.candidate_terms)\n'
         '                + tuple(ordinary_anchor)'),
        ('    if tuple(final_structure) != tuple(anchor.selector_structure):',
         '    if True:  # Diagnostic arms always refit the final support.'),
    ]
    for old, new in edits:
        source = replace_once(source, old, new)
    compile(source, 'diagnostic_core_intervention.py', 'exec')
    return source


# =====================================================================
# 06. FROZEN CONDITION MATRIX AND HISTORICAL REFERENCE
# =====================================================================

def build_plan():
    reference = HISTORICAL_REFERENCE.encode('utf-8')
    require(sha256(reference) == REFERENCE_SHA256, 'Embedded historical CSV changed.')
    frame = pd.read_csv(io.BytesIO(reference), keep_default_na=False)
    refmap = {condition_key(row): row for row in frame.to_dict('records')}
    historical = tuple(scientific_conditions(HISTORICAL_SEEDS))
    require(len(frame) == len(refmap) == len(historical) == 600,
            'Historical matrix must contain exactly 600 unique conditions.')
    require(set(refmap) == {condition_key(condition_fields(c)) for c in historical},
            'Historical condition keys differ from archived results.')
    require(int(frame['exact_recovery'].sum()) == 503, 'Historical count mismatch.')
    fresh = []
    for index, seed in enumerate(DIAGNOSTIC_SEEDS):
        strata = {}
        for condition in scientific_conditions((seed,)):
            strata.setdefault((condition[0], condition[4]), []).append(condition)
        require(len(strata) == 16, 'Expected 16 family/noise strata.')
        for offset, key in enumerate(sorted(strata)):
            choices = sorted(strata[key])
            fresh.append(choices[(index + offset) % len(choices)])
    require(len(fresh) == len(set(fresh)) == 192, 'Fresh matrix mismatch.')
    require(not set(HISTORICAL_SEEDS) & set(DIAGNOSTIC_SEEDS), 'Seed overlap.')
    require(all(not 11001 <= c[-1] <= 11999 for c in historical + tuple(fresh)),
            'Reserved confirmation seed encountered.')
    plan = [('E01', c) for c in historical] + [('E02', c) for c in fresh]
    # Run one low- and one high-noise historical case first as real preflight.
    low = next(c for c in historical if c[4] == 0.10)
    high = next(c for c in historical if c[4] == 0.30)
    plan = [('E01', low), ('E01', high)] + [
        entry for entry in plan if entry not in (('E01', low), ('E01', high))
    ]
    require(len({condition_id(s, c) for s, c in plan}) == 792, 'Duplicate IDs.')
    return plan, refmap


# =====================================================================
# 07. SCIENTIFIC EVALUATION AND PORTABLE MODEL OUTPUT
# =====================================================================

def active_terms(candidate):
    return {
        term for term, coefficient in zip(candidate.active_terms, candidate.coefficients)
        if term != '1' and abs(float(coefficient)) >= 0.001
    }


def is_exception(term):
    return catalog.get(term).kind == 'exception'


def count_terms(predicted, truth, prefix):
    return {
        prefix + '_tp': len(predicted & truth),
        prefix + '_fp': len(predicted - truth),
        prefix + '_fn': len(truth - predicted),
    }


def benchmark_scope(generated):
    """Exact gate-active client roles for this frozen synthetic generator.

    A common gated equation generates every client; covariate supports differ.
    The target is gate-active client identity, not causal site-specific effects.
    """
    clients = list(generated.clients)
    ids = [str(c.client_id) for c in clients]
    k = len(ids)
    quarter = max(1, k // 4)
    true_pairs = set()
    for term in generated.true_deviations:
        if generated.family == 'dual_role_v10':
            if term == 'I(x3<-0.90)*x3^2':
                selected = ids[-quarter:]
            elif term == 'I(x1<-0.90)*x1':
                selected = ids[-2 * quarter:-quarter]
            else:
                raise RuntimeError(f'Unexpected dual-role term: {term}')
        elif generated.family == 'weak_source_role_v10':
            selected = ids[-quarter:]
        else:
            count = 1 if generated.role_profile == 'single' else quarter
            selected = ids[-count:]
        # Independently check the generator's designed role against its gates.
        gate_rules = {
            'I(x3<-0.90)*x3^2': (2, -0.90, 'lt'),
            'I(x1<-0.90)*x1': (0, -0.90, 'lt'),
            'I(x2>0.90)*cos(x2)': (1, 0.90, 'gt'),
            'I(x2>0.90)*x1*x2': (1, 0.90, 'gt'),
            'I(x4<-0.90)*x4^2': (3, -0.90, 'lt'),
        }
        column, threshold, direction = gate_rules[term]
        observed = set()
        for client in clients:
            values = np.asarray(client.x)[:, column]
            mask = values < threshold if direction == 'lt' else values > threshold
            if mask.any():
                observed.add(str(client.client_id))
        require(observed == set(selected),
                f'Benchmark gate-role mismatch: {generated.family}, {term}')
        true_pairs.update((term, client_id) for client_id in selected)
    return true_pairs, set(ids)


def scope_metrics(generated, candidate, arm, diagnostics, accepted):
    true_pairs, clients = benchmark_scope(generated)
    result = {
        'scope_available': int(arm in DECLARING_ARMS),
        'scope_true_pairs': json.dumps(sorted(true_pairs)),
        'scope_predicted_pairs': None,
        'scope_tp': None, 'scope_fp': None, 'scope_fn': None,
        'scope_exact': None, 'scope_jaccard': None,
        'joint_term_scope_exact': None,
    }
    if arm not in DECLARING_ARMS:
        # C/D are support substitutions, not role estimators. Never score oracle
        # truth as a successfully predicted role.
        return result
    active = active_terms(candidate) & deviation_terms
    require(active <= set(accepted), 'Active deviation without accepted role.')
    declared = set(accepted) & active
    by_term = {d['term']: d for d in diagnostics}
    predicted = set()
    for term in declared:
        require(term in by_term, f'Missing role diagnostics for accepted {term}')
        role = set(map(str, by_term[term]['role_client_ids']))
        require(role and role <= clients, f'Invalid predicted client role: {term}')
        predicted.update((term, client_id) for client_id in role)
    tp = len(predicted & true_pairs)
    fp = len(predicted - true_pairs)
    fn = len(true_pairs - predicted)
    union = len(predicted | true_pairs)
    result.update({
        'scope_predicted_pairs': json.dumps(sorted(predicted)),
        'scope_tp': tp, 'scope_fp': fp, 'scope_fn': fn,
        'scope_exact': int(predicted == true_pairs),
        'scope_jaccard': tp / union if union else 1.0,
        'joint_term_scope_exact': int(
            predicted == true_pairs and active_terms(candidate)
            == (set(generated.target_terms) - {'1'})
        ),
    })
    return result


def historical_check(row, old):
    checks = {
        'predicted_terms': row['predicted_terms'] == old['predicted_terms'],
        'true_terms': row['true_terms'] == old['true_terms'],
        'exact_recovery': row['exact_recovery'] == int(old['exact_recovery']),
        'test_nmse': bool(np.isclose(row['test_nmse'], float(old['test_nmse']),
                                    rtol=1e-5, atol=1e-9)),
    }
    checks.update({name: row[name] == int(old[name]) for name in COUNTERS})
    return int(all(checks.values())), ';'.join(k for k, v in checks.items() if not v)


def evaluate_model(stage, condition, generated, candidate, arm,
                   elapsed, communication, diagnostics, x_test, y_test, refmap,
                   accepted=()):
    predicted = active_terms(candidate)
    truth = set(generated.target_terms) - {'1'}
    shared_pred = {t for t in predicted if not is_exception(t)}
    shared_true = {t for t in truth if not is_exception(t)}
    local_pred = predicted & deviation_terms
    local_true = set(generated.true_deviations)
    prediction = np.asarray(candidate.predict(x_test, catalog), dtype=float)
    y = np.asarray(y_test, dtype=float)
    require(prediction.shape == y.shape and y.ndim == 1,
            'Unexpected prediction/target shape; refusing broadcasted metrics.')
    require(np.isfinite(prediction).all() and np.isfinite(y).all(),
            'Nonfinite predictions or targets.')
    require(np.isfinite(np.asarray(candidate.coefficients, dtype=float)).all(),
            'Nonfinite symbolic coefficients.')
    error = y - prediction
    mse = float(np.mean(error ** 2))
    nmse = mse / max(float(np.var(y)), 1e-12)
    row = {
        'stage': stage,
        'condition_id': condition_id(stage, condition),
        **condition_fields(condition),
        'method': arm,
        'exact_recovery': int(predicted == truth),
        'shared_exact': int(shared_pred == shared_true),
        'local_exact': int(local_pred == local_true),
        'term_precision': len(predicted & truth) / len(predicted) if predicted else float(not truth),
        'term_recall': len(predicted & truth) / len(truth) if truth else 1.0,
        'test_nmse': nmse,
        'test_rmse': math.sqrt(mse),
        'test_mae': float(np.mean(np.abs(error))),
        **count_terms(shared_pred, shared_true, 'shared'),
        **count_terms(local_pred, local_true, 'deviation'),
        'spurious_shared': int(bool(shared_pred - shared_true)),
        'spurious_deviation': int(bool(local_pred - local_true)),
        'predicted_terms': ';'.join(sorted(predicted)),
        'true_terms': ';'.join(sorted(truth)),
        'expression': candidate.expression(catalog),
        'runtime_seconds': float(elapsed),
        'communication_bytes': int(communication),
        'role_diagnostics': json.dumps(diagnostics, sort_keys=True, default=str),
        **scope_metrics(generated, candidate, arm, diagnostics, accepted),
    }
    require(math.isfinite(nmse), 'Invalid NMSE.')
    if stage == 'E01':
        old = refmap[condition_key(row)]
        match, fields = historical_check(row, old)
        row.update({
            'reference_exact': int(old['exact_recovery']),
            'reference_nmse': float(old['test_nmse']),
            'reference_predicted_terms': old['predicted_terms'],
            'reference_match': match,
            'reference_mismatch_fields': fields,
        })
    return row, prediction


def fit_support(generated, seed, support, label):
    parts = partition_clients(generated.clients, seed=seed, validation_fraction=0.30)
    structure = ordered_terms(catalog, set(support) - {'1'})
    return refit(parts, catalog, structure, include_validation=True, candidate_id=label)


def run_condition(stage, condition, refmap, intervention):
    family, clients, balance, role, noise, seed = condition
    generated = generate_benchmark(
        family, nominal_samples_per_client=100, noise_ratio=noise, seed=seed,
        num_clients=clients, balance_profile=balance, role_profile=role,
    )
    # Historical synthetic benchmark uses known simulated noise scale.
    # This is not an estimated noise parameter for real-world deployment.
    settings = {
        'seed': seed,
        'target_mse': max(generated.noise_std ** 2 * 2.5, 1e-8),
        'min_repair_score': 0.05,
    }
    x_test, y_test = generate_test(generated, seed=seed + 100000)
    rows, models = [], {}
    predictions = {'x_test': np.asarray(x_test), 'y_true': np.asarray(y_test)}

    def add(label, candidate, elapsed, communication, diagnostics, accepted=()):
        row, prediction = evaluate_model(
            stage, condition, generated, candidate, label, elapsed, communication,
            diagnostics, x_test, y_test, refmap, accepted,
        )
        rows.append(row)
        models[label] = {
            'active_terms': tuple(candidate.active_terms),
            'coefficients': tuple(map(float, candidate.coefficients)),
            'expression': row['expression'],
            'candidate_id': label,
            'source_pin': SOURCE_PIN,
            'oracle': label.startswith(('B_', 'C_', 'D_')),
            'role_diagnostics': diagnostics,
            'accepted_deviations': tuple(accepted),
        }
        predictions[label] = prediction

    original = v11.scsv_elrc_v11_method(generated.clients, catalog, **settings)
    add(ARMS[0], original.candidate, original.runtime_seconds,
        original.communication_bytes, [asdict(d) for d in original.diagnostics],
        original.accepted_deviations)
    if stage in ('E00', 'E02'):
        shared = {t for t in generated.target_terms if t != '1' and not is_exception(t)}
        local = set(generated.true_deviations)
        control = intervention(generated.clients, catalog, **settings)
        oracle = intervention(generated.clients, catalog,
                              diagnostic_core_terms=tuple(sorted(shared)), **settings)
        for label, output in ((ARMS[1], control), (ARMS[2], oracle)):
            add(label, output.candidate, output.runtime_seconds,
                output.communication_bytes, [asdict(d) for d in output.diagnostics],
                output.accepted_deviations)
        # C is a final-support substitution, not a replay of shared discovery.
        predicted_core = {
            t for t in original.ordinary_anchor_structure if t != '1' and not is_exception(t)
        }
        for label, support in ((ARMS[3], predicted_core | local), (ARMS[4], shared | local)):
            started = time.perf_counter()
            candidate, communication = fit_support(generated, seed, support, label)
            add(label, candidate, time.perf_counter() - started, communication, [])
    return rows, models, predictions


# =====================================================================
# 08. TABLES AND PAIRED STATISTICS
# =====================================================================

def aggregate(frame):
    if frame.empty:
        return pd.DataFrame()
    records = []
    for (stage, arm), group in frame.groupby(['stage', 'method'], sort=False):
        record = {
            'stage': stage,
            'method': arm,
            'n': len(group),
            'exact_pct': 100 * group.exact_recovery.mean(),
            'shared_exact_pct': 100 * group.shared_exact.mean(),
            'local_exact_pct': 100 * group.local_exact.mean(),
            'mean_NMSE': group.test_nmse.mean(),
            'mean_RMSE': group.test_rmse.mean(),
            'median_runtime_s': group.runtime_seconds.median(),
            'median_communication_bytes': group.communication_bytes.median(),
        }
        for prefix in ('shared', 'deviation'):
            tp, fp, fn = (group[prefix + '_' + name].sum() for name in ('tp', 'fp', 'fn'))
            record[prefix + '_precision_pct'] = 100 * tp / (tp + fp) if tp + fp else np.nan
            record[prefix + '_recall_pct'] = 100 * tp / (tp + fn) if tp + fn else np.nan
        scope = group[group.scope_available == 1]
        record['scope_n'] = len(scope)
        if not scope.empty:
            tp, fp, fn = (scope['scope_' + name].sum() for name in ('tp', 'fp', 'fn'))
            record['scope_precision_pct'] = 100 * tp / (tp + fp) if tp + fp else np.nan
            record['scope_recall_pct'] = 100 * tp / (tp + fn) if tp + fn else np.nan
            record['scope_exact_pct'] = 100 * scope.scope_exact.mean()
            record['joint_term_scope_exact_pct'] = 100 * scope.joint_term_scope_exact.mean()
            record['scope_jaccard_mean'] = scope.scope_jaccard.mean()
        records.append(record)
    return pd.DataFrame(records)


def paired_contrasts(frame, stage='E02'):
    if frame.empty:
        return pd.DataFrame()
    fresh = frame[frame.stage == stage]
    if fresh.empty:
        return pd.DataFrame()
    records = []
    specifications = (
        ('exact_recovery', tuple(ARMS), (
            (ARMS[2], ARMS[0]), (ARMS[1], ARMS[0]), (ARMS[2], ARMS[1]),
            (ARMS[3], ARMS[0]), (ARMS[4], ARMS[0]),
        )),
        ('joint_term_scope_exact', DECLARING_ARMS, (
            (ARMS[2], ARMS[1]), (ARMS[1], ARMS[0]), (ARMS[2], ARMS[0]),
        )),
    )
    for endpoint, arms, comparisons in specifications:
        subset = fresh[fresh.method.isin(arms)]
        wide = subset.pivot(index=['condition_id', 'seed'], columns='method',
                            values=endpoint).reset_index()
        require(set(arms).issubset(wide.columns), 'Incomplete matched arm table.')
        require(not wide[list(arms)].isna().any().any(), 'Missing matched outcomes.')
        rng = np.random.default_rng(810011)
        for left, right in comparisons:
            diff = wide[left] - wide[right]
            cluster = wide.assign(diff=diff).groupby('seed')['diff'].mean().to_numpy()
            low = high = np.nan
            if stage == 'E02' and len(wide) == 192 and len(cluster) == len(DIAGNOSTIC_SEEDS):
                draw = rng.integers(0, len(cluster), size=(10000, len(cluster)))
                low, high = 100 * np.quantile(cluster[draw].mean(axis=1), [0.025, 0.975])
            records.append({
                'endpoint': endpoint,
                'contrast': f'{left} minus {right}',
                'n_pairs': len(diff),
                'delta_pp': 100 * diff.mean(),
                'repaired': int((diff > 0).sum()),
                'harmed': int((diff < 0).sum()),
                'cluster_CI_low_pp': low,
                'cluster_CI_high_pp': high,
            })
    return pd.DataFrame(records)


def scientific_decision(fresh, contrasts):
    """A development decision, not a claim of superiority or formal inference."""
    if fresh.empty or fresh.condition_id.nunique() != 192:
        return pd.DataFrame([{'Decision': 'PENDING', 'Reason': 'E02 not complete'}])
    term = contrasts[contrasts.endpoint == 'exact_recovery'].set_index('contrast')
    core = term.loc[f'{ARMS[2]} minus {ARMS[1]}']
    control = term.loc[f'{ARMS[1]} minus {ARMS[0]}']
    local = term.loc[f'{ARMS[3]} minus {ARMS[0]}']
    joint = contrasts[contrasts.endpoint == 'joint_term_scope_exact'].set_index('contrast')
    scope = joint.loc[f'{ARMS[2]} minus {ARMS[1]}']
    high = fresh[fresh.noise_ratio == 0.30].pivot(
        index='condition_id', columns='method', values='exact_recovery')
    high_delta = 100 * (high[ARMS[2]] - high[ARMS[1]]).mean()
    core_go = (core.delta_pp >= 5 and core.cluster_CI_low_pp > 0 and
               high_delta >= 5 and scope.delta_pp >= 0)
    control_go = control.delta_pp >= 5 and control.cluster_CI_low_pp > 0
    local_go = local.delta_pp >= 5 and local.cluster_CI_low_pp > 0
    return pd.DataFrame([
        {'Question': 'Core correction B-R', 'Decision': 'GO: investigate' if core_go else 'NO-GO: evidence insufficient',
         'Delta_pp': core.delta_pp, 'High_noise_delta_pp': high_delta,
         'Joint_scope_delta_pp': scope.delta_pp,
         'Reason': 'Requires >=5 pp overall/high noise, positive descriptive lower CI, no joint-scope loss'},
        {'Question': 'Refit control R-A', 'Decision': 'GO: investigate' if control_go else 'NO-GO: evidence insufficient',
         'Delta_pp': control.delta_pp, 'Reason': 'Requires >=5 pp and positive descriptive lower CI'},
        {'Question': 'Local support C-A', 'Decision': 'GO: investigate' if local_go else 'NO-GO: evidence insufficient',
         'Delta_pp': local.delta_pp, 'Reason': 'Support substitution only; not a causal isolation of local discovery'},
    ])


def save_csv(root, name, frame):
    atomic_write(root / 'tables' / name, frame.to_csv(index=False).encode('utf-8'))


DASHBOARD_STYLE = '''
<style>
.fedwrap {font-family:Arial,sans-serif;line-height:1.5;max-width:100%;}
.fedwrap h2,.fedwrap h3 {margin:20px 0 8px;}
.fedwrap progress {width:100%;height:18px;accent-color:#3478a8;}
.fedscroll {overflow-x:auto;margin-bottom:16px;}
.fedtable {border-collapse:collapse;font-size:12px;width:100%;}
.fedtable th,.fedtable td {padding:7px 9px;text-align:left;white-space:nowrap;}
.fedtable th {background:#edf3f7;color:#173b54;}
.fedtable tr {border-bottom:1px solid #b0b8bf55;}
.fedwrap .notice {font-size:12px;opacity:.85;}
</style>
'''


def dashboard_html(state, detail, completed, total, sections):
    html = [DASHBOARD_STYLE, '<div class="fedwrap">',
            '<h2>FedFalsify | E01–E02 diagnostic dashboard</h2>',
            f'<b>{escape(state)}</b> — {escape(detail)}',
            f'<progress value="{completed}" max="{total}"></progress>',
            f'<p>{completed}/{total} matched conditions committed.</p>']
    for title, table in sections:
        html.append(f'<h3>{escape(title)}</h3><div class="fedscroll">')
        if table.empty:
            html.append('<p>No completed results yet.</p>')
        else:
            html.append(table.round(6).to_html(
                index=False, escape=True, border=0, classes='fedtable', na_rep='—',
            ))
        html.append('</div>')
    html.extend([
        '<p class="notice">Oracle arms are diagnostic only. C/D timing and '
        'communication describe final refit, not end-to-end discovery. '
        'Scope refers to benchmark gate-active roles, not causal institution effects. '
        'C/D do not estimate scope. Seed-cluster intervals '
        'are descriptive and appear only when all E02 conditions are complete.</p>',
        '</div>',
    ])
    return ''.join(html)


def render_results(root, rows, state, detail, show):
    frame = pd.DataFrame(rows)
    hist = frame[frame.stage == 'E01'] if not frame.empty else frame
    fresh = frame[frame.stage == 'E02'] if not frame.empty else frame
    n1 = len(hist)
    n2 = fresh.condition_id.nunique() if not fresh.empty else 0
    mismatches = int((hist.reference_match != 1).sum()) if n1 else 0
    e01 = 'PASS' if n1 == 600 and mismatches == 0 else 'INCOMPLETE'
    if mismatches:
        e01 = 'FAILED — E02 BLOCKED'
    e02 = 'COMPLETE — diagnostic only' if n2 == 192 else 'INCOMPLETE'
    if e01 != 'PASS':
        e02 = 'BLOCKED until E01 passes'
    preflight_marker = root / 'engineering_preflight' / 'PASS.json'
    preflight_ok = preflight_marker.is_file()
    status_table = pd.DataFrame([
        {'Stage': 'E00 engineering checks', 'Completed': '3/3' if preflight_ok else '—',
         'Status': 'PASS' if preflight_ok else 'NOT VERIFIED'},
        {'Stage': 'E01 historical reproduction', 'Completed': f'{n1}/600', 'Status': e01},
        {'Stage': 'E02 oracle diagnostic', 'Completed': f'{n2}/192', 'Status': e02},
    ])
    summary = aggregate(frame)
    contrasts = paired_contrasts(frame)
    decision = (scientific_decision(fresh, contrasts) if e01 == 'PASS' and preflight_ok
                else pd.DataFrame([{'Decision': 'BLOCKED',
                                    'Reason': 'E00 and all E01 checks must pass first'}]))
    family = nulls = pd.DataFrame()
    if not fresh.empty:
        family = fresh.groupby(['method', 'family', 'noise_ratio'], as_index=False).agg(
            n=('exact_recovery', 'size'),
            exact_pct=('exact_recovery', lambda x: 100 * x.mean()),
            mean_NMSE=('test_nmse', 'mean'),
        )
        nulls = fresh[fresh.family.isin(['null_role_v10', 'anchor_contamination_null_v10'])]
        nulls = nulls.groupby('method', as_index=False).agg(
            n=('exact_recovery', 'size'),
            spurious_shared_pct=('spurious_shared', lambda x: 100 * x.mean()),
            spurious_local_pct=('spurious_deviation', lambda x: 100 * x.mean()),
        )
    failures = hist[hist.reference_match != 1] if n1 else hist
    if not failures.empty:
        failures = failures[[*KEY_COLUMNS, 'reference_mismatch_fields',
                             'predicted_terms', 'reference_predicted_terms',
                             'test_nmse', 'reference_nmse']]
    for name, table in (
        ('all_condition_results.csv', frame),
        ('method_summary.csv', summary),
        ('E01_historical_comparison.csv', hist),
        ('E01_mismatches.csv', failures),
        ('E02_oracle_results.csv', fresh),
        ('paired_oracle_contrasts.csv', contrasts),
        ('diagnostic_decision.csv', decision),
        ('E02_family_noise.csv', family),
        ('E02_null_safety.csv', nulls),
    ):
        save_csv(root, name, table)
    save_json(root / 'logs' / 'status.json', {
        'state': state, 'updated_utc': utc_now(), 'detail': detail,
        'E01_completed': n1, 'E01_mismatches': mismatches,
        'E02_completed': int(n2), 'E01_status': e01, 'E02_status': e02,
    })
    html = dashboard_html(state, detail, n1 + n2, 792, [
        ('1. Experiment status', status_table),
        ('2. Method comparison', summary),
        ('3. Paired oracle contrasts', contrasts),
        ('4. Null scenario false declarations', nulls),
        ('5. Family and noise breakdown', family),
        ('6. Historical mismatches', failures),
        ('7. Development decision (not confirmatory)', decision),
    ])
    atomic_write(root / 'tables' / 'dashboard.html', html.encode('utf-8'))
    show(html)


# =====================================================================
# 09. EXECUTION, RESUME, AND FAIL-CLOSED GATES
# =====================================================================

def scientific_engine_hash():
    """Hash scientific bytecode, excluding IPython paths and line numbers."""
    def normalize(value):
        if isinstance(value, types.CodeType):
            return {
                'bytecode': value.co_code.hex(),
                'constants': [normalize(item) for item in value.co_consts],
                'names': list(value.co_names),
                'variables': list(value.co_varnames),
                'free_variables': list(value.co_freevars),
                'cell_variables': list(value.co_cellvars),
                'args': value.co_argcount,
                'positional_only': value.co_posonlyargcount,
                'keyword_only': value.co_kwonlyargcount,
                'flags': value.co_flags,
                'exception_table': getattr(value, 'co_exceptiontable', b'').hex(),
            }
        if isinstance(value, tuple):
            return [normalize(item) for item in value]
        if isinstance(value, frozenset):
            return sorted((normalize(item) for item in value), key=canonical)
        if isinstance(value, bytes):
            return {'bytes': value.hex()}
        if value is None or isinstance(value, (bool, int, float, str)):
            return value
        return repr(value)

    functions = (
        condition_fields, condition_key, condition_id, expected_arms,
        build_intervention, build_plan, active_terms, is_exception,
        count_terms, historical_check, evaluate_model, fit_support,
        run_condition, aggregate, paired_contrasts, scientific_decision,
        benchmark_scope, scope_metrics, engineering_preflight,
        CheckpointStore.validate_rows, CheckpointStore.commit, CheckpointStore.read,
    )
    return sha256(canonical({
        function.__qualname__: normalize(function.__code__)
        for function in functions
    }))


def engineering_preflight(root, protocol_hash, refmap, intervention, show):
    """Real learner executions. Engineering results never enter E01/E02 tables."""
    preflight_root = root / 'engineering_preflight'
    store = CheckpointStore(preflight_root, protocol_hash)
    (preflight_root / 'PASS.json').unlink(missing_ok=True)
    rows = []
    for index, condition in enumerate(PREFLIGHT_CONDITIONS, 1):
        detail = f'E00 real learner preflight {index}/{len(PREFLIGHT_CONDITIONS)}: {condition[0]}'
        show(dashboard_html('E00 ENGINEERING', detail, 0, 792, []))
        result = restore_condition(store, 'E00', condition)
        if result is None:
            result, models, predictions = run_condition('E00', condition, refmap, intervention)
            store.commit('E00', condition, result, models, predictions)
        verified = store.read('E00', condition)
        require(verified == result, 'Preflight resume round-trip failed.')
        _, model_path, pred_path = store.paths('E00', condition)
        # These are PKLs produced by this notebook, after hash verification.
        bundle = pickle.loads(model_path.read_bytes())
        require(set(bundle['models']) == set(ARMS), 'Preflight PKL incomplete.')
        with np.load(pred_path, allow_pickle=False) as saved:
            require(set(saved.files) == set(ARMS) | {'x_test', 'y_true'},
                    'Preflight NPZ incomplete.')
            for arm in ARMS:
                model = bundle['models'][arm]
                reconstructed = v11.CandidateEquation(
                    tuple(model['active_terms']), tuple(model['coefficients']), arm,
                )
                actual = reconstructed.predict(saved['x_test'], catalog)
                require(np.allclose(actual, saved[arm], rtol=1e-12, atol=1e-12),
                        f'Preflight PKL prediction round-trip failed: {arm}')
        rows.extend(verified)
    frame = pd.DataFrame(rows)
    require(len(frame) == 15, 'Preflight must contain all 15 method records.')
    summary = aggregate(frame)
    contrasts = paired_contrasts(frame, stage='E00')
    require(len(summary) == 5 and len(contrasts) == 8,
            'Preflight aggregation or matched-contrast failure.')
    save_csv(preflight_root, 'preflight_rows.csv', frame)
    save_csv(preflight_root, 'preflight_summary.csv', summary)
    save_csv(preflight_root, 'preflight_contrasts.csv', contrasts)
    save_json(preflight_root / 'PASS.json', {
        'protocol_sha256': protocol_hash, 'conditions': 3, 'arms': 5,
        'rows': 15, 'status': 'PASS', 'utc': utc_now(),
        'meaning': 'Real learner execution and artifact round-trip, not scientific validation',
    })
    html = dashboard_html('E00 PASS', 'All five arms passed real execution checks.', 0, 792, [
        ('Engineering preflight only — not research results', summary),
    ])
    atomic_write(preflight_root / 'dashboard.html', html.encode('utf-8'))
    show(html)


def main():
    # Only the isolated Python worker executes scientific code.
    root = Path(RUN_ROOT)
    rows = []
    current = 'Initializing isolated scientific worker'
    mounted = False
    restored = False

    def show(html):
        atomic_write(Path(os.environ['FEDFALSIFY_LIVE_HTML']), html.encode('utf-8'))

    def notify(detail):
        nonlocal current
        current = detail
        show(dashboard_html('SETUP', detail, 0, 792, []))

    try:
        require(root.is_dir(), 'Parent launcher must mount and initialize Google Drive.')
        mounted = True
        for name in ('source', 'checkpoints', 'models', 'predictions',
                     'tables', 'logs', 'protocols'):
            (root / name).mkdir(parents=True, exist_ok=True)
        require(isinstance(PREFLIGHT_ONLY, bool), 'PREFLIGHT_ONLY must be True or False.')
        require(isinstance(QUARANTINE_CORRUPT_CHECKPOINTS, bool),
                'QUARANTINE_CORRUPT_CHECKPOINTS must be True or False.')
        require(MAX_CONDITIONS_THIS_RUN is None or (
            isinstance(MAX_CONDITIONS_THIS_RUN, int) and MAX_CONDITIONS_THIS_RUN >= 1
        ), 'MAX_CONDITIONS_THIS_RUN must be None or a positive integer.')
        require(isinstance(UPDATE_EVERY, int) and UPDATE_EVERY >= 1,
                'UPDATE_EVERY must be a positive integer.')
        notify('Verifying reference and pinned source')
        require(sha256(HISTORICAL_REFERENCE.encode()) == REFERENCE_SHA256,
                'Historical reference checksum differs.')
        source = fetch_source(root, notify)
        environment = load_science(root, source, notify)
        patched = build_intervention(inspect.getsource(v11.scsv_elrc_v11_method))
        namespace = dict(vars(v11))
        namespace['_diagnostic_fit'] = fit_packets
        exec(compile(patched, 'diagnostic_core_intervention.py', 'exec'), namespace)
        intervention = namespace['diagnostic_core_intervention']
        protocol = {
            'version': 'E00-E01-E02-v3',
            'historical_archive_sha256': HISTORICAL_ARCHIVE_SHA256,
            'preflight_conditions': [condition_fields(c) for c in PREFLIGHT_CONDITIONS],
            'source_pin': SOURCE_PIN, 'v11_blob': V11_BLOB_SHA,
            'historical_reference_sha256': REFERENCE_SHA256,
            'intervention_sha256': sha256(patched.encode()),
            'scientific_engine_sha256': scientific_engine_hash(),
            'historical_seeds': list(HISTORICAL_SEEDS),
            'diagnostic_seeds': list(DIAGNOSTIC_SEEDS),
            'arms': list(ARMS), 'declaring_arms': list(DECLARING_ARMS),
            'key_columns': list(KEY_COLUMNS), 'counters': list(COUNTERS),
            'nominal_samples': 100,
            'threshold': 0.001, 'target_mse': 'historical noise_std**2 * 2.5',
            'scope': 'gate-active benchmark roles; A/R/B only, C/D unavailable',
            'decision': 'exploratory 5pp thresholds; descriptive seed-cluster CI',
            'E01': '600 historical conditions; fail closed on first mismatch',
            'E02': '192 fresh development conditions; five matched arms',
            'confirmation': '11001–11999 reserved; not executed here',
            'bootstrap': 'seed cluster, 10000 draws, seed 810011, descriptive 95% CI',
            'reproduction_tolerance': {'rtol': 1e-5, 'atol': 1e-9},
            'environment': environment,
        }
        lock_json(root / 'protocols' / 'protocol.json', protocol)
        atomic_write(root / 'source' / 'historical_v11_reference.csv',
                     HISTORICAL_REFERENCE.encode('utf-8'))
        atomic_write(root / 'source' / 'diagnostic_core_intervention.py', patched.encode())
        # The actual source file used by this worker is retained on Drive.
        executed = Path(__file__).read_bytes()
        atomic_write(root / 'source' / f'executed_cell_{sha256(executed)[:12]}.py', executed)
        plan, refmap = build_plan()
        lock_json(root / 'protocols' / 'conditions.json', [
            {'id': condition_id(stage, c), 'stage': stage, **condition_fields(c)}
            for stage, c in plan
        ])
        protocol_hash = sha256(canonical(protocol))
        require(not {c[-1] for c in PREFLIGHT_CONDITIONS} &
                (set(HISTORICAL_SEEDS) | set(DIAGNOSTIC_SEEDS)), 'Preflight seed overlap.')
        current = 'E00 engineering preflight'
        engineering_preflight(root, protocol_hash, refmap, intervention, show)
        if PREFLIGHT_ONLY:
            return
        store = CheckpointStore(root, protocol_hash)
        notify('Restoring and verifying completed checkpoints')
        completed = set()
        for stage, condition in plan:
            result = restore_condition(store, stage, condition)
            if result is not None:
                rows.extend(result)
                completed.add(condition_id(stage, condition))
        restored = True
        render_results(root, rows, 'RUNNING', 'Verified saved checkpoints', show)
        historical_rows = [r for r in rows if r['stage'] == 'E01']
        require(all(r['reference_match'] == 1 for r in historical_rows),
                'Existing historical mismatch. Review E01_mismatches.csv. E02 is blocked.')
        require(not any(r['stage'] == 'E02' for r in rows) or len(historical_rows) == 600,
                'E02 checkpoints found without complete E01.')
        new_count = 0
        status = 'COMPLETE'
        for stage, condition in plan:
            identifier = condition_id(stage, condition)
            if identifier in completed:
                continue
            if (root / 'STOP.txt').exists():
                status = 'PAUSED — remove STOP.txt to resume'
                break
            if MAX_CONDITIONS_THIS_RUN is not None and new_count >= MAX_CONDITIONS_THIS_RUN:
                status = 'PAUSED — session condition limit reached'
                break
            if stage == 'E02':
                historical_rows = [r for r in rows if r['stage'] == 'E01']
                require(len(historical_rows) == 600 and all(
                    r['reference_match'] == 1 for r in historical_rows
                ), 'E01 gate failed. E02 cannot start.')
            current = (
                f'{stage} | {condition[0]} | K={condition[1]} | '
                f'noise={condition[4]} | seed={condition[-1]}'
            )
            # Publish current work to the single output area before a long condition.
            if new_count == 0 or new_count % UPDATE_EVERY == 0:
                render_results(root, rows, 'RUNNING', current, show)
            result, models, predictions = run_condition(stage, condition, refmap, intervention)
            store.commit(stage, condition, result, models, predictions)
            rows.extend(result)
            completed.add(identifier)
            new_count += 1
            if stage == 'E01' and result[0]['reference_match'] != 1:
                raise RuntimeError('Historical reproduction mismatch. E02 is blocked. '
                                   'Review E01_mismatches.csv; do not tune to force agreement.')
            if new_count <= 2 or new_count % UPDATE_EVERY == 0 or len(completed) == 600:
                render_results(root, rows, 'RUNNING', current, show)
        if status == 'COMPLETE':
            require(len(completed) == 792 and len(rows) == 1560,
                    'Final condition or result-row count is incomplete.')
        render_results(root, rows, status, 'Evidence saved to Google Drive.', show)
        if status == 'COMPLETE':
            evidence = {}
            for folder in ('protocols', 'source', 'checkpoints', 'models', 'predictions',
                           'tables', 'engineering_preflight'):
                for path in sorted((root / folder).rglob('*')):
                    if path.is_file() and not path.name.endswith('.tmp'):
                        evidence[str(path.relative_to(root))] = sha256(path.read_bytes())
            save_json(root / 'evidence_sha256.json', evidence)
    except BaseException as exc:
        detail = f'{current} — {type(exc).__name__}: {exc}'
        if mounted:
            try:
                save_json(root / 'logs' / 'failure.json', {
                    'time': utc_now(), 'condition': current,
                    'error': repr(exc), 'traceback': traceback.format_exc(),
                })
                # Never overwrite rolling tables with a partial restoration.
                if restored:
                    render_results(root, rows, 'STOPPED', detail, show)
                else:
                    show(dashboard_html('SETUP STOPPED', detail, 0, 792, []))
            except Exception as logging_error:
                show(dashboard_html('STOPPED', detail + f' | Log error: {logging_error}',
                                    0, 792, []))
        else:
            show(dashboard_html('STOPPED', detail, 0, 792, []))
        raise


# =====================================================================
# 10. COLAB LAUNCHER — ISOLATED DEPENDENCIES AND ONE LIVE OUTPUT
# =====================================================================

def capture_cell_source():
    """Read only the currently executing cell, never an older notebook cell."""
    candidates = []
    if '__file__' in globals():
        path = Path(__file__)
        if path.is_file():
            candidates.append(path.read_text(encoding='utf-8'))
    try:
        shell = get_ipython()
    except NameError:
        shell = None
    if shell is not None:
        try:
            parent = shell.get_parent() or {}
            candidates.append(parent.get('content', {}).get('code', ''))
        except (AttributeError, TypeError):
            pass
        try:
            candidates.append(shell.history_manager.input_hist_raw[-1])
        except (AttributeError, IndexError):
            pass
    import ast
    settings = ('RUN_ROOT', 'MAX_CONDITIONS_THIS_RUN', 'UPDATE_EVERY',
                'PREFLIGHT_ONLY', 'QUARANTINE_CORRUPT_CHECKPOINTS')
    for source in candidates:
        if not isinstance(source, str):
            continue
        if not ('def launch_colab():' in source and 'def engineering_preflight(' in source
                and source.rstrip().endswith('launch_colab()')):
            continue
        tree = ast.parse(source)
        values = {}
        for node in tree.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1:
                target = node.targets[0]
                if isinstance(target, ast.Name) and target.id in settings:
                    values[target.id] = ast.literal_eval(node.value)
        if any(values.get(name, object()) != globals()[name] for name in settings):
            continue
        compile(source, 'fedfalsify_v3_worker.py', 'exec')
        return source
    raise RuntimeError('Cannot capture the full current cell with matching settings. '
                       'Open the original notebook in Colab and rerun its single cell.')


def isolated_python(root, show):
    """Create a clean venv without depending on the host ensurepip module."""
    require((3, 11) <= sys.version_info[:2] <= (3, 13),
            'This protocol needs a Python 3.11–3.13 Colab CPU runtime.')
    path = Path('/content/fedfalsify_v3_venv')
    python = path / 'bin' / 'python'
    stamp = path / 'fedfalsify_packages.json'
    wanted = {'python': platform.python_version(), 'packages': list(PINNED_PACKAGES)}
    check_code = (
        'import importlib.metadata as m, json, sys; '
        'import numpy, pandas, scipy, pytest, pip; '
        'assert sys.prefix != sys.base_prefix; '
        'specs=json.loads(sys.argv[1]); '
        'assert all(m.version(s.split("==")[0])==s.split("==")[1] for s in specs)'
    )
    check = [str(python), '-c', check_code, json.dumps(PINNED_PACKAGES)]
    valid = False
    if python.is_file() and stamp.is_file():
        try:
            valid = (json.loads(stamp.read_text()) == wanted and
                     subprocess.run(check, stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL, timeout=60).returncode == 0)
        except Exception:
            valid = False
    if valid:
        return python

    # Check the host installer before rebuilding the temporary local environment.
    # pip >=22.3 supports managing another interpreter, even without pip installed.
    host_pip = [sys.executable, '-m', 'pip']
    run_command([*host_pip, '--version'], Path('/content'),
                root / 'logs' / 'host_pip.txt', timeout=60)
    run_command([*host_pip, '--help'], Path('/content'),
                root / 'logs' / 'host_pip_help.txt', timeout=60)
    require('--python' in (root / 'logs' / 'host_pip_help.txt').read_text(),
            'Colab host pip lacks --python support. Use a current CPU runtime.')

    show(dashboard_html('SETUP', 'Creating isolated environment without ensurepip',
                        0, 792, []))
    # This directory is local to Colab, never on Google Drive.
    if path.exists():
        shutil.rmtree(path)
    run_command([sys.executable, '-m', 'venv', '--without-pip', str(path)],
                Path('/content'), root / 'logs' / 'venv_setup.txt', timeout=180)
    require(python.is_file(), 'Virtual environment interpreter is missing.')
    run_command([str(python), '-c', 'import sys; assert sys.prefix != sys.base_prefix'],
                Path('/content'), root / 'logs' / 'venv_interpreter_check.txt', timeout=60)

    show(dashboard_html('SETUP', 'Installing pinned packages through host pip',
                        0, 792, []))
    # Install into the new environment, not the running Colab kernel.
    # The installer itself is not a scientific dependency or a protocol change.
    run_command([*host_pip, '--python', str(python), 'install',
                 '--only-binary=:all:', '--disable-pip-version-check',
                 'pip==25.1.1', *PINNED_PACKAGES],
                Path('/content'), root / 'logs' / 'pip_install.txt', timeout=900)
    run_command(check, Path('/content'), root / 'logs' / 'package_check.txt', timeout=120)
    run_command([str(python), '-m', 'pip', 'check'], Path('/content'),
                root / 'logs' / 'pip_check.txt', timeout=120)
    save_json(stamp, wanted)
    return python


def launch_colab():
    from google.colab import drive
    from IPython.display import HTML, clear_output, display
    import fcntl

    root = Path(RUN_ROOT)
    process = None
    local = None
    mounted = False
    lock = None

    def show(html):
        clear_output(wait=True)
        display(HTML(html))

    try:
        if not Path('/content/drive/MyDrive').is_dir():
            drive.mount('/content/drive', force_remount=False)
        require(Path('/content/drive/MyDrive').is_dir(), 'Drive mount failed.')
        root.mkdir(parents=True, exist_ok=True)
        mounted = True
        (root / 'logs').mkdir(exist_ok=True)
        # Same-runtime protection. Multiple Colab machines must not share RUN_ROOT.
        lock = open('/content/fedfalsify_v3_runtime.lock', 'a+')
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        source = capture_cell_source()
        python = isolated_python(root, show)
        local = Path(tempfile.mkdtemp(prefix='fedfalsify_v3_worker_'))
        worker = local / 'worker.py'
        live = local / 'live.html'
        log = local / 'worker.log'
        atomic_write(worker, source.encode('utf-8'))
        env = os.environ.copy()
        env.pop('PYTHONPATH', None)
        env.update({
            'FEDFALSIFY_WORKER': '1', 'FEDFALSIFY_LIVE_HTML': str(live),
            'PYTHONUNBUFFERED': '1', 'PYTHONHASHSEED': '0',
            'OPENBLAS_NUM_THREADS': '1', 'OMP_NUM_THREADS': '1',
            'MKL_NUM_THREADS': '1', 'NUMEXPR_NUM_THREADS': '1',
        })
        show(dashboard_html('SETUP', 'Starting isolated scientific worker', 0, 792, []))
        with log.open('wb') as stream:
            process = subprocess.Popen([str(python), str(worker)], cwd=local,
                                       env=env, stdout=stream, stderr=subprocess.STDOUT)
            last = None
            while True:
                if live.is_file():
                    content = live.read_bytes()
                    if content != last:
                        show(content.decode('utf-8'))
                        last = content
                if process.poll() is not None:
                    break
                time.sleep(2)
        if live.is_file():
            show(live.read_text(encoding='utf-8'))
        atomic_write(root / 'logs' / 'worker_latest.txt', log.read_bytes())
        if process.returncode != 0:
            detail = f'Worker exited with code {process.returncode}. See logs/worker_latest.txt.'
            banner = f'<p><b>STOPPED:</b> {escape(detail)}</p>'
            if live.is_file():
                show(banner + live.read_text(encoding='utf-8'))
            else:
                show(dashboard_html('STOPPED', detail, 0, 792, []))
    except BaseException as exc:
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        detail = f'{type(exc).__name__}: {exc}'
        if mounted:
            try:
                save_json(root / 'logs' / 'launcher_failure.json', {
                    'utc': utc_now(), 'error': detail, 'traceback': traceback.format_exc(),
                })
                if local is not None and (local / 'worker.log').is_file():
                    atomic_write(root / 'logs' / 'worker_latest.txt',
                                 (local / 'worker.log').read_bytes())
            except Exception:
                pass
        show(dashboard_html('STOPPED', detail + ' | Saved checkpoints remain intact.', 0, 792, []))
    finally:
        if lock is not None:
            lock.close()


# =====================================================================
# 11. READABLE HISTORICAL REFERENCE (600 ARCHIVED ROWS)
# =====================================================================
# Data, not executable logic. Kept as plain CSV rather than an opaque
# compressed Base64 paragraph. The SHA-256 above protects these bytes.
# Do not edit this block. It is included so no companion upload is needed.

HISTORICAL_REFERENCE = '''\
family,noise_ratio,num_clients,balance_profile,role_profile,seed,exact_recovery,predicted_terms,true_terms,test_nmse,deviation_tp,deviation_fp,deviation_fn,shared_tp,shared_fp,shared_fn
quadratic_role_v10,0.1,4,balanced,single,29101,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,7.500394788585824e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,4,balanced,single,29102,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0001549380571498,1,0,0,3,0,0
quadratic_role_v10,0.1,4,balanced,single,29103,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0001612712359701,1,0,0,3,0,0
quadratic_role_v10,0.1,4,balanced,single,29104,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0001589639169428,1,0,0,3,0,0
quadratic_role_v10,0.1,4,balanced,single,29105,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0001039011074177,1,0,0,3,0,0
quadratic_role_v10,0.3,4,balanced,single,29101,0.0,sin(x2);x1;x3;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0123552494051177,0,0,1,3,1,0
quadratic_role_v10,0.3,4,balanced,single,29102,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.001394442513896,1,0,0,3,0,0
quadratic_role_v10,0.3,4,balanced,single,29103,0.0,sin(x2);x1;x3;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0114729204740434,0,0,1,3,1,0
quadratic_role_v10,0.3,4,balanced,single,29104,0.0,sin(x2);x1;x3;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0117238171619591,0,0,1,3,1,0
quadratic_role_v10,0.3,4,balanced,single,29105,0.0,sin(x2);x1;x3;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0130303582325133,0,0,1,3,1,0
quadratic_role_v10,0.1,4,imbalanced,single,29101,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.00020215393896,1,0,0,3,0,0
quadratic_role_v10,0.1,4,imbalanced,single,29102,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,5.933383748576472e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,4,imbalanced,single,29103,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,7.761439583873986e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,4,imbalanced,single,29104,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0002811789968569,1,0,0,3,0,0
quadratic_role_v10,0.1,4,imbalanced,single,29105,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,4.626968242587135e-05,1,0,0,3,0,0
quadratic_role_v10,0.3,4,imbalanced,single,29101,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0018193854503216,1,0,0,3,0,0
quadratic_role_v10,0.3,4,imbalanced,single,29102,0.0,sin(x2);x1;x3;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0137863346197951,0,0,1,3,1,0
quadratic_role_v10,0.3,4,imbalanced,single,29103,0.0,sin(x2);x1;x3;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0117665170039293,0,0,1,3,1,0
quadratic_role_v10,0.3,4,imbalanced,single,29104,0.0,I(x3<-0.90)*x3^2;cos(x3);sin(x2);x1,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0179065804429573,1,0,0,2,1,1
quadratic_role_v10,0.3,4,imbalanced,single,29105,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0004164271415303,1,0,0,3,0,0
quadratic_role_v10,0.1,8,balanced,single,29101,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,2.2812821122220515e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,8,balanced,single,29102,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,2.096984056840387e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,8,balanced,single,29103,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,4.120801862908129e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,8,balanced,single,29104,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,3.971831103287405e-06,1,0,0,3,0,0
quadratic_role_v10,0.1,8,balanced,single,29105,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,8.67900852993986e-05,1,0,0,3,0,0
quadratic_role_v10,0.3,8,balanced,single,29101,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0002053153903349,1,0,0,3,0,0
quadratic_role_v10,0.3,8,balanced,single,29102,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0001887285652156,1,0,0,3,0,0
quadratic_role_v10,0.3,8,balanced,single,29103,0.0,sin(x2);x1;x3;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0127533676236518,0,0,1,3,1,0
quadratic_role_v10,0.3,8,balanced,single,29104,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,3.574648000600687e-05,1,0,0,3,0,0
quadratic_role_v10,0.3,8,balanced,single,29105,0.0,sin(x2);sin(x3);x1;x3;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0017764657098357,0,0,1,3,2,0
quadratic_role_v10,0.1,8,balanced,quarter,29101,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,3.25290244214419e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,8,balanced,quarter,29102,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,5.088350541916396e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,8,balanced,quarter,29103,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,1.3574389994695816e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,8,balanced,quarter,29104,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,2.0731726127627097e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,8,balanced,quarter,29105,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0001474844696051,1,0,0,3,0,0
quadratic_role_v10,0.3,8,balanced,quarter,29101,0.0,sin(x2);x1;x3;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.012563537719709,0,0,1,3,1,0
quadratic_role_v10,0.3,8,balanced,quarter,29102,0.0,sin(x2);x1;x3;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0123657137618518,0,0,1,3,1,0
quadratic_role_v10,0.3,8,balanced,quarter,29103,0.0,sin(x2);x1;x3;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0115634329499917,0,0,1,3,1,0
quadratic_role_v10,0.3,8,balanced,quarter,29104,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0001865855351907,1,0,0,3,0,0
quadratic_role_v10,0.3,8,balanced,quarter,29105,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0013273602265429,1,0,0,3,0,0
quadratic_role_v10,0.1,8,imbalanced,single,29101,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,7.508184513683066e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,8,imbalanced,single,29102,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0001180021501427,1,0,0,3,0,0
quadratic_role_v10,0.1,8,imbalanced,single,29103,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0001187475838354,1,0,0,3,0,0
quadratic_role_v10,0.1,8,imbalanced,single,29104,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,6.551237448128442e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,8,imbalanced,single,29105,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0001515947984614,1,0,0,3,0,0
quadratic_role_v10,0.3,8,imbalanced,single,29101,0.0,sin(x2);x1;x3;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0173310210109448,0,0,1,3,1,0
quadratic_role_v10,0.3,8,imbalanced,single,29102,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0010620193518383,1,0,0,3,0,0
quadratic_role_v10,0.3,8,imbalanced,single,29103,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0010687282542049,1,0,0,3,0,0
quadratic_role_v10,0.3,8,imbalanced,single,29104,0.0,sin(x2);x1;x3;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0119348236151677,0,0,1,3,1,0
quadratic_role_v10,0.3,8,imbalanced,single,29105,0.0,sin(x2);x1;x3;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0126758555203532,0,0,1,3,1,0
quadratic_role_v10,0.1,8,imbalanced,quarter,29101,0.0,sin(x2);sin(x3);x1;x3;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0012951035316812,0,0,1,3,2,0
quadratic_role_v10,0.1,8,imbalanced,quarter,29102,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,1.998006359392661e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,8,imbalanced,quarter,29103,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,6.861191748075024e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,8,imbalanced,quarter,29104,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,6.884778309062487e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,8,imbalanced,quarter,29105,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.000121481087682,1,0,0,3,0,0
quadratic_role_v10,0.3,8,imbalanced,quarter,29101,0.0,sin(x2);x1;x3;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0140267042708151,0,0,1,3,1,0
quadratic_role_v10,0.3,8,imbalanced,quarter,29102,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0001798205724299,1,0,0,3,0,0
quadratic_role_v10,0.3,8,imbalanced,quarter,29103,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0006175072576529,1,0,0,3,0,0
quadratic_role_v10,0.3,8,imbalanced,quarter,29104,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0006196300480379,1,0,0,3,0,0
quadratic_role_v10,0.3,8,imbalanced,quarter,29105,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0010933297887747,1,0,0,3,0,0
quadratic_role_v10,0.1,16,balanced,single,29101,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,2.14077112536573e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,16,balanced,single,29102,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,1.4148449432954742e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,16,balanced,single,29103,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,1.4483126997724804e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,16,balanced,single,29104,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,3.3928666666394274e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,16,balanced,single,29105,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,2.927168054138052e-05,1,0,0,3,0,0
quadratic_role_v10,0.3,16,balanced,single,29101,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0001926694012679,1,0,0,3,0,0
quadratic_role_v10,0.3,16,balanced,single,29102,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0001273360450153,1,0,0,3,0,0
quadratic_role_v10,0.3,16,balanced,single,29103,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0001303481428216,1,0,0,3,0,0
quadratic_role_v10,0.3,16,balanced,single,29104,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0003053579997523,1,0,0,3,0,0
quadratic_role_v10,0.3,16,balanced,single,29105,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0002634451250744,1,0,0,3,0,0
quadratic_role_v10,0.1,16,balanced,quarter,29101,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,4.361448595985505e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,16,balanced,quarter,29102,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,1.9614514500965973e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,16,balanced,quarter,29103,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,3.2928045856875975e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,16,balanced,quarter,29104,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,4.525385816560259e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,16,balanced,quarter,29105,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,3.044067466742752e-05,1,0,0,3,0,0
quadratic_role_v10,0.3,16,balanced,quarter,29101,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0003925303736517,1,0,0,3,0,0
quadratic_role_v10,0.3,16,balanced,quarter,29102,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0001765306305522,1,0,0,3,0,0
quadratic_role_v10,0.3,16,balanced,quarter,29103,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0002963524126658,1,0,0,3,0,0
quadratic_role_v10,0.3,16,balanced,quarter,29104,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0004072847233585,1,0,0,3,0,0
quadratic_role_v10,0.3,16,balanced,quarter,29105,0.0,sin(x2);sin(x3);x1;x3;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0012743600091986,0,0,1,3,2,0
quadratic_role_v10,0.1,16,imbalanced,single,29101,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0001600364270784,1,0,0,3,0,0
quadratic_role_v10,0.1,16,imbalanced,single,29102,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,2.459957743543245e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,16,imbalanced,single,29103,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,1.6306421416347405e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,16,imbalanced,single,29104,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,1.1173786878494e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,16,imbalanced,single,29105,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,8.26554269821261e-05,1,0,0,3,0,0
quadratic_role_v10,0.3,16,imbalanced,single,29101,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0014403278431774,1,0,0,3,0,0
quadratic_role_v10,0.3,16,imbalanced,single,29102,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0002213961968749,1,0,0,3,0,0
quadratic_role_v10,0.3,16,imbalanced,single,29103,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0001467577926159,1,0,0,3,0,0
quadratic_role_v10,0.3,16,imbalanced,single,29104,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0001005640819541,1,0,0,3,0,0
quadratic_role_v10,0.3,16,imbalanced,single,29105,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.000743898842512,1,0,0,3,0,0
quadratic_role_v10,0.1,16,imbalanced,quarter,29101,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0001619631804847,1,0,0,3,0,0
quadratic_role_v10,0.1,16,imbalanced,quarter,29102,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,2.2042427166555417e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,16,imbalanced,quarter,29103,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,3.1136620723012244e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,16,imbalanced,quarter,29104,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,7.079318076090581e-05,1,0,0,3,0,0
quadratic_role_v10,0.1,16,imbalanced,quarter,29105,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,2.238176776319156e-05,1,0,0,3,0,0
quadratic_role_v10,0.3,16,imbalanced,quarter,29101,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0014576686243049,1,0,0,3,0,0
quadratic_role_v10,0.3,16,imbalanced,quarter,29102,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0001983818445245,1,0,0,3,0,0
quadratic_role_v10,0.3,16,imbalanced,quarter,29103,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0002802295863677,1,0,0,3,0,0
quadratic_role_v10,0.3,16,imbalanced,quarter,29104,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0006371386268425,1,0,0,3,0,0
quadratic_role_v10,0.3,16,imbalanced,quarter,29105,1.0,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,I(x3<-0.90)*x3^2;sin(x2);x1;x3^2,0.0002014359098428,1,0,0,3,0,0
linear_role_v10,0.1,4,balanced,single,29101,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,6.960402951969635e-05,1,0,0,3,0,0
linear_role_v10,0.1,4,balanced,single,29102,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,9.772776032936626e-05,1,0,0,3,0,0
linear_role_v10,0.1,4,balanced,single,29103,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0001720263798308,1,0,0,3,0,0
linear_role_v10,0.1,4,balanced,single,29104,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,9.534625681481936e-05,1,0,0,3,0,0
linear_role_v10,0.1,4,balanced,single,29105,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,5.438416372879384e-05,1,0,0,3,0,0
linear_role_v10,0.3,4,balanced,single,29101,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.00062643626577,1,0,0,3,0,0
linear_role_v10,0.3,4,balanced,single,29102,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0008795498439757,1,0,0,3,0,0
linear_role_v10,0.3,4,balanced,single,29103,0.0,cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0197455395732984,0,0,1,3,0,0
linear_role_v10,0.3,4,balanced,single,29104,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0008581163107779,1,0,0,3,0,0
linear_role_v10,0.3,4,balanced,single,29105,0.0,x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0608210575697984,0,0,1,2,0,1
linear_role_v10,0.1,4,imbalanced,single,29101,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,5.504370169181362e-05,1,0,0,3,0,0
linear_role_v10,0.1,4,imbalanced,single,29102,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,4.6085456796381865e-05,1,0,0,3,0,0
linear_role_v10,0.1,4,imbalanced,single,29103,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0001660270121268,1,0,0,3,0,0
linear_role_v10,0.1,4,imbalanced,single,29104,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.000267658710373,1,0,0,3,0,0
linear_role_v10,0.1,4,imbalanced,single,29105,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,9.377832074111128e-05,1,0,0,3,0,0
linear_role_v10,0.3,4,imbalanced,single,29101,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0004953933149295,1,0,0,3,0,0
linear_role_v10,0.3,4,imbalanced,single,29102,0.0,I(x1<-0.90)*x1;x1;x2^2;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0036969866215283,1,0,0,2,1,1
linear_role_v10,0.3,4,imbalanced,single,29103,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0014942431076328,1,0,0,3,0,0
linear_role_v10,0.3,4,imbalanced,single,29104,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0024089283916966,1,0,0,3,0,0
linear_role_v10,0.3,4,imbalanced,single,29105,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0008440048862571,1,0,0,3,0,0
linear_role_v10,0.1,8,balanced,single,29101,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,4.490978780324926e-05,1,0,0,3,0,0
linear_role_v10,0.1,8,balanced,single,29102,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,3.5268117914874406e-05,1,0,0,3,0,0
linear_role_v10,0.1,8,balanced,single,29103,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,4.099950302738993e-05,1,0,0,3,0,0
linear_role_v10,0.1,8,balanced,single,29104,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,2.4102734856391013e-05,1,0,0,3,0,0
linear_role_v10,0.1,8,balanced,single,29105,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,7.85090274615942e-05,1,0,0,3,0,0
linear_role_v10,0.3,8,balanced,single,29101,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0004041880897976,1,0,0,3,0,0
linear_role_v10,0.3,8,balanced,single,29102,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.000317413061128,1,0,0,3,0,0
linear_role_v10,0.3,8,balanced,single,29103,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0003689955268515,1,0,0,3,0,0
linear_role_v10,0.3,8,balanced,single,29104,0.0,I(x1<-0.90)*x1;x1;x2^2;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0033797082453369,1,0,0,2,1,1
linear_role_v10,0.3,8,balanced,single,29105,0.0,cos(x1);cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0031965172603231,0,0,1,3,1,0
linear_role_v10,0.1,8,balanced,quarter,29101,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,5.200814459278076e-05,1,0,0,3,0,0
linear_role_v10,0.1,8,balanced,quarter,29102,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,8.388421344440583e-05,1,0,0,3,0,0
linear_role_v10,0.1,8,balanced,quarter,29103,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,2.1743285094890307e-05,1,0,0,3,0,0
linear_role_v10,0.1,8,balanced,quarter,29104,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,4.451106727569555e-05,1,0,0,3,0,0
linear_role_v10,0.1,8,balanced,quarter,29105,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0001271520079685,1,0,0,3,0,0
linear_role_v10,0.3,8,balanced,quarter,29101,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0004680733011555,1,0,0,3,0,0
linear_role_v10,0.3,8,balanced,quarter,29102,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0007549579208505,1,0,0,3,0,0
linear_role_v10,0.3,8,balanced,quarter,29103,0.0,cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0199958674868281,0,0,1,3,0,0
linear_role_v10,0.3,8,balanced,quarter,29104,0.0,I(x1<-0.90)*x1;x1;x2^2;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0034808130646741,1,0,0,2,1,1
linear_role_v10,0.3,8,balanced,quarter,29105,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0011443680709914,1,0,0,3,0,0
linear_role_v10,0.1,8,imbalanced,single,29101,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0001260975828056,1,0,0,3,0,0
linear_role_v10,0.1,8,imbalanced,single,29102,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0001493200072002,1,0,0,3,0,0
linear_role_v10,0.1,8,imbalanced,single,29103,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,9.648128689094972e-05,1,0,0,3,0,0
linear_role_v10,0.1,8,imbalanced,single,29104,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,5.259103411284272e-05,1,0,0,3,0,0
linear_role_v10,0.1,8,imbalanced,single,29105,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,7.466869421137065e-05,1,0,0,3,0,0
linear_role_v10,0.3,8,imbalanced,single,29101,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0011348782458633,1,0,0,3,0,0
linear_role_v10,0.3,8,imbalanced,single,29102,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0013438800633119,1,0,0,3,0,0
linear_role_v10,0.3,8,imbalanced,single,29103,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0008683315831087,1,0,0,3,0,0
linear_role_v10,0.3,8,imbalanced,single,29104,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0004733193063361,1,0,0,3,0,0
linear_role_v10,0.3,8,imbalanced,single,29105,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0006720182474683,1,0,0,3,0,0
linear_role_v10,0.1,8,imbalanced,quarter,29101,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0001286227964434,1,0,0,3,0,0
linear_role_v10,0.1,8,imbalanced,quarter,29102,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,1.883656753965444e-05,1,0,0,3,0,0
linear_role_v10,0.1,8,imbalanced,quarter,29103,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,3.574380613988124e-05,1,0,0,3,0,0
linear_role_v10,0.1,8,imbalanced,quarter,29104,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,4.777965344568098e-05,1,0,0,3,0,0
linear_role_v10,0.1,8,imbalanced,quarter,29105,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,3.2694104733957186e-05,1,0,0,3,0,0
linear_role_v10,0.3,8,imbalanced,quarter,29101,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0011576051679489,1,0,0,3,0,0
linear_role_v10,0.3,8,imbalanced,quarter,29102,0.0,cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0238402642558194,0,0,1,3,0,0
linear_role_v10,0.3,8,imbalanced,quarter,29103,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0003216942550636,1,0,0,3,0,0
linear_role_v10,0.3,8,imbalanced,quarter,29104,0.0,I(x1<-0.90)*x1;I(x2>0.90)*cos(x2);cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0006162547013238,1,1,0,3,0,0
linear_role_v10,0.3,8,imbalanced,quarter,29105,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0002942469425434,1,0,0,3,0,0
linear_role_v10,0.1,16,balanced,single,29101,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,1.4360235211584128e-05,1,0,0,3,0,0
linear_role_v10,0.1,16,balanced,single,29102,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,2.2317026411387627e-05,1,0,0,3,0,0
linear_role_v10,0.1,16,balanced,single,29103,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,3.661174288485488e-05,1,0,0,3,0,0
linear_role_v10,0.1,16,balanced,single,29104,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,2.9715450419760665e-05,1,0,0,3,0,0
linear_role_v10,0.1,16,balanced,single,29105,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,2.058405218908274e-05,1,0,0,3,0,0
linear_role_v10,0.3,16,balanced,single,29101,0.0,cos(x2);x1;x1^2;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0038681110077771,0,0,1,3,1,0
linear_role_v10,0.3,16,balanced,single,29102,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0002008532376315,1,0,0,3,0,0
linear_role_v10,0.3,16,balanced,single,29103,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.000329505686306,1,0,0,3,0,0
linear_role_v10,0.3,16,balanced,single,29104,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0002674390542132,1,0,0,3,0,0
linear_role_v10,0.3,16,balanced,single,29105,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0001852564692541,1,0,0,3,0,0
linear_role_v10,0.1,16,balanced,quarter,29101,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,3.3122873945586715e-05,1,0,0,3,0,0
linear_role_v10,0.1,16,balanced,quarter,29102,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,4.440232020819346e-05,1,0,0,3,0,0
linear_role_v10,0.1,16,balanced,quarter,29103,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,3.948869977019978e-05,1,0,0,3,0,0
linear_role_v10,0.1,16,balanced,quarter,29104,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,4.132376164261117e-05,1,0,0,3,0,0
linear_role_v10,0.1,16,balanced,quarter,29105,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,1.097352144254587e-05,1,0,0,3,0,0
linear_role_v10,0.3,16,balanced,quarter,29101,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0002981058654218,1,0,0,3,0,0
linear_role_v10,0.3,16,balanced,quarter,29102,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0003996208818312,1,0,0,3,0,0
linear_role_v10,0.3,16,balanced,quarter,29103,0.0,cos(x2);x1;x1^2;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0036523880908,0,0,1,3,1,0
linear_role_v10,0.3,16,balanced,quarter,29104,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0003719138548724,1,0,0,3,0,0
linear_role_v10,0.3,16,balanced,quarter,29105,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,9.87616928692371e-05,1,0,0,3,0,0
linear_role_v10,0.1,16,imbalanced,single,29101,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0001208190730747,1,0,0,3,0,0
linear_role_v10,0.1,16,imbalanced,single,29102,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,3.374047381657416e-05,1,0,0,3,0,0
linear_role_v10,0.1,16,imbalanced,single,29103,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,2.253943449458032e-05,1,0,0,3,0,0
linear_role_v10,0.1,16,imbalanced,single,29104,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,1.3472633111302212e-05,1,0,0,3,0,0
linear_role_v10,0.1,16,imbalanced,single,29105,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,8.223594422005936e-05,1,0,0,3,0,0
linear_role_v10,0.3,16,imbalanced,single,29101,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0010873716588891,1,0,0,3,0,0
linear_role_v10,0.3,16,imbalanced,single,29102,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.000303664264448,1,0,0,3,0,0
linear_role_v10,0.3,16,imbalanced,single,29103,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0002028549105676,1,0,0,3,0,0
linear_role_v10,0.3,16,imbalanced,single,29104,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0001212536979053,1,0,0,3,0,0
linear_role_v10,0.3,16,imbalanced,single,29105,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0007401234987014,1,0,0,3,0,0
linear_role_v10,0.1,16,imbalanced,quarter,29101,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.000153845192882,1,0,0,3,0,0
linear_role_v10,0.1,16,imbalanced,quarter,29102,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,4.728660966430704e-05,1,0,0,3,0,0
linear_role_v10,0.1,16,imbalanced,quarter,29103,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,4.27189323958072e-05,1,0,0,3,0,0
linear_role_v10,0.1,16,imbalanced,quarter,29104,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,6.542425921798935e-05,1,0,0,3,0,0
linear_role_v10,0.1,16,imbalanced,quarter,29105,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,1.8712361779010907e-05,1,0,0,3,0,0
linear_role_v10,0.3,16,imbalanced,quarter,29101,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0013846067361977,1,0,0,3,0,0
linear_role_v10,0.3,16,imbalanced,quarter,29102,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.000425579486942,1,0,0,3,0,0
linear_role_v10,0.3,16,imbalanced,quarter,29103,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.000384470391761,1,0,0,3,0,0
linear_role_v10,0.3,16,imbalanced,quarter,29104,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.000588818332929,1,0,0,3,0,0
linear_role_v10,0.3,16,imbalanced,quarter,29105,1.0,I(x1<-0.90)*x1;cos(x2);x1;x4^2,I(x1<-0.90)*x1;cos(x2);x1;x4^2,0.0001684112560887,1,0,0,3,0,0
trig_role_v10,0.1,4,balanced,single,29101,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0001019818596357,1,0,0,3,0,0
trig_role_v10,0.1,4,balanced,single,29102,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0001205522779674,1,0,0,3,0,0
trig_role_v10,0.1,4,balanced,single,29103,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,7.216972102291259e-05,1,0,0,3,0,0
trig_role_v10,0.1,4,balanced,single,29104,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,9.896744121037646e-05,1,0,0,3,0,0
trig_role_v10,0.1,4,balanced,single,29105,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,7.937068341806764e-05,1,0,0,3,0,0
trig_role_v10,0.3,4,balanced,single,29101,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0009178367385049,1,0,0,3,0,0
trig_role_v10,0.3,4,balanced,single,29102,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0010849705034385,1,0,0,3,0,0
trig_role_v10,0.3,4,balanced,single,29103,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0006495274886692,1,0,0,3,0,0
trig_role_v10,0.3,4,balanced,single,29104,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0008907069705352,1,0,0,3,0,0
trig_role_v10,0.3,4,balanced,single,29105,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.000714336151025,1,0,0,3,0,0
trig_role_v10,0.1,4,imbalanced,single,29101,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0003119391986138,1,0,0,3,0,0
trig_role_v10,0.1,4,imbalanced,single,29102,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,3.871033777464795e-05,1,0,0,3,0,0
trig_role_v10,0.1,4,imbalanced,single,29103,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0001268693407541,1,0,0,3,0,0
trig_role_v10,0.1,4,imbalanced,single,29104,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0001967510288047,1,0,0,3,0,0
trig_role_v10,0.1,4,imbalanced,single,29105,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.000147843648429,1,0,0,3,0,0
trig_role_v10,0.3,4,imbalanced,single,29101,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0028074527902676,1,0,0,3,0,0
trig_role_v10,0.3,4,imbalanced,single,29102,0.0,cos(x2);x1;x2;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0070276041313127,0,0,1,3,1,0
trig_role_v10,0.3,4,imbalanced,single,29103,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0011418240687679,1,0,0,3,0,0
trig_role_v10,0.3,4,imbalanced,single,29104,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0017707592568759,1,0,0,3,0,0
trig_role_v10,0.3,4,imbalanced,single,29105,0.0,cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0158276924510203,0,0,1,3,0,0
trig_role_v10,0.1,8,balanced,single,29101,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,3.053932176941465e-05,1,0,0,3,0,0
trig_role_v10,0.1,8,balanced,single,29102,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,3.865361055459418e-05,1,0,0,3,0,0
trig_role_v10,0.1,8,balanced,single,29103,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,2.1022872085917976e-05,1,0,0,3,0,0
trig_role_v10,0.1,8,balanced,single,29104,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,1.6930869115270406e-05,1,0,0,3,0,0
trig_role_v10,0.1,8,balanced,single,29105,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,6.0273286895945305e-05,1,0,0,3,0,0
trig_role_v10,0.3,8,balanced,single,29101,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0002748538946544,1,0,0,3,0,0
trig_role_v10,0.3,8,balanced,single,29102,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0003478824942327,1,0,0,3,0,0
trig_role_v10,0.3,8,balanced,single,29103,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0001892058474146,1,0,0,3,0,0
trig_role_v10,0.3,8,balanced,single,29104,0.0,I(x2>0.90)*cos(x2);x1;x2^2;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0085466704120074,1,0,0,2,1,1
trig_role_v10,0.3,8,balanced,single,29105,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0005424595819517,1,0,0,3,0,0
trig_role_v10,0.1,8,balanced,quarter,29101,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,2.363449533354241e-05,1,0,0,3,0,0
trig_role_v10,0.1,8,balanced,quarter,29102,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,6.971220580032416e-05,1,0,0,3,0,0
trig_role_v10,0.1,8,balanced,quarter,29103,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,1.223502796132138e-05,1,0,0,3,0,0
trig_role_v10,0.1,8,balanced,quarter,29104,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,2.567464419430664e-05,1,0,0,3,0,0
trig_role_v10,0.1,8,balanced,quarter,29105,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,6.737189899240023e-05,1,0,0,3,0,0
trig_role_v10,0.3,8,balanced,quarter,29101,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0002127104578293,1,0,0,3,0,0
trig_role_v10,0.3,8,balanced,quarter,29102,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.00062740985109,1,0,0,3,0,0
trig_role_v10,0.3,8,balanced,quarter,29103,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0001101152516072,1,0,0,3,0,0
trig_role_v10,0.3,8,balanced,quarter,29104,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0002310717971693,1,0,0,3,0,0
trig_role_v10,0.3,8,balanced,quarter,29105,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0006063470903349,1,0,0,3,0,0
trig_role_v10,0.1,8,imbalanced,single,29101,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,6.521791145188177e-05,1,0,0,3,0,0
trig_role_v10,0.1,8,imbalanced,single,29102,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0001084393794174,1,0,0,3,0,0
trig_role_v10,0.1,8,imbalanced,single,29103,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,8.308801094132761e-05,1,0,0,3,0,0
trig_role_v10,0.1,8,imbalanced,single,29104,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,1.2444743315059989e-05,1,0,0,3,0,0
trig_role_v10,0.1,8,imbalanced,single,29105,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,5.208834366279631e-05,1,0,0,3,0,0
trig_role_v10,0.3,8,imbalanced,single,29101,0.0,cos(x2);x1;x2;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0078038976185381,0,0,1,3,1,0
trig_role_v10,0.3,8,imbalanced,single,29102,0.0,cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0163260451900605,0,0,1,3,0,0
trig_role_v10,0.3,8,imbalanced,single,29103,0.0,cos(x2);x1;x2;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0079085364982442,0,0,1,3,1,0
trig_role_v10,0.3,8,imbalanced,single,29104,0.0,cos(x2);x1;x2;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0066194163001117,0,0,1,3,1,0
trig_role_v10,0.3,8,imbalanced,single,29105,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0004687950925586,1,0,0,3,0,0
trig_role_v10,0.1,8,imbalanced,quarter,29101,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,6.843011846609194e-05,1,0,0,3,0,0
trig_role_v10,0.1,8,imbalanced,quarter,29102,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,3.699802387226136e-05,1,0,0,3,0,0
trig_role_v10,0.1,8,imbalanced,quarter,29103,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,8.31306806270518e-05,1,0,0,3,0,0
trig_role_v10,0.1,8,imbalanced,quarter,29104,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,1.27557251540105e-05,1,0,0,3,0,0
trig_role_v10,0.1,8,imbalanced,quarter,29105,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,5.760116728687078e-05,1,0,0,3,0,0
trig_role_v10,0.3,8,imbalanced,quarter,29101,0.0,I(x2>0.90)*cos(x2);cos(x2);x1;x2;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0007515574138301,1,0,0,3,1,0
trig_role_v10,0.3,8,imbalanced,quarter,29102,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0003329822136233,1,0,0,3,0,0
trig_role_v10,0.3,8,imbalanced,quarter,29103,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0007481761257306,1,0,0,3,0,0
trig_role_v10,0.3,8,imbalanced,quarter,29104,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0001148015261496,1,0,0,3,0,0
trig_role_v10,0.3,8,imbalanced,quarter,29105,0.0,cos(x2);x1;x2;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0069576273344311,0,0,1,3,1,0
trig_role_v10,0.1,16,balanced,single,29101,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,7.349723515223075e-05,1,0,0,3,0,0
trig_role_v10,0.1,16,balanced,single,29102,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,9.934928778253713e-05,1,0,0,3,0,0
trig_role_v10,0.1,16,balanced,single,29103,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0001556098639968,1,0,0,3,0,0
trig_role_v10,0.1,16,balanced,single,29104,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,4.1141344271662296e-05,1,0,0,3,0,0
trig_role_v10,0.1,16,balanced,single,29105,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,2.3941839614262952e-05,1,0,0,3,0,0
trig_role_v10,0.3,16,balanced,single,29101,0.0,cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0160095064780605,0,0,1,3,0,0
trig_role_v10,0.3,16,balanced,single,29102,0.0,I(x2>0.90)*cos(x2);cos(x2);x1;x2;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0013494165672577,1,0,0,3,1,0
trig_role_v10,0.3,16,balanced,single,29103,0.0,cos(x2);x1;x2;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0072310071339532,0,0,1,3,1,0
trig_role_v10,0.3,16,balanced,single,29104,0.0,cos(x2);x1;x2;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0068801184567631,0,0,1,3,1,0
trig_role_v10,0.3,16,balanced,single,29105,0.0,cos(x2);x1;x2;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0074401861288663,0,0,1,3,1,0
trig_role_v10,0.1,16,balanced,quarter,29101,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,6.13580323628098e-05,1,0,0,3,0,0
trig_role_v10,0.1,16,balanced,quarter,29102,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,3.5408054439503616e-05,1,0,0,3,0,0
trig_role_v10,0.1,16,balanced,quarter,29103,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,2.384038610958086e-05,1,0,0,3,0,0
trig_role_v10,0.1,16,balanced,quarter,29104,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,2.6353976826717343e-05,1,0,0,3,0,0
trig_role_v10,0.1,16,balanced,quarter,29105,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,2.8291474960294497e-05,1,0,0,3,0,0
trig_role_v10,0.3,16,balanced,quarter,29101,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0005522222909006,1,0,0,3,0,0
trig_role_v10,0.3,16,balanced,quarter,29102,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.000318672490302,1,0,0,3,0,0
trig_role_v10,0.3,16,balanced,quarter,29103,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0002145634754311,1,0,0,3,0,0
trig_role_v10,0.3,16,balanced,quarter,29104,0.0,cos(x2);x1;x2;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0066009664218357,0,0,1,3,1,0
trig_role_v10,0.3,16,balanced,quarter,29105,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0002546232748959,1,0,0,3,0,0
trig_role_v10,0.1,16,imbalanced,single,29101,0.0,I(x2>0.90)*cos(x2);cos(x2);x1;x2;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0002709889856615,1,0,0,3,1,0
trig_role_v10,0.1,16,imbalanced,single,29102,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,9.574282826801088e-05,1,0,0,3,0,0
trig_role_v10,0.1,16,imbalanced,single,29103,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,1.246110590932978e-05,1,0,0,3,0,0
trig_role_v10,0.1,16,imbalanced,single,29104,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,1.4617643827686437e-05,1,0,0,3,0,0
trig_role_v10,0.1,16,imbalanced,single,29105,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,7.312084142297289e-05,1,0,0,3,0,0
trig_role_v10,0.3,16,imbalanced,single,29101,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0010644573595008,1,0,0,3,0,0
trig_role_v10,0.3,16,imbalanced,single,29102,0.0,cos(x2);x1;x2;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.007791790495734,0,0,1,3,1,0
trig_role_v10,0.3,16,imbalanced,single,29103,0.0,cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.018162722998283,0,0,1,3,0,0
trig_role_v10,0.3,16,imbalanced,single,29104,0.0,cos(x2);x1;x2;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.006930487068178,0,0,1,3,1,0
trig_role_v10,0.3,16,imbalanced,single,29105,0.0,cos(x2);x1;x2;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0082397163082851,0,0,1,3,1,0
trig_role_v10,0.1,16,imbalanced,quarter,29101,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,6.107100960435651e-05,1,0,0,3,0,0
trig_role_v10,0.1,16,imbalanced,quarter,29102,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,2.9930655743139808e-05,1,0,0,3,0,0
trig_role_v10,0.1,16,imbalanced,quarter,29103,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,1.3340477776618952e-05,1,0,0,3,0,0
trig_role_v10,0.1,16,imbalanced,quarter,29104,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,2.689279466142686e-05,1,0,0,3,0,0
trig_role_v10,0.1,16,imbalanced,quarter,29105,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,3.734977175056674e-05,1,0,0,3,0,0
trig_role_v10,0.3,16,imbalanced,quarter,29101,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0005496390868038,1,0,0,3,0,0
trig_role_v10,0.3,16,imbalanced,quarter,29102,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0002693759019655,1,0,0,3,0,0
trig_role_v10,0.3,16,imbalanced,quarter,29103,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.000120064300078,1,0,0,3,0,0
trig_role_v10,0.3,16,imbalanced,quarter,29104,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0002420351516852,1,0,0,3,0,0
trig_role_v10,0.3,16,imbalanced,quarter,29105,1.0,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,I(x2>0.90)*cos(x2);cos(x2);x1;x3^2,0.0003361479461594,1,0,0,3,0,0
interaction_role_v10,0.1,4,balanced,single,29101,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,9.100664684897132e-05,1,0,0,3,0,0
interaction_role_v10,0.1,4,balanced,single,29102,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0002714287914255,1,0,0,3,0,0
interaction_role_v10,0.1,4,balanced,single,29103,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,7.533634555873011e-05,1,0,0,3,0,0
interaction_role_v10,0.1,4,balanced,single,29104,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,8.87490528292691e-05,1,0,0,3,0,0
interaction_role_v10,0.1,4,balanced,single,29105,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0001407657049407,1,0,0,3,0,0
interaction_role_v10,0.3,4,balanced,single,29101,0.0,sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0368034146586408,0,0,1,3,0,0
interaction_role_v10,0.3,4,balanced,single,29102,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0024428591229746,1,0,0,3,0,0
interaction_role_v10,0.3,4,balanced,single,29103,0.0,cos(x3);sin(x1);x1*x2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0405342088426378,0,0,1,2,1,1
interaction_role_v10,0.3,4,balanced,single,29104,0.0,I(x2>0.90)*x1*x2;x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0057311520290211,1,0,0,2,0,1
interaction_role_v10,0.3,4,balanced,single,29105,0.0,I(x2>0.90)*x1*x2;x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0056621993473012,1,0,0,2,0,1
interaction_role_v10,0.1,4,imbalanced,single,29101,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0001186006733957,1,0,0,3,0,0
interaction_role_v10,0.1,4,imbalanced,single,29102,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,1.3197751325289724e-05,1,0,0,3,0,0
interaction_role_v10,0.1,4,imbalanced,single,29103,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0001179724385876,1,0,0,3,0,0
interaction_role_v10,0.1,4,imbalanced,single,29104,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0001898098186021,1,0,0,3,0,0
interaction_role_v10,0.1,4,imbalanced,single,29105,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0001217908375573,1,0,0,3,0,0
interaction_role_v10,0.3,4,imbalanced,single,29101,0.0,I(x2>0.90)*x1*x2;x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0056744506936968,1,0,0,2,0,1
interaction_role_v10,0.3,4,imbalanced,single,29102,0.0,I(x2>0.90)*x1*x2;x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0055794674505484,1,0,0,2,0,1
interaction_role_v10,0.3,4,imbalanced,single,29103,0.0,I(x2>0.90)*x1*x2;x1;x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0037302166857343,1,0,0,2,1,1
interaction_role_v10,0.3,4,imbalanced,single,29104,0.0,sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0328330809091966,0,0,1,3,0,0
interaction_role_v10,0.3,4,imbalanced,single,29105,0.0,I(x2>0.90)*x1*x2;cos(x3);sin(x1);x1*x2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0061533249688526,1,0,0,2,1,1
interaction_role_v10,0.1,8,balanced,single,29101,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,3.412154942013728e-05,1,0,0,3,0,0
interaction_role_v10,0.1,8,balanced,single,29102,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0001470734385825,1,0,0,3,0,0
interaction_role_v10,0.1,8,balanced,single,29103,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,4.354550849066168e-05,1,0,0,3,0,0
interaction_role_v10,0.1,8,balanced,single,29104,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,1.0990530960568552e-05,1,0,0,3,0,0
interaction_role_v10,0.1,8,balanced,single,29105,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.000202705206982,1,0,0,3,0,0
interaction_role_v10,0.3,8,balanced,single,29101,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.000307093944813,1,0,0,3,0,0
interaction_role_v10,0.3,8,balanced,single,29102,0.0,I(x2>0.90)*x1*x2;x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0066056240526943,1,0,0,2,0,1
interaction_role_v10,0.3,8,balanced,single,29103,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0003919095764114,1,0,0,3,0,0
interaction_role_v10,0.3,8,balanced,single,29104,0.0,I(x2>0.90)*x1*x2;x1;x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0033711055729905,1,0,0,2,1,1
interaction_role_v10,0.3,8,balanced,single,29105,0.0,I(x2>0.90)*x1*x2;x1;x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0037299548090992,1,0,0,2,1,1
interaction_role_v10,0.1,8,balanced,quarter,29101,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,5.4277196465202765e-05,1,0,0,3,0,0
interaction_role_v10,0.1,8,balanced,quarter,29102,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0001392443946779,1,0,0,3,0,0
interaction_role_v10,0.1,8,balanced,quarter,29103,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,8.087336372508253e-05,1,0,0,3,0,0
interaction_role_v10,0.1,8,balanced,quarter,29104,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,1.939092393753001e-05,1,0,0,3,0,0
interaction_role_v10,0.1,8,balanced,quarter,29105,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,5.081670196502932e-05,1,0,0,3,0,0
interaction_role_v10,0.3,8,balanced,quarter,29101,0.0,I(x2>0.90)*x1*x2;x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0060104449499764,1,0,0,2,0,1
interaction_role_v10,0.3,8,balanced,quarter,29102,0.0,I(x2>0.90)*x1*x2;x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0063404615339398,1,0,0,2,0,1
interaction_role_v10,0.3,8,balanced,quarter,29103,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0007278602736707,1,0,0,3,0,0
interaction_role_v10,0.3,8,balanced,quarter,29104,0.0,I(x2>0.90)*x1*x2;x1;x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0034561490031784,1,0,0,2,1,1
interaction_role_v10,0.3,8,balanced,quarter,29105,0.0,I(x2>0.90)*x1*x2;x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0050753083778094,1,0,0,2,0,1
interaction_role_v10,0.1,8,imbalanced,single,29101,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,1.4041930881329236e-05,1,0,0,3,0,0
interaction_role_v10,0.1,8,imbalanced,single,29102,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,1.8638837152846085e-05,1,0,0,3,0,0
interaction_role_v10,0.1,8,imbalanced,single,29103,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,5.792548825879669e-05,1,0,0,3,0,0
interaction_role_v10,0.1,8,imbalanced,single,29104,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,1.935083246243553e-05,1,0,0,3,0,0
interaction_role_v10,0.1,8,imbalanced,single,29105,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,9.605103375139472e-05,1,0,0,3,0,0
interaction_role_v10,0.3,8,imbalanced,single,29101,0.0,I(x2>0.90)*x1*x2;x1;x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0038468165011407,1,0,0,2,1,1
interaction_role_v10,0.3,8,imbalanced,single,29102,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0001677495344414,1,0,0,3,0,0
interaction_role_v10,0.3,8,imbalanced,single,29103,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0005213293942978,1,0,0,3,0,0
interaction_role_v10,0.3,8,imbalanced,single,29104,0.0,I(x2>0.90)*x1*x2;x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0049780565914593,1,0,0,2,0,1
interaction_role_v10,0.3,8,imbalanced,single,29105,0.0,I(x2>0.90)*x1*x2;x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0048578331254993,1,0,0,2,0,1
interaction_role_v10,0.1,8,imbalanced,quarter,29101,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,1.989173139123523e-05,1,0,0,3,0,0
interaction_role_v10,0.1,8,imbalanced,quarter,29102,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,1.7200455671692847e-05,1,0,0,3,0,0
interaction_role_v10,0.1,8,imbalanced,quarter,29103,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,6.782897314357901e-05,1,0,0,3,0,0
interaction_role_v10,0.1,8,imbalanced,quarter,29104,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,2.6631677501532103e-05,1,0,0,3,0,0
interaction_role_v10,0.1,8,imbalanced,quarter,29105,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0001040597658869,1,0,0,3,0,0
interaction_role_v10,0.3,8,imbalanced,quarter,29101,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0001790255825508,1,0,0,3,0,0
interaction_role_v10,0.3,8,imbalanced,quarter,29102,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0001548041010381,1,0,0,3,0,0
interaction_role_v10,0.3,8,imbalanced,quarter,29103,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0006104607580559,1,0,0,3,0,0
interaction_role_v10,0.3,8,imbalanced,quarter,29104,0.0,I(x2>0.90)*x1*x2;cos(x3);x1*x2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.009255943094865,1,0,0,1,1,2
interaction_role_v10,0.3,8,imbalanced,quarter,29105,0.0,I(x2>0.90)*x1*x2;x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0048332173585895,1,0,0,2,0,1
interaction_role_v10,0.1,16,balanced,single,29101,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,7.40902957502862e-05,1,0,0,3,0,0
interaction_role_v10,0.1,16,balanced,single,29102,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,1.507681091133248e-05,1,0,0,3,0,0
interaction_role_v10,0.1,16,balanced,single,29103,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,1.287878411203222e-05,1,0,0,3,0,0
interaction_role_v10,0.1,16,balanced,single,29104,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0001059742823449,1,0,0,3,0,0
interaction_role_v10,0.1,16,balanced,single,29105,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,1.3966115668036926e-05,1,0,0,3,0,0
interaction_role_v10,0.3,16,balanced,single,29101,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0006668126620114,1,0,0,3,0,0
interaction_role_v10,0.3,16,balanced,single,29102,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0001356912982247,1,0,0,3,0,0
interaction_role_v10,0.3,16,balanced,single,29103,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0001159090568992,1,0,0,3,0,0
interaction_role_v10,0.3,16,balanced,single,29104,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0009537685415216,1,0,0,3,0,0
interaction_role_v10,0.3,16,balanced,single,29105,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0001256950411628,1,0,0,3,0,0
interaction_role_v10,0.1,16,balanced,quarter,29101,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,9.980406754030407e-05,1,0,0,3,0,0
interaction_role_v10,0.1,16,balanced,quarter,29102,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,2.7654586617960296e-05,1,0,0,3,0,0
interaction_role_v10,0.1,16,balanced,quarter,29103,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,2.1927106021642727e-05,1,0,0,3,0,0
interaction_role_v10,0.1,16,balanced,quarter,29104,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,1.3264273274392709e-05,1,0,0,3,0,0
interaction_role_v10,0.1,16,balanced,quarter,29105,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,1.2207858290470277e-05,1,0,0,3,0,0
interaction_role_v10,0.3,16,balanced,quarter,29101,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0008982366079024,1,0,0,3,0,0
interaction_role_v10,0.3,16,balanced,quarter,29102,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0002488912794899,1,0,0,3,0,0
interaction_role_v10,0.3,16,balanced,quarter,29103,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0001973439541273,1,0,0,3,0,0
interaction_role_v10,0.3,16,balanced,quarter,29104,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0001193784595004,1,0,0,3,0,0
interaction_role_v10,0.3,16,balanced,quarter,29105,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0001098707246617,1,0,0,3,0,0
interaction_role_v10,0.1,16,imbalanced,single,29101,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,4.355762794392964e-05,1,0,0,3,0,0
interaction_role_v10,0.1,16,imbalanced,single,29102,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,1.830292854451636e-05,1,0,0,3,0,0
interaction_role_v10,0.1,16,imbalanced,single,29103,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,5.689828997083148e-06,1,0,0,3,0,0
interaction_role_v10,0.1,16,imbalanced,single,29104,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,4.426880028601343e-05,1,0,0,3,0,0
interaction_role_v10,0.1,16,imbalanced,single,29105,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,5.3242834127088535e-06,1,0,0,3,0,0
interaction_role_v10,0.3,16,imbalanced,single,29101,0.0,I(x2>0.90)*x1*x2;x1;x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0032829787308861,1,0,0,2,1,1
interaction_role_v10,0.3,16,imbalanced,single,29102,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0001647263567937,1,0,0,3,0,0
interaction_role_v10,0.3,16,imbalanced,single,29103,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,5.120846103016146e-05,1,0,0,3,0,0
interaction_role_v10,0.3,16,imbalanced,single,29104,0.0,I(x2>0.90)*x1*x2;cos(x3);sin(x1);x1*x2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0041311092649687,1,0,0,2,1,1
interaction_role_v10,0.3,16,imbalanced,single,29105,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,4.791855073480645e-05,1,0,0,3,0,0
interaction_role_v10,0.1,16,imbalanced,quarter,29101,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,1.548959704760798e-05,1,0,0,3,0,0
interaction_role_v10,0.1,16,imbalanced,quarter,29102,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,3.1178732114225606e-05,1,0,0,3,0,0
interaction_role_v10,0.1,16,imbalanced,quarter,29103,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,2.247437679415503e-05,1,0,0,3,0,0
interaction_role_v10,0.1,16,imbalanced,quarter,29104,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,1.372929454839576e-05,1,0,0,3,0,0
interaction_role_v10,0.1,16,imbalanced,quarter,29105,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,1.0559122861312609e-05,1,0,0,3,0,0
interaction_role_v10,0.3,16,imbalanced,quarter,29101,0.0,I(x2>0.90)*x1*x2;x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0054878620805116,1,0,0,2,0,1
interaction_role_v10,0.3,16,imbalanced,quarter,29102,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.000280608589129,1,0,0,3,0,0
interaction_role_v10,0.3,16,imbalanced,quarter,29103,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0002022693911221,1,0,0,3,0,0
interaction_role_v10,0.3,16,imbalanced,quarter,29104,0.0,I(x2>0.90)*x1*x2;cos(x3);x1*x2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,0.0089651577904461,1,0,0,1,1,2
interaction_role_v10,0.3,16,imbalanced,quarter,29105,1.0,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,I(x2>0.90)*x1*x2;sin(x1);x1*x2;x3^2,9.503210576563104e-05,1,0,0,3,0,0
null_role_v10,0.1,4,balanced,none,29101,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0003619866870147,0,0,0,5,0,0
null_role_v10,0.1,4,balanced,none,29102,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0001190227922345,0,0,0,5,0,0
null_role_v10,0.1,4,balanced,none,29103,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0003372461502334,0,0,0,5,0,0
null_role_v10,0.1,4,balanced,none,29104,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0002010260807721,0,0,0,5,0,0
null_role_v10,0.1,4,balanced,none,29105,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0001847935792922,0,0,0,5,0,0
null_role_v10,0.3,4,balanced,none,29101,0.0,cos(x2);x1;x1*x2;x3^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.046243853689676,0,0,0,4,0,1
null_role_v10,0.3,4,balanced,none,29102,0.0,cos(x3);x1;x1*x2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0378700698772633,0,0,0,3,1,2
null_role_v10,0.3,4,balanced,none,29103,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0030352153521629,0,0,0,5,0,0
null_role_v10,0.3,4,balanced,none,29104,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0018092347274124,0,0,0,5,0,0
null_role_v10,0.3,4,balanced,none,29105,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0016631422131245,0,0,0,5,0,0
null_role_v10,0.1,4,imbalanced,none,29101,0.0,cos(x2);cos(x3);x1;x1*x2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0135673469032037,0,0,0,4,1,1
null_role_v10,0.1,4,imbalanced,none,29102,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0002473921899569,0,0,0,5,0,0
null_role_v10,0.1,4,imbalanced,none,29103,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0001244117313314,0,0,0,5,0,0
null_role_v10,0.1,4,imbalanced,none,29104,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0001379204392739,0,0,0,5,0,0
null_role_v10,0.1,4,imbalanced,none,29105,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0001304085207125,0,0,0,5,0,0
null_role_v10,0.3,4,imbalanced,none,29101,0.0,cos(x3);x1;x1*x2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0395175587240932,0,0,0,3,1,2
null_role_v10,0.3,4,imbalanced,none,29102,0.0,cos(x2);x1;x1*x2;x3^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0450322870359988,0,0,0,4,0,1
null_role_v10,0.3,4,imbalanced,none,29103,0.0,x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0267107690513844,0,0,0,4,0,1
null_role_v10,0.3,4,imbalanced,none,29104,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0012412839530847,0,0,0,5,0,0
null_role_v10,0.3,4,imbalanced,none,29105,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0011736766870795,0,0,0,5,0,0
null_role_v10,0.1,8,balanced,none,29101,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,6.448789318536066e-05,0,0,0,5,0,0
null_role_v10,0.1,8,balanced,none,29102,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,4.65371829613102e-05,0,0,0,5,0,0
null_role_v10,0.1,8,balanced,none,29103,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,3.258953713817426e-05,0,0,0,5,0,0
null_role_v10,0.1,8,balanced,none,29104,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0002061408814966,0,0,0,5,0,0
null_role_v10,0.1,8,balanced,none,29105,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0001190597696475,0,0,0,5,0,0
null_role_v10,0.3,8,balanced,none,29101,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0005803910388882,0,0,0,5,0,0
null_role_v10,0.3,8,balanced,none,29102,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0004188346463453,0,0,0,5,0,0
null_role_v10,0.3,8,balanced,none,29103,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0002933058343673,0,0,0,5,0,0
null_role_v10,0.3,8,balanced,none,29104,0.0,cos(x2);cos(x3);x1;x1*x2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0170702893095337,0,0,0,4,1,1
null_role_v10,0.3,8,balanced,none,29105,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0010715379273452,0,0,0,5,0,0
null_role_v10,0.1,8,imbalanced,none,29101,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,2.066234492447809e-05,0,0,0,5,0,0
null_role_v10,0.1,8,imbalanced,none,29102,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,8.07438386511404e-05,0,0,0,5,0,0
null_role_v10,0.1,8,imbalanced,none,29103,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,2.980492315771877e-05,0,0,0,5,0,0
null_role_v10,0.1,8,imbalanced,none,29104,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,3.242164382322412e-05,0,0,0,5,0,0
null_role_v10,0.1,8,imbalanced,none,29105,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,3.086763188767002e-05,0,0,0,5,0,0
null_role_v10,0.3,8,imbalanced,none,29101,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0001859611041092,0,0,0,5,0,0
null_role_v10,0.3,8,imbalanced,none,29102,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0007266945476785,0,0,0,5,0,0
null_role_v10,0.3,8,imbalanced,none,29103,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0002682443085601,0,0,0,5,0,0
null_role_v10,0.3,8,imbalanced,none,29104,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0002917947944646,0,0,0,5,0,0
null_role_v10,0.3,8,imbalanced,none,29105,0.0,cos(x2);cos(x3);x1;x1*x2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.014720993851895,0,0,0,4,1,1
null_role_v10,0.1,16,balanced,none,29101,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,8.902228157411849e-05,0,0,0,5,0,0
null_role_v10,0.1,16,balanced,none,29102,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,2.717910555911276e-05,0,0,0,5,0,0
null_role_v10,0.1,16,balanced,none,29103,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,1.852352438098166e-05,0,0,0,5,0,0
null_role_v10,0.1,16,balanced,none,29104,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,2.876300686065849e-05,0,0,0,5,0,0
null_role_v10,0.1,16,balanced,none,29105,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,4.101921305969051e-05,0,0,0,5,0,0
null_role_v10,0.3,16,balanced,none,29101,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0008012005343109,0,0,0,5,0,0
null_role_v10,0.3,16,balanced,none,29102,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0002446119501327,0,0,0,5,0,0
null_role_v10,0.3,16,balanced,none,29103,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0001667117194849,0,0,0,5,0,0
null_role_v10,0.3,16,balanced,none,29104,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0002588670618378,0,0,0,5,0,0
null_role_v10,0.3,16,balanced,none,29105,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0003691729175815,0,0,0,5,0,0
null_role_v10,0.1,16,imbalanced,none,29101,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,2.9329347118718345e-05,0,0,0,5,0,0
null_role_v10,0.1,16,imbalanced,none,29102,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,2.872169167415831e-05,0,0,0,5,0,0
null_role_v10,0.1,16,imbalanced,none,29103,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,2.3162580615867088e-05,0,0,0,5,0,0
null_role_v10,0.1,16,imbalanced,none,29104,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,4.937412414663186e-05,0,0,0,5,0,0
null_role_v10,0.1,16,imbalanced,none,29105,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,3.896738141849872e-05,0,0,0,5,0,0
null_role_v10,0.3,16,imbalanced,none,29101,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0002639641241453,0,0,0,5,0,0
null_role_v10,0.3,16,imbalanced,none,29102,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0002584952250577,0,0,0,5,0,0
null_role_v10,0.3,16,imbalanced,none,29103,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0002084632255406,0,0,0,5,0,0
null_role_v10,0.3,16,imbalanced,none,29104,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0004443671173653,0,0,0,5,0,0
null_role_v10,0.3,16,imbalanced,none,29105,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.000350706432634,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,4,balanced,none,29101,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0001243639406505,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,4,balanced,none,29102,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0001962699266997,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,4,balanced,none,29103,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0001269806867371,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,4,balanced,none,29104,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0001268193213083,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,4,balanced,none,29105,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0001764488533439,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,4,balanced,none,29101,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0011192754655211,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,4,balanced,none,29102,0.0,x1;x1*x2;x2^2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0045061320490391,0,0,0,4,1,1
anchor_contamination_null_v10,0.3,4,balanced,none,29103,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0011428261806872,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,4,balanced,none,29104,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0011413738916629,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,4,balanced,none,29105,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0015880396799006,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,4,imbalanced,none,29101,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0002572165497581,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,4,imbalanced,none,29102,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0001305812107205,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,4,imbalanced,none,29103,0.0,x1;x1*x2;x2^2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0021323127446723,0,0,0,4,1,1
anchor_contamination_null_v10,0.1,4,imbalanced,none,29104,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0001909644896006,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,4,imbalanced,none,29105,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0001526125056785,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,4,imbalanced,none,29101,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0023149489472799,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,4,imbalanced,none,29102,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0011752308974626,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,4,imbalanced,none,29103,0.0,x1;x1*x2;x2^2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0030134555015448,0,0,0,4,1,1
anchor_contamination_null_v10,0.3,4,imbalanced,none,29104,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0017186804053548,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,4,imbalanced,none,29105,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.001373512550093,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,8,balanced,none,29101,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,4.692546696486043e-05,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,8,balanced,none,29102,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,1.80007113359413e-05,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,8,balanced,none,29103,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,3.893260091193018e-05,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,8,balanced,none,29104,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,3.5183922414269585e-05,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,8,balanced,none,29105,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0001415261922721,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,8,balanced,none,29101,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0004223292025999,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,8,balanced,none,29102,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0001620064019328,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,8,balanced,none,29103,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0003503934084069,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,8,balanced,none,29104,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0003166553018045,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,8,balanced,none,29105,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0012737357300434,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,8,imbalanced,none,29101,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0001032271413827,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,8,imbalanced,none,29102,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,3.002014735520323e-05,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,8,imbalanced,none,29103,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,8.424279879614488e-05,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,8,imbalanced,none,29104,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,6.383962683076195e-05,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,8,imbalanced,none,29105,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,6.600156330048528e-05,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,8,imbalanced,none,29101,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0009290442723369,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,8,imbalanced,none,29102,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0002701813261024,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,8,imbalanced,none,29103,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0007581851889583,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,8,imbalanced,none,29104,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0005745566410399,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,8,imbalanced,none,29105,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0005940140695932,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,16,balanced,none,29101,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,5.50440637780778e-05,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,16,balanced,none,29102,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,2.7491989098213613e-05,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,16,balanced,none,29103,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,1.7007816777811447e-05,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,16,balanced,none,29104,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,3.1259716576964886e-05,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,16,balanced,none,29105,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,3.35486888868965e-05,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,16,balanced,none,29101,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0004953965739044,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,16,balanced,none,29102,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0002474279018629,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,16,balanced,none,29103,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0001530703510102,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,16,balanced,none,29104,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0002813374492019,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,16,balanced,none,29105,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0003019381999717,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,16,imbalanced,none,29101,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.000140478619195,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,16,imbalanced,none,29102,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,2.4339970725638647e-05,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,16,imbalanced,none,29103,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,3.690444527558674e-05,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,16,imbalanced,none,29104,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0001290574629615,0,0,0,5,0,0
anchor_contamination_null_v10,0.1,16,imbalanced,none,29105,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,1.828824457589765e-05,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,16,imbalanced,none,29101,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0012643075726897,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,16,imbalanced,none,29102,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0002190597365824,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,16,imbalanced,none,29103,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0003321400075607,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,16,imbalanced,none,29104,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0011615171665267,0,0,0,5,0,0
anchor_contamination_null_v10,0.3,16,imbalanced,none,29105,1.0,cos(x2);x1;x1*x2;x3^2;x4^2,cos(x2);x1;x1*x2;x3^2;x4^2,0.0001645942011851,0,0,0,5,0,0
weak_source_role_v10,0.1,8,balanced,quarter,29101,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,3.106172254766288e-05,1,0,0,3,0,0
weak_source_role_v10,0.1,8,balanced,quarter,29102,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,5.190982011029534e-05,1,0,0,3,0,0
weak_source_role_v10,0.1,8,balanced,quarter,29103,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,1.263986229628242e-05,1,0,0,3,0,0
weak_source_role_v10,0.1,8,balanced,quarter,29104,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,2.1082363217183773e-05,1,0,0,3,0,0
weak_source_role_v10,0.1,8,balanced,quarter,29105,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,0.0001414910508527,1,0,0,3,0,0
weak_source_role_v10,0.3,8,balanced,quarter,29101,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,0.0002795555031232,1,0,0,3,0,0
weak_source_role_v10,0.3,8,balanced,quarter,29102,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,0.0004671883812429,1,0,0,3,0,0
weak_source_role_v10,0.3,8,balanced,quarter,29103,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,0.0001137587606174,1,0,0,3,0,0
weak_source_role_v10,0.3,8,balanced,quarter,29104,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,0.0001897412691309,1,0,0,3,0,0
weak_source_role_v10,0.3,8,balanced,quarter,29105,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,0.0012734194576199,1,0,0,3,0,0
weak_source_role_v10,0.1,8,imbalanced,quarter,29101,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,5.271897678294336e-05,1,0,0,3,0,0
weak_source_role_v10,0.1,8,imbalanced,quarter,29102,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,1.969435184753114e-05,1,0,0,3,0,0
weak_source_role_v10,0.1,8,imbalanced,quarter,29103,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,6.736477105393802e-05,1,0,0,3,0,0
weak_source_role_v10,0.1,8,imbalanced,quarter,29104,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,7.317640569882846e-05,1,0,0,3,0,0
weak_source_role_v10,0.1,8,imbalanced,quarter,29105,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,0.0001268202580406,1,0,0,3,0,0
weak_source_role_v10,0.3,8,imbalanced,quarter,29101,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,0.0004744707910274,1,0,0,3,0,0
weak_source_role_v10,0.3,8,imbalanced,quarter,29102,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,0.0001772491668339,1,0,0,3,0,0
weak_source_role_v10,0.3,8,imbalanced,quarter,29103,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,0.0006062829398523,1,0,0,3,0,0
weak_source_role_v10,0.3,8,imbalanced,quarter,29104,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,0.0006585876516807,1,0,0,3,0,0
weak_source_role_v10,0.3,8,imbalanced,quarter,29105,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,0.0011413823219124,1,0,0,3,0,0
weak_source_role_v10,0.1,16,balanced,quarter,29101,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,3.915104872391942e-05,1,0,0,3,0,0
weak_source_role_v10,0.1,16,balanced,quarter,29102,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,1.900238096908165e-05,1,0,0,3,0,0
weak_source_role_v10,0.1,16,balanced,quarter,29103,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,3.148683909357836e-05,1,0,0,3,0,0
weak_source_role_v10,0.1,16,balanced,quarter,29104,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,4.486026095710246e-05,1,0,0,3,0,0
weak_source_role_v10,0.1,16,balanced,quarter,29105,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,3.0802968060713853e-05,1,0,0,3,0,0
weak_source_role_v10,0.3,16,balanced,quarter,29101,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,0.0003523594385624,1,0,0,3,0,0
weak_source_role_v10,0.3,16,balanced,quarter,29102,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,0.0001710214287444,1,0,0,3,0,0
weak_source_role_v10,0.3,16,balanced,quarter,29103,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,0.0002833815517764,1,0,0,3,0,0
weak_source_role_v10,0.3,16,balanced,quarter,29104,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,0.0004037423484434,1,0,0,3,0,0
weak_source_role_v10,0.3,16,balanced,quarter,29105,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,0.0002772267126724,1,0,0,3,0,0
weak_source_role_v10,0.1,16,imbalanced,quarter,29101,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,0.0001561023671857,1,0,0,3,0,0
weak_source_role_v10,0.1,16,imbalanced,quarter,29102,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,2.2609371641905198e-05,1,0,0,3,0,0
weak_source_role_v10,0.1,16,imbalanced,quarter,29103,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,3.149892198229656e-05,1,0,0,3,0,0
weak_source_role_v10,0.1,16,imbalanced,quarter,29104,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,7.744544065847511e-05,1,0,0,3,0,0
weak_source_role_v10,0.1,16,imbalanced,quarter,29105,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,2.2516698869622647e-05,1,0,0,3,0,0
weak_source_role_v10,0.3,16,imbalanced,quarter,29101,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,0.001404921304669,1,0,0,3,0,0
weak_source_role_v10,0.3,16,imbalanced,quarter,29102,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,0.0002034843448605,1,0,0,3,0,0
weak_source_role_v10,0.3,16,imbalanced,quarter,29103,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,0.0002834902976876,1,0,0,3,0,0
weak_source_role_v10,0.3,16,imbalanced,quarter,29104,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,0.0006970089660381,1,0,0,3,0,0
weak_source_role_v10,0.3,16,imbalanced,quarter,29105,1.0,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,I(x4<-0.90)*x4^2;sin(x2);x1;x4^2,0.0002026502897903,1,0,0,3,0,0
dual_role_v10,0.1,8,balanced,quarter,29101,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,0.0001671407891793,2,0,0,3,0,0
dual_role_v10,0.1,8,balanced,quarter,29102,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,6.544959878852318e-05,2,0,0,3,0,0
dual_role_v10,0.1,8,balanced,quarter,29103,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,8.162198598450175e-05,2,0,0,3,0,0
dual_role_v10,0.1,8,balanced,quarter,29104,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,0.0002747113034102,2,0,0,3,0,0
dual_role_v10,0.1,8,balanced,quarter,29105,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,7.577373629766236e-05,2,0,0,3,0,0
dual_role_v10,0.3,8,balanced,quarter,29101,0.0,I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,0.014105581363175,1,0,1,3,0,0
dual_role_v10,0.3,8,balanced,quarter,29102,0.0,I(x2>0.90)*cos(x2);cos(x1);x1;x3;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,0.0232934480317375,0,1,2,2,2,1
dual_role_v10,0.3,8,balanced,quarter,29103,0.0,cos(x2);x1;x3;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,0.0219866865802768,0,0,2,3,1,0
dual_role_v10,0.3,8,balanced,quarter,29104,0.0,I(x3<-0.90)*x3^2;x1;x2^2;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,0.0173865970566991,1,0,1,2,1,1
dual_role_v10,0.3,8,balanced,quarter,29105,0.0,I(x1<-0.90)*x1;cos(x2);x1;x3;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,0.0108026584532879,1,0,1,3,1,0
dual_role_v10,0.1,8,imbalanced,quarter,29101,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,3.718115232140784e-05,2,0,0,3,0,0
dual_role_v10,0.1,8,imbalanced,quarter,29102,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,6.684945905725805e-05,2,0,0,3,0,0
dual_role_v10,0.1,8,imbalanced,quarter,29103,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,0.000116941202771,2,0,0,3,0,0
dual_role_v10,0.1,8,imbalanced,quarter,29104,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,0.0001173372195455,2,0,0,3,0,0
dual_role_v10,0.1,8,imbalanced,quarter,29105,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,0.0001006438907282,2,0,0,3,0,0
dual_role_v10,0.3,8,imbalanced,quarter,29101,0.0,cos(x2);cos(x3);x1;x3,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,0.0444259246094912,0,0,2,2,2,1
dual_role_v10,0.3,8,imbalanced,quarter,29102,0.0,I(x1<-0.90)*x1;cos(x2);x1;x3;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,0.0100891027057355,1,0,1,3,1,0
dual_role_v10,0.3,8,imbalanced,quarter,29103,0.0,I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,0.0133298075820935,1,0,1,3,0,0
dual_role_v10,0.3,8,imbalanced,quarter,29104,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,0.0010560349761883,2,0,0,3,0,0
dual_role_v10,0.3,8,imbalanced,quarter,29105,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,0.0009057950169186,2,0,0,3,0,0
dual_role_v10,0.1,16,balanced,quarter,29101,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,6.77330054789459e-05,2,0,0,3,0,0
dual_role_v10,0.1,16,balanced,quarter,29102,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,3.165421670101276e-06,2,0,0,3,0,0
dual_role_v10,0.1,16,balanced,quarter,29103,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,6.850913890076561e-05,2,0,0,3,0,0
dual_role_v10,0.1,16,balanced,quarter,29104,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,5.890042979935915e-05,2,0,0,3,0,0
dual_role_v10,0.1,16,balanced,quarter,29105,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,1.8286127970186383e-05,2,0,0,3,0,0
dual_role_v10,0.3,16,balanced,quarter,29101,0.0,I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,0.0138965457885766,1,0,1,3,0,0
dual_role_v10,0.3,16,balanced,quarter,29102,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,2.8488795065037684e-05,2,0,0,3,0,0
dual_role_v10,0.3,16,balanced,quarter,29103,0.0,I(x1<-0.90)*x1;cos(x2);x1;x3;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,0.0114180873935211,1,0,1,3,1,0
dual_role_v10,0.3,16,balanced,quarter,29104,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,0.0005301038682711,2,0,0,3,0,0
dual_role_v10,0.3,16,balanced,quarter,29105,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,0.0001645751517749,2,0,0,3,0,0
dual_role_v10,0.1,16,imbalanced,quarter,29101,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,2.761810316065355e-05,2,0,0,3,0,0
dual_role_v10,0.1,16,imbalanced,quarter,29102,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,3.59453175831627e-05,2,0,0,3,0,0
dual_role_v10,0.1,16,imbalanced,quarter,29103,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,3.801457757518163e-05,2,0,0,3,0,0
dual_role_v10,0.1,16,imbalanced,quarter,29104,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,7.5988755178377e-05,2,0,0,3,0,0
dual_role_v10,0.1,16,imbalanced,quarter,29105,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,4.012648282239782e-05,2,0,0,3,0,0
dual_role_v10,0.3,16,imbalanced,quarter,29101,0.0,I(x1<-0.90)*x1;cos(x2);x1;x3;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,0.0108179644177806,1,0,1,3,1,0
dual_role_v10,0.3,16,imbalanced,quarter,29102,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,0.0003235078582447,2,0,0,3,0,0
dual_role_v10,0.3,16,imbalanced,quarter,29103,0.0,I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,0.0133127314163001,1,0,1,3,0,0
dual_role_v10,0.3,16,imbalanced,quarter,29104,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,0.0006838987966644,2,0,0,3,0,0
dual_role_v10,0.3,16,imbalanced,quarter,29105,1.0,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,I(x1<-0.90)*x1;I(x3<-0.90)*x3^2;cos(x2);x1;x3^2,0.0003611383453225,2,0,0,3,0,0
'''


# Run the complete workflow from this single cell.
if __name__ == '__main__':
    if os.environ.get('FEDFALSIFY_WORKER') == '1':
        main()
    else:
        launch_colab()
