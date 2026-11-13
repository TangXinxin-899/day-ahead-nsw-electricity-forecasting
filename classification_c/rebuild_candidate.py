"""Rebuild the selected classifier from the released CSV and locked candidate configuration."""

import argparse
import tempfile
from pathlib import Path

import joblib
import pandas as pd
from threadpoolctl import threadpool_limits

from run import DEFAULT_DATA, HERE, bundle, fit, load_data, read_json, sha256
from shared_features import features as reference_features


def verify_features(data, runtime, original):
    if runtime['feature_sha256'] != original['feature_sha256']:
        if sha256(HERE / 'shared_features.py') != original['feature_sha256']:
            raise ValueError('Recorded feature source is unavailable for parity verification.')
        pd.testing.assert_frame_equal(data.x, reference_features(data.frame), check_exact=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data', type=Path, default=DEFAULT_DATA)
    parser.add_argument('--config', type=Path, default=HERE/'output/candidate_manifest.json')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    candidate = read_json(args.config)
    original = read_json(args.config.with_name('manifest.json'))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as directory, threadpool_limits(2):
        data, runtime = load_data(args.data, Path(directory))
        for key in ('csv_sha256', 'versions', 'features'):
            if runtime[key] != original[key]:
                raise ValueError(f'Candidate rebuild mismatch: {key}')
        verify_features(data, runtime, original)
        start = pd.Timestamp(candidate['training_first_market_day'])
        end = pd.Timestamp(candidate['training_last_market_day'])
        mask = data.valid & (data.day >= start) & (data.day <= end)
        if int(mask.sum()) != candidate['n_train']:
            raise ValueError('Training row count does not match locked candidate.')
        config = candidate['config']
        model, cols, fit_s = fit(data, config, mask)
        if cols != candidate['columns']:
            raise ValueError('Feature order does not match locked candidate.')
        joblib.dump(bundle(model, cols, config), args.output, compress=3)
    print(f'{args.output} | {int(mask.sum())} rows | {fit_s:.2f}s fit | SHA256 {sha256(args.output)}')


if __name__ == '__main__':
    main()
