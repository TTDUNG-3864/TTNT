
import kagglehub
import os
import shutil

# 1. Tải dataset từ Kaggle
print("Dang tai dataset...")

path = kagglehub.dataset_download(
    "rabieelkharoua/predicting-hiring-decisions-in-recruitment-data"
)

print("Duong dan dataset goc:", path)

# 2. Tao thu muc luu du lieu
thu_muc_dich = "data/raw"
os.makedirs(thu_muc_dich, exist_ok=True)

# 3. Tim cac file CSV trong dataset
danh_sach_csv = []

for ten_file in os.listdir(path):
    if ten_file.lower().endswith(".csv"):
        danh_sach_csv.append(ten_file)

# 4. Kiem tra va sao chep file CSV
if len(danh_sach_csv) == 0:
    print("Khong tim thay file CSV!")
else:
    for ten_file in danh_sach_csv:
        duong_dan_nguon = os.path.join(path, ten_file)
        duong_dan_dich = os.path.join(thu_muc_dich, ten_file)

        shutil.copy2(duong_dan_nguon, duong_dan_dich)

        print("Da sao chep:", ten_file)

print("\nHOAN THANH TAI DU LIEU!")
