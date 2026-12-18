
import pandas as pd
from pathlib import Path

# ==========================================
# 1. KHAI BAO DUONG DAN
# ==========================================

DUONG_DAN_DU_LIEU_GOC = Path("data/raw/recruitment_data.csv")
DUONG_DAN_DU_LIEU_XU_LY = Path("data/processed")

# Tao thu muc neu chua ton tai
DUONG_DAN_DU_LIEU_XU_LY.mkdir(parents=True, exist_ok=True)


# ==========================================
# 2. DOC DU LIEU GOC
# ==========================================

print("========== 1. DOC DU LIEU ==========")

du_lieu = pd.read_csv(DUONG_DAN_DU_LIEU_GOC)

print("Doc du lieu thanh cong!")
print("Kich thuoc ban dau:", du_lieu.shape)


# ==========================================
# 3. LUA CHON THUOC TINH
# ==========================================

print("\n========== 2. CHON THUOC TINH ==========")

danh_sach_thuoc_tinh = [
    "EducationLevel",
    "ExperienceYears",
    "PreviousCompanies",
    "InterviewScore",
    "SkillScore",
    "PersonalityScore"
]

cot_muc_tieu = "HiringDecision"

# Kiem tra cac cot co ton tai hay khong
cac_cot_can_thiet = danh_sach_thuoc_tinh + [cot_muc_tieu]

for ten_cot in cac_cot_can_thiet:
    if ten_cot not in du_lieu.columns:
        raise ValueError(f"Khong tim thay cot: {ten_cot}")

# Tao bo du lieu moi
du_lieu_moi = du_lieu[cac_cot_can_thiet].copy()

print("Cac thuoc tinh dau vao:")
for ten_cot in danh_sach_thuoc_tinh:
    print("-", ten_cot)

print("Nhan muc tieu:", cot_muc_tieu)
print("Kich thuoc sau khi chon:", du_lieu_moi.shape)


# ==========================================
# 4. KIEM TRA DU LIEU SAU KHI CHON
# ==========================================

print("\n========== 3. KIEM TRA DU LIEU ==========")

print("\nSo luong gia tri thieu:")
print(du_lieu_moi.isnull().sum())

print("\nSo ban ghi trung lap:")
print(du_lieu_moi.duplicated().sum())

print("\nKieu du lieu:")
print(du_lieu_moi.dtypes)

print("\nPhan bo nhan muc tieu:")
print(du_lieu_moi[cot_muc_tieu].value_counts().sort_index())


# ==========================================
# 5. LUU DU LIEU DA XU LY
# ==========================================

print("\n========== 4. LUU DU LIEU ==========")

duong_dan_luu = DUONG_DAN_DU_LIEU_XU_LY / "recruitment_processed.csv"

du_lieu_moi.to_csv(duong_dan_luu, index=False, encoding="utf-8-sig")

print("Da luu du lieu tai:", duong_dan_luu)


# ==========================================
# 6. TONG KET
# ==========================================

print("\n========== 5. TONG KET ==========")

print("So ban ghi:", len(du_lieu_moi))
print("So thuoc tinh dau vao:", len(danh_sach_thuoc_tinh))
print("So nhan muc tieu:", 1)
print("Tong so cot:", len(du_lieu_moi.columns))

print("\n5 ban ghi dau tien:")
print(du_lieu_moi.head())

print("\nHOAN THANH TIEN XU LY DU LIEU!")
