
import pandas as pd
from pathlib import Path
from sklearn.model_selection import train_test_split

# ==========================================
# 1. KHAI BAO DUONG DAN
# ==========================================

DUONG_DAN_DU_LIEU = Path("data/processed/recruitment_processed.csv")
THU_MUC_LUU = Path("data/processed")

THU_MUC_LUU.mkdir(parents=True, exist_ok=True)


# ==========================================
# 2. DOC DU LIEU
# ==========================================

print("========== 1. DOC DU LIEU ==========")

du_lieu = pd.read_csv(DUONG_DAN_DU_LIEU)

print("Doc du lieu thanh cong!")
print("Kich thuoc du lieu:", du_lieu.shape)


# ==========================================
# 3. TACH THUOC TINH X VA NHAN Y
# ==========================================

print("\n========== 2. TACH X VA Y ==========")

cot_muc_tieu = "HiringDecision"

X = du_lieu.drop(columns=[cot_muc_tieu])
y = du_lieu[cot_muc_tieu]

print("So thuoc tinh dau vao:", X.shape[1])
print("So ban ghi:", len(X))

print("\nDanh sach thuoc tinh X:")
print(list(X.columns))

print("\nPhan bo nhan y:")
print(y.value_counts().sort_index())


# ==========================================
# 4. CHIA TRAIN VA TEST
# ==========================================

print("\n========== 3. CHIA TRAIN VA TEST ==========")

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

print("So ban ghi Train:", len(X_train))
print("So ban ghi Test:", len(X_test))


# ==========================================
# 5. KIEM TRA PHAN BO NHAN
# ==========================================

print("\n========== 4. KIEM TRA PHAN BO NHAN ==========")

print("\nTap Train:")
print(y_train.value_counts().sort_index())
print("\nTy le nhan trong Train (%):")
print(y_train.value_counts(normalize=True).sort_index().mul(100).round(2))

print("\nTap Test:")
print(y_test.value_counts().sort_index())
print("\nTy le nhan trong Test (%):")
print(y_test.value_counts(normalize=True).sort_index().mul(100).round(2))


# ==========================================
# 6. LUU CAC TAP DU LIEU
# ==========================================

print("\n========== 5. LUU DU LIEU ==========")

X_train.to_csv(THU_MUC_LUU / "X_train.csv", index=False)
X_test.to_csv(THU_MUC_LUU / "X_test.csv", index=False)

y_train.to_csv(THU_MUC_LUU / "y_train.csv", index=False, header=True)
y_test.to_csv(THU_MUC_LUU / "y_test.csv", index=False, header=True)

print("Da luu 4 file:")
print("- data/processed/X_train.csv")
print("- data/processed/X_test.csv")
print("- data/processed/y_train.csv")
print("- data/processed/y_test.csv")


# ==========================================
# 7. TONG KET
# ==========================================

print("\n========== 6. TONG KET ==========")

print("Tong so ban ghi:", len(X_train) + len(X_test))
print("Train:", len(X_train), f"({len(X_train) / len(X) * 100:.0f}%)")
print("Test:", len(X_test), f"({len(X_test) / len(X) * 100:.0f}%)")

print("\nHOAN THANH CHIA DU LIEU!")
