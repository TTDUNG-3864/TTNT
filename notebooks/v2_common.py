"""Dữ liệu đã khóa và các quy ước dùng chung cho nghiên cứu V2."""
import hashlib
import json
from pathlib import Path

import pandas as pd
import sklearn
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/v2"
RAW = ROOT / "data/raw/recruitment_data.csv"
V1 = json.loads((ROOT / "reports/model_metadata.json").read_text(encoding="utf8"))
F = V1["features"]
Y = "HiringDecision"
S = "RecruitmentStrategy"
SEED = 42


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def data():
    if not __debug__ or sklearn.__version__ != "1.7.2":
        raise RuntimeError("Dùng sklearn 1.7.2, không chạy với -O")
    assert sha(RAW) == V1["raw_sha256"] and sha(ROOT / V1["path"]) == V1["sha256"]
    raw = pd.read_csv(RAW)
    parts = train_test_split(raw, test_size=0.2, stratify=raw[Y], random_state=SEED)
    for part, name in zip(parts, ["train", "test"]):
        for cols, prefix in [(F, "X"), ([Y], "y")]:
            saved = pd.read_csv(ROOT / f"data/processed/{prefix}_{name}.csv")
            pd.testing.assert_frame_equal(part[cols].reset_index(drop=True), saved)
    assert not parts[0].index.intersection(parts[1].index).size
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "figures").mkdir(exist_ok=True)
    return parts


def save(frame, name):
    pd.DataFrame(frame).to_csv(OUT / f"{name}.csv", index=False, float_format="%.9g")

