
import pandas as pd
import numpy as np
import os

# ==========================================
# 1. TIM VA DOC FILE CSV
# ==========================================

thu_muc_du_lieu = "data/raw"

danh_sach_file = [
    ten_file for ten_file in os.listdir(thu_muc_du_lieu)
    if ten_file.lower().endswith(".csv")
]

if len(danh_sach_file) == 0:
    raise FileNotFoundError("Khong tim thay file CSV trong data/raw!")

if len(danh_sach_file) > 1:
    raise ValueError(
        "Co nhieu file CSV. Hay chi de lai file dataset can khao sat "
        "trong data/raw hoac chon file cu the."
    )

duong_dan_file = os.path.join(
    thu_muc_du_lieu,
    danh_sach_file[0]
)

print("File du lieu:", duong_dan_file)

# Thu doc voi cac bang ma pho bien
du_lieu = None

for ma_hoa in ["utf-8", "utf-8-sig", "latin1"]:
    try:
        du_lieu = pd.read_csv(
            duong_dan_file,
            encoding=ma_hoa
        )
        print("Doc file thanh cong voi encoding:", ma_hoa)
        break
    except UnicodeDecodeError:
        continue

if du_lieu is None:
    raise ValueError("Khong the doc file CSV!")

# ==========================================
# 2. KICH THUOC DU LIEU
# ==========================================

print("\n========== 1. KICH THUOC DU LIEU ==========")

so_dong, so_cot = du_lieu.shape

print("So dong:", so_dong)
print("So cot:", so_cot)

# ==========================================
# 3. DANH SACH THUOC TINH
# ==========================================

print("\n========== 2. DANH SACH THUOC TINH ==========")

for vi_tri, ten_cot in enumerate(du_lieu.columns, start=1):
    print(f"{vi_tri}. {ten_cot}")

# ==========================================
# 4. KIEU DU LIEU
# ==========================================

print("\n========== 3. KIEU DU LIEU ==========")

print(du_lieu.dtypes)

# ==========================================
# 5. KIEM TRA DU LIEU THIEU
# ==========================================

print("\n========== 4. DU LIEU THIEU ==========")

du_lieu_thieu = du_lieu.isnull().sum()

ty_le_thieu = (
    du_lieu.isnull().mean() * 100
).round(2)

bang_thieu = pd.DataFrame({
    "So_luong_thieu": du_lieu_thieu,
    "Ty_le_thieu_%": ty_le_thieu
})

print(bang_thieu)

# ==========================================
# 6. KIEM TRA BAN GHI TRUNG LAP
# ==========================================

print("\n========== 5. BAN GHI TRUNG LAP ==========")

so_ban_ghi_trung = du_lieu.duplicated().sum()

print("So ban ghi trung lap:", so_ban_ghi_trung)

# ==========================================
# 7. THONG KE DU LIEU SO
# ==========================================

print("\n========== 6. THONG KE THUOC TINH SO ==========")

print(du_lieu.describe().T)

# ==========================================
# 8. THONG KE THUOC TINH PHAN LOAI
# ==========================================

print("\n========== 7. THONG KE THUOC TINH PHAN LOAI ==========")

cot_phan_loai = du_lieu.select_dtypes(
    include=["object", "category", "bool"]
).columns

for ten_cot in cot_phan_loai:
    print(f"\nThuoc tinh: {ten_cot}")
    print(du_lieu[ten_cot].value_counts(dropna=False).head(20))


# ==========================================
# 9. PHAN BO NHAN HIRING DECISION
# ==========================================

print("\n========== 8. PHAN BO HIRING DECISION ==========")

cot_muc_tieu = "HiringDecision"

if cot_muc_tieu in du_lieu.columns:

    print("Cot muc tieu:", cot_muc_tieu)

    print("\nSo luong tung nhan:")
    print(du_lieu[cot_muc_tieu].value_counts().sort_index())

    print("\nTy le tung nhan (%):")
    print(
        du_lieu[cot_muc_tieu]
        .value_counts(normalize=True)
        .sort_index()
        .mul(100)
        .round(2)
    )

else:
    print("Khong tim thay cot HiringDecision!")


# ==========================================
# 10. KIEM TRA NGOAI LE BANG IQR
# ==========================================

print("\n========== 9. KIEM TRA GIA TRI NGOAI LE ==========")

cot_so = du_lieu.select_dtypes(
    include=[np.number]
).columns

for ten_cot in cot_so:

    q1 = du_lieu[ten_cot].quantile(0.25)
    q3 = du_lieu[ten_cot].quantile(0.75)

    iqr = q3 - q1

    gioi_han_duoi = q1 - 1.5 * iqr
    gioi_han_tren = q3 + 1.5 * iqr

    so_ngoai_le = (
        (du_lieu[ten_cot] < gioi_han_duoi) |
        (du_lieu[ten_cot] > gioi_han_tren)
    ).sum()

    print(
        f"{ten_cot}: {so_ngoai_le} gia tri "
        f"ngoai le theo IQR"
    )

# ==========================================
# 11. XEM MOT SO BAN GHI DAU TIEN
# ==========================================

print("\n========== 10. 5 BAN GHI DAU TIEN ==========")

print(du_lieu.head())

# ==========================================
# 12. TONG KET
# ==========================================

print("\n========== HOAN THANH KHAO SAT DU LIEU ==========")

print("Tong so dong:", so_dong)
print("Tong so cot:", so_cot)
print("So ban ghi trung lap:", so_ban_ghi_trung)
print("So cot co du lieu thieu:", (du_lieu.isnull().sum() > 0).sum())

print("\nChua thay doi hay xoa bat ky du lieu nao.")


# ==========================================
# 13. KIEM TRA GIA TRI MA HOA
# ==========================================

print("\n========== 11. KIEM TRA GIA TRI MA HOA ==========")

cac_cot_phan_loai = [
    "Gender",
    "EducationLevel",
    "RecruitmentStrategy",
    "HiringDecision"
]

for ten_cot in cac_cot_phan_loai:

    print(f"\nThuoc tinh: {ten_cot}")

    print(
        du_lieu[ten_cot]
        .value_counts(dropna=False)
        .sort_index()
    )

# ==========================================
# 14. KIEM TRA KHOANG GIA TRI
# ==========================================

print("\n========== 12. KHOANG GIA TRI CAC THUOC TINH ==========")

for ten_cot in du_lieu.columns:

    print(
        f"{ten_cot}: "
        f"Min = {du_lieu[ten_cot].min()}, "
        f"Max = {du_lieu[ten_cot].max()}, "
        f"So gia tri khac nhau = {du_lieu[ten_cot].nunique()}"
    )
