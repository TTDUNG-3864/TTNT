"""Đánh giá ghép cặp, khóa lựa chọn trước khi mở Test lịch sử."""
import json
import platform
from collections import Counter

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import scipy
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.inspection import permutation_importance
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import KBinsDiscretizer, OneHotEncoder
from sklearn.tree import DecisionTreeClassifier

from v2_common import F, Y, S, V1, ROOT, OUT, SEED, data, save, sha

# Danh sách cố định trước khi xem kết quả. Mỗi ứng viên chỉ thay một nhóm thiết kế.
DROP = dict(zip(["FS02", "FS03", "FS04", "FS05", "FS06", "FS07"], [F[i] for i in [2,5,0,1,3,4]]))
FS = ["FS01", *DROP]
FE = ["OneHot", "Bins"]
ALPHAS = [0.001, 0.0025, 0.004, 0.006, 0.008, 0.012, 0.016]
PRUNE = {kind + str(i+1): dict(max_depth=depth, min_samples_leaf=leaf, ccp_alpha=a)
         for kind, depth, leaf in [("Post", None, 1), ("Both", 7, 5)]
         for i, a in enumerate(ALPHAS)}
LOCAL = {"Depth5": dict(max_depth=5), "Leaf10": dict(min_samples_leaf=10),
         "Gini": dict(criterion="gini"), "Depth6Leaf8": dict(max_depth=6, min_samples_leaf=8)}
CANDIDATES = FS + FE + list(PRUNE) + list(LOCAL)
FAMILIES = {"FS": FS, "FE": FE, "Prune": list(PRUNE), "V2": CANDIDATES}
COUNTS = Counter()
METRICS = ["accuracy","precision","recall","f1","ba","macro_f1","train_f1","gap","depth","leaves"]


def cols(key):
    return [c for c in F if c != DROP.get(key)] + ([S] if key == "FS08" else [])


def build(key):
    if key == "Dummy":
        return DummyClassifier(strategy="most_frequent")
    params = V1["params"] | PRUNE.get(key, {}) | LOCAL.get(key, {})
    tree = DecisionTreeClassifier(**params)
    if key not in FE:
        return tree
    if key == "OneHot":
        step = OneHotEncoder(sparse_output=False, handle_unknown="ignore")
        columns = F[:1]
    else:
        step = KBinsDiscretizer(n_bins=5, strategy="quantile", encode="ordinal",
                                quantile_method="linear", random_state=SEED)
        columns = F[3:]
    transform = ColumnTransformer([("encode", step, columns)], remainder="passthrough")
    return Pipeline([("transform", transform), ("tree", tree)])


def fit(key, d, stage):
    COUNTS[stage] += 1
    return build(key).fit(d[cols(key)], d[Y])


def scores(y, p):
    tn, fp, fn, tp = map(int, np.bincount(2*np.asarray(y) + p.astype(int), minlength=4))
    f1 = 2*tp / max(2*tp+fp+fn, 1)
    return dict(accuracy=(tp+tn)/len(p), precision=tp/max(1,tp+fp), recall=tp/(tp+fn),
                f1=f1, ba=(tp/(tp+fn)+tn/(tn+fp))/2,
                macro_f1=(f1+2*tn/max(2*tn+fp+fn,1))/2, tn=tn, fp=fp, fn=fn, tp=tp)


def evaluate(m, key, a, b):
    p = m.predict(b[cols(key)])
    stats = scores(b[Y], p)
    tr = scores(a[Y], m.predict(a[cols(key)]))["f1"]
    tree = m[-1] if isinstance(m, Pipeline) else m
    size = {} if key == "Dummy" else dict(depth=tree.get_depth(), leaves=int(tree.get_n_leaves()))
    return stats | dict(train_f1=tr, gap=tr-stats["f1"]) | size, p


def folds(d, k):
    for i, (a, b) in enumerate(StratifiedKFold(k, shuffle=True, random_state=SEED).split(d, d[Y]), 1):
        assert not np.intersect1d(a, b).size
        yield i, d.iloc[a], d.iloc[b]


def choose(d, outer, log):
    result = {}
    splits = list(folds(d, 3))
    for key in CANDIDATES:
        rows = [evaluate(fit(key, a, "inner"), key, a, b)[0] for _, a, b in splits]
        means = {c: np.mean([r[c] for r in rows]) for c in METRICS}
        result[key] = means | dict(sd=np.std([r["f1"] for r in rows]))
        log.append(dict(outer=outer, key=key, **result[key]))
    def select(keys):
        best = max(result[k]["f1"] for k in keys)
        close = [k for k in keys if result[k]["f1"] >= best - .005]
        return min(close, key=lambda k: (result[k]["leaves"], len(cols(k)), k in FE,
                                         -result[k]["ba"], result[k]["sd"], -result[k]["f1"]))
    return {family: select(keys) for family, keys in FAMILIES.items()}


def branch(m, x):
    tree = m[-1] if isinstance(m, Pipeline) else m
    z = m[0].transform(x) if isinstance(m, Pipeline) else x
    names = m[0].get_feature_names_out() if isinstance(m, Pipeline) else x.columns
    t = tree.tree_
    out = []
    for row in np.asarray(z):
        node, rules = 0, []
        while len(rules) < 2 and t.children_left[node] != -1:
            j, threshold = t.feature[node], t.threshold[node]
            left = row[j] <= threshold
            rules.append(f"{names[j]}{'<=' if left else '>'}{threshold:g}")
            node = t.children_left[node] if left else t.children_right[node]
        out.append(" & ".join(rules))
    return out


def summarize(rows, by):
    df = pd.DataFrame(rows)
    agg = df.groupby(by, sort=False)[METRICS].agg(["mean", lambda v: v.std(ddof=0)])
    agg.columns = [k if stat == "mean" else k+"_sd" for k, stat in agg.columns]
    return agg.join(df.groupby(by)[["tn","fp","fn","tp"]].sum()).reset_index()


def nested(d):
    logs, fixed, results, errors, importance = [], [], [], [], []
    for outer, a, b in folds(d, 5):
        choices = choose(a, outer, logs)
        cache = {}
        for key in CANDIDATES + ["FS08", "Dummy"]:
            model = fit(key, a, "outer")
            stats, p = evaluate(model, key, a, b)
            cache[key] = (model, stats, p)
            fixed.append(dict(fold=outer, key=key, **stats))
        err = b.copy()
        err["fold"] = outer
        for name, key in ({"V1":"FS01","Dummy":"Dummy","Control":"FS08"} | choices).items():
            m, stats, p = cache[key]
            results.append(dict(fold=outer, model=name, key=key, **stats))
            if name in ("V1", "V2", "Control"):
                err[name] = p
            if name in ("V1", "V2"):
                err[name+"_branch"] = branch(m, b[cols(key)])
                err[name+"_error"] = np.select([(p==1)&(b[Y]==0),(p==0)&(b[Y]==1)],
                                               ["FP","FN"], default="OK")
        errors.append(err)
        base = cache["FS01"][0]
        perm = permutation_importance(base, b[F], b[Y], scoring="f1", n_repeats=8,
                                      random_state=SEED+outer, n_jobs=1)
        for j, c in enumerate(F):
            importance.append(dict(fold=outer, feature=c, mdi=base.feature_importances_[j],
                                   perm=perm.importances_mean[j], perm_sd=perm.importances_std[j]))
    locked = choose(d, "full", logs)
    save(logs, "inner_selection")
    save(results, "nested_cv_results")
    save(fixed, "candidate_folds")
    err = pd.concat(errors).sort_index().rename_axis("row").reset_index()
    assert len(err) == err.row.nunique() == len(d)
    save(err, "error_analysis")
    imp = pd.DataFrame(importance)
    save(imp, "importance_folds")
    summary = summarize(fixed, "key")
    fs = summary[summary.key.isin(FS+["FS08"])].copy()
    fs["excluded"] = fs.key.map(DROP)
    save(fs, "feature_selection")
    save(summary[summary.key.isin(["FS01"]+FE)], "feature_engineering")
    pruning = summary[summary.key.isin(["FS01", *PRUNE, *LOCAL])].copy()
    pruning["alpha"] = pruning.key.map(lambda k: PRUNE.get(k, {}).get("ccp_alpha",0))
    save(pruning, "pruning_results")
    return locked, summarize(results, "model")


def curves(d, key):
    rows = []
    for fold, a, b in folds(d, 3):
        for n in [160,320,480,640,800]:
            sub = a if n == len(a) else train_test_split(
                a, train_size=n, stratify=a[Y], random_state=SEED)[0]
            for k in dict.fromkeys(["FS01", key]):
                # 100% đã có trong inner CV toàn Train. Tái sử dụng qua bảng lưu ở main.
                if n < len(a):
                    stats, _ = evaluate(fit(k, sub, "curve"), k, sub, b)
                    rows.append(dict(key=k, n=n, fold=fold, **stats))
    last = pd.read_csv(OUT / "inner_selection.csv")
    last = last[(last.outer=="full") & last.key.isin(["FS01", key])]
    mean = pd.DataFrame(rows).groupby(["key","n"])[["train_f1","f1","gap"]].mean().reset_index()
    mean = pd.concat([mean, last.assign(n=800)[mean.columns]]).sort_values(["key","n"])
    save(mean, "learning_curve")
    fig, ax = plt.subplots(figsize=(8, 4.5), layout="constrained")
    for (k, sub), color in zip(mean.groupby("key"), ["#166487","#af4e16"]):
        for col, line, label in [("train_f1","--","Train"),("f1","-","Validation")]:
            ax.plot(sub.n, sub[col], line, marker="o", label=f"{k} · {label}", color=color)
    ax.set(xlabel="Số mẫu huấn luyện mỗi fold", ylabel="F1 Hired",
           title="Đường học • Trung bình 3 fold", xticks=[160,320,480,640,800])
    ax.grid(alpha=.2)
    ax.legend(ncol=2)
    fig.savefig(OUT / "figures/learning_curve.png", dpi=150)
    plt.close(fig)


def main():
    d, test = data()
    locked, comparison = nested(d)
    key = locked["V2"]
    # Ra quyết định bằng kết quả outer, không sửa danh sách hoặc huấn luyện theo Test.
    table = comparison.set_index("model")
    v, w = table.loc["V1"], table.loc["V2"]
    upgrade = bool(key != "FS01" and w.ba >= v.ba-.01 and
                   ((w.f1 >= v.f1+.01 and w.f1_sd <= v.f1_sd+.015) or
                    (w.f1 >= v.f1-.005 and w.leaves <= .75*v.leaves and w.gap <= v.gap-.03)))
    base = joblib.load(ROOT / V1["path"])
    assert base.get_params() == V1["params"] and list(base.feature_names_in_) == F
    candidate = fit(key, d, "final")
    curves(d, key)
    historical = []
    for name, m, k in [("V1",base,"FS01"),("V2",candidate,key)]:
        stats, _ = evaluate(m, k, d, test)
        historical.append(dict(model=name, **stats))
    save(pd.concat([comparison.assign(split="outer"), pd.DataFrame(historical).assign(split="historical")]),
         "model_comparison_v1_v2")
    print("Full strategy rates", pd.concat([d,test]).groupby(S)[Y].mean().to_dict())
    target = ROOT / V1["path"]
    chosen, model = ("FS01",base)
    if upgrade:
        chosen, model = key, candidate
        target = ROOT / "models/v2/decision_tree_v2.pkl"
        target.parent.mkdir(exist_ok=True)
        if not target.exists():
            with target.open("xb") as file:
                joblib.dump(model, file)
    features = cols(chosen)
    assert set(features) <= set(F)
    restored = joblib.load(target)
    x = pd.concat([d,test])[features]
    np.testing.assert_array_equal(model.predict(x), restored.predict(x))
    tree = model[-1] if isinstance(model, Pipeline) else model
    meta = V1 | dict(path=target.relative_to(ROOT).as_posix(), sha256=sha(target),
                     decision="UPGRADE TO V2" if upgrade else "KEEP V1", selected=chosen,
                     locked=locked, fits=dict(COUNTS), seed=SEED, python=platform.python_version(),
                     versions={m.__name__: m.__version__ for m in [sklearn,joblib,pd,np,scipy,matplotlib]},
                     features=features, observed_ranges={c:V1["observed_ranges"][c] for c in features},
                     estimator=type(model).__name__, params=tree.get_params(), depth=int(tree.get_depth()),
                     leaves=int(tree.get_n_leaves()), v2_params=build(key).get_params(deep=False)
                     if key not in FE else str(build(key)), transform=str(model[0]) if chosen in FE else None)
    names = model[0].get_feature_names_out() if chosen in FE else features
    meta["importance"] = dict(zip(names, tree.feature_importances_))
    (OUT/"model_metadata_v2.json").write_text(json.dumps(meta, indent=2), encoding="utf8")
    print(locked, meta["decision"], COUNTS, sum(COUNTS.values()))


if __name__ == "__main__":
    main()
