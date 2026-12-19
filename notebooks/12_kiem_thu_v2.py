"""Kiểm thử độc lập bản demo và số liệu OOF, không huấn luyện thêm."""
import json
import runpy
from io import BytesIO

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.metrics import confusion_matrix, f1_score
from sklearn.model_selection import StratifiedKFold

from v2_common import ROOT, OUT, F, Y, SEED, data, sha

validate = runpy.run_path(str(ROOT / "notebooks/09_kiem_thu_mo_hinh.py"))["validate"]


def predict(m, frame, meta):
    validate(frame, meta)
    return m.predict(frame)


def main():
    d, test = data()
    meta = json.loads((OUT / "model_metadata_v2.json").read_text(encoding="utf8"))
    path = ROOT / meta["path"]
    assert sha(path) == meta["sha256"] and meta["versions"]["sklearn"] == sklearn.__version__
    model = joblib.load(path)
    assert meta["decision"] == "KEEP V1" and meta["features"] == list(model.feature_names_in_) == F
    assert model.n_features_in_ == 6 and model.get_params() == meta["params"]
    assert model.classes_.tolist() == [0,1] and meta["labels"] == {"0":"Not Hired","1":"Hired"}
    x = pd.concat([d,test])[F]
    assert set(x[F[0]]) == {1,2,3,4} and meta["dtype"] == "int64"
    for c in F:
        assert [x[c].min(), x[c].max()] == meta["observed_ranges"][c]
    before = predict(model, x, meta)
    stream = BytesIO()
    joblib.dump(model, stream)
    stream.seek(0)
    after = predict(joblib.load(stream), x, meta)
    np.testing.assert_array_equal(before, after)
    assert confusion_matrix(test[Y], after[len(d):]).tolist() == [[159,48],[48,45]]
    one = x.iloc[:1]
    cases = [one.iloc[:, :-1], one.iloc[:, ::-1], one.assign(SkillScore="90"),
             one.assign(SkillScore=np.nan), one.iloc[:0], one.assign(Age=20),
             one.assign(ExperienceYears=1.5), one.assign(SkillScore="abc")]
    for c, (lo, hi) in meta["observed_ranges"].items():
        cases.extend([one.assign(**{c:lo-1}), one.assign(**{c:hi+1})])
    for bad in cases:
        try:
            predict(model, bad, meta)
        except ValueError:
            continue
        raise AssertionError("Dữ liệu sai vượt qua kiểm tra")
    err = pd.read_csv(OUT/"error_analysis.csv").set_index("row").loc[d.index]
    results = pd.read_csv(OUT/"nested_cv_results.csv")
    assert len(err) == err.index.nunique() == len(d) and not set(err.index) & set(test.index)
    pd.testing.assert_frame_equal(err[F+[Y]], d[F+[Y]])
    for fold, (_, idx) in enumerate(StratifiedKFold(5, shuffle=True, random_state=SEED).split(d,d[Y]),1):
        b = err.iloc[idx]
        assert b.fold.eq(fold).all()
        for name in ["V1","V2","Control"]:
            row, = results[(results.fold==fold)&(results.model==name)].to_dict("records")
            np.testing.assert_allclose(row["f1"], f1_score(b[Y], b[name]))
            np.testing.assert_array_equal([row[c] for c in ("tn","fp","fn","tp")],
                                          confusion_matrix(b[Y], b[name]).ravel())
    assert "FS08" not in meta["locked"].values()
    assert not results.loc[results.model!="Control","key"].eq("FS08").any()
    print(f"PASS • {len(cases)} invalid inputs • {len(x)} round-trip • {len(err)} OOF • 15 matrices")


if __name__ == "__main__":
    main()
