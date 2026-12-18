
import pandas as pd
import joblib

from pathlib import Path
from sklearn.tree import DecisionTreeClassifier
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report
)

# ==========================================
# 1. KHAI BAO DUONG DAN
# ==========================================

THU_MUC_DU_LIEU = Path("data/processed")
THU_MUC_MO_HINH = Path("models")

THU_MUC_MO_HINH.mkdir(parents=True, exist_ok=True)


# ==========================================
# 2. DOC DU LIEU
# ==========================================

print("========== 1. DOC DU LIEU ==========")

X_train = pd.read_csv(THU_MUC_DU_LIEU / "X_train.csv")
X_test = pd.read_csv(THU_MUC_DU_LIEU / "X_test.csv")

y_train = pd.read_csv(
    THU_MUC_DU_LIEU / "y_train.csv"
).squeeze()

y_test = pd.read_csv(
    THU_MUC_DU_LIEU / "y_test.csv"
).squeeze()

print("Doc du lieu thanh cong!")
print("Train:", X_train.shape)
print("Test:", X_test.shape)


# ==========================================
# 3. KHAI BAO CAC CAU HINH THU NGHIEM
# ==========================================

print("\n========== 2. KHAI BAO THAM SO ==========")

mo_hinh_co_so = DecisionTreeClassifier(
    criterion="entropy",
    random_state=42
)

luoi_tham_so = {
    "max_depth": [3, 5, 7, 9, None],
    "min_samples_split": [2, 5, 10],
    "min_samples_leaf": [1, 2, 5, 10],
    "class_weight": [None, "balanced"]
}

so_cau_hinh = 1
for cac_gia_tri in luoi_tham_so.values():
    so_cau_hinh *= len(cac_gia_tri)

print("So cau hinh thu nghiem:", so_cau_hinh)
print("So lan kiem dinh cheo: 5")


# ==========================================
# 4. KHOI TAO GRID SEARCH
# ==========================================

print("\n========== 3. TOI UU MO HINH ==========")

chia_kiem_dinh = StratifiedKFold(
    n_splits=5,
    shuffle=True,
    random_state=42
)

tim_kiem = GridSearchCV(
    estimator=mo_hinh_co_so,
    param_grid=luoi_tham_so,
    scoring="f1",
    cv=chia_kiem_dinh,
    n_jobs=-1,
    refit=True
)

print("Bat dau tim kiem cau hinh tot nhat...")

tim_kiem.fit(X_train, y_train)

print("Da hoan thanh Grid Search!")


# ==========================================
# 5. HIEN THI CAU HINH TOT NHAT
# ==========================================

print("\n========== 4. KET QUA TOI UU ==========")

mo_hinh_tot_nhat = tim_kiem.best_estimator_

print("Tham so tot nhat:")
print(tim_kiem.best_params_)

print(
    "F1-score trung binh tren Cross Validation:",
    round(tim_kiem.best_score_, 4)
)

print("Do sau cua cay:", mo_hinh_tot_nhat.get_depth())
print("So la cua cay:", mo_hinh_tot_nhat.get_n_leaves())


# ==========================================
# 6. DANH GIA TREN TAP TEST
# ==========================================

print("\n========== 5. DANH GIA TREN TAP TEST ==========")

y_du_doan = mo_hinh_tot_nhat.predict(X_test)

accuracy = accuracy_score(y_test, y_du_doan)

precision = precision_score(
    y_test,
    y_du_doan,
    zero_division=0
)

recall = recall_score(
    y_test,
    y_du_doan,
    zero_division=0
)

f1 = f1_score(
    y_test,
    y_du_doan,
    zero_division=0
)

print(f"Accuracy:  {accuracy:.4f}")
print(f"Precision: {precision:.4f}")
print(f"Recall:    {recall:.4f}")
print(f"F1-score:  {f1:.4f}")


# ==========================================
# 7. CONFUSION MATRIX
# ==========================================

print("\n========== 6. CONFUSION MATRIX ==========")

ma_tran = confusion_matrix(
    y_test,
    y_du_doan,
    labels=[0, 1]
)

print(ma_tran)

print("\nBao cao phan loai:")
print(
    classification_report(
        y_test,
        y_du_doan,
        labels=[0, 1],
        target_names=["Khong duoc tuyen", "Duoc tuyen"],
        zero_division=0
    )
)


# ==========================================
# 8. SO SANH VOI MO HINH BAN DAU
# ==========================================

print("\n========== 7. SO SANH MO HINH ==========")

duong_dan_baseline = THU_MUC_MO_HINH / "decision_tree_baseline.pkl"

mo_hinh_ban_dau = joblib.load(duong_dan_baseline)

du_doan_ban_dau = mo_hinh_ban_dau.predict(X_test)

f1_ban_dau = f1_score(
    y_test,
    du_doan_ban_dau,
    zero_division=0
)

print("Mo hinh ban dau:")
print("F1-score:", round(f1_ban_dau, 4))

print("\nMo hinh sau toi uu:")
print("F1-score:", round(f1, 4))

print("\nChenh lech F1-score:", round(f1 - f1_ban_dau, 4))


# ==========================================
# 9. LUU MO HINH TOT NHAT
# ==========================================

print("\n========== 8. LUU MO HINH ==========")

duong_dan_luu = THU_MUC_MO_HINH / "decision_tree_optimized.pkl"

joblib.dump(mo_hinh_tot_nhat, duong_dan_luu)

print("Da luu mo hinh toi uu tai:", duong_dan_luu)


# Luu bang ket qua thu nghiem
ket_qua_tim_kiem = pd.DataFrame(tim_kiem.cv_results_)

ket_qua_tim_kiem = ket_qua_tim_kiem.sort_values(
    by="rank_test_score"
)

ket_qua_tim_kiem.to_csv(
    THU_MUC_DU_LIEU / "ket_qua_toi_uu_mo_hinh.csv",
    index=False
)

print("Da luu bang ket qua Grid Search!")


# ==========================================
# 10. TONG KET
# ==========================================

print("\n========== 9. TONG KET ==========")

print("So mau Train:", len(X_train))
print("So mau Test:", len(X_test))
print("So thuoc tinh:", X_train.shape[1])
print("Do sau cay:", mo_hinh_tot_nhat.get_depth())
print("So la:", mo_hinh_tot_nhat.get_n_leaves())
print(f"Accuracy Test: {accuracy:.4f}")
print(f"F1-score Test: {f1:.4f}")

print("\nHOAN THANH TOI UU MO HINH!")
