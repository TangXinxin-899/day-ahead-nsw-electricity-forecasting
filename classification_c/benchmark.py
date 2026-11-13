"""Verify the standalone classification candidate under local or Docker limits."""

import argparse
import hashlib
import json
from pathlib import Path
import platform
import time

import joblib
import numpy as np
import psutil
from threadpoolctl import threadpool_limits

from handoff import predict_price_up
from run import DEFAULT_DATA, HERE, official, shared_feature_function


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifact', type=Path, default=HERE/'output/classification_candidate.joblib')
    parser.add_argument('--data', type=Path, default=DEFAULT_DATA)
    parser.add_argument('--compare', type=Path)
    args = parser.parse_args()
    data = official.load_dataset(args.data)
    transform, feature_source = shared_feature_function()
    timings, load_timings = [], []
    digest = hashlib.sha256()
    process = psutil.Process()
    with threadpool_limits(2):
        for day in official.complete_days(data)[-14:]:
            history, weather = official.make_inputs(data, day)
            start = time.perf_counter()
            fitted = joblib.load(args.artifact)
            load_timings.append(time.perf_counter()-start)
            start = time.perf_counter()
            pred = predict_price_up(fitted, history, weather, transform)
            timings.append(time.perf_counter()-start)
            if (len(pred) != 48 or not pred.index.equals(weather.index)
                    or not np.issubdtype(pred.dtype, np.integer) or not pred.isin([0, 1]).all()):
                raise ValueError(f'Contract violated for {day.date()}')
            digest.update(pred.to_numpy(dtype=np.int8).tobytes())
    info = process.memory_info()
    report = {
        'platform': platform.platform(), 'python': platform.python_version(),
        'feature_source': feature_source, 'days': len(timings),
        'max_init_seconds': max(load_timings), 'max_prediction_seconds': max(timings),
        'artifact_bytes': args.artifact.stat().st_size,
        'ending_process_rss_bytes': info.rss, 'windows_peak_working_set_bytes': getattr(info, 'peak_wset', None),
        'predictions_sha256': digest.hexdigest(),
    }
    if args.compare:
        reference = json.loads(args.compare.read_text(encoding='utf-8-sig'))
        report['same_predictions_as_reference'] = report['predictions_sha256'] == reference['predictions_sha256']
        if not report['same_predictions_as_reference']:
            raise ValueError('Prediction labels differ from the reference platform.')
    if (max(load_timings) >= 60 or max(timings) >= 20 or args.artifact.stat().st_size >= 100 * 2**20):
        raise ValueError('Classification candidate exceeded a submission limit.')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
