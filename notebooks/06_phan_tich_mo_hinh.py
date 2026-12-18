
import pandas as pd
import joblib

from pathlib import Path
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score
)

# ==========================================
# 1. KHAI BAO DUONG DAN
# ==========================================

THU_MUC_DU_LIEU = Path("data/processed")
DUONG_DAN_MO_HINH = Path("models/decision_tree_optimized.pkl")


# ==========================================
# 2. DOC DU LIEU VA MO HINH
# ==========================================

print("========== 1. DOC DU LIEU VA MO HINH ==========")

X_train = pd.read_csv(THU_MUC_DU_LIEU / "X_train.csv")
X_test = pd.read_csv(THU_MUC_DU_LIEU / "X_test.csv")

y_train = pd.read_csv(
    THU_MUC_DU_LIEU / "y_train.csv"
).squeeze()

y_test = pd.read_csv(
    THU_MUC_DU_LIEU / "y_test.csv"
).squeeze()

mo_hinh = joblib.load(DUONG_DAN_MO_HINH)

print("Doc du lieu thanh cong!")
print("Doc mo hinh thanh cong!")


# ==========================================
# 3. DANH GIA TREN TRAIN VA TEST
# ==========================================

print("\n========== 2. SO SANH TRAIN VA TEST ==========")

du_doan_train = mo_hinh.predict(X_train)
du_doan_test = mo_hinh.predict(X_test)

ket_qua = {
    "Tap du lieu": ["Train", "Test"],
    "Accuracy": [
        accuracy_score(y_train, du_doan_train),
        accuracy_score(y_test, du_doan_test)
    ],
    "Precision": [
        precision_score(y_train, du_doan_train, zero_division=0),
        precision_score(y_test, du_doan_test, zero_division=0)
    ],
    "Recall": [
        recall_score(y_train, du_doan_train, zero_division=0),
        recall_score(y_test, du_doan_test, zero_division=0)
    ],
    "F1-score": [
        f1_score(y_train, du_doan_train, zero_division=0),
        f1_score(y_test, du_doan_test, zero_division=0)
    ]
}

bang_ket_qua = pd.DataFrame(ket_qua)

print(bang_ket_qua.round(4).to_string(index=False))


# ==========================================
# 4. PHAN TICH DO PHUC TAP CUA CAY
# ==========================================

print("\n========== 3. DO PHUC TAP CUA CAY ==========")

print("Do sau cua cay:", mo_hinh.get_depth())
print("So nut la:", mo_hinh.get_n_leaves())
print("So mau Train:", len(X_train))


# ==========================================
# 5. PHAN TICH TAM QUAN TRONG THUOC TINH
# ==========================================

print("\n========== 4. TAM QUAN TRONG THUOC TINH ==========")

muc_do_quan_trong = pd.DataFrame({
    "Thuoc tinh": X_train.columns,
    "Muc do quan trong": mo_hinh.feature_importances_
})

muc_do_quan_trong = muc_do_quan_trong.sort_values(
    by="Muc do quan trong",
    ascending=False
)

print(muc_do_quan_trong.to_string(index=False))

muc_do_quan_trong.to_csv(
    THU_MUC_DU_LIEU / "muc_do_quan_trong_thuoc_tinh.csv",
    index=False
)


# ==========================================
# 6. TONG KET
# ==========================================

print("\n========== 5. TONG KET ==========")

chenh_lech_f1 = (
    f1_score(y_train, du_doan_train, zero_division=0)
    - f1_score(y_test, du_doan_test, zero_division=0)
)

print(f"Chenh lech F1 Train - Test: {chenh_lech_f1:.4f}")

print("\nDa luu muc do quan trong cua cac thuoc tinh.")
print("HOAN THANH PHAN TICH MO HINH!")
