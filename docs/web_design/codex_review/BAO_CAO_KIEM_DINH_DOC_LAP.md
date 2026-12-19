# Kiểm định độc lập thiết kế website DecisionTree_Recruitment

**19/12/2026 · Giai đoạn 07–10 · DESIGN READY · 9,14/10 sau sửa**

## I. Tóm tắt điều hành

Có thể bắt đầu lập trình từ giai đoạn 11. Antigravity đã chọn đúng kiến trúc cho đồ án, tách trạng thái HR khỏi nhãn, bảo toàn sáu đặc trưng và tổ chức đủ bảy trang chức năng. Phát hiện **17 nhóm lỗi**, gồm 0 Critical, 7 High, 8 Medium, 2 Low. Đã xử lý cả 17 trong phạm vi thiết kế. Hai lỗi giao diện xuất hiện trong quá trình sửa và đã qua kiểm tra lại. Không quy toàn bộ lỗi cho bản gốc.

Đã chạy SQLite trong RAM, đối chiếu 10 hồ sơ với mô hình thật và kiểm tra Chrome trên hai kích thước màn hình. Trạng thái AI vẫn là **KEEP V1 · CONDITIONAL READY**. Quyết định ở đây chỉ cho phép bắt đầu lập trình website demo học thuật. Chưa có nghiệm thu tích hợp Flask hoặc cơ sở để dùng cho quyết định tuyển dụng thật.

## II. Phạm vi và phương pháp

- Đọc có trọng tâm `1.txt`, `README.md`, `ai_model.py`, `models/model_metadata.json`, hai báo cáo `BAO_CAO_TONG_HOP_MO_HINH_AI.md` và `BAO_CAO_HOP_NHAT_VA_DON_DEP.md`. Đối chiếu CSV so sánh, đường học và cấu hình vẽ trong notebook 07, không chạy nghiên cứu.
- Kiểm tra sáu tài liệu trong `docs/web_design`, schema, seed, test gốc, tất cả 8 HTML, 2 CSS, 2 JS và 4 PNG của prototype. Đọc báo cáo `ui_audit/BROWSER_TEST_REPORT.md`, đếm và giữ 16 ảnh gốc. Không thấy script chạy browser gốc trong hai thư mục thiết kế.
- Dùng Git, SHA-256, Python 3.12.10, SQLite 3.49.1, BeautifulSoup, Node.js 24.19.0, Playwright 1.64.1 và Chrome 159.0.8154.59. Kiểm tra tĩnh, chạy thí nghiệm lỗi có kiểm soát trong RAM, xem ảnh, sửa và chạy lại. Chi tiết ở [biên bản kiểm thử](BROWSER_RETEST.md).
- Git đã có thay đổi ở README, requirements, notebooks và tệp CSV cũ bị xóa từ trước. `docs/`, `prototype/` và nhiều tệp AI chưa được theo dõi. So sánh cả hash trước/sau vì Git diff không bao phủ tệp mới. Không stage, commit, push, cài thư viện hay thay đổi môi trường.

## III. Shared Contract và nghiệp vụ

`00_SHARED_CONTRACT.md` là chuẩn triển khai. 8 yêu cầu bắt buộc gồm FR-01 đến FR-07 và FR-09. FR-08 là Should, prototype đã có. Đối chiếu với 9 use case, BR-01…11, AC-01…09 và bản đồ FR trong báo cáo bàn giao. Không bổ sung xử lý hàng loạt hay nghiệp vụ cho người ứng tuyển.

| Quyền của người dùng đang hoạt động | HR | Admin |
|---|---|---|
| Xem Dashboard, phân tích, tìm kiếm, tạo và xem hồ sơ | Tất cả | Tất cả |
| Sửa trạng thái và ghi chú | Tất cả | Tất cả |
| Sửa sáu đầu vào hoặc đổi nhãn đã lưu | Không | Không |
| Xóa hồ sơ | Chỉ hồ sơ mình tạo | Tất cả, gồm chủ sở hữu NULL |
| Khôi phục toàn bộ mẫu trong prototype | Không | Có, sau xác nhận |

Chọn SQL làm chuẩn cho 10 mẫu. Chọn duy nhất mã theo ASCII không phân biệt hoa thường vì JS đã tìm và chặn trùng theo cách này. Chọn 6 dòng/trang theo UI và prototype. Trạng thái gồm `pending_review`, `reviewed`, `shortlisted` và `rejected_manual`. Tạo mới luôn chờ xét, kể cả khi nhãn là Hired.

Đã so tên, thứ tự và miền giữa metadata, form, JS, SQL và hợp đồng. Dùng EducationLevel 1–4, ExperienceYears 0–15, PreviousCompanies 1–5, InterviewScore, SkillScore và PersonalityScore 0–100. Chỉ nhận mã học vấn gốc. Tên, mã, ghi chú và các cột loại bỏ không vào DataFrame.

## IV. Kiến trúc và hợp đồng HTTP

Modular Monolith, Flask Application Factory và bốn Blueprint phù hợp ứng dụng cục bộ. Controller kiểm tra request và điều phối phản hồi, service xử lý nghiệp vụ, repository chịu trách nhiệm truy vấn và giao dịch. Factory nạp model một lần cho mỗi ứng dụng. Truyền model từ controller qua service, tránh import ngược `app.py`. Đã chạy EXPLAIN cho các câu SQL mẫu trong thiết kế và thử KPI ở hai trạng thái có và không có hồ sơ.

Hai bảng route khớp **11 đường dẫn, 13 cặp method–path**, gồm 5 POST. Đã đối chiếu tài liệu, chưa chạy HTTP Flask. Trong bảng dưới, `<id>` viết tắt của `<int:candidate_id>`. Thiếu phiên trên route bảo vệ trả 302 về login trước khi kiểm tra CSRF. Khi có yêu cầu kiểm token, sai hoặc thiếu trả 403. Lỗi nội bộ khác trả 500 chung.

| Route | Luồng đã chốt |
|---|---|
| GET / | 302 đến dashboard hoặc login theo phiên hoạt động |
| GET, POST /login | 200 form, POST đúng 302 dashboard, sai hoặc khóa 401 chung |
| POST /logout | Xóa phiên, 302 login |
| GET /dashboard | 200, KPI và 5 hồ sơ gần nhất |
| GET, POST /candidates/new | 200 form, sai hoặc trùng mã 400, lỗi AI/DB 500, thành công 302 đến kết quả |
| GET /candidates/<id>/result | 200 hoặc 404 |
| GET /candidates | 200, query sai 400, tìm theo mã hoặc tên và hai bộ lọc |
| GET /candidates/<id> | 200 hoặc 404 |
| POST /candidates/<id>/review | Trạng thái hoặc ghi chú sai 400, thiếu hồ sơ 404, thành công 302 chi tiết |
| POST /candidates/<id>/delete | Thiếu hồ sơ 404, sai quyền 403, thành công 302 danh sách |
| GET /model-analysis | 200 chỉ đọc, dùng ảnh tĩnh |

`load_model()` kiểm phiên bản sklearn, SHA-256, loại estimator, tham số, tên và thứ tự cột, classes. `validate(frame, meta=META)` yêu cầu DataFrame không rỗng, đúng cột, dtype int64 và miền. Thành công không trả dữ liệu. `predict(model, frame)` tự validate và trả `list[str]`. Đã nhận `["Not Hired"]` với UV-0001. Một hồ sơ yêu cầu danh sách đúng một nhãn hợp lệ. Lấy phần tử đầu làm label_text và ánh xạ Not Hired → 0, Hired → 1. Lỗi nạp dừng khởi động. Lỗi suy luận dừng trước giao dịch. Cấm tự suy luận thay, nạp pickle cũ hoặc huấn luyện trong Flask.

## V. SQLite

`python -B -X utf8 docs/web_design/database/test_schema.py` đạt **5/5** ở bản gốc và **8/8** sau bổ sung, exit 0. PRAGMA integrity_check trả ok. Schema có 3 bảng, 4 index tường minh, khóa chính, UNIQUE, NOT NULL, CHECK chéo mã và chữ, thời gian UTC, CASCADE, SET NULL, không trigger. Bật foreign_keys cho từng kết nối. Cập nhật updated_at tường minh khi sửa.

| Bằng chứng | Kết quả |
|---|---|
| Bộ gốc | Cấu trúc, seed, CRUD, biên, FK, truy vấn tìm kiếm và thống kê đều đạt. |
| Lỗi một dự đoán khi nạp seed | Trước sửa, thay một nhãn trong RAM để tạo lỗi CHECK rồi rollback vẫn còn 10 hồ sơ thiếu dự đoán. Sau sửa, cả 3 bảng còn 0 dòng. |
| Lỗi dự đoán khi thêm mới | INSERT hồ sơ thành công rồi sai cặp 0/Hired. Rollback giữ 10 hồ sơ và 10 dự đoán ban đầu, LEFT JOIN không có dòng thiếu, foreign_key_check rỗng. |
| Affinity, mã, chủ sở hữu | SQLite lưu cả 2.0, chuỗi 2.0, 2e0 và chuỗi 2 có khoảng trắng thành integer 2. Chặn NULL, chuỗi rỗng, khoảng trắng, 2.5, ngoài miền và mã trùng khác hoa thường. |
| KPI | 10 hồ sơ, 5 Hired và 5 Not Hired, bốn trạng thái 3/3/2/2. Xóa hết trong savepoint thu được 7 số 0 rồi hoàn tác. |

UNIQUE chỉ giới hạn tối đa một dự đoán. Ghi đủ hai dòng phụ thuộc transaction. Backend kiểm chuỗi số trước chuyển kiểu, không dùng typeof thay thế. So khớp tất cả trường chung của 10 mẫu giữa SQL và JS, bao gồm ghi chú, thời gian, nhãn và chủ sở hữu. UV-0005, UV-0008, UV-0010 thuộc admin_demo, bảy mẫu khác thuộc hr_demo. Chạy module chính thức cho **10/10 nhãn khớp**.

## VI. Bảo mật theo giai đoạn

Prototype có kiểm tra phiên demo, quyền thao tác, escape văn bản, xác nhận xóa và kiểm tra dữ liệu lưu. Đã chạy với CSP do server thử nghiệm cấp. Người sử dụng vẫn kiểm soát localStorage. Mật khẩu minh họa chỉ cần không rỗng. Đây không phải cơ chế xác thực tin cậy.

**DEFERRED TO IMPLEMENTATION** — nghiệm thu các điều kiện sau bằng Flask test client và E2E tích hợp trong giai đoạn 11–15.

- Tạo tài khoản bằng CLI dùng mật khẩu riêng và Werkzeug hash, không dùng hai placeholder trong seed để đăng nhập. Không ghi mật khẩu hoặc token vào log. SECRET_KEY lấy từ môi trường theo cấu hình đã chốt.
- Xóa phiên cũ, đổi token sau login, xóa phiên khi logout. Kiểm tra tài khoản và vai trò từ DB mỗi request bảo vệ, xử lý khóa hoặc xóa tài khoản. Kiểm thử phiên 8 giờ, HttpOnly, SameSite=Lax và Secure trên HTTPS.
- Helper `csrf_token()` tạo hoặc lấy `session["_csrf_token"]`. Xác minh trường `csrf_token` trên cả năm POST, từ chối sai hoặc thiếu. Kiểm tra quyền tại server trước khi xóa, kể cả hồ sơ không còn chủ.
- Dùng SQL tham số hóa, escape ký tự đặc biệt của LIKE, chuẩn hóa chữ Việt ở cả hai phía. Bật Jinja autoescape, kiểm tra lại enum, miền, độ dài và trường lặp. Nghiệm thu CSP, nosniff, chống nhúng khung, Referrer-Policy, lỗi thân thiện, tắt debugger.

## VII. Code review prototype

Kiểm tĩnh liên kết và tài nguyên, thuộc tính ARIA tham chiếu ID, tên trường, nút và heading. Hai tệp JS qua Node --check. Kiểm tra form khi rời ô số và gửi, không ghi khi lỗi, tránh submit lặp, tìm và lọc kết hợp, xác nhận thao tác, cập nhật độc lập, reload và quay lại sau logout. Hồ sơ thiếu mã hoặc mã lạ không rơi về hồ sơ mặc định. Không thay dữ liệu hỏng bằng seed âm thầm. Admin mới được chủ động khôi phục. Bộ nhớ cũ hợp lệ được chuẩn hóa chủ sở hữu mẫu khi đọc, giữ ghi chú và trạng thái.

V1 có 1.500 mẫu tổng hợp, 1.035 nhãn 0 và 465 nhãn 1. Xác nhận mô hình sâu 7, 72 lá, gốc EducationLevel ≤ 2,5. Đối chiếu 6 importance, 4 dòng chỉ số chính V1/V2 và ma trận với metadata và CSV. Test lịch sử 300 mẫu có Accuracy 68,00%, F1 48,39%, BA 62,60%, TN/FP/FN/TP 159/48/48/45. V1 cố định trên 5 fold Train có F1 51,76% ± 3,34 điểm phần trăm, V2 49,79% ± 5,19. FS08 82,71% chỉ là đối chứng có RecruitmentStrategy. Bốn PNG trùng từng byte với ảnh nguồn. Ảnh cây minh họa bốn tầng đầu theo script 07. Không nạp lại pickle cũ để tái tạo ảnh.

## VIII. Browser test và visual audit

Kết quả cuối **30/30 desktop, 32/32 mobile**. Mỗi viewport 178 request nội bộ, không thấy lỗi console, pageerror, HTTP từ 400 hoặc request thất bại. Kiểm đủ 7 trang chức năng và điểm vào. Không tràn ngang toàn trang ở các trạng thái chụp. Vùng bảng vẫn cần cuộn ngang trên mobile. Đã quan sát ảnh, đối chiếu mẫu gốc, sửa nút co chữ và va chạm giữa skip link với nút menu. [Xem nhật ký 3 lượt và 17 ảnh cuối](BROWSER_RETEST.md). Các server thử nghiệm đã dừng.

## IX. Danh sách lỗi

Mỗi dòng là một nhóm nguyên nhân. FIXED ở tài liệu nghĩa là đã sửa đặc tả và kiểm tra chéo. Việc kiểm tra triển khai thuộc mục VI.

| ID | Mức độ | File/vị trí | Lỗi | Nguyên nhân | Cách sửa và xác nhận | Trạng thái |
|---|---|---|---|---|---|---|
| H01 | HIGH | 00, 01, 02 · FR-05 | Đầu ra AI được mô tả vừa số vừa chuỗi | Nhầm kết quả module với mã DB | Chốt list[str], kiểm một phần tử và ánh xạ. 10 nhãn đạt | FIXED |
| H02 | HIGH | 00–02 · login, session | Hai tên khóa CSRF, lưu role và phản hồi khóa mâu thuẫn | Các luồng mô tả phiên khác nhau | Thống nhất _csrf_token, user_id, 401 chung và thứ tự guard. So lại 5 POST | FIXED |
| H03 | HIGH | app.js, data.js · shell | Truy cập trực tiếp có thể nhận vai HR | Dự phòng HR khi thiếu phiên | Kiểm tra phiên demo, xử lý Back và phiên lỗi. Chrome đạt | FIXED |
| H04 | HIGH | candidates.html, app.js, data.js | HR có thể reset toàn kho, thao tác xóa thiếu kiểm tra lại | Dựa vào trạng thái nút | Admin mới reset, kiểm tra chủ lúc xác nhận. Thử HR và Admin đạt | FIXED |
| H05 | HIGH | data.js, app.js · persistence | Dữ liệu hỏng bị thay, lỗi ghi vẫn có thể báo thành công | Chỉ kiểm mảng, bỏ qua ngoại lệ | Kiểm cấu trúc, giữ dữ liệu cũ, chặn ghi và chuyển trang. Thử 4 dạng hỏng và lỗi ghi đạt | FIXED |
| H06 | HIGH | seed_demo.sql, test_schema.py | Seed dở dang khi nhãn lỗi | Ba INSERT không có giao dịch chung | BEGIN/COMMIT và rollback phía gọi. Từ 10 dòng mồ côi về 0 | FIXED |
| H07 | HIGH | schema.sql, 00–04, app.js | Mã khác hoa thường có thể trùng, cú pháp số chưa thống nhất | UNIQUE mặc định khác so sánh JS, tài liệu cho nhiều regex | NOCASE, CHECK mã, quy tắc chữ số. Kiểm SQL và form đạt | FIXED |
| M01 | MEDIUM | data.js, 00, 01, 03, báo cáo | UV-0010 sai chủ, ghi chú và giờ mẫu khác SQL | Hai bộ mẫu độc lập | Đồng bộ theo SQL. So 10/10 dòng và khóa xóa HR | FIXED |
| M02 | MEDIUM | 00, 02, 03, schema, test | Đánh đồng UNIQUE với đúng một dự đoán, chưa rõ ép kiểu | Thiếu ca thất bại giữa hai INSERT | Sửa ERD, quy định transaction, thử rollback và affinity đạt | FIXED |
| M03 | MEDIUM | 8 HTML, app.js, app.css | CSP dự kiến chặn chuyển trang, style và favicon | Inline và data URI | Dùng tệp ngoài, progress và SVG cục bộ. Chrome với CSP không báo lỗi | FIXED |
| M04 | MEDIUM | app.js · detail/result | Thiếu mã hiển thị hồ sơ khác | Fallback dòng đầu hoặc UV-0001 | Báo không tìm thấy. Thử thiếu và sai mã đạt | FIXED |
| M05 | MEDIUM | dashboard, candidates, candidate_new, app.js | Nhãn mới dễ bị hiểu là suy luận V1 | Nội dung dùng chung cho seed và mock | Gắn nguồn JS, sửa cảnh báo. Kiểm kết quả và chi tiết | FIXED |
| M06 | MEDIUM | 02 · route 4, 7 và app.js | KPI rỗng trả NULL, truy vấn thiếu cột, phân trang và thứ tự khác UI | SQL mẫu chưa phủ trạng thái rỗng, 15 và 6 dòng | COALESCE, bổ sung cột, thống nhất 6 dòng mới nhất trước. Thử 0, 10, 11 hồ sơ | FIXED |
| M07 | MEDIUM | app.js, app.css · focus | Tab rời vùng tương tác, skip link che menu ở lượt 2 | Sidebar ẩn bằng dịch chuyển, liên kết focus chồng topbar | inert, giữ Tab, dời skip link. Thử lại Tab, Escape và click đạt | FIXED |
| M08 | MEDIUM | app.css · bảng mobile | Nút thao tác xuống từng chữ ở lượt 1 | Nút co theo ô và được phép ngắt dòng | Giữ chiều rộng nút, hướng dẫn cuộn, thử kích thước và xem ảnh modal | FIXED |
| L01 | LOW | model_analysis.html | Ảnh rút gọn chưa nêu giới hạn, tên tham số rút sai | Nhầm độ sâu hình với cây đầy đủ | Ghi độ sâu ảnh 3, min_samples_leaf, mở ảnh lớn. So script và metadata | FIXED |
| L02 | LOW | 02, 04 · static | Tên stylesheet và phương án phục vụ ảnh khác nhau | Cây thư mục còn hai phương án | Chốt tokens.css, app.css và ảnh tĩnh nội bộ. Kiểm tệp và 11 đường dẫn | FIXED |

### Đối chiếu 12 nghi vấn ban đầu

| Mã | Phán quyết | Căn cứ |
|---|---|---|
| R01 | FIXED | H02 |
| R02 | FIXED | M01 |
| R03 | VERIFIED PASS | localStorage chỉ là bộ nhớ demo, phải bỏ khi chuyển sang Flask |
| R04 | FIXED | M05. Xóa hoàn toàn simulateUiFlowPrediction khi tích hợp |
| R05 | VERIFIED PASS | Seed gốc đã cảnh báo placeholder. Khởi tạo hash thật DEFERRED TO IMPLEMENTATION |
| R06 | FIXED | M02, H06 và hai ca rollback |
| R07 | FIXED | M03, không nới CSP |
| R08 | VERIFIED PASS | Không tự gán tên bằng cấp |
| R09 | FIXED | H01 |
| R10 | FIXED | H03, H04, M01. Quyền server DEFERRED TO IMPLEMENTATION |
| R11 | FIXED | H05, H07, M04 |
| R12 | VERIFIED PASS | Hoàn thành đánh giá riêng, không xác nhận điểm chủ quan 98/100 |

## X. Các thay đổi đã thực hiện

**20 tệp có sẵn được sửa**. Đường dẫn dưới đây tính từ thư mục dự án.

| Thư mục | Tệp | Mục đích |
|---|---|---|
| docs/web_design | 00_SHARED_CONTRACT.md, 01_REQUIREMENTS.md | Chốt AI, CSRF, quyền, mã, lỗi và nghiệm thu |
| docs/web_design | 02_SYSTEM_ARCHITECTURE.md, 03_DATABASE_DESIGN.md | Chuẩn hóa service, truy vấn, phiên, transaction và ERD |
| docs/web_design | 04_UI_UX_DESIGN.md, BAO_CAO_THIET_KE_WEBSITE.md | Đồng bộ hành vi và ghi chú hiệu chỉnh, giữ lịch sử gốc |
| docs/web_design/database | schema.sql, seed_demo.sql, test_schema.py | Mã duy nhất, nạp nguyên tử, thêm ba bộ thử |
| prototype/web | index.html, login.html, dashboard.html, candidates.html, candidate_new.html, candidate_detail.html, result.html, model_analysis.html | Tài nguyên cục bộ, form, quyền, nội dung và điều hướng |
| prototype/web | css/app.css, js/app.js, js/data.js | Hiển thị, focus, lưu trữ, luồng demo và đồng bộ mẫu |

**Tạo mới** `prototype/web/assets/images/favicon.svg` từ biểu tượng có sẵn, cùng `docs/web_design/codex_review/` gồm báo cáo này, `BROWSER_RETEST.md`, `browser_retest.py` và 17 PNG trong `screenshots/`. Không sửa tokens.css hoặc 4 PNG nghiên cứu.

## XI. So sánh trước và sau

| Kết quả Antigravity | Kiểm định độc lập |
|---|---|
| 5/5 SQLite | Tái hiện 5/5. Bộ cuối 8/8 có thêm ba nhóm lỗi và biên. |
| 10/10 luồng E2E, 2 lượt | Báo cáo và 16 ảnh gốc tồn tại. Không có script gốc để chứng minh lịch sử chạy. Dùng kịch bản độc lập 3 lượt, 30 điểm chung, thêm 2 điểm mobile. |
| Không lỗi console, runtime, HTTP, tràn ngang | Quan sát cùng kết quả trên bản đã sửa. Chỉ đo chiều rộng không phát hiện nút co chữ hay lớp focus che nút. |
| UI/UX 98/100 | Chấm riêng 9,0/10 cho UI hiện tại. Bảng cần cuộn, trang phân tích dài, chỉ thử một họ trình duyệt. |
| DESIGN READY | Đồng ý chuyển giai đoạn sau các hiệu chỉnh, không nghiệm thu production. |

## XII. Điểm độc lập sau sửa

| Hạng mục | Trọng số | Điểm /10 | Căn cứ |
|---|---:|---:|---|
| Phân tích yêu cầu | 10% | 9,4 | Có FR, BR, UC và AC. Cần đo NFR ở giai đoạn sau. |
| Tính nhất quán tài liệu | 15% | 9,2 | Khớp contract và SQL. Các bảng lặp vẫn cần cập nhật đồng thời. |
| Kiến trúc | 15% | 9,2 | Phân trách nhiệm rõ, chưa chạy factory thực. |
| Database | 15% | 9,5 | 8 bộ đạt. Chưa đo khóa và ghi đồng thời trên tệp. |
| Thiết kế bảo mật | 15% | 8,8 | Các kiểm soát đã đặc tả, chưa thử backend. |
| Chất lượng code prototype | 10% | 8,8 | Có xử lý lỗi và kiểm tra lại quyền. localStorage không hỗ trợ giao dịch giữa nhiều tab. |
| UI/UX và responsive | 10% | 9,0 | Hai viewport đạt, có giới hạn bảng và độ dài nội dung. |
| Khả năng kiểm thử | 5% | 9,2 | Có script chạy lại, chưa có bộ tích hợp Flask. |
| Khả năng triển khai tiếp | 5% | 9,1 | Có thể bắt đầu, cần cấu hình và nghiệm thu trên máy đích. |

**Tổng 9,14/10** theo trung bình có trọng số. Đây là đánh giá kỹ thuật của thiết kế sau sửa, không phải tỷ lệ kiểm thử đạt.

## XIII. Tồn tại và điều kiện bàn giao

- Không còn lỗi đã xác minh ở trạng thái OPEN hoặc BLOCKED trong phạm vi 07–10. Giới hạn kiểm tra gồm Chrome ở hai viewport, chưa thử trình duyệt khác, thiết bị thật, đọc màn hình hay nhiều phiên ghi đồng thời.
- Giai đoạn 11–15 cần thực hiện mục VI, loại bỏ bộ nhớ và dự đoán giả, xác minh PRG, rollback, quyền theo từng ID và kiểm tra thời gian tải dưới 300 ms, suy luận nóng dưới 100 ms theo NFR-05. Không dùng trực tiếp SQL placeholder làm tài khoản Flask.
- Môi trường kiểm tra nhanh khớp Python 3.12.10, scikit-learn 1.7.2, pandas 2.3.3, NumPy 2.2.6, joblib 1.5.2 và SciPy 1.16.3. Còn điều kiện kiểm tra 09/12 trên máy đích theo báo cáo AI. Không chạy lại các nghiên cứu trong đợt này.
- Tên bằng cấp chưa có căn cứ xác minh. Không tự gán. Dữ liệu tổng hợp không cho phép suy rộng sang tuyển dụng thật.

| Tệp đóng băng | SHA-256 trước và sau |
|---|---|
| models/decision_tree_entropy_sk172.pkl | `a5ca4e3107223c05f02075975abad4991ece4559195b67cc3076249be191490f` |
| data/raw/recruitment_data.csv | `282faa349f5e6a817c347209502be41212d2eb2b4985bfd5c45ce3308221f68a` |
| models/model_metadata.json | `eeb5bcfb127174a0af526fe0b66ddcc04d403ff532e8cd2f3ca5f94ddc779267` |
| ai_model.py | `7f8a28ce0e3d97ac1cf2fb2e9ebafe4cd306f59d6bd2849dd41b0067c2f63d18` |

Mô hình và CSV khớp checksum trong metadata. Không thay đổi phần AI, dữ liệu, production hoặc bằng chứng gốc.

## XIV. Kết luận

**DESIGN READY** cho lập trình demo từ giai đoạn 11. Đã giải quyết các mâu thuẫn ảnh hưởng triển khai, xác nhận rollback và các luồng trình duyệt chính sau sửa. **AI Freeze giữ KEEP V1 · CONDITIONAL READY**. Dừng ở bàn giao thiết kế.
