
import pandas as pd
import joblib

from pathlib import Path
from sklearn.tree import DecisionTreeClassifier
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
# 2. DOC DU LIEU TRAIN VA TEST
# ==========================================

print("========== 1. DOC DU LIEU ==========")

X_train = pd.read_csv(THU_MUC_DU_LIEU / "X_train.csv")
X_test = pd.read_csv(THU_MUC_DU_LIEU / "X_test.csv")

y_train = pd.read_csv(THU_MUC_DU_LIEU / "y_train.csv").squeeze()
y_test = pd.read_csv(THU_MUC_DU_LIEU / "y_test.csv").squeeze()

print("Doc du lieu thanh cong!")
print("Kich thuoc X_train:", X_train.shape)
print("Kich thuoc X_test:", X_test.shape)
print("Kich thuoc y_train:", y_train.shape)
print("Kich thuoc y_test:", y_test.shape)


# ==========================================
# 3. KHOI TAO MO HINH DECISION TREE
# ==========================================

print("\n========== 2. KHOI TAO MO HINH ==========")

mo_hinh = DecisionTreeClassifier(
    criterion="entropy",
    random_state=42
)

print("Thuat toan: Decision Tree")
print("Tieu chi chia nhanh: Entropy")
print("Random state: 42")


# ==========================================
# 4. HUAN LUYEN MO HINH
# ==========================================

print("\n========== 3. HUAN LUYEN MO HINH ==========")

mo_hinh.fit(X_train, y_train)

print("Huan luyen mo hinh thanh cong!")
print("Do sau cua cay:", mo_hinh.get_depth())
print("So la cua cay:", mo_hinh.get_n_leaves())


# ==========================================
# 5. DU DOAN TREN TAP TRAIN VA TEST
# ==========================================

print("\n========== 4. DU DOAN ==========")

y_du_doan_train = mo_hinh.predict(X_train)
y_du_doan_test = mo_hinh.predict(X_test)

print("Da du doan tren tap Train va Test!")


# ==========================================
# 6. DANH GIA MO HINH
# ==========================================

print("\n========== 5. DANH GIA MO HINH ==========")

# Danh gia tren tap Train
accuracy_train = accuracy_score(y_train, y_du_doan_train)
f1_train = f1_score(y_train, y_du_doan_train)

# Danh gia tren tap Test
accuracy_test = accuracy_score(y_test, y_du_doan_test)
precision_test = precision_score(y_test, y_du_doan_test, zero_division=0)
recall_test = recall_score(y_test, y_du_doan_test, zero_division=0)
f1_test = f1_score(y_test, y_du_doan_test, zero_division=0)

print("\nKet qua tren tap Train:")
print(f"Accuracy: {accuracy_train:.4f}")
print(f"F1-score: {f1_train:.4f}")

print("\nKet qua tren tap Test:")
print(f"Accuracy:  {accuracy_test:.4f}")
print(f"Precision: {precision_test:.4f}")
print(f"Recall:    {recall_test:.4f}")
print(f"F1-score:  {f1_test:.4f}")


# ==========================================
# 7. CONFUSION MATRIX
# ==========================================

print("\n========== 6. CONFUSION MATRIX ==========")

ma_tran_nham_lan = confusion_matrix(
    y_test,
    y_du_doan_test,
    labels=[0, 1]
)

print("Ma tran nham lan:")
print(ma_tran_nham_lan)

print("\nBao cao phan loai:")
print(
    classification_report(
        y_test,
        y_du_doan_test,
        labels=[0, 1],
        target_names=["Khong duoc tuyen", "Duoc tuyen"],
        zero_division=0
    )
)


# ==========================================
# 8. LUU MO HINH
# ==========================================

print("\n========== 7. LUU MO HINH ==========")

duong_dan_mo_hinh = THU_MUC_MO_HINH / "decision_tree_baseline.pkl"

joblib.dump(mo_hinh, duong_dan_mo_hinh)

print("Da luu mo hinh tai:", duong_dan_mo_hinh)


# ==========================================
# 9. TONG KET
# ==========================================

print("\n========== 8. TONG KET ==========")

print("Thuat toan: Decision Tree")
print("Criterion: entropy")
print("So thuoc tinh:", X_train.shape[1])
print("So mau Train:", len(X_train))
print("So mau Test:", len(X_test))
print(f"Accuracy Test: {accuracy_test:.4f}")
print(f"F1-score Test: {f1_test:.4f}")

print("\nHOAN THANH XAY DUNG MO HINH DECISION TREE!")
