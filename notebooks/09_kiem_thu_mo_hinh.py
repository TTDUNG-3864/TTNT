"""Kiểm tra bản đã chốt và hợp đồng đầu vào cho dữ liệu mô phỏng."""
import hashlib
import json
import sys
from pathlib import Path

import joblib
import pandas as pd
import sklearn
from sklearn.metrics import confusion_matrix


ROOT = Path(__file__).resolve().parents[1]


if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from ai_model import validate


def main():
    meta = json.loads((ROOT / "reports/model_metadata.json").read_text(encoding="utf8"))
    path = ROOT / meta["path"]
    if not __debug__ or sklearn.__version__ != meta["versions"]["sklearn"]:
        raise RuntimeError("Kiểm tra phiên bản scikit-learn và tắt -O")
    if hashlib.sha256(path.read_bytes()).hexdigest() != meta["sha256"]:
        raise RuntimeError("Sai mã SHA-256 của mô hình")
    model = joblib.load(path)
    assert model.get_params() == meta["params"]
    assert model.n_features_in_ == 6 and list(model.feature_names_in_) == meta["features"]
    assert list(model.classes_) == [0, 1]
    assert (model.get_depth(), model.get_n_leaves()) == (meta["depth"], meta["leaves"])
    test = pd.read_csv(ROOT / "data/processed/X_test.csv")
    validate(test, meta)
    labels = pd.read_csv(ROOT / "data/processed/y_test.csv").squeeze()
    matrix = confusion_matrix(labels, model.predict(test), labels=[0, 1])
    assert matrix.tolist() == [[159, 48], [48, 45]]
    data = pd.DataFrame([[1, 0, 1, 0, 0, 0], [4, 15, 5, 100, 100, 100],
                         [2, 3, 2, 85, 90, 80]], columns=meta["features"], dtype="int64")
    validate(data, meta)
    print("valid", model.predict(data))
    cases = {"order": data.iloc[:, ::-1], "missing": data.iloc[:, :-1],
             "text": data.assign(SkillScore="abc"), "empty": data.iloc[:0],
             "range": data.assign(SkillScore=101), "nan": data.assign(SkillScore=float("nan")),
             "fraction": data.assign(ExperienceYears=1.5), "extra": data.assign(extra=1)}
    for name, frame in cases.items():
        try:
            print(name, model.predict(frame))
        except ValueError as exc:
            print(name, str(exc).splitlines()[0])
        try:
            validate(frame, meta)
        except ValueError:
            continue
        raise AssertionError(name)
    print("PASS", matrix)


if __name__ == "__main__":
    main()
