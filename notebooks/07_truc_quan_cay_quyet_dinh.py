
import pandas as pd
import matplotlib.pyplot as plt
import joblib

from pathlib import Path
from sklearn.tree import plot_tree

# ==========================================
# 1. KHAI BAO DUONG DAN
# ==========================================

DUONG_DAN_MO_HINH = Path("models/decision_tree_optimized.pkl")
DUONG_DAN_DU_LIEU = Path("data/processed/X_train.csv")
THU_MUC_LUU_ANH = Path("static/images")

THU_MUC_LUU_ANH.mkdir(parents=True, exist_ok=True)

# ==========================================
# 2. DOC MO HINH VA DU LIEU
# ==========================================

print("========== 1. DOC MO HINH ==========")

mo_hinh = joblib.load(DUONG_DAN_MO_HINH)
X_train = pd.read_csv(DUONG_DAN_DU_LIEU)

print("Doc mo hinh thanh cong!")
print("So thuoc tinh:", len(X_train.columns))
print("Ten thuoc tinh:", list(X_train.columns))

# ==========================================
# 3. VE CAY QUYET DINH
# ==========================================

print("\n========== 2. TRUC QUAN CAY QUYET DINH ==========")

ten_thuoc_tinh = list(X_train.columns)
ten_lop = ["Khong duoc tuyen", "Duoc tuyen"]

plt.figure(figsize=(28, 14))

plot_tree(
    mo_hinh,
    feature_names=ten_thuoc_tinh,
    class_names=ten_lop,
    filled=True,
    rounded=True,
    proportion=True,
    max_depth=3,
    fontsize=9
)

plt.title(
    "CAY QUYET DINH PHAN LOAI UNG VIEN TUYEN DUNG\n"
    "(Hien thi 4 tang dau tien)",
    fontsize=16
)

plt.tight_layout()

duong_dan_cay = THU_MUC_LUU_ANH / "cay_quyet_dinh.png"

plt.savefig(
    duong_dan_cay,
    dpi=300,
    bbox_inches="tight"
)

plt.close()

print("Da luu cay quyet dinh:", duong_dan_cay)

# ==========================================
# 4. VE MUC DO QUAN TRONG THUOC TINH
# ==========================================

print("\n========== 3. TRUC QUAN DO QUAN TRONG ==========")

muc_do_quan_trong = pd.DataFrame({
    "Thuoc tinh": ten_thuoc_tinh,
    "Muc do quan trong": mo_hinh.feature_importances_
})

muc_do_quan_trong = muc_do_quan_trong.sort_values(
    by="Muc do quan trong",
    ascending=True
)

plt.figure(figsize=(10, 6))

plt.barh(
    muc_do_quan_trong["Thuoc tinh"],
    muc_do_quan_trong["Muc do quan trong"]
)

plt.xlabel("Muc do quan trong")
plt.ylabel("Thuoc tinh")
plt.title("MUC DO QUAN TRONG CUA CAC THUOC TINH")

plt.tight_layout()

duong_dan_dac_trung = (
    THU_MUC_LUU_ANH / "muc_do_quan_trong.png"
)

plt.savefig(
    duong_dan_dac_trung,
    dpi=300,
    bbox_inches="tight"
)

plt.close()

print("Da luu bieu do:", duong_dan_dac_trung)

# ==========================================
# 5. KET THUC
# ==========================================

print("\n========== 4. HOAN THANH ==========")
print("Do sau cay:", mo_hinh.get_depth())
print("So nut la:", mo_hinh.get_n_leaves())
print("Da tao 2 hinh anh truc quan.")
