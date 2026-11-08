# 中文学习注释版：评分单日子进程：读取输入、导入学生模型、限时初始化和预测、验证输出，写 JSON。
# 仅新增中文注释；英文标识符、文档字符串及运行信息保留，以便对照原始版本。
"""Run one group's Forecaster for one target day.

This is the exact wrapper used in marking. It loads the package, calls
Forecaster.predict once, checks the output and writes a JSON result.
It never raises: every failure is recorded in the JSON as an error.

Usage:
    python run_day.py --package DIR --input DIR --output FILE

--input must contain history.parquet and weather_next.parquet.
"""
import argparse
import json
import math
import os
import signal
import sys
import threading
import time
import traceback

INIT_LIMIT_S = 60
PREDICT_LIMIT_S = 20
N_PERIODS = 48
DEMAND_MIN, DEMAND_MAX = 0.0, 20000.0


# 中文说明：自定义超时异常，由评分框架识别并写入失败原因。
class TimeLimit(Exception):
    pass


# Unix (and the marking server) interrupt slow code with SIGALRM. Windows has no SIGALRM,
# so there the call runs in a worker thread and the wrapper stops waiting at the limit.
USE_SIGNAL = hasattr(signal, "SIGALRM")


# 中文说明：Unix 闹钟触发时抛出自定义超时异常。
def _alarm(signum, frame):
    raise TimeLimit()


# 中文说明：Unix 用 SIGALRM 中断；无 SIGALRM 的系统用工作线程并限时等待。
def _run_with_limit(seconds, fn, *args):
    if USE_SIGNAL:
        signal.signal(signal.SIGALRM, _alarm)
        signal.alarm(seconds)
        try:
            return fn(*args)
        finally:
            signal.alarm(0)
    box = {}

    def target():
        try:
            box["value"] = fn(*args)
        except BaseException as exc:
            box["error"] = exc

    worker = threading.Thread(target=target, daemon=True)
    worker.start()
    worker.join(seconds)
    if worker.is_alive():
        raise TimeLimit()
    if "error" in box:
        raise box["error"]
    return box.get("value")


# 中文说明：检查 DataFrame 类型、列、48 行、索引、有限需求与范围、二元类别；返回干净列表或错误。
def validate(pred, expected_index):
    """Return (clean predictions as lists, None) or (None, error message)."""
    import numpy as np
    import pandas as pd

    if not isinstance(pred, pd.DataFrame):
        return None, f"predict returned {type(pred).__name__}, expected a pandas DataFrame"
    missing = [c for c in ("nsw_demand_mw", "nsw_price_up") if c not in pred.columns]
    if missing:
        return None, f"missing columns: {missing}"
    if len(pred) != N_PERIODS:
        return None, f"expected {N_PERIODS} rows, got {len(pred)}"
    if not pred.index.equals(expected_index):
        return None, "index does not match weather_next.index"
    demand = pd.to_numeric(pred["nsw_demand_mw"], errors="coerce").to_numpy(dtype=float)
    if not np.all(np.isfinite(demand)):
        return None, "nsw_demand_mw contains NaN, infinite or non-numeric values"
    if demand.min() < DEMAND_MIN or demand.max() > DEMAND_MAX:
        return None, f"nsw_demand_mw outside [{DEMAND_MIN:.0f}, {DEMAND_MAX:.0f}] MW"
    up = pd.to_numeric(pred["nsw_price_up"], errors="coerce").to_numpy(dtype=float)
    if not np.all(np.isin(up, [0.0, 1.0])):
        return None, "nsw_price_up must contain only 0 and 1"
    return {"nsw_demand_mw": [float(x) for x in demand],
            "nsw_price_up": [int(x) for x in up]}, None


# 中文说明：评分单日子进程：读取输入、导入学生模型、限时初始化和预测、验证输出，写 JSON。
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--package", required=True)
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()

    result = {"status": "error", "stage": "setup", "error": None,
              "init_seconds": None, "predict_seconds": None, "predictions": None}
    try:
        import pandas as pd
        history = pd.read_parquet(f"{args.input}/history.parquet")
        weather_next = pd.read_parquet(f"{args.input}/weather_next.parquet")
        result["target_index"] = [t.isoformat() for t in weather_next.index]

        result["stage"] = "import"
        # 将项目模块目录加入导入路径，复用课程框架或共享特征函数。
        sys.path.insert(0, args.package)
        import model  # the group's model.py

        result["stage"] = "init"
        t0 = time.time()
        forecaster = _run_with_limit(INIT_LIMIT_S, model.Forecaster, f"{args.package}/artifacts")
        result["init_seconds"] = round(time.time() - t0, 2)

        result["stage"] = "predict"
        t0 = time.time()
        pred = _run_with_limit(PREDICT_LIMIT_S, forecaster.predict,
                               history.copy(), weather_next.copy())
        result["predict_seconds"] = round(time.time() - t0, 2)

        result["stage"] = "validate"
        clean, err = validate(pred, weather_next.index)
        if err:
            result["error"] = err
        else:
            result["predictions"] = clean
            result["status"] = "ok"
            result["stage"] = "done"
    except TimeLimit:
        limit = INIT_LIMIT_S if result["stage"] == "init" else PREDICT_LIMIT_S
        result["error"] = f"time limit of {limit} s exceeded during {result['stage']}"
    except BaseException as exc:  # includes SystemExit and KeyboardInterrupt from student code
        tb = traceback.format_exc(limit=5)
        result["error"] = f"{type(exc).__name__}: {exc}\n{tb[-2000:]}"

    with open(args.output, "w") as fh:
        json.dump(result, fh, default=lambda o: None if isinstance(o, float) and math.isnan(o) else str(o))
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(0)      # do not wait for a timed-out worker thread


# 仅作为主程序执行时运行入口；import 不会调用该入口。
if __name__ == "__main__":
    main()
