"""Chạy trong môi trường kiểm thử. Chỉ đọc pickle đáng tin cậy của nhóm."""
import ast
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import joblib
import matplotlib
import numpy as np
import pandas as pd
import scipy
import sklearn
from joblib.numpy_pickle import NumpyUnpickler
from sklearn.dummy import DummyClassifier
from sklearn.metrics import balanced_accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_score, train_test_split
from sklearn.tree import DecisionTreeClassifier

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed"
OUT = ROOT / "reports"
RAW = ROOT / "data/raw/recruitment_data.csv"
MODEL = ROOT / "models/decision_tree_entropy_sk172.pkl"
FIELDS = ["EducationLevel", "ExperienceYears", "PreviousCompanies",
          "InterviewScore", "SkillScore", "PersonalityScore"]
TARGET = "HiringDecision"
LIMITS = [[1, 4], [0, 15], [1, 5], [0, 100], [0, 100], [0, 100]]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replay(tmp):
    (tmp / "data/raw").mkdir(parents=True)
    shutil.copy2(RAW, tmp / "data/raw")
    env = dict(os.environ, MPLBACKEND="Agg", LOKY_MAX_CPU_COUNT="2", PYTHONUTF8="1")
    for i in range(1, 8):
        script, = ROOT.glob(f"notebooks/{i:02}_*.py")
        subprocess.run([sys.executable, str(script)], cwd=tmp, env=env, check=True)
    for name in ["recruitment_processed", "X_train", "X_test", "y_train", "y_test"]:
        file = f"{name}.csv"
        pd.testing.assert_frame_equal(pd.read_csv(DATA / file),
                                      pd.read_csv(tmp / "data/processed" / file))
    return [joblib.load(tmp / f"models/decision_tree_{k}.pkl")
            for k in ("baseline", "optimized")]


# Đọc trạng thái lưu của cây 1.10.0 mà không tạo estimator khác phiên bản.
class Record:
    def __init__(self, *args):
        pass


class Reader(NumpyUnpickler):
    def find_class(self, module, name):
        if module.startswith("sklearn"):
            return Record
        return super().find_class(module, name)


def inspect_old(name, model, x):
    path = ROOT / f"models/decision_tree_{name}.pkl"
    with path.open("rb") as f:
        old = Reader(str(path), f, True).load()
    assert old._sklearn_version == "1.10.0"
    assert list(old.feature_names_in_) == FIELDS and list(old.classes_) == [0, 1]
    assert all(getattr(old, k) == v for k, v in model.get_params().items())
    nodes = old.tree_.nodes
    assert (nodes["split_kind"][nodes["left_child"] != -1] == 0).all()
    def walk(row):
        i = 0
        while nodes[i]["left_child"] != -1:
            n = nodes[i]
            i = n["left_child"] if row[n["feature"]] <= n["threshold"] else n["right_child"]
        return old.classes_[old.tree_.values[i, 0].argmax()]
    pred = np.array([walk(row) for row in x.to_numpy()])
    same = all(np.array_equal(nodes[k], getattr(model.tree_, attr)) for k, attr in
               zip(["feature", "threshold", "left_child", "right_child"],
                   ["feature", "threshold", "children_left", "children_right"]))
    print(name, old.tree_.max_depth, sum(nodes["left_child"] == -1),
          "same structure", same, "prediction differences", sum(pred != model.predict(x)))
    assert same and np.array_equal(pred, model.predict(x))
    if name == "optimized":
        weights = nodes["weighted_n_node_samples"] * nodes["impurity"]
        imp = np.zeros(6)
        for i, n in enumerate(nodes):
            if n["left_child"] != -1:
                imp[n["feature"]] += weights[i] - weights[n["left_child"]] - weights[n["right_child"]]
        saved = pd.read_csv(DATA / "muc_do_quan_trong_thuoc_tinh.csv", index_col=0)
        np.testing.assert_allclose(imp / imp.sum(), saved.loc[FIELDS].iloc[:, 0])
    return pred, old.tree_.max_depth, int(sum(nodes["left_child"] == -1))


def metrics(name, split, y, pred, depth, leaves, scores):
    report = classification_report(y, pred, labels=[0, 1], output_dict=True, zero_division=0)
    print(name, split, classification_report(y, pred, zero_division=0, digits=4))
    row = dict(model=name, split=split, depth=depth, leaves=leaves,
               accuracy=report["accuracy"], balanced_accuracy=balanced_accuracy_score(y, pred),
               macro_f1=report["macro avg"]["f1-score"])
    for label in ["0", "1", "weighted avg"]:
        for key, val in report[label].items():
            row[f"{label}_{key}"] = val
    row.update(zip(["TN", "FP", "FN", "TP"], confusion_matrix(y, pred).ravel()))
    if scores is not None:
        row.update(cv_mean=np.mean(scores), cv_std=np.std(scores))
        row.update({f"fold{i+1}": s for i, s in enumerate(scores)})
    return row


def main():
    if sklearn.__version__ != "1.7.2" or not __debug__:
        raise RuntimeError("Dùng scikit-learn 1.7.2, không bật -O")
    raw = pd.read_csv(RAW)
    assert raw.shape == (1500, 11) and not raw.isna().any().any()
    assert not raw.duplicated().any() and not raw.duplicated(FIELDS).any()
    assert set(raw[TARGET]) == {0, 1}
    for col, (lo, hi) in zip(FIELDS, LIMITS):
        assert raw[col].dtype == "int64" and set(raw[col]) == set(range(lo, hi + 1))
    pd.testing.assert_frame_equal(raw[FIELDS + [TARGET]], pd.read_csv(DATA / "recruitment_processed.csv"))
    train, test, y, yt = train_test_split(raw[FIELDS], raw[TARGET], test_size=.2,
                                          random_state=42, stratify=raw[TARGET])
    assert not set(train.index) & set(test.index)
    for key, frame in zip(["X_train", "X_test", "y_train", "y_test"], [train, test, y, yt]):
        pd.testing.assert_frame_equal(pd.DataFrame(frame).reset_index(drop=True),
                                      pd.read_csv(DATA / f"{key}.csv"))
    with TemporaryDirectory() as folder:
        base, opt = replay(Path(folder))
    folds = list(StratifiedKFold(5, shuffle=True, random_state=42).split(train, y))
    params = dict(criterion=["gini", "entropy"], max_depth=[3, 5, 7, 9, None],
                  min_samples_split=[2, 5, 10], min_samples_leaf=[1, 2, 5, 10],
                  class_weight=[None, "balanced"])
    search = GridSearchCV(DecisionTreeClassifier(random_state=42), params, cv=folds,
                          scoring="f1", error_score="raise").fit(train, y)
    results = search.cv_results_
    models = {"Dummy": DummyClassifier(strategy="most_frequent").fit(train, y),
              "Baseline": base, "Optimized": opt}
    for criterion in params["criterion"]:
        idx = max((i for i, p in enumerate(results["params"]) if p["criterion"] == criterion),
                  key=lambda i: results["mean_test_score"][i])
        models[criterion] = DecisionTreeClassifier(random_state=42, **results["params"][idx]).fit(train, y)
        print(criterion, results["params"][idx])
    final = search.best_estimator_
    assert final.get_params() == opt.get_params() == models["entropy"].get_params()
    models["Final"] = final
    all_x = pd.concat([train, test])
    np.testing.assert_array_equal(final.predict(all_x), opt.predict(all_x))
    rows = []
    for name, model in models.items():
        scores = cross_val_score(model, train, y, cv=folds, scoring="f1", error_score="raise")
        tree = isinstance(model, DecisionTreeClassifier)
        for split, x, labels in [("train", train, y), ("test", test, yt)]:
            rows.append(metrics(name, split, labels, model.predict(x),
                                model.get_depth() if tree else None,
                                model.get_n_leaves() if tree else None, scores))
    history = pd.read_csv(DATA / "ket_qua_toi_uu_mo_hinh.csv")
    for key, model in [("baseline", base), ("optimized", opt)]:
        pred, depth, leaves = inspect_old(key, model, all_x)
        record, = [r for _, r in history.iterrows() if all(
            model.get_params()[k] == v for k, v in ast.literal_eval(r.params).items())]
        scores = [record[f"split{i}_test_score"] for i in range(5)]
        for split, labels, part in [("train", y, pred[:len(y)]), ("test", yt, pred[len(y):])]:
            rows.append(metrics(key + "_archive", split, labels, part, depth, leaves, scores))
    OUT.mkdir(exist_ok=True)
    with TemporaryDirectory() as folder:
        candidate = Path(folder) / MODEL.name
        joblib.dump(final, candidate)
        restored = joblib.load(candidate)
        np.testing.assert_array_equal(restored.predict(all_x), final.predict(all_x))
        if MODEL.exists():
            assert sha(candidate) == sha(MODEL), "Giữ nguyên phiên bản đã lưu"
        else:
            with MODEL.open("xb") as f:
                f.write(candidate.read_bytes())
    versions = {m.__name__: m.__version__ for m in [sklearn, joblib, pd, np, scipy, matplotlib]}
    metadata = dict(path=MODEL.relative_to(ROOT).as_posix(), sha256=sha(MODEL),
                    raw_sha256=sha(RAW), python=platform.python_version(), versions=versions,
                    estimator=type(final).__name__, params=final.get_params(), features=FIELDS,
                    dtype="int64", observed_ranges=dict(zip(FIELDS, LIMITS)),
                    education="1-4, original codes, degree names unverified",
                    target=TARGET, labels={"0": "Not Hired", "1": "Hired"},
                    depth=int(final.get_depth()), leaves=int(final.get_n_leaves()),
                    importance=dict(zip(FIELDS, final.feature_importances_)),
                    use="Synthetic academic demo only")
    (OUT / "model_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf8")
    pd.DataFrame(rows).to_csv(OUT / "model_comparison.csv", index=False)


if __name__ == "__main__":
    main()
