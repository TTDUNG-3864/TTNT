# Kiểm định độc lập DecisionTree_Recruitment · Giai đoạn 11–12
Ngày 19/12/2026 · Windows · Python 3.12.10 · SQLite 3.49.1

## 1. Tóm tắt điều hành
**CONDITIONAL READY FOR AI INTEGRATION · 8,78/10.** Có thể bắt đầu tích hợp cục bộ trên interpreter đã kiểm thử. Trước khi bàn giao sang máy khác, cần tái lập môi trường sạch. Đã sửa 3 nhóm High và 3 Medium. Chưa xác nhận lỗi Critical. Không bắt đầu giai đoạn 13.

## 2. Phạm vi
Đọc hợp đồng chung, kiến trúc, kết luận thiết kế, báo cáo triển khai và trình duyệt, đối chiếu mã Flask, SQLite, Jinja, JS, metadata và test. Chỉ dùng dữ liệu mô phỏng, SQLite memory hoặc fixture tạm. Không kiểm định lại nghiên cứu, không huấn luyện hay triển khai. Phần bảo mật giới hạn ở kiểm soát phòng vệ và hồi quy có sẵn.

## 3. Đối chiếu Antigravity
Xác nhận schema 8/8, 11 URL nghiệp vụ, 13 cặp method–path, 18 luồng trên mỗi kích thước, 23 ảnh mới. Thư mục ảnh gốc có 23 tệp. Không tái lập trọn vẹn tuyên bố 103/103 trước sửa. Lỗi duy nhất thuộc test CLI trong challenger, tương ứng core 69/69 và challenger 33/34 theo cách chia cũ. Không xác minh lại lịch sử hai vòng chạy của tác giả.

## 4. Môi trường
Dùng C:\Python312\python.exe. .venv cũ trỏ tới Python315 của máy khác, giữ nguyên. Phiên bản cài thực tế Flask 3.1.3, Werkzeug 3.1.3, Jinja2 3.1.6, click 8.4.2, pytest 9.1.1, Playwright 1.64.1. Sáu phiên bản AI khớp metadata. kagglehub chỉ cần cho notebook tải dữ liệu, chưa cài trên interpreter này.

pip check trước và sau đều exit 1. google-auth-oauthlib 1.2.3 yêu cầu google-auth <2.42.0 nhưng máy có 2.56.3. gTTS 2.5.4 yêu cầu click <8.2 nhưng máy có 8.4.2. Không đổi môi trường dùng chung. Đã tạo venv sạch và thử cài requirements-dev bằng pip --python. Nguồn gói khả dụng không trả bản scikit-learn 1.7.2. Đã dọn venv thử.

## 5. Backend
Bốn blueprint, factory đọc lại DB_PATH và cookie Secure, đăng ký CLI, mở DB theo g và đóng qua teardown. Map khớp từng dòng hợp đồng, loại static, HEAD, OPTIONS. GET không ghi nghiệp vụ. Ghi thành công chuyển hướng 302. ID thiếu hoặc vượt int64 trả 404. Trang lỗi được kiểm tra với 400/401/403/404/500/503. CLI Flask init-db và seed-demo chạy qua test_cli_runner, seed lần hai thêm 0/0/0. Không tự tạo DB lúc khởi động.

## 6. Xác thực, phiên và CSRF
Werkzeug băm mật khẩu. Tài khoản không tồn tại, bị khóa hoặc sai mật khẩu có phản hồi 401 chung. Chưa đo thời gian phản hồi. Truy vấn lại tài khoản cho request động, xóa phiên khi mất hiệu lực. Kiểm thử dịch đồng hồ xác nhận truy cập giờ 7 và 14 thành công, giờ 23 chuyển về login. Giữ cơ chế gia hạn 8 giờ theo request làm mới cookie, kể cả tài nguyên tĩnh. Logout không thu hồi tập trung bản sao cookie. HttpOnly, Lax, Secure mặc định ở Production. Production yêu cầu khóa đủ dài.
Guard đăng nhập chạy trước CSRF trên route bảo vệ. Năm POST kiểm tra một csrf_token với _csrf_token, không sinh khi xác thực. Đổi token sau login. Bộ hồi quy hiện có đạt, chưa xác minh mọi tổ hợp token trên từng route.

## 7. Phân quyền và bảo mật
Test quyền qua HTTP xác nhận HR xóa hồ sơ của mình, nhận 403 với chủ khác hoặc NULL, Admin xóa được hồ sơ HR và NULL. Review giới hạn trường. SQL tham số hóa, LIKE escape, Jinja escape, CSP self, nosniff, DENY, same-origin và no-store cho trang động. Debug tắt. Không phát hiện sử dụng innerHTML hoặc |safe trong phần giao diện kiểm tra. Chưa kiểm chứng độc lập mọi tác động DB sau từng phản hồi 403. Không kết luận an toàn tuyệt đối.

## 8. SQLite và giao dịch
foreign_keys=1, WAL, busy_timeout=5000, CHECK, NOCASE, UNIQUE, FK, CASCADE, SET NULL, timestamp và chỉ mục có kiểm thử. Affinity có thể ép kiểu nên validation vẫn thực hiện trước ghi. Bốn kết nối tranh cùng mã cho một thành công và ba DuplicateCodeError. Khi giữ khóa ghi và giảm timeout của kết nối test xuống 25 ms, POST trả 500 có kiểm soát. Ép lỗi lưu prediction sau suy luận cũng trả 500. Cả hai giữ nguyên số dòng.
Seed Python tạo 2 tài khoản, 10 hồ sơ, 10 nhãn đối chiếu nguồn chuẩn. Ép lỗi ở prediction thứ 5 và lỗi FK trì hoãn tới commit đều đưa ba bảng về rỗng. Seed lại giữ nguyên bản dump sau chỉnh sửa ghi chú và vai trò. Tham số mật khẩu CLI vẫn được hỗ trợ để tương thích, nên dùng prompt ẩn hoặc biến môi trường.

## 9. Validation
EducationLevel 1–4, ExperienceYears 0–15, PreviousCompanies 1–5, ba điểm 0–100. Chuỗi số ASCII sau trim tối đa 20 ký tự. Kiểm tra biên, định dạng, trường thiếu/lặp/thừa, enum, mã trùng và phân trang. Mã gốc đã từ chối NUL, khác cách diễn đạt “loại bỏ” trong báo cáo cũ. Bổ sung từ chối C0/C1 và DEL trước trim, cho phép tab và xuống dòng trong ghi chú. Không suy diễn tên bằng cấp.

## 10. AI Adapter
DataFrame một hàng, sáu cột PascalCase theo metadata, int64, gọi ai_model.validate. Không truyền mã, tên, ghi chú hay thuộc tính bị loại. Đối chiếu DB cho Not Hired=0 và Hired=1, phiên bản, tên file, SHA-256 và pending_review. Predictor vắng trả 503. None trả về, chuỗi, danh sách trống, nhiều phần tử, sai nhãn hoặc exception trả 500, số dòng không đổi. Development và Production đều kiểm tra riêng trên DB tạm, trả 503 và giữ 10/10 dòng. Chỉ test đối chiếu nguồn chuẩn dùng V1, website chưa nạp mô hình.

## 11. Frontend
Kế thừa Jinja, url_for, form POST, flash, dashboard động, lọc, phân trang, xử lý lỗi, skip link, focus modal và drawer. Không thấy DTProtoData, simulateUiFlowPrediction hoặc localStorage trong mã chạy. Nội dung học thuật khớp Accuracy 68%, F1 48,39%, Balanced Accuracy 62,60%, F1 outer CV 51,76% ± 3,34%, sâu 7, 72 lá. FS08 82,71% chỉ đối chứng. Kết quả mô phỏng không đưa xác suất năng lực.

## 12. Browser retest
Một vòng Playwright Chrome 159.0.8154.59, Flask 127.0.0.1 cổng động, exit 0. Luồng 1–17 Testing, luồng 18 Development. Desktop 1440×900 đạt 18/18 (208 request ở 1–17), mobile 390×844 đạt 18/18 (207 request ở 1–17). Không ghi nhận lỗi console, JS, CSP hay HTTP ngoài dự kiến. Kiểm tra DOM tại điểm chụp 1–17 không tràn toàn trang, không trùng ID, một h1, ảnh tải xong. Đã xem tổng quan 23 ảnh, bảng cuộn cục bộ, nút thao tác, modal và drawer hiển thị đúng. Không đo tương phản WCAG. Server và browser đóng qua finally.

[Desktop](ui_audit/screenshots/dashboard_desktop.png) · [Mobile](ui_audit/screenshots/candidates_mobile.png) · [Drawer](ui_audit/screenshots/drawer_mobile.png) · [Modal](ui_audit/screenshots/confirm_mobile.png) · [Development](ui_audit/screenshots/error_503_desktop.png)

## 13. Lỗi và xử lý
| ID | Mức | Vị trí và cách tái hiện | Nguyên nhân, sửa và xác nhận | Trạng thái |
|---|---|---|---|---|
| F1 | High | requirements.txt, README phần Windows. Đối chiếu import và bộ cài | Thiếu web/test và lệnh bỏ qua venv. Tách dependency dev, sửa lệnh, đối chiếu phiên bản cài | FIXED, cài sạch BLOCKED |
| F2 | High | app.py create_app dòng 105. Truyền DB giả có sẵn hoặc DB_PATH khác mặc định | Chỉ so tên mặc định. Kiểm tra đường dẫn chuẩn, dành riêng thư mục mới trước seed. Test factory_requires | FIXED |
| F3 | High | app.py dòng 88. Factory development nhận TESTING ghi đè | Chế độ phụ thuộc dict. Khóa theo lớp cấu hình, test cả Production | FIXED |
| F4 | Medium | database/seed.py dòng 462. Chạy module với stdout cp1252 | In tiếng Việt lỗi sau commit. Dùng thông báo thành công ASCII và ép cp1252 trong test CLI | FIXED |
| F5 | Medium | database/seed.py dòng 234. Seed mật khẩu 129 ký tự hoặc NUL | Seed chấp nhận giá trị login từ chối. Đồng bộ trước transaction, test seed idempotency | FIXED |
| F6 | Medium | validation_service.py dòng 53, app.js dòng 196. Ghi chú chứa U+0001 hoặc số có U+001F đầu chuỗi | Kiểm tra NUL chưa bao quát ký tự điều khiển. Đồng bộ quy tắc trước trim, test HTTP và flow 6 | FIXED |

| Nghi vấn | Kết quả |
|---|---|
| R01, R02 | FIXED F1, F2. Alias đặc biệt chưa thực nghiệm |
| R03 | VERIFIED PASS rollback và seed lại. F4, F5 xử lý riêng |
| R04, R05 | VERIFIED PASS trong các ca phân quyền và CSRF sẵn có |
| R06, R07 | VERIFIED PASS cho NUL và ghi cạnh tranh |
| R08 | FIXED tài liệu phiên trượt, có test |
| R09 | BLOCKED cài sạch |
| R10 | VERIFIED PASS hai viewport Chrome |
| R11 | FIXED F3 |
| R12, R13 | Bổ sung assertion DB và ca lỗi. NOT VERIFIED cho toàn bộ tổ hợp |
| R14 | FIXED hợp đồng dependency, DB tạm, session và validation |

## 14. Kiểm thử bổ sung
11 ca pytest mới gồm 3 ký tự điều khiển, 2 đầu ra predictor, 2 factory/phiên, 3 seed/CLI và 1 ca khóa cùng lỗi ghi. Bổ sung assertion metadata, PRAGMA, mật khẩu, encoding và Playwright flow 6. Không xóa test gốc.

## 15. Trước và sau
| Bộ | Trước | Sau |
|---|---|---|
| Pytest | 103 thu thập, 102 đạt, 1 lỗi, exit 1 | 114 thu thập, 114 đạt, 0 lỗi, exit 0 |
| Skip / xfail | 0 / 0 | 0 / 0 |
| Schema | 8/8 exit 0 | 8/8 exit 0 |
| pip check | exit 1 | exit 1, cùng hai xung đột |

Kiểm tra chọn lọc 6/6. Compile 27 file Python thành công, node --check exit 0. git diff --check không báo lỗi nội dung ở các file tracked đã sửa, Git cảnh báo chuyển LF sang CRLF. Nhiều thư mục chưa được track từ trước, không coi toàn bộ Git diff là thay đổi của lần này.

## 16. Tệp thay đổi
- README.md, requirements.txt, requirements-dev.txt, app.py, database/seed.py, services/validation_service.py, static/js/app.js.
- tests/conftest.py, tests/browser_flask_test.py, tests/test_challenger_probes.py, tests/test_database.py, tests/test_security_and_config.py, tests/test_validation_and_ai.py.
- docs/web_implementation/00_IMPLEMENTATION_CONTRACT.md, báo cáo này và 23 PNG trong codex_review/ui_audit/screenshots. Đổi đích chụp để bảo toàn ảnh gốc.

## 17. AI Freeze
KEEP V1 · CONDITIONAL READY. SHA-256 trước và sau trùng cả bốn giá trị yêu cầu.

| Tệp | SHA-256 |
|---|---|
| decision_tree_entropy_sk172.pkl | a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f |
| recruitment_data.csv | 282faa349f5e6a817c347209502be41212d2eb2b4985bfd5c45ce3308221f68a |
| model_metadata.json | eeb5bcfb127174a0af526fe0b66ddcc04d403ff532e8cd2f3ca5f94ddc779267 |
| ai_model.py | 7f8a28ce0e3d97ac1cf2fb2e9ebafe4cd306f59d6bd2849dd41b0067c2f63d18 |

Không có DB runtime mặc định trước hoặc sau. Mọi thao tác ghi thử dùng fixture. Không sửa notebook, dữ liệu, mô hình, ảnh hay báo cáo gốc. Không commit hoặc push.

## 18. Hạn chế
Chưa cài sạch. Windows từ chối tạo junction và không tạo được symlink. Đã thử đường dẫn tương đối, tương đương, DB có sẵn và DB_PATH tùy chỉnh. Chỉ kiểm tra Chrome, không kiểm thử tấn công, không đo thời gian xác thực hoặc so từng pixel với prototype.

## 19. Tái lập
Dùng PowerShell ở gốc dự án, Python 3.12.10 trong venv mới, Chrome cài sẵn. Cần nguồn gói có các phiên bản đã chốt. Không chạy seed vào DB runtime để tái lập.

~~~powershell
python -m pip install -r requirements-dev.txt
python -m pip check
python -B -X utf8 docs/web_design/database/test_schema.py
python -B -X utf8 -m pytest -p no:cacheprovider -q tests --ignore=tests/browser_flask_test.py --tb=short
node --check static/js/app.js
python -B -X utf8 tests/browser_flask_test.py
~~~

## 20. Điểm và quyết định
| Hạng mục | Trọng số | Điểm /10 | Căn cứ |
|---|---:|---:|---|
| Backend | 15% | 9 | Đủ route và CLI, lỗi khóa trả 500 chung |
| Xác thực và bảo mật | 20% | 8 | Hồi quy đạt, giới hạn tại mục 6–7 |
| SQLite | 15% | 9,5 | Rollback và cạnh tranh đạt, alias chưa đủ |
| Validation và adapter | 15% | 9,5 | Kiểm tra kiểu, nhãn và metadata DB |
| Frontend | 15% | 9 | Hai viewport, một engine |
| Mã nguồn | 5% | 8,5 | Phân lớp rõ, còn lặp điều kiện AI |
| Kiểm thử | 10% | 9 | 114 ca và E2E, còn khoảng trống mục 18 |
| Tái lập | 5% | 6 | Đủ khai báo, cài sạch bị chặn |

Tổng 8,775/10. **CONDITIONAL READY FOR AI INTEGRATION**. Điều kiện để xác nhận tái lập đầy đủ là cài sạch, pip check exit 0 và chạy lại mục 19. Việc nạp V1 thật và kiểm chứng dự đoán trong website là DEFERRED cho giai đoạn 13, cần đối chiếu nhãn chuẩn, metadata và không ghi dở dang khi lỗi.
