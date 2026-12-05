# FedFalsify E05 | Frozen J4 replication and revision-gate ablation
# One Colab code cell. Run on CPU. All evidence is saved to Google Drive.
# Use one active runtime per RUN_ROOT; concurrent writers are not supported.
# Development pilot, not a validated or confirmatory methodology.

# =====================================================================
# 01. USER SETTINGS
# =====================================================================

RUN_ROOT = '/content/drive/MyDrive/FedFalsify/E05_replication_v1'
PREVIOUS_ROOT = '/content/drive/MyDrive/FedFalsify/E04_joint_discovery_v1'
MAX_CONDITIONS_THIS_RUN = None  # None = all; e.g. 2 = two new E05 conditions
UPDATE_EVERY = 5               # Dashboard refresh interval (conditions)
PREFLIGHT_ONLY = False           # First E00; change ONLY this to False after PASS.
# A failed completed checkpoint is never silently discarded.
# Set True ONLY after inspecting its error and retaining its provenance.
QUARANTINE_CORRUPT_CHECKPOINTS = False

# Do not change the scientific settings below during an existing run.
SOURCE_REPO = 'AzizulHakim00/fedfalsify'
SOURCE_PIN = 'e58ff85a93a7498a6220a3032d153c02290de352'
V11_BLOB_SHA = '2704a9447ad19964a9eb1847c4ad081732494b6f'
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
    ('quadratic_role_v10', 4, 'balanced', 'single', 0.10, 47991),
    ('dual_role_v10', 8, 'imbalanced', 'quarter', 0.30, 47992),
    ('anchor_contamination_null_v10', 8, 'balanced', 'none', 0.30, 47993),
)
DIAGNOSTIC_SEEDS = tuple(range(47001, 47025))
N_CONDITIONS = 384
NOMINAL_SAMPLES = 200  # 80/20 outer split preserves >=71 rows/client for v11.
MAX_CORE_TERMS = 6
MAX_GATED_TERMS = 2
RANK_TOL = 1e-9
REVISION_MIN_GAIN = .01
REVISION_MAX_CLIENT_LOSS = .05
REQUIRED_PYTHON = '3.13.16'
ARMS = (
    'A_v11_known_noise',
    'A2_v11_estimated_noise',
    'J1_full_joint',
    'J2_estimated_nuisance',
    'J3_bank_joint',
    'J4_outer_revision',
    'O_oracle_core',
)
# Four paired counterfactual gates, evaluated on the exact same A2/J3 evidence.
ABLATION_RULES = {
    'G_gain_only': ('gain',),
    'G_no_gain': ('client', 'complexity'),
    'G_no_client': ('gain', 'complexity'),
    'G_no_complexity': ('gain', 'client'),
}
ALL_ARMS = ARMS + tuple(ABLATION_RULES)
DECLARING_ARMS = ALL_ARMS

KEY_COLUMNS = (
    'family', 'noise_ratio', 'num_clients',
    'balance_profile', 'role_profile', 'seed',
)
COUNTERS = (
    'shared_tp', 'shared_fp', 'shared_fn',
    'deviation_tp', 'deviation_fp', 'deviation_fn',
)


# Frozen E04 archive provenance, generated from the uploaded verified ZIP.
PRIOR_HASHES = {'tables/paired_contrasts.csv': 'c4128e7113d15d8417e450edabf26ccf765050c5884bb8cda19fc18d2a67c6c4',
 'tables/method_summary.csv': 'b0f2054fb609540328b826e147b893884af9c1044a9f2727986739706d2809e2',
 'tables/diagnostic_decision.csv': '8a9708cf73d008a58ff914c0b9a3cab69e748cf8637b2c0aa54c606820b0d8b7',
 'tables/all_condition_results.csv': '9d941a20cea1ed399b4d9518fbc09af8af6f71eaf30c96531f5c35a9217958f9',
 'tables/revision_decisions.csv': '688f0aef4579d22fa6e7e6758abad2bfa348b1901b260c300490efdd5e4aacea',
 'protocols/protocol.json': '48f5e9558842e20888c7a854c9218e364dbaf3ec49c2dbb2c3cc3a4bc99e43fd',
 'protocols/environment.json': '29be58628311e0a8b5008a785da50008bb2563361ff138e42d324abb9005c62f',
 'protocols/conditions.json': '8c7d4a465bbf50b04ce0286dc5701e60dd516e9577a5104594b5eadd0ef33ffe',
 'prior_evidence/protocols/conditions.json': '19543f61ab2f4109118e87834b2a58ebe41a3d943704a67d65806043b6b441ea',
 'prior_evidence/prior_evidence/protocols/conditions.json': '5739f16eb8f74134db4ff91019cca3e05d5043587866ff95db2d525ba71e7601',
 'logs/recovery_replay_latest.json': 'f1790be1b09e575d28c8c6edbf053915b4d141c160d29d6f65a9fb17dbe7b100',
 'engineering_preflight/PASS.json': 'b576928531249c0c1f8ea98b2c928db115cf4a99a9b354f5c780dec11fc7aaa3',
 'source/executed_cell_73004845edf0.py': '73004845edf06549d10feaf34cddd9b4bade3ef5e055a1e80817ee48797c1202',
 'source/diagnostic_core_intervention.py': '465d8a6bc2dc092ef7329741e59ebde5eec654a4c05bfcad7ee5d27de314232f'}
FROZEN_E04_ENGINE_HASH = '35e8180434d13a9861861f033c6e5db634fcb99936aa78146119bc266202cdd7'
FROZEN_E04_FUNCTIONS = {'build_intervention': '6a67f7301d3e58ae8bede6376abc66837e0d3e1f977d9f08cab19b8ca5105671',
 'outer_partition': 'fc5aaffb7ff7dc564b05a106bf4027ee2b68a870dad7d02eaea12bc0976c2a79',
 'training_statistics': '16c74109ca33e26976031d881f3492ff71046456046f24dc8a01a8a484211fa0',
 'symmetric_inverse': '490b6ad384bbee2620ef72ae0eb1167eae2f9eeb208c8b0e3b0b6ae989a31011',
 'score_factory': 'cd89df66cea2a9985be84fb0a2f551b753b006daa2ff4ed43da3d99f68715a6b',
 'estimate_noise': '07b93df6324fd2f6d4bee3ad6101dcd0497a809446e4fa6da6b7fed9f7d3bdae',
 'select_joint': '4aee35644971f880196240537937089b0300f3899a157d7519cd842aa32c32b7',
 'estimate_nuisance': '094d7c8e0f6aca5dd417b2cdda5deec252db14c1292e7ab5cf2afb4bd28e22f6',
 'packet_loss': '4a1b216d5c8029f44cb4f0f99157cc303153b7750c47e27d883e8b29ed47013a',
 'fit_joint_candidate': '98d3a04e445462c2904a5a5f4cd389f8a1771cc562fe09bcadf18ac05cb828f9',
 'compare_revision': '6209fa71cdbc35485c409b58a8caccf6c017436af34f72e9ed86922992b21135',
 'numerical_self_test': '6ae7a665965168223054e7262527d02a8fe275436f550e274cad5231852f90f1',
 'active_terms': '7a51499e238b8f6c99af4421598b51cab63433413ebe9aab005f4f0464f44bcc',
 'is_exception': 'cc1ca572f911cebad6ae66d834f370b06b78c5233d3b9bc77f44cc6f2b4d3d1a',
 'count_terms': 'dc13fce6c9f3590ec92c024e9dadae69ef2640a31a5b2d84d8dcbde11b532245',
 'benchmark_scope': 'f33061481f601adc2a3f9d0da542226aa76e818799a9d2c7a61722c4efe46bc8',
 'scope_metrics': '69534ba0a490ff6cffb0f6e5d7ac7058a4f691f3c8b4b23d2075aa61528ced3b',
 'evaluate_model': 'b219261130087e4633babba50714d9ebea0ffd543f625db0c53423fe1b7aede5',
 'run_condition': 'b37a33866364ce9ad30e2bce919fb503b8efe0e0d60e3cec8ee5689c9da35038'}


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
    require(stage in ('E00', 'E05'), f'Unknown stage: {stage}')
    return set(ALL_ARMS)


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

            require(row['uses_known_noise'] == int(row['method'] == ARMS[0])
                    and row['uses_structural_oracle'] == int(row['method'] == ARMS[6]),
                    'Oracle provenance flag mismatch.')
            require(row['train_rows'] > 0 and row['outer_rows'] > 0
                    and math.isfinite(row['noise_estimate_variance'])
                    and row['noise_estimate_variance'] > 0, 'Invalid training/noise metadata.')
            require(row['discovery_shared_exact'] in (0, 1),
                    'Missing discovery support metric.')
            if row['method'] in ARMS[2:6] + tuple(ABLATION_RULES):
                require(isinstance(row['search_diagnostics'], dict),
                        'Missing matched search diagnostics.')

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
    previous = Path(PREVIOUS_ROOT) / 'source' / archive_path.name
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
                    url, headers={'User-Agent': 'FedFalsify-E05'},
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
# 06. FROZEN E04 CONDITION MATRIX AND PRIOR EVIDENCE
# =====================================================================

def prior_evidence(root):
    """Verify the completed E04 audit and upstream E01/E02 seed lists."""
    prior = Path(PREVIOUS_ROOT)
    require(prior.is_dir(), 'Completed E04 directory not found. Mount the same Drive.')
    require(prior.resolve() != root.resolve() and prior.resolve() not in root.resolve().parents
            and root.resolve() not in prior.resolve().parents, 'Keep E05 separate from E04.')
    seeds = set()
    for relative, expected in PRIOR_HASHES.items():
        path = prior / relative
        require(path.is_file(), f'Missing frozen E04 evidence: {relative}')
        data = path.read_bytes()
        require(sha256(data) == expected, f'Frozen E04 evidence changed: {relative}')
        destination = root / 'prior_evidence' / relative
        if not destination.is_file():
            atomic_write(destination, data)
        else:
            require(sha256(destination.read_bytes()) == expected, 'Copied evidence mismatch.')
        if relative.endswith('conditions.json'):
            seeds.update(int(c['seed']) for c in json.loads(data))
    status = json.loads((prior / 'logs/status.json').read_text())
    require(status['E04_completed'] == 192 and status['result_rows'] == 1344
            and status['state'] == 'COMPLETE', 'E04 completion gate failed.')
    require(json.loads((prior / 'logs/recovery_replay_latest.json').read_text())['status'] == 'PASS',
            'E04 recovery replay not passed.')
    snapshot = root / 'prior_evidence/logs/status.json'
    if not snapshot.exists():
        save_json(snapshot, status)
    prior_protocol = json.loads((prior / 'protocols/protocol.json').read_text())
    require(prior_protocol['scientific_engine_sha256'] == FROZEN_E04_ENGINE_HASH, 'E04 frozen engine hash mismatch.')
    seeds.update(int(c['seed']) for c in prior_protocol['preflight'])
    # Include earlier engineering and historical development ranges.
    seeds.update((41991,41992,41993,43991,43992,43993,29001))
    for start, end in [(28101,28105),(29101,29105),(29301,29310),(29401,29410)]:
        seeds.update(range(start,end+1))
    return seeds


def build_plan(previous_seeds):
    fresh = []
    for index, seed in enumerate(DIAGNOSTIC_SEEDS):
        strata = {}
        for condition in scientific_conditions((seed,)):
            strata.setdefault((condition[0], condition[4]), []).append(condition)
        require(len(strata) == 16, 'Expected 8 families x 2 noise levels.')
        for offset, key in enumerate(sorted(strata)):
            choices = sorted(strata[key])
            fresh.append(choices[(index + offset) % len(choices)])
    require(len(fresh) == len(set(fresh)) == N_CONDITIONS, 'E05 condition matrix mismatch.')
    seeds = set(DIAGNOSTIC_SEEDS) | {c[-1] for c in PREFLIGHT_CONDITIONS}
    require(len(seeds) == len(DIAGNOSTIC_SEEDS) + len(PREFLIGHT_CONDITIONS),
            'Engineering seed overlap.')
    require(not seeds & previous_seeds and not any(11001 <= s <= 11999 for s in seeds),
            'Prior or reserved confirmation seeds encountered.')
    return fresh


# =====================================================================
# 06. PRACTICAL JOINT DISCOVERY — NO TRUTH IN J1–J4 OR A2
# =====================================================================


def outer_partition(clients, seed):
    """Reserve 20% before any discovery; v11 needs >=71 training rows."""
    train, holdout = [], []
    for client in clients:
        ident = str(client.client_id)
        digest = hashlib.sha256(f'E04:outer:{seed}:{ident}'.encode()).digest()
        rng = np.random.default_rng(int.from_bytes(digest[:8], 'big'))
        order = rng.permutation(len(client.y))
        n_hold = max(10, int(round(.20 * len(order))))
        a, b = order[n_hold:], order[:n_hold]
        require(len(a) >= 71 and len(set(a) & set(b)) == 0,
                'Insufficient disjoint training rows for frozen v11.')
        train.append(type(client)(ident, client.x[a], client.y[a]))
        holdout.append(type(client)(ident, client.x[b], client.y[b]))
    return tuple(train), tuple(holdout)


def training_statistics(clients, seed):
    """All J arms share one inner discovery/validation packet schema."""
    terms = ('1',) + tuple(sorted(t for t in catalog.names() if t != '1'))
    parts = partition_clients(clients, seed=seed, validation_fraction=.30)
    fit = tuple(packet(p.discovery, catalog, terms) for p in parts)
    val = tuple(packet(p.validation, catalog, terms) for p in parts)
    gram = sum((p.gram for p in fit), np.zeros((len(terms), len(terms))))
    target = sum((p.target for p in fit), np.zeros(len(terms)))
    energy = sum(float(p.target_energy) for p in fit)
    n = sum(int(p.support) for p in fit)
    require(n > len(terms) and np.isfinite(gram).all() and np.isfinite(target).all(),
            'Invalid discovery statistics.')
    return terms, gram, target, energy, n, fit, val


def symmetric_inverse(matrix):
    if not matrix.size:
        return matrix.copy(), 0, None
    eigen, vectors = np.linalg.eigh((matrix + matrix.T) / 2)
    cutoff = RANK_TOL * max(float(eigen[-1]), 1.)
    require(float(eigen[0]) >= -10 * cutoff, 'Non-PSD Gram block.')
    good = eigen > cutoff
    rank = int(good.sum())
    inverse = (vectors[:, good] / eigen[good]) @ vectors[:, good].T
    condition = float(eigen[-1] / eigen[0]) if rank == len(eigen) else None
    return inverse, rank, condition


def score_factory(stats):
    """Rank-aware BIC for a fixed dictionary, normalized for stable arithmetic."""
    terms, gram, target, energy, n, _, _ = stats
    scale = np.sqrt(np.maximum(np.diag(gram), 0.))
    scale[scale <= 1e-12] = 1.
    g = gram / scale[:, None] / scale[None, :]
    h = target / scale
    cache = {}
    def score(support):
        key = tuple(sorted(set(support) - {'1'}))
        if key not in cache:
            idx = [terms.index(t) for t in ('1', *key)]
            inv, rank, cond = symmetric_inverse(g[np.ix_(idx, idx)])
            coef = inv @ h[idx]
            sse = float(energy - h[idx] @ coef)
            require(sse >= -1e-7 * max(energy, 1.), 'Negative discovery SSE.')
            sse = max(sse, 0.)
            bic = n * math.log(max(sse / n, 1e-15)) + rank * math.log(n)
            cache[key] = (float(bic) if rank == len(idx) else math.inf,
                          sse, rank, cond, coef / scale[idx])
        return cache[key]
    return score, cache


def estimate_noise(stats):
    """Full-grammar residual variance, df corrected; no generator noise input."""
    terms, gram, target, energy, n, _, _ = stats
    score, _ = score_factory(stats)
    _, sse, rank, _, _ = score(terms)
    require(n > rank, 'Noise estimate lacks residual degrees of freedom.')
    return max(float(sse / (n - rank)), 1e-12), rank


def select_joint(stats, ordinary, gated, fixed=(), initial=()):
    """Deterministic add/drop/swap search with fixed nuisance terms if supplied.

    With fixed gated support, minimizing joint BIC over ordinary supports is
    equivalent to FWL profiling, since nuisance parameters are jointly fitted.
    This is a local search, not a guarantee of global optimality.
    """
    ordinary, gated, fixed = set(ordinary), set(gated), set(fixed)
    universe = ordinary | gated
    require(not ordinary & gated and fixed <= gated, 'Invalid search dictionary.')
    score, cache = score_factory(stats)
    def admissible(s):
        return (fixed <= s <= universe and len(s & ordinary) <= MAX_CORE_TERMS
                and len(s & gated) <= MAX_GATED_TERMS)
    support = frozenset(set(initial) | fixed)
    require(admissible(support) and math.isfinite(score(support)[0]), 'Invalid initial support.')
    for iteration in range(1, 101):
        remaining = universe - support
        removable = support - fixed
        neighbors = {support | {x} for x in remaining}
        neighbors |= {support - {x} for x in removable}
        neighbors |= {(support - {x}) | {y} for x in removable for y in remaining}
        neighbors = [s for s in neighbors if admissible(s)]
        if not neighbors:
            break
        best = min(neighbors, key=lambda s: (score(s)[0], tuple(sorted(s))))
        if score(best)[0] >= score(support)[0] - 1e-8:
            break
        support = best
    else:
        raise RuntimeError('Joint search did not converge.')
    bic, sse, rank, cond, _ = score(support)
    return set(support), {'selected_terms': sorted(support), 'fixed_gates': sorted(fixed),
                          'ordinary_bank_size': len(ordinary), 'ordinary_bank_terms': sorted(ordinary),
                          'subsets_scored': len(cache),
                          'iterations': iteration, 'BIC': bic, 'SSE': sse,
                          'rank': rank, 'gram_condition': cond}


def estimate_nuisance(stats, core, gated):
    """Enumerate <=2 gates conditional on the data-selected A2 core."""
    from itertools import combinations
    score, cache = score_factory(stats)
    choices = [set(c) for k in range(MAX_GATED_TERMS + 1)
               for c in combinations(sorted(gated), k)]
    best = min(choices, key=lambda s: (score(set(core) | s)[0], tuple(sorted(s))))
    if not math.isfinite(score(set(core) | best)[0]):
        # Rank-deficient A2 core cannot support a conditional nuisance estimate.
        # Record unresolved nuisance selection and use empty fixed support.
        return set(), len(cache), False
    return best, len(cache), True


def packet_loss(p, terms, support, coefficients):
    idx = [terms.index(t) for t in support]
    beta = np.asarray(coefficients, dtype=float)
    sse = float(p.target_energy - 2 * beta @ p.target[idx]
                + beta @ p.gram[np.ix_(idx, idx)] @ beta)
    require(sse >= -1e-7 * max(float(p.target_energy), 1.), 'Invalid packet loss.')
    return max(sse, 0.)


def fit_joint_candidate(stats, support, label):
    """Estimate scope on inner validation with frozen discovery coefficients; refit all training rows afterwards.

    Scope declarations use positive conditional held-out gain and gate support.
    Failure to localize is recorded as unresolved, not silently treated as true.
    No formal statistical certificate is claimed by this pilot.
    """
    terms, _, _, _, _, fit, val = stats
    score, _ = score_factory(stats)
    _, _, rank, _, coeff = score(support)
    selected = ('1', *sorted(support))
    require(rank == len(selected), 'Selected joint support is rank deficient.')
    candidate = v11.CandidateEquation(selected, tuple(map(float, coeff)), label)
    diagnostics = []
    for term in sorted(set(support) & deviation_terms):
        j = terms.index(term)
        reduced = coeff.copy()
        reduced[selected.index(term)] = 0.
        role, gains = [], []
        for p, q in zip(fit, val):
            require(str(p.client_id) == str(q.client_id), 'Packet client mismatch.')
            gain = packet_loss(q, terms, selected, reduced) - packet_loss(q, terms, selected, coeff)
            eligible = p.observed_support[j] >= 4 and q.observed_support[j] >= 2
            if eligible and gain > 0:
                role.append(str(q.client_id))
            gains.append({'client_id': str(q.client_id), 'eligible': bool(eligible),
                          'validation_gain': float(gain)})
        # Match the prior definition of localized: no more than half of clients.
        if len(role) > max(1, len(fit) // 2):
            role = []
        diagnostics.append({'term': term, 'role_client_ids': sorted(role),
                            'unresolved': not role, 'client_effects': gains})
    # Refit on all training observations, never outer holdout or global test.
    all_packets = fit + val
    gram = sum((p.gram for p in all_packets), np.zeros_like(stats[1]))
    target = sum((p.target for p in all_packets), np.zeros_like(stats[2]))
    energy = sum(float(p.target_energy) for p in all_packets)
    n = sum(int(p.support) for p in all_packets)
    full_score, _ = score_factory((terms, gram, target, energy, n, fit, val))
    _, _, rank, _, full_coef = full_score(support)
    require(rank == len(selected), 'Full training refit rank mismatch.')
    candidate = v11.CandidateEquation(selected, tuple(map(float, full_coef)), label)
    return candidate, diagnostics, tuple(sorted(active_terms(candidate) & deviation_terms))


def compare_revision(reference, revision, holdout):
    """One frozen pair only, on untouched outer validation; no test labels used.

    This conservative prediction-risk gate is a heuristic, not proof of
    structural correctness or a calibrated error-rate certificate.
    """
    terms = tuple(dict.fromkeys((*reference.active_terms, *revision.active_terms)))
    messages = tuple(packet(c, catalog, terms) for c in holdout)
    a = np.array([packet_loss(p, terms, reference.active_terms, reference.coefficients)
                  for p in messages])
    b = np.array([packet_loss(p, terms, revision.active_terms, revision.coefficients)
                  for p in messages])
    relative = float((a.sum() - b.sum()) / max(float(a.sum()), 1e-12))
    client_loss = (b - a) / np.maximum(a, 1e-12)
    complexity_ok = len(active_terms(revision)) <= len(active_terms(reference)) + 1
    accepted = bool(relative >= REVISION_MIN_GAIN and
                    np.max(client_loss) <= REVISION_MAX_CLIENT_LOSS and complexity_ok)
    return accepted, {'accepted_revision': accepted, 'outer_relative_gain': relative,
                      'outer_worst_client_loss': float(np.max(client_loss)),
                      'complexity_ok': bool(complexity_ok),
                      'reference_outer_SSE': float(a.sum()), 'revision_outer_SSE': float(b.sum()),
                      'outer_clients': len(messages)}, sum(p.communication_bytes for p in messages)


def numerical_self_test():
    """Verify BIC/SSE, fixed-nuisance behavior, rank and df correction."""
    rng = np.random.default_rng(511)
    x = rng.normal(size=(250, 2))
    terms = ('1', 'x1', 'x3^2', 'I(x3<-0.90)*x3^2')
    X = np.column_stack([np.ones(len(x)), x[:, 0], x[:, 1] ** 2,
                         (x[:, 1] < -.9) * x[:, 1] ** 2])
    y = X @ np.array([.2, .8, .6, 2.]) + rng.normal(0, .1, len(X))
    stats = (terms, X.T @ X, X.T @ y, float(y @ y), len(y), (), ())
    score, _ = score_factory(stats)
    from itertools import combinations
    for k in range(4):
        for support in combinations(terms[1:], k):
            idx = [terms.index(t) for t in ('1', *sorted(support))]
            design = X[:, idx]
            residual = y - design @ np.linalg.lstsq(design, y, rcond=None)[0]
            require(np.isclose(score(support)[1], residual @ residual, rtol=1e-8, atol=1e-8),
                    'Joint score differs from direct OLS.')
    chosen, _ = select_joint(stats, terms[1:3], terms[3:], fixed=terms[3:])
    require(set(terms[1:]) == chosen, 'Known synthetic joint support not found.')
    variance, rank = estimate_noise(stats)
    require(rank == 4 and .005 < variance < .02, 'Noise estimation test failed.')
    _, rank, _ = symmetric_inverse(np.ones((2, 2)))
    require(rank == 1, 'Rank detection failed.')
    return {'joint_score_vs_OLS': 'PASS', 'fixed_nuisance': 'PASS',
            'noise_df_correction': 'PASS', 'rank_test': 'PASS'}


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
        # Keep unavailable-scope handling explicit for future arms.
        return result
    active = active_terms(candidate) & deviation_terms
    require(active <= set(accepted), 'Active deviation without accepted role.')
    declared = set(accepted) & active
    by_term = {d['term']: d for d in diagnostics}
    predicted = set()
    for term in declared:
        require(term in by_term, f'Missing role diagnostics for accepted {term}')
        role = set(map(str, by_term[term]['role_client_ids']))
        require(role <= clients, f'Invalid predicted client role: {term}')
        if arm in (ARMS[0], ARMS[1], ARMS[6]):
            require(role, f'Frozen v11 accepted term has no role: {term}')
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


def evaluate_model(stage, condition, generated, candidate, arm,
                   elapsed, communication, diagnostics, x_test, y_test,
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
    return row, prediction


def run_condition(stage, condition, intervention):
    family, clients, balance, role, noise, seed = condition
    generated = generate_benchmark(
        family, nominal_samples_per_client=NOMINAL_SAMPLES, noise_ratio=noise,
        seed=seed, num_clients=clients, balance_profile=balance, role_profile=role)
    train, outer = outer_partition(generated.clients, seed)
    x_test, y_test = generate_test(generated, seed=seed + 100000)
    # Truth is confined to evaluation and explicitly labelled A/O controls.
    rows, models = [], {}
    predictions = {'x_test': np.asarray(x_test), 'y_true': np.asarray(y_test)}
    start = time.perf_counter()
    stats = training_statistics(train, seed)
    noise_var, noise_rank = estimate_noise(stats)
    stat_time = time.perf_counter() - start
    stat_bytes = sum(p.communication_bytes for group in stats[-2:] for p in group)
    estimated_settings = {'seed': seed, 'target_mse': max(noise_var * 2.5, 1e-8),
                          'min_repair_score': .05}
    ordinary = {t for t in stats[0] if t != '1' and not is_exception(t)}
    gated = set(deviation_terms)
    truth = {t for t in generated.target_terms if t != '1' and not is_exception(t)}
    bundles = {}

    def add(label, candidate, elapsed, communication, diagnostics, core, accepted,
            search=None, known_noise=False):
        core = set(core) - {'1'}
        row, prediction = evaluate_model(stage, condition, generated, candidate, label,
                                        elapsed, communication, diagnostics, x_test, y_test, accepted)
        row.update({'discovery_shared_exact': int(core == truth),
                    'discovery_shared_terms': ';'.join(sorted(core)),
                    **count_terms(core, truth, 'discovery_shared'),
                    'search_diagnostics': search,
                    'noise_estimate_variance': noise_var,
                    'noise_estimate_rank': noise_rank,
                    'true_noise_variance_evaluation_only': float(generated.noise_std ** 2),
                    'uses_known_noise': int(known_noise),
                    'uses_structural_oracle': int(label == ARMS[6]),
                    'train_rows': sum(len(c.y) for c in train),
                    'outer_rows': sum(len(c.y) for c in outer),
                    'ordinary_bank_truth_coverage_eval_only': (
                        len(set(search['ordinary_bank_terms']) & truth) / max(len(truth), 1)
                        if search and 'ordinary_bank_terms' in search else None),
                    'scope_unresolved_terms': sum(not d.get('role_client_ids')
                        for d in diagnostics if d['term'] in active_terms(candidate) & gated)})
        rows.append(row)
        models[label] = {'active_terms': tuple(candidate.active_terms),
                         'coefficients': tuple(map(float, candidate.coefficients)),
                         'expression': row['expression'], 'candidate_id': label,
                         'source_pin': SOURCE_PIN, 'oracle': bool(known_noise or label == ARMS[6]),
                         'role_diagnostics': diagnostics, 'accepted_deviations': tuple(accepted),
                         'discovery_shared_terms': tuple(sorted(core)), 'search_diagnostics': search}
        predictions[label] = prediction
        bundles[label] = (candidate, diagnostics, tuple(core), tuple(accepted), float(elapsed), int(communication))

    def from_v11(label, output, known_noise=False, extra_time=0., extra_bytes=0):
        add(label, output.candidate, output.runtime_seconds + extra_time,
            output.communication_bytes + extra_bytes, [asdict(d) for d in output.diagnostics],
            output.ordinary_anchor_structure, output.accepted_deviations, known_noise=known_noise)

    # A is historical-style known-noise reference on the NEW training budget.
    a = v11.scsv_elrc_v11_method(train, catalog, seed=seed,
        target_mse=max(generated.noise_std ** 2 * 2.5, 1e-8), min_repair_score=.05)
    from_v11(ARMS[0], a, known_noise=True)
    a2 = v11.scsv_elrc_v11_method(train, catalog, **estimated_settings)
    from_v11(ARMS[1], a2, extra_time=stat_time, extra_bytes=stat_bytes)
    a2core = set(a2.ordinary_anchor_structure) - {'1'}
    bank = (set(a2.bank_terms) | a2core) & ordinary
    # J1/J3 share objective, caps, starting support and search policy.
    for label in (ARMS[2], ARMS[3], ARMS[4]):
        started = time.perf_counter()
        if label == ARMS[2]:
            support, diag = select_joint(stats, ordinary, gated)
        elif label == ARMS[3]:
            nuisance, count, estimable = estimate_nuisance(stats, a2core, gated)
            support, diag = select_joint(stats, ordinary, gated, fixed=nuisance)
            diag['nuisance_subsets_scored'] = count
            diag['nuisance_core_estimable'] = estimable
        else:
            support, diag = select_joint(stats, bank, gated)
        candidate, diagnostics, accepted = fit_joint_candidate(stats, support, label)
        elapsed = stat_time + time.perf_counter() - started
        communication = stat_bytes
        if label in (ARMS[3], ARMS[4]):
            # Conceptual end-to-end cost, without double-counting shared stats.
            elapsed += a2.runtime_seconds
            communication += a2.communication_bytes
        add(label, candidate, elapsed, communication, diagnostics,
            support & ordinary, accepted, diag)
    # J4 uses exactly one preselected J3 candidate versus A2; outer data used once.
    started = time.perf_counter()
    reference, revision = bundles[ARMS[1]][0], bundles[ARMS[4]][0]
    use_revision, diag, outer_bytes = compare_revision(reference, revision, outer)
    chosen_label = ARMS[4] if use_revision else ARMS[1]
    candidate, diagnostics, core, accepted, _, _ = bundles[chosen_label]
    diag['selected_arm'] = chosen_label
    add(ARMS[5], candidate, bundles[ARMS[4]][4] + time.perf_counter() - started,
        bundles[ARMS[4]][5] + outer_bytes, diagnostics, core, accepted, diag)
    oracle = intervention(train, catalog, diagnostic_core_terms=tuple(sorted(truth)),
                          **estimated_settings)
    from_v11(ARMS[6], oracle, extra_time=stat_time, extra_bytes=stat_bytes)
    require(len(rows) == len(ARMS), 'Incomplete condition.')
    return rows, models, predictions




def verify_frozen_functions():
    actual = {name: sha256(textwrap.dedent(inspect.getsource(globals()[name])).encode())
              for name in FROZEN_E04_FUNCTIONS}
    require(actual == FROZEN_E04_FUNCTIONS, 'Frozen E04 algorithm source changed.')
    return actual


def gate_flags(diagnostic):
    return {'gain': diagnostic['outer_relative_gain'] >= REVISION_MIN_GAIN,
            'client': diagnostic['outer_worst_client_loss'] <= REVISION_MAX_CLIENT_LOSS,
            'complexity': bool(diagnostic['complexity_ok'])}


def derive_ablation_arms(rows, models, predictions):
    # Select using only frozen held-out diagnostics. Truth-containing rows are
    # copied after selection solely for evaluation; no fitting or threshold tuning.
    from copy import deepcopy
    by_arm = {r['method']: r for r in rows}
    gate = deepcopy(by_arm[ARMS[5]]['search_diagnostics'])
    flags = gate_flags(gate)
    require(bool(gate['accepted_revision']) == all(flags.values()), 'Frozen J4 gate mismatch.')
    require(gate['selected_arm'] == (ARMS[4] if all(flags.values()) else ARMS[1]),
            'Frozen J4 selected arm mismatch.')
    for arm, rules in ABLATION_RULES.items():
        accepted = all(flags[k] for k in rules)
        chosen = ARMS[4] if accepted else ARMS[1]
        diag = deepcopy(gate)
        diag.update({'accepted_revision': bool(accepted), 'selected_arm': chosen,
                     'required_rules': list(rules), 'gate_flags': flags,
                     'counterfactual_same_frozen_candidates': True})
        row = deepcopy(by_arm[chosen])
        row.update(method=arm, search_diagnostics=diag,
                   runtime_seconds=by_arm[ARMS[5]]['runtime_seconds'],
                   communication_bytes=by_arm[ARMS[5]]['communication_bytes'],
                   ordinary_bank_truth_coverage_eval_only=None)
        model = deepcopy(models[chosen])
        model.update(candidate_id=arm, search_diagnostics=diag)
        rows.append(row)
        models[arm] = model
        predictions[arm] = predictions[chosen].copy()
    require(len(rows) == len(ALL_ARMS), 'Incomplete E05 arms.')
    return rows, models, predictions


def run_condition_e05(stage, condition, intervention):
    return derive_ablation_arms(*run_condition(stage, condition, intervention))


def gate_self_test():
    # Boundary and component-removal tests, with no generated truth involved.
    for gain, client, complexity in [(True,True,True),(False,True,True),
            (True,False,True),(True,True,False),(False,False,False)]:
        d = {'outer_relative_gain': .01 if gain else .009,
             'outer_worst_client_loss': .05 if client else .051,
             'complexity_ok': complexity}
        flags = gate_flags(d)
        require(tuple(flags.values()) == (gain, client, complexity), 'Gate boundary check failed.')
        require(all(flags[k] for k in ABLATION_RULES['G_gain_only']) == gain, 'Gain-only test failed.')
    return 'PASS'


# =====================================================================
# 08. PAIRED DIAGNOSTIC STATISTICS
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
            'pre_refit_shared_support_exact_pct': 100 * group.discovery_shared_exact.mean(),
            'exact_pct': 100 * group.exact_recovery.mean(),
            'shared_exact_pct': 100 * group.shared_exact.mean(),
            'local_exact_pct': 100 * group.local_exact.mean(),
            'mean_NMSE': group.test_nmse.mean(),
            'mean_RMSE': group.test_rmse.mean(),
            'known_noise': int(group.uses_known_noise.max()),
            'structural_oracle': int(group.uses_structural_oracle.max()),
            'unresolved_scope_terms': int(group.scope_unresolved_terms.sum()),
            'mean_bank_truth_coverage_eval_only': group.ordinary_bank_truth_coverage_eval_only.mean(),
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


def paired_contrasts(frame, stage='E05'):
    if frame.empty:
        return pd.DataFrame()
    fresh = frame[frame.stage == stage]
    if fresh.empty:
        return pd.DataFrame()
    records = []
    comparisons = [(ARMS[1], ARMS[0]), (ARMS[2], ARMS[1]), (ARMS[3], ARMS[1]),
                   (ARMS[4], ARMS[2]), (ARMS[4], ARMS[1]), (ARMS[5], ARMS[4]),
                   (ARMS[5], ARMS[1]), (ARMS[6], ARMS[1])]
    comparisons += [(arm, ARMS[1]) for arm in ABLATION_RULES]
    comparisons += [(arm, ARMS[5]) for arm in ABLATION_RULES]
    complete = stage == 'E05' and fresh.condition_id.nunique() == N_CONDITIONS
    subsets = [('all', fresh), ('high_noise', fresh[fresh.noise_ratio == .30]),
               ('low_noise', fresh[fresh.noise_ratio == .10]),
               ('non_null', fresh[~fresh.family.isin(NULL_FAMILIES)]),
               ('null', fresh[fresh.family.isin(NULL_FAMILIES)])]
    for subset_name, subset in subsets:
        if subset.empty:
            continue
        for endpoint in ('exact_recovery', 'discovery_shared_exact', 'joint_term_scope_exact',
                         'scope_exact', 'local_exact', 'spurious_shared', 'spurious_deviation', 'test_nmse'):
            wide = subset.pivot(index=['condition_id', 'seed'], columns='method', values=endpoint).reset_index()
            for left, right in comparisons:
                require(wide[[left, right]].notna().all().all(), 'Incomplete matched comparison.')
                diff = wide[left] - wide[right]
                scale = 1 if endpoint == 'test_nmse' else 100
                cluster = wide.assign(diff=diff).groupby('seed')['diff'].mean().to_numpy()
                low = high = None
                if complete and len(cluster) == len(DIAGNOSTIC_SEEDS):
                    rng = np.random.default_rng(850011)
                    draws = rng.integers(0, len(cluster), size=(10000, len(cluster)))
                    low, high = scale * np.quantile(cluster[draws].mean(axis=1), [.025, .975])
                # For loss endpoints, negative differences are improvements.
                lower_better = endpoint in ('test_nmse', 'spurious_shared', 'spurious_deviation')
                benefit = -diff if lower_better else diff
                records.append({'subset': subset_name, 'endpoint': endpoint,
                    'contrast': f'{left} minus {right}', 'n_pairs': len(diff),
                    'seed_clusters': len(cluster), 'delta': scale * diff.mean(),
                    'unit': 'NMSE' if scale == 1 else 'pp',
                    'improved': int((benefit > 0).sum()), 'worsened': int((benefit < 0).sum()),
                    'cluster_CI_low': low, 'cluster_CI_high': high})
    return pd.DataFrame(records)


NULL_FAMILIES = ('null_role_v10', 'anchor_contamination_null_v10')


def scientific_decision(fresh, contrasts):
    if fresh.empty or fresh.condition_id.nunique() != N_CONDITIONS:
        return pd.DataFrame([{'Decision': 'PENDING', 'Reason': 'Finish all E05 conditions.'}])
    def get(subset, endpoint, left, right):
        f = contrasts[(contrasts.subset == subset) & (contrasts.endpoint == endpoint)
                      & (contrasts.contrast == f'{left} minus {right}')]
        require(len(f) == 1, 'Missing decision contrast.')
        return f.iloc[0]
    records = []
    for arm in (ARMS[5],):
        high = get('high_noise', 'exact_recovery', arm, ARMS[1])
        overall = get('all', 'exact_recovery', arm, ARMS[1])
        low = get('low_noise', 'exact_recovery', arm, ARMS[1])
        scope = get('all', 'joint_term_scope_exact', arm, ARMS[1])
        shared_fp = get('null', 'spurious_shared', arm, ARMS[1])
        local_fp = get('null', 'spurious_deviation', arm, ARMS[1])
        # High-noise and exact/role gains, low-noise protection, and null safety.
        criteria = {'high_gain': high.delta >= 5 and high.cluster_CI_low > 0,
                    'overall_gain': overall.delta >= 3 and overall.cluster_CI_low > 0,
                    'low_protection': low.delta >= -2 and low.worsened <= 2,
                    'joint_scope': scope.delta >= 0,
                    'null_safety': shared_fp.delta <= 0 and local_fp.delta <= 0}
        records.append({'Arm': arm, 'Decision': 'GO: replication criteria met' if all(criteria.values()) else 'HOLD',
                        'High_delta_pp': high.delta, 'Overall_delta_pp': overall.delta,
                        'Low_delta_pp': low.delta, 'Low_harms': int(low.worsened),
                        'Joint_scope_delta_pp': scope.delta,
                        'Null_shared_delta_pp': shared_fp.delta, 'Null_local_delta_pp': local_fp.delta,
                        'Failed_criteria': ';'.join(k for k, v in criteria.items() if not v)})
    return pd.DataFrame(records)


def extra_tables(frame):
    if frame.empty:
        return (pd.DataFrame(),) * 4
    family = frame.groupby(['method', 'family', 'noise_ratio'], as_index=False).agg(
        n=('exact_recovery', 'size'), exact_pct=('exact_recovery', lambda x: 100*x.mean()),
        discovery_shared_pct=('discovery_shared_exact', lambda x: 100*x.mean()),
        mean_NMSE=('test_nmse', 'mean'), joint_scope_pct=('joint_term_scope_exact', lambda x: 100*x.mean()))
    nulls = frame[frame.family.isin(NULL_FAMILIES)].groupby('method', as_index=False).agg(
        n=('exact_recovery', 'size'), false_shared=('spurious_shared', 'sum'),
        false_local=('spurious_deviation', 'sum'))
    noise = frame[frame.method == ARMS[1]][['condition_id', *KEY_COLUMNS,
        'noise_estimate_variance', 'true_noise_variance_evaluation_only', 'noise_estimate_rank',
        'train_rows', 'outer_rows']].copy()
    noise['variance_ratio'] = noise.noise_estimate_variance / noise.true_noise_variance_evaluation_only
    revision = frame[frame.method == ARMS[5]][['condition_id', *KEY_COLUMNS, 'exact_recovery',
        'joint_term_scope_exact', 'search_diagnostics']].copy()
    if not revision.empty:
        diagnostics = pd.DataFrame(revision.pop('search_diagnostics').tolist(), index=revision.index)
        revision = pd.concat([revision, diagnostics], axis=1)
        reference = frame[frame.method == ARMS[1]].set_index('condition_id')
        revision['exact_delta_vs_A2'] = revision.exact_recovery - revision.condition_id.map(reference.exact_recovery)
        revision['joint_delta_vs_A2'] = revision.joint_term_scope_exact - revision.condition_id.map(reference.joint_term_scope_exact)
    return family, nulls, noise, revision




def gate_tables(frame):
    if frame.empty:
        return pd.DataFrame(), pd.DataFrame()
    ref = frame[frame.method == ARMS[1]].set_index('condition_id')
    candidate = frame[frame.method == ARMS[4]].set_index('condition_id')
    results = []
    for _, r in frame[frame.method.isin((ARMS[5], *ABLATION_RULES))].iterrows():
        d = r.search_diagnostics
        a, b = ref.loc[r.condition_id], candidate.loc[r.condition_id]
        flags = gate_flags(d)
        accepted = bool(d['accepted_revision'])
        selected = b if accepted else a
        # Verify the evaluation is a pure choice, not an altered learner.
        for key in ('predicted_terms','scope_predicted_pairs','exact_recovery',
                    'joint_term_scope_exact','scope_fp','scope_fn','test_nmse'):
            require(r[key] == selected[key], f'Gate choice mismatch: {r.method} {key}')
        results.append({'condition_id': r.condition_id, **{k:r[k] for k in KEY_COLUMNS},
            'method':r.method, 'accepted':int(accepted), 'selected_arm':d['selected_arm'],
            'gain_ok':int(flags['gain']), 'client_ok':int(flags['client']),
            'complexity_ok':int(flags['complexity']),
            'outer_relative_gain':d['outer_relative_gain'],
            'outer_worst_client_loss':d['outer_worst_client_loss'],
            'potential_repair':int(b.exact_recovery > a.exact_recovery),
            'potential_harm':int(b.exact_recovery < a.exact_recovery),
            'repair':int(r.exact_recovery > a.exact_recovery),
            'harm':int(r.exact_recovery < a.exact_recovery),
            'prevented_harm':int(not accepted and b.exact_recovery < a.exact_recovery),
            'missed_repair':int(not accepted and b.exact_recovery > a.exact_recovery),
            'joint_repair':int(r.joint_term_scope_exact > a.joint_term_scope_exact),
            'joint_harm':int(r.joint_term_scope_exact < a.joint_term_scope_exact),
            'scope_fp_delta':int(r.scope_fp-a.scope_fp), 'scope_fn_delta':int(r.scope_fn-a.scope_fn),
            'nmse_delta':float(r.test_nmse-a.test_nmse),
            'accepted_client_loss_excess':int(accepted and not flags['client']),
            'accepted_gain_failure':int(accepted and not flags['gain']),
            'accepted_complexity_excess':int(accepted and not flags['complexity'])})
    cases = pd.DataFrame(results)
    summaries = []
    for name, subset in [('all',cases),('low_noise',cases[cases.noise_ratio==.1]),
                         ('high_noise',cases[cases.noise_ratio==.3])]:
        for arm,g in subset.groupby('method',sort=False):
            count = int(g.accepted.sum())
            summaries.append({'subset':name,'method':arm,'n':len(g),'accepted':count,
                'acceptance_pct':100*count/len(g),'potential_repairs':int(g.potential_repair.sum()),
                'repairs':int(g.repair.sum()),'harms':int(g.harm.sum()),
                'potential_harms':int(g.potential_harm.sum()),'prevented_harms':int(g.prevented_harm.sum()),
                'missed_repairs':int(g.missed_repair.sum()),
                'repair_capture_pct':100*g.repair.sum()/g.potential_repair.sum() if g.potential_repair.sum() else None,
                'harm_pct_accepted':100*g.harm.sum()/count if count else None,
                'joint_repairs':int(g.joint_repair.sum()),'joint_harms':int(g.joint_harm.sum()),
                'scope_fp_delta':int(g.scope_fp_delta.sum()),'scope_fn_delta':int(g.scope_fn_delta.sum()),
                'mean_NMSE_delta':g.nmse_delta.mean(),
                'accepted_client_loss_excess':int(g.accepted_client_loss_excess.sum()),
                'accepted_gain_failure':int(g.accepted_gain_failure.sum()),
                'accepted_complexity_excess':int(g.accepted_complexity_excess.sum())})
    return cases,pd.DataFrame(summaries)


def failure_table(frame):
    if frame.empty:
        return pd.DataFrame()
    base = frame[frame.method == ARMS[1]].set_index('condition_id')
    proposal = frame[frame.method == ARMS[4]].set_index('condition_id')
    records=[]
    for _,r in frame[(frame.method==ARMS[5]) & ((frame.exact_recovery==0)|(frame.scope_exact==0))].iterrows():
        a,b=base.loc[r.condition_id],proposal.loc[r.condition_id]
        truth=set(r.true_terms.split(';'))-{''}; pred=set(r.predicted_terms.split(';'))-{''}
        d=r.search_diagnostics
        records.append({'condition_id':r.condition_id,**{k:r[k] for k in KEY_COLUMNS},
            'missing_terms':';'.join(sorted(truth-pred)), 'extra_terms':';'.join(sorted(pred-truth)),
            'scope_fp':r.scope_fp,'scope_fn':r.scope_fn,'A2_exact':a.exact_recovery,'J3_exact':b.exact_recovery,
            'J4_exact':r.exact_recovery,'J3_bank_coverage_eval_only':b.ordinary_bank_truth_coverage_eval_only,
            'selected_arm':d['selected_arm'],'outer_gain':d['outer_relative_gain'],
            'worst_client_loss':d['outer_worst_client_loss'],'complexity_ok':d['complexity_ok']})
    return pd.DataFrame(records)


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
            '<h2>FedFalsify | E05 | Frozen J4 replication and gate ablation dashboard</h2>',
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
        '<p class="notice">Development only. A uses known simulator noise; O uses true shared support. '
        'A2/J1–J4 use no true noise or structural support. All arms share an 80% training budget; '
        'J4 and its four ablations use the same outer 20% and frozen candidate pair, never for coefficient fitting. '
        'Scope means gate-active roles, not causal institutions. J scope rule and revision gate are '
        'heuristic, not formal guarantees. Intervals are descriptive after all 384 conditions. Ablations are derived decisions, not independent fits.</p>', '</div>'])
    return ''.join(html)


def render_results(root, rows, state, detail, show):
    frame = pd.DataFrame(rows)
    completed = frame.condition_id.nunique() if not frame.empty else 0
    summary = aggregate(frame)
    contrasts = paired_contrasts(frame)
    decision = scientific_decision(frame, contrasts)
    family, nulls, noise, revision = extra_tables(frame)
    gate_cases, gate_summary = gate_tables(frame)
    failures = failure_table(frame)
    for name, table in [('all_condition_results.csv', frame), ('method_summary.csv', summary),
                        ('paired_contrasts.csv', contrasts), ('diagnostic_decision.csv', decision),
                        ('family_noise.csv', family), ('null_safety.csv', nulls),
                        ('noise_estimates.csv', noise), ('revision_decisions.csv', revision),
                        ('gate_cases.csv', gate_cases), ('gate_ablation_summary.csv', gate_summary),
                        ('J4_failure_cases.csv', failures)]:
        output = table.copy()
        if 'search_diagnostics' in output.columns:
            output['search_diagnostics'] = output.search_diagnostics.map(lambda x: json.dumps(x, sort_keys=True))
        save_csv(root, name, output)
    save_json(root / 'logs/status.json', {'state': state, 'detail': detail, 'updated_utc': utc_now(),
              'E05_completed': int(completed), 'E05_total': N_CONDITIONS,
              'result_rows': len(rows), 'engineering_pass': (root / 'engineering_preflight/PASS.json').is_file()})
    primary = overall = pd.DataFrame()
    if not contrasts.empty:
        primary = contrasts[(contrasts.subset == 'high_noise') & (contrasts.endpoint == 'exact_recovery')]
        overall = contrasts[(contrasts.subset == 'all') & contrasts.endpoint.isin(
            ['exact_recovery', 'joint_term_scope_exact', 'test_nmse'])]
    revision_summary = pd.DataFrame()
    if not revision.empty:
        revision_summary = revision.groupby('selected_arm', as_index=False).agg(
            n=('condition_id', 'size'), exact_delta=('exact_delta_vs_A2', 'sum'),
            joint_delta=('joint_delta_vs_A2', 'sum'), mean_outer_gain=('outer_relative_gain', 'mean'))
    html = dashboard_html(state, detail, completed, N_CONDITIONS, [
        ('1. Method performance', summary), ('2. High-noise exact contrasts', primary),
        ('3. Overall matched contrasts', overall), ('4. Development decision', decision),
        ('5. Null safety', nulls), ('6. Revision outcomes', revision_summary), ('7. Gate ablation (all conditions)', gate_summary[gate_summary.subset=='all'] if not gate_summary.empty else gate_summary),
        ('8. Family and noise', family)])
    atomic_write(root / 'tables/dashboard.html', html.encode('utf-8'))
    show(html)


def scientific_engine_hash():
    # Hash all scientific functions, including selection, scoring and evaluation.
    functions = (condition_fields, condition_id, expected_arms, build_intervention, build_plan,
                 outer_partition, training_statistics, symmetric_inverse, score_factory,
                 estimate_noise, select_joint, estimate_nuisance, packet_loss,
                 fit_joint_candidate, compare_revision, numerical_self_test, active_terms,
                 is_exception, count_terms, benchmark_scope, scope_metrics, evaluate_model,
                 run_condition, verify_frozen_functions, gate_flags, derive_ablation_arms, run_condition_e05, gate_self_test, gate_tables, failure_table, aggregate, paired_contrasts, scientific_decision, extra_tables,
                 CheckpointStore.validate_rows, CheckpointStore.commit, CheckpointStore.read,
                 engineering_preflight)
    return sha256(canonical({f.__qualname__: textwrap.dedent(inspect.getsource(f)) for f in functions}))


def engineering_preflight(root, protocol_hash, intervention, show):
    pre = root / 'engineering_preflight'
    store = CheckpointStore(pre, protocol_hash)
    (pre / 'PASS.json').unlink(missing_ok=True)
    checks = numerical_self_test()
    checks['gate_ablation_boundaries'] = gate_self_test()
    verify_frozen_functions()
    checks['frozen_E04_functions'] = 'PASS'
    rows = []
    for i, condition in enumerate(PREFLIGHT_CONDITIONS, 1):
        show(dashboard_html('E00 ENGINEERING', f'Condition {i}/3: {condition[0]}', 0, N_CONDITIONS, []))
        result = restore_condition(store, 'E00', condition)
        if result is None:
            result, models, predictions = run_condition_e05('E00', condition, intervention)
            store.commit('E00', condition, result, models, predictions)
        require(store.read('E00', condition) == result, 'Engineering restore mismatch.')
        _, pkl, npz = store.paths('E00', condition)
        bundle = pickle.loads(pkl.read_bytes())
        with np.load(npz, allow_pickle=False) as saved:
            for arm in ALL_ARMS:
                model = bundle['models'][arm]
                reconstructed = v11.CandidateEquation(tuple(model['active_terms']),
                                                       tuple(model['coefficients']), arm)
                require(np.allclose(reconstructed.predict(saved['x_test'], catalog), saved[arm],
                                    rtol=1e-12, atol=1e-12), 'PKL round-trip failed.')
        rows.extend(result)
    frame = pd.DataFrame(rows)
    require(len(rows) == 3 * len(ALL_ARMS), 'Incomplete engineering test.')
    summary = aggregate(frame)
    contrasts = paired_contrasts(frame, 'E00')
    save_csv(pre, 'preflight_rows.csv', frame)
    save_csv(pre, 'preflight_summary.csv', summary)
    save_csv(pre, 'preflight_contrasts.csv', contrasts)
    save_json(pre / 'PASS.json', {'protocol_sha256': protocol_hash, 'checks': checks,
              'conditions': 3, 'arms': len(ALL_ARMS), 'rows': len(rows), 'status': 'PASS', 'utc': utc_now()})
    html = dashboard_html('E00 PASS', 'All eleven arms and numerical checks passed. Engineering only.',
                          0, N_CONDITIONS, [('Engineering checks', pd.DataFrame([checks])),
                                           ('Engineering method summary', summary)])
    atomic_write(pre / 'dashboard.html', html.encode('utf-8'))
    show(html)


def export_evidence(root, store, conditions):
    # Checkpoint restoration already verifies prior artifacts. Each new commit verifies bytes.
    # Build the lightweight audit ZIP using the committed checkpoint digests; do not reread
    # every PKL/NPZ solely to produce a second whole-directory manifest.
    evidence = {}
    for stage, active_store, sequence in [('E05', store, conditions),
            ('E00', CheckpointStore(root / 'engineering_preflight', store.protocol_hash), PREFLIGHT_CONDITIONS)]:
        for condition in sequence:
            checkpoint, model, prediction = active_store.paths(stage, condition)
            raw = checkpoint.read_bytes()
            meta = json.loads(raw)
            evidence[str(checkpoint.relative_to(root))] = sha256(raw)
            evidence[str(model.relative_to(root))] = meta['pkl_sha256']
            evidence[str(prediction.relative_to(root))] = meta['prediction_sha256']
    folders = ['tables', 'protocols', 'prior_evidence', 'source', 'engineering_preflight/tables']
    included = []
    for folder in folders:
        for path in sorted((root / folder).rglob('*')):
            if path.is_file() and not path.name.endswith('.tmp'):
                evidence[str(path.relative_to(root))] = sha256(path.read_bytes())
                if path.suffix != '.zip':
                    included.append(path)
    for relative in ('logs/status.json', 'engineering_preflight/PASS.json',
                     'logs/recovery_replay_latest.json'):
        path = root / relative
        if not path.is_file():
            require(relative == 'logs/recovery_replay_latest.json', f'Missing export file: {relative}')
            continue
        evidence[relative] = sha256(path.read_bytes())
        included.append(path)
    save_json(root / 'evidence_sha256.json', evidence)
    included.append(root / 'evidence_sha256.json')
    # Fast local creation, then a verified copy to Drive.
    with tempfile.TemporaryDirectory() as directory:
        out = Path(directory) / 'FedFalsify_E05_Final_Tables.zip'
        with zipfile.ZipFile(out, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            for path in included:
                archive.write(path, str(path.relative_to(root)))
        atomic_write(root / out.name, out.read_bytes())



def verify_recovery_replays(root, store, conditions, completed, intervention, show):
    """Read-only scientific replay on up to four existing conditions, no new commits."""
    available = [c for c in conditions if condition_id('E05', c) in completed]
    predicates = (
        lambda c: c[0] in NULL_FAMILIES and c[4] == .30,
        lambda c: c[0] not in NULL_FAMILIES and c[4] == .10,
        lambda c: c[0] == 'dual_role_v10' and c[4] == .30,
        lambda c: c[0] not in NULL_FAMILIES and c[4] == .30,
    )
    selected = []
    for predicate in predicates:
        candidate = next((c for c in available if predicate(c) and c not in selected), None)
        if candidate is not None:
            selected.append(candidate)
    for candidate in available:
        if len(selected) >= min(4, len(available)):
            break
        if candidate not in selected:
            selected.append(candidate)
    require(len(selected) == min(4, len(available)) and selected, 'Invalid recovery sample.')
    fields = ('predicted_terms', 'true_terms', 'discovery_shared_terms',
              'discovery_shared_exact', 'exact_recovery', 'shared_exact', 'local_exact',
              'scope_true_pairs', 'scope_predicted_pairs', 'scope_exact',
              'joint_term_scope_exact', 'scope_tp', 'scope_fp', 'scope_fn',
              'uses_known_noise', 'uses_structural_oracle', 'scope_unresolved_terms', *COUNTERS)
    report = {'utc': utc_now(), 'python': platform.python_version(),
              'python_build': list(platform.python_build()), 'executable': sys.executable,
              'protocol_sha256': store.protocol_hash, 'rtol': 1e-8, 'atol': 1e-10,
              'conditions': [], 'status': 'IN_PROGRESS'}
    report_path = root / 'logs/recovery_replay_latest.json'
    save_json(report_path, report)
    try:
        for i, c in enumerate(selected, 1):
            cid = condition_id('E05', c)
            show(dashboard_html('RECOVERY CHECK', f'Replaying saved condition {i}/{len(selected)}: {c[0]}',
                                len(completed), N_CONDITIONS, []))
            old = {r['method']: r for r in store.read('E05', c)}
            fresh_rows, _, fresh_predictions = run_condition_e05('E05', c, intervention)
            _, _, prediction_path = store.paths('E05', c)
            with np.load(prediction_path, allow_pickle=False) as previous:
                require(set(previous.files) == set(fresh_predictions), 'Replay array keys mismatch.')
                for row in fresh_rows:
                    arm = row['method']
                    for field in fields:
                        require(row[field] == old[arm][field], f'Replay mismatch: {cid} {arm} {field}')
                    if arm == ARMS[5] or arm in ABLATION_RULES:
                        require(row['search_diagnostics']['selected_arm'] ==
                                old[arm]['search_diagnostics']['selected_arm'], 'Replay revision decision mismatch.')
                    for field in ('test_nmse', 'test_rmse', 'test_mae', 'noise_estimate_variance'):
                        require(np.isclose(row[field], old[arm][field], rtol=1e-8, atol=1e-10),
                                f'Replay numeric mismatch: {cid} {arm} {field}')
                for name, arr in fresh_predictions.items():
                    require(previous[name].shape == np.asarray(arr).shape and
                            np.allclose(previous[name], arr, rtol=1e-8, atol=1e-10),
                            f'Replay array mismatch: {cid} {name}')
            report['conditions'].append({'id': cid, **condition_fields(c), 'arms': len(ALL_ARMS)})
            save_json(report_path, report)
        report['status'] = 'PASS'
        save_json(report_path, report)
        show(dashboard_html('RECOVERY PASS', f'{len(selected)} saved conditions replayed; all eleven arms agree.',
                            len(completed), N_CONDITIONS, []))
    except BaseException as exc:
        report['status'] = 'FAIL'
        report['error'] = repr(exc)
        save_json(report_path, report)
        raise


def main():
    root = Path(RUN_ROOT)
    rows = []
    restored = False
    current = 'Initializing E05'
    def show(html):
        atomic_write(Path(os.environ['FEDFALSIFY_LIVE_HTML']), html.encode('utf-8'))
    def notify(detail):
        nonlocal current
        current = detail
        show(dashboard_html('SETUP', detail, 0, N_CONDITIONS, []))
    try:
        require(root.is_dir(), 'Mount Drive first.')
        require(isinstance(PREFLIGHT_ONLY, bool) and isinstance(QUARANTINE_CORRUPT_CHECKPOINTS, bool),
                'Boolean settings required.')
        require(MAX_CONDITIONS_THIS_RUN is None or (type(MAX_CONDITIONS_THIS_RUN) is int
                and MAX_CONDITIONS_THIS_RUN > 0), 'Invalid session limit.')
        require(type(UPDATE_EVERY) is int and UPDATE_EVERY > 0, 'Invalid refresh interval.')
        for name in ('source', 'checkpoints', 'models', 'predictions', 'tables', 'logs', 'protocols'):
            (root / name).mkdir(parents=True, exist_ok=True)
        notify('Checking frozen E04 evidence (read only)')
        previous_seeds = prior_evidence(root)
        source = fetch_source(root, notify)
        environment = load_science(root, source, notify)
        # E05 uses the exact Python patch version that passed E03 recovery.
        verify_frozen_functions()
        require(environment == json.loads((Path(PREVIOUS_ROOT)/'protocols/environment.json').read_text()), 'E04 environment mismatch')
        patched = build_intervention(inspect.getsource(v11.scsv_elrc_v11_method))
        require(sha256(patched.encode()) == PRIOR_HASHES['source/diagnostic_core_intervention.py'], 'Frozen intervention mismatch')
        namespace = dict(vars(v11))
        namespace['_diagnostic_fit'] = fit_packets
        exec(compile(patched, 'diagnostic_core_intervention.py', 'exec'), namespace)
        intervention = namespace['diagnostic_core_intervention']
        conditions = build_plan(previous_seeds)
        protocol = {
            'version': 'E05-v1', 'source_pin': SOURCE_PIN, 'archive_sha256': HISTORICAL_ARCHIVE_SHA256,
            'prior_hashes': PRIOR_HASHES, 'intervention_sha256': sha256(patched.encode()),
            'scientific_engine_sha256': scientific_engine_hash(), 'environment': environment,
            'seeds': list(DIAGNOSTIC_SEEDS), 'preflight': [condition_fields(c) for c in PREFLIGHT_CONDITIONS],
            'arms': list(ALL_ARMS), 'original_E04_arms': list(ARMS),
            'frozen_E04_engine_sha256': FROZEN_E04_ENGINE_HASH,
            'frozen_E04_function_hashes': verify_frozen_functions(),
            'ablation_rules': {k:list(v) for k,v in ABLATION_RULES.items()},
            'ablation_note': 'Same A2/J3 fitted candidates and same outer statistics; no additional fitting; descriptive counterfactual gates', 'max_core_terms': MAX_CORE_TERMS, 'max_gated_terms': MAX_GATED_TERMS,
            'rank_tol': RANK_TOL, 'nominal_samples': NOMINAL_SAMPLES, 'outer_holdout_fraction': .20,
            'inner_validation_fraction': .30, 'term_cutoff': .001,
            'noise': 'A known simulator variance; A2 and O full grammar OLS discovery residual variance, df corrected',
            'joint_search': 'add/drop/swap BIC, full dictionary J1, fixed estimated gates J2, A2 ordinary bank J3',
            'scope': 'conditional held-out gain and support threshold; unresolved allowed; not calibrated',
            'joint_refit': 'all training rows only, after scope assessment',
            'revision': {'candidate': ARMS[4], 'reference': ARMS[1], 'min_relative_gain': REVISION_MIN_GAIN,
                         'max_client_loss': REVISION_MAX_CLIENT_LOSS, 'max_extra_active_terms': 1},
            'decision': 'vs A2: high >=5 pp and CI low >0; overall >=3 pp and CI low >0; low >=-2 pp and <=2 harms; joint >=0; no increase in either null FP rate',
            'primary': 'Frozen J4 vs A2 high-noise and overall exact recovery; ablations exploratory, no automatic winner selection',
            'bootstrap': 'descriptive seed-cluster 10000 draws seed 850011',
            'confirmation': '11001-11999 reserved; not executed',
        }
        lock_json(root / 'protocols/protocol.json', protocol)
        lock_json(root / 'protocols/conditions.json', [dict(id=condition_id('E05', c), **condition_fields(c))
                                                       for c in conditions])
        atomic_write(root / 'source/diagnostic_core_intervention.py', patched.encode())
        executed = Path(__file__).read_bytes()
        atomic_write(root / 'source' / f'executed_cell_{sha256(executed)[:12]}.py', executed)
        ph = sha256(canonical(protocol))
        current = 'E00 engineering preflight'
        engineering_preflight(root, ph, intervention, show)
        if PREFLIGHT_ONLY:
            return
        store = CheckpointStore(root, ph)
        notify('Restoring and verifying E05 checkpoints')
        completed = set()
        for c in conditions:
            result = restore_condition(store, 'E05', c)
            if result is not None:
                rows.extend(result)
                completed.add(condition_id('E05', c))
        restored = True
        if completed and len(completed) < N_CONDITIONS:
            current = 'Verifying exact-version recovery replays'
            verify_recovery_replays(root, store, conditions, completed, intervention, show)
        render_results(root, rows, 'RUNNING', 'Verified saved E05 checkpoints', show)
        state = 'COMPLETE'
        new_count = 0
        for c in conditions:
            cid = condition_id('E05', c)
            if cid in completed:
                continue
            if (root / 'STOP.txt').exists():
                state = 'PAUSED — remove STOP.txt to resume'
                break
            if MAX_CONDITIONS_THIS_RUN is not None and new_count >= MAX_CONDITIONS_THIS_RUN:
                state = 'PAUSED — session condition limit reached'
                break
            current = f'E05 | {c[0]} | K={c[1]} | noise={c[4]} | seed={c[-1]}'
            if new_count % UPDATE_EVERY == 0:
                render_results(root, rows, 'RUNNING', current, show)
            result, models, predictions = run_condition_e05('E05', c, intervention)
            store.commit('E05', c, result, models, predictions)
            rows.extend(result)
            completed.add(cid)
            new_count += 1
            if new_count <= 2 or new_count % UPDATE_EVERY == 0:
                render_results(root, rows, 'RUNNING', current, show)
        if state == 'COMPLETE':
            require(len(completed) == N_CONDITIONS and len(rows) == N_CONDITIONS * len(ALL_ARMS),
                    'Final E05 count mismatch.')
            render_results(root, rows, 'EXPORTING', 'Creating small evidence archive', show)
            # Final status must be stable before the archive is produced.
            render_results(root, rows, 'COMPLETE', 'All E05 conditions committed. Export follows.', show)
            current = 'Creating final tables ZIP'
            export_evidence(root, store, conditions)
            show('<p><b>Export complete:</b> FedFalsify_E05_Final_Tables.zip '
                 'saved in the E05 Drive root.</p>' +
                 (root / 'tables/dashboard.html').read_text(encoding='utf-8'))
        else:
            render_results(root, rows, state, 'Committed evidence saved to Drive.', show)
    except BaseException as exc:
        detail = f'{current} — {type(exc).__name__}: {exc}'
        try:
            save_json(root / 'logs/failure.json', {'utc': utc_now(), 'error': detail,
                                                   'traceback': traceback.format_exc()})
            if restored:
                render_results(root, rows, 'STOPPED', detail, show)
            else:
                show(dashboard_html('SETUP STOPPED', detail, 0, N_CONDITIONS, []))
        except Exception:
            show(dashboard_html('STOPPED', detail, 0, N_CONDITIONS, []))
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
                'PREFLIGHT_ONLY', 'QUARANTINE_CORRUPT_CHECKPOINTS', 'PREVIOUS_ROOT')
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
        compile(source, 'fedfalsify_e05_worker.py', 'exec')
        return source
    raise RuntimeError('Cannot capture the full current cell with matching settings. '
                       'Open the original notebook in Colab and rerun its single cell.')



def isolated_python(root, show):
    """Restore the exact saved Python patch version in a separate local venv."""
    saved_path = root / 'protocols/environment.json'
    required = REQUIRED_PYTHON
    if saved_path.is_file():
        saved = json.loads(saved_path.read_text())
        require(saved['python'] == required, 'Unexpected saved Python version.')
        require(saved['machine'] == platform.machine(), 'CPU architecture mismatch.')
        require(saved['dependencies'] == dict(p.split('==') for p in PINNED_PACKAGES),
                'Saved dependency pins differ from notebook.')
    path = Path('/content/fedfalsify_e05_exact_31316_venv')
    python = path / 'bin/python'
    stamp = path / 'fedfalsify_packages.json'
    wanted = {'python': required, 'packages': list(PINNED_PACKAGES)}
    check_code = (
        'import importlib.metadata as m, json, sys, platform; '
        'import numpy, pandas, scipy, pytest, pip; '
        'assert sys.prefix != sys.base_prefix; '
        'assert platform.python_version()==sys.argv[1]; '
        'specs=json.loads(sys.argv[2]); '
        'assert all(m.version(s.split("==")[0])==s.split("==")[1] for s in specs)'
    )
    check = [str(python), '-c', check_code, required, json.dumps(PINNED_PACKAGES)]
    if python.is_file() and stamp.is_file():
        try:
            if (json.loads(stamp.read_text()) == wanted and
                    subprocess.run(check, capture_output=True, timeout=60).returncode == 0):
                return python
        except (OSError, ValueError, subprocess.TimeoutExpired):
            pass
    base = sys.executable
    if platform.python_version() != required:
        show(dashboard_html('SETUP', 'Restoring exact Python ' + required, 0, N_CONDITIONS, []))
        # Install uv into a local tools directory, not the Colab kernel or Drive.
        tool_dir = Path('/content/fedfalsify_e05_uv_tools')
        uv = tool_dir / 'bin/uv'
        if not uv.is_file():
            run_command([sys.executable, '-m', 'pip', 'install', '--target', str(tool_dir),
                         '--only-binary=:all:', 'uv'], Path('/content'),
                        root / 'logs/recovery_uv_install.txt', timeout=600)
        require(uv.is_file(), 'uv executable not installed; see recovery_uv_install.txt.')
        run_command([str(uv), '--version'], Path('/content'),
                    root / 'logs/recovery_uv_version.txt', timeout=60)
        run_command([str(uv), 'python', 'install', required], Path('/content'),
                    root / 'logs/recovery_python_install.txt', timeout=900)
        run_command([str(uv), 'python', 'find', '--managed-python', '--system', required],
                    Path('/content'), root / 'logs/recovery_python_find.txt', timeout=120)
        # stdout/stderr are merged by run_command; select the absolute executable path.
        lines = (root / 'logs/recovery_python_find.txt').read_text().splitlines()
        candidates = [x.strip() for x in lines if x.strip().startswith('/')
                      and Path(x.strip()).is_file()]
        require(len(candidates) == 1, 'Cannot identify exact Python executable.')
        base = candidates[0]
    actual = subprocess.check_output([base, '-c', 'import platform;print(platform.python_version())'],
                                     text=True, timeout=60).strip()
    require(actual == required, 'Exact Python unavailable; no fallback to another patch allowed.')
    # Never change Colab system Python, and never touch an existing Drive environment.
    if path.exists():
        shutil.rmtree(path)
    run_command([base, '-m', 'venv', '--without-pip', str(path)], Path('/content'),
                root / 'logs/recovery_venv_setup.txt', timeout=180)
    require(python.is_file(), 'Recovery venv interpreter missing.')
    show(dashboard_html('SETUP', 'Installing original pinned packages', 0, N_CONDITIONS, []))
    run_command([sys.executable, '-m', 'pip', '--python', str(python), 'install',
                 '--only-binary=:all:', '--disable-pip-version-check',
                 'pip==25.1.1', *PINNED_PACKAGES], Path('/content'),
                root / 'logs/recovery_pip_install.txt', timeout=900)
    run_command(check, Path('/content'), root / 'logs/recovery_package_check.txt', timeout=120)
    run_command([str(python), '-m', 'pip', 'check'], Path('/content'),
                root / 'logs/recovery_pip_check.txt', timeout=120)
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
        require(root.resolve() != Path(PREVIOUS_ROOT).resolve()
                and Path(PREVIOUS_ROOT).resolve() not in root.resolve().parents
                and root.resolve() not in Path(PREVIOUS_ROOT).resolve().parents,
                'E05 must use a separate directory, not completed E04.')
        old_v3 = Path('/content/drive/MyDrive/FedFalsify/E01_E02_diagnostic_v3').resolve()
        require(root.resolve() != old_v3 and old_v3 not in root.resolve().parents
                and root.resolve() not in old_v3.parents, 'Do not write inside V3.')
        old_e03 = Path('/content/drive/MyDrive/FedFalsify/E03_identifiability_v1').resolve()
        require(root.resolve() != old_e03 and old_e03 not in root.resolve().parents
                and root.resolve() not in old_e03.parents, 'Do not write inside E03.')
        root.mkdir(parents=True, exist_ok=True)
        mounted = True
        (root / 'logs').mkdir(exist_ok=True)
        # Same-runtime protection. Multiple Colab machines must not share RUN_ROOT.
        lock = open('/content/fedfalsify_e05_runtime.lock', 'a+')
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        require(MAX_CONDITIONS_THIS_RUN is None or (type(MAX_CONDITIONS_THIS_RUN) is int
                and MAX_CONDITIONS_THIS_RUN > 0), 'Invalid session limit: use None or a positive integer.')
        require(type(PREFLIGHT_ONLY) is bool, 'PREFLIGHT_ONLY must be True or False.')
        source = capture_cell_source()
        python = isolated_python(root, show)
        local = Path(tempfile.mkdtemp(prefix='fedfalsify_e05_worker_'))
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
        show(dashboard_html('SETUP', 'Starting isolated scientific worker', 0, N_CONDITIONS, []))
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
                show(dashboard_html('STOPPED', detail, 0, N_CONDITIONS, []))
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
        show(dashboard_html('STOPPED', detail + ' | Saved checkpoints remain intact.', 0, N_CONDITIONS, []))
    finally:
        if lock is not None:
            lock.close()



if __name__ == '__main__':
    if os.environ.get('FEDFALSIFY_WORKER') == '1':
        main()
    else:
        launch_colab()
