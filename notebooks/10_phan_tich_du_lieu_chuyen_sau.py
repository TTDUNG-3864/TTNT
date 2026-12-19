"""Phân tích mô tả trên Train. Không dùng các bảng này để chọn ứng viên."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from sklearn.metrics import mutual_info_score

from v2_common import F, Y, S, SEED, OUT, data, save


def groups(d):
    result = {}
    for col in d.columns.drop(Y):
        if col in (F[0], F[2], "Gender", S):
            result[col] = d[col].astype(str)
        else:
            edges = {F[1]: [-1, 3, 7, 11, 15], "Age": [19, 29, 39, 50],
                     "DistanceFromCompany": [0, 10, 20, 30, 40, 51]}
            result[col] = pd.cut(d[col], edges.get(col, [-1, 20, 40, 60, 80, 100]))
    return result


def main():
    d, _ = data()
    y = d[Y].to_numpy()
    bins = groups(d)
    numeric = [c for c in bins if c not in ("Gender", F[0], S)]
    summary, rates, assoc = [], [], []
    rng = np.random.default_rng(SEED)
    null = [rng.permutation(y) for _ in range(50)]
    for col, labels in bins.items():
        table = pd.crosstab(labels, y)
        overlap = (table / table.sum()).min(axis=1).sum()
        for name, (neg, pos) in table.iterrows():
            rates.append(dict(feature=col, group=str(name), n0=neg, n1=pos, rate=pos/(neg+pos)))
        # MI thô dễ thiên lệch khi nhiều mức. Đối chiếu với MI hoán vị và MI nhóm.
        codes = pd.factorize(labels if col == "DistanceFromCompany" else d[col])[0]
        mi = mutual_info_score(y, codes)
        chance = np.mean([mutual_info_score(p, codes) for p in null])
        assoc.append(dict(feature=col, mi_nats=mi, null_mean=chance, excess=mi-chance,
                          grouped_mi=mutual_info_score(y, pd.factorize(labels)[0]), overlap=overlap))
        if col in numeric:
            for label, s in d.groupby(Y)[col]:
                summary.append(dict(feature=col, label=label, mean=s.mean(), std=s.std(),
                                    q1=s.quantile(.25), median=s.median(), q3=s.quantile(.75)))
    save(summary, "data_analysis")
    save(rates, "label_rates")
    save(assoc, "association")
    cor = []
    for method in ("pearson", "spearman"):
        mat = d[numeric + [Y]].corr(method)
        for i, a in enumerate(numeric):
            for b in mat.columns[i+1:]:
                cor.append(dict(method=method, a=a, b=b, r=mat.loc[a, b]))
    save(cor, "correlations")
    interactions = []
    for a, b in [(F[0], S), (F[0], F[4]), (F[3], F[4])]:
        for (i, j), sub in d.groupby([bins[a], bins[b]], observed=True):
            interactions.append(dict(a=a, b=b, level_a=i, level_b=j, n=len(sub),
                                     hired=sub[Y].sum(), rate=sub[Y].mean()))
    save(interactions, "interactions")
    # Khoảng cách Gower cho sáu trường, học vấn chỉ xét bằng/khác.
    z = d[F[1:]].to_numpy() / np.array([15, 4, 100, 100, 100])
    dist = cdist(z, z, metric="cityblock")
    for c in (F[0], S):
        codes = d[c].to_numpy()
        dist += (codes[:, None] != codes)
        np.fill_diagonal(dist, np.inf)
        near = np.argsort(dist, axis=1, kind="stable")[:, :5]
        if c == F[0]:
            pairs = pd.DataFrame(dict(row=d.index, nearest=d.index[near[:, 0]],
                                      distance=dist.min(axis=1)/6, different=y != y[near[:, 0]],
                                      same_strategy=codes_equal(d[S].to_numpy(), near),
                                      hired_in_5=y[near].sum(axis=1)))
        else:
            pairs["different_with_strategy"] = y != y[near[:, 0]]
    save(pairs, "neighbors")
    fig, axes = plt.subplots(2, 2, figsize=(10, 6), layout="constrained")
    for ax, col in zip(axes.flat, [F[0], S, F[3], F[4]]):
        sub = [r for r in rates if r["feature"] == col]
        ax.bar([r["group"] for r in sub], [100*r["rate"] for r in sub], color="#14796f")
        ax.axhline(y.mean()*100, ls="--", color="#a14216")
        ax.set(title=col, ylim=(0, 85), ylabel="Hired (%)")
        ax.tick_params(axis="x", labelsize=8)
    fig.suptitle("Tỷ lệ Hired trên Train • Nét đứt là mức chung 31%")
    fig.savefig(OUT / "figures/ty_le_nhan.png", dpi=150)
    plt.close(fig)


def codes_equal(values, near):
    return values == values[near[:, 0]]


if __name__ == "__main__":
    main()
