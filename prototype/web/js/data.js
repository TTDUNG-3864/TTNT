/* ==========================================================================
   Seed Data, Verified Model Metadata & LocalStorage Store
   Source of truth: docs/web_design/00_SHARED_CONTRACT.md
   ========================================================================== */
(function (global) {
  "use strict";

  var STORAGE_KEY_CANDIDATES = "dt_recruitment_demo_candidates_v1";
  var STORAGE_KEY_SESSION = "dt_recruitment_demo_session_v1";

  var DEMO_USERS = {
    hr_demo: {
      username: "hr_demo",
      role: "hr",
      roleLabel: "HR (Nhân sự)",
      fullName: "Nhân viên HR Demo"
    },
    admin_demo: {
      username: "admin_demo",
      role: "admin",
      roleLabel: "Admin (Quản trị)",
      fullName: "Quản trị viên Demo"
    }
  };

  var FEATURES_SPEC = [
    {
      key: "education_level",
      metaName: "EducationLevel",
      labelVi: "Mã học vấn",
      min: 1,
      max: 4,
      step: 1,
      note: "Giữ nguyên mã gốc 1–4 (Mã 1 đến Mã 4); chưa xác minh tên bằng cấp từ nguồn dữ liệu."
    },
    {
      key: "experience_years",
      metaName: "ExperienceYears",
      labelVi: "Số năm kinh nghiệm",
      min: 0,
      max: 15,
      step: 1,
      note: "Số nguyên từ 0 đến 15 năm."
    },
    {
      key: "previous_companies",
      metaName: "PreviousCompanies",
      labelVi: "Số công ty từng làm",
      min: 1,
      max: 5,
      step: 1,
      note: "Số nguyên từ 1 đến 5 công ty."
    },
    {
      key: "interview_score",
      metaName: "InterviewScore",
      labelVi: "Điểm phỏng vấn",
      min: 0,
      max: 100,
      step: 1,
      note: "Số nguyên từ 0 đến 100."
    },
    {
      key: "skill_score",
      metaName: "SkillScore",
      labelVi: "Điểm kỹ năng",
      min: 0,
      max: 100,
      step: 1,
      note: "Số nguyên từ 0 đến 100."
    },
    {
      key: "personality_score",
      metaName: "PersonalityScore",
      labelVi: "Điểm tính cách",
      min: 0,
      max: 100,
      step: 1,
      note: "Số nguyên từ 0 đến 100."
    }
  ];

  var REVIEW_STATUS_META = {
    pending_review: {
      value: "pending_review",
      labelVi: "Chờ HR xem xét",
      desc: "Giá trị mặc định khi tạo hồ sơ mới."
    },
    reviewed: {
      value: "reviewed",
      labelVi: "Đã xem xét",
      desc: "HR đã kiểm tra hồ sơ và ghi nhận đánh giá."
    },
    shortlisted: {
      value: "shortlisted",
      labelVi: "Đạt vòng sơ tuyển",
      desc: "HR quyết định đưa hồ sơ vào vòng tiếp theo (mô phỏng)."
    },
    rejected_manual: {
      value: "rejected_manual",
      labelVi: "Không tiếp tục",
      desc: "HR tự đánh giá không tiếp tục (không tự động từ AI)."
    }
  };

  var FEATURE_IMPORTANCE_V1 = [
    { name: "SkillScore", labelVi: "Điểm kỹ năng", value: 0.2638, pct: "26,38%" },
    { name: "InterviewScore", labelVi: "Điểm phỏng vấn", value: 0.2168, pct: "21,68%" },
    { name: "ExperienceYears", labelVi: "Số năm kinh nghiệm", value: 0.1732, pct: "17,32%" },
    { name: "PersonalityScore", labelVi: "Điểm tính cách", value: 0.1692, pct: "16,92%" },
    { name: "EducationLevel", labelVi: "Mã học vấn", value: 0.1285, pct: "12,85%" },
    { name: "PreviousCompanies", labelVi: "Số công ty từng làm", value: 0.0485, pct: "4,85%" }
  ];

  var SEED_CANDIDATES = [
    {
      candidate_code: "UV-0001",
      display_name: "Ứng viên Mô phỏng 01",
      education_level: 1,
      experience_years: 0,
      previous_companies: 1,
      interview_score: 0,
      skill_score: 0,
      personality_score: 0,
      predicted_label: 0,
      label_text: "Not Hired",
      review_status: "pending_review",
      notes: "Hồ sơ biên dưới mô phỏng; chờ HR xem xét.",
      created_by: "hr_demo",
      created_at: "2026-12-18T08:05:00Z",
      updated_at: "2026-12-18T08:05:00Z",
      is_seed: true
    },
    {
      candidate_code: "UV-0002",
      display_name: "Ứng viên Mô phỏng 02",
      education_level: 4,
      experience_years: 15,
      previous_companies: 5,
      interview_score: 100,
      skill_score: 100,
      personality_score: 100,
      predicted_label: 1,
      label_text: "Hired",
      review_status: "shortlisted",
      notes: "Hồ sơ biên trên mô phỏng; HR đưa vào danh sách sơ tuyển.",
      created_by: "hr_demo",
      created_at: "2026-12-18T08:10:00Z",
      updated_at: "2026-12-18T08:12:00Z",
      is_seed: true
    },
    {
      candidate_code: "UV-0003",
      display_name: "Ứng viên Mô phỏng 03",
      education_level: 2,
      experience_years: 3,
      previous_companies: 2,
      interview_score: 85,
      skill_score: 90,
      personality_score: 80,
      predicted_label: 0,
      label_text: "Not Hired",
      review_status: "reviewed",
      notes: "Điểm phỏng vấn/kỹ năng cao nhưng nhãn V1 là Not Hired; HR tự đánh giá độc lập.",
      created_by: "hr_demo",
      created_at: "2026-12-18T08:15:00Z",
      updated_at: "2026-12-18T08:18:00Z",
      is_seed: true
    },
    {
      candidate_code: "UV-0004",
      display_name: "Ứng viên Mô phỏng 04",
      education_level: 3,
      experience_years: 8,
      previous_companies: 2,
      interview_score: 82,
      skill_score: 88,
      personality_score: 76,
      predicted_label: 1,
      label_text: "Hired",
      review_status: "pending_review",
      notes: "Hồ sơ mô phỏng kinh nghiệm trung-cao; chờ HR rà soát.",
      created_by: "hr_demo",
      created_at: "2026-12-18T08:20:00Z",
      updated_at: "2026-12-18T08:20:00Z",
      is_seed: true
    },
    {
      candidate_code: "UV-0005",
      display_name: "Ứng viên Mô phỏng 05",
      education_level: 4,
      experience_years: 10,
      previous_companies: 3,
      interview_score: 91,
      skill_score: 84,
      personality_score: 70,
      predicted_label: 1,
      label_text: "Hired",
      review_status: "shortlisted",
      notes: "HR đã xem xét và chọn sơ tuyển trên dữ liệu mô phỏng.",
      created_by: "admin_demo",
      created_at: "2026-12-18T08:25:00Z",
      updated_at: "2026-12-18T08:27:00Z",
      is_seed: true
    },
    {
      candidate_code: "UV-0006",
      display_name: "Ứng viên Mô phỏng 06",
      education_level: 1,
      experience_years: 2,
      previous_companies: 4,
      interview_score: 45,
      skill_score: 50,
      personality_score: 40,
      predicted_label: 0,
      label_text: "Not Hired",
      review_status: "rejected_manual",
      notes: "HR đánh giá thủ công không tiếp tục vòng sau.",
      created_by: "hr_demo",
      created_at: "2026-12-18T08:30:00Z",
      updated_at: "2026-12-18T08:33:00Z",
      is_seed: true
    },
    {
      candidate_code: "UV-0007",
      display_name: "Ứng viên Mô phỏng 07",
      education_level: 2,
      experience_years: 5,
      previous_companies: 1,
      interview_score: 68,
      skill_score: 72,
      personality_score: 65,
      predicted_label: 0,
      label_text: "Not Hired",
      review_status: "reviewed",
      notes: "Hồ sơ mức trung bình; HR đã ghi nhận nhận xét.",
      created_by: "hr_demo",
      created_at: "2026-12-18T08:35:00Z",
      updated_at: "2026-12-18T08:36:00Z",
      is_seed: true
    },
    {
      candidate_code: "UV-0008",
      display_name: "Ứng viên Mô phỏng 08",
      education_level: 3,
      experience_years: 12,
      previous_companies: 3,
      interview_score: 75,
      skill_score: 92,
      personality_score: 85,
      predicted_label: 1,
      label_text: "Hired",
      review_status: "pending_review",
      notes: "Kỹ năng chuyên môn cao; chờ HR xác nhận.",
      created_by: "admin_demo",
      created_at: "2026-12-18T08:40:00Z",
      updated_at: "2026-12-18T08:40:00Z",
      is_seed: true
    },
    {
      candidate_code: "UV-0009",
      display_name: "Ứng viên Mô phỏng 09",
      education_level: 2,
      experience_years: 1,
      previous_companies: 3,
      interview_score: 30,
      skill_score: 35,
      personality_score: 55,
      predicted_label: 0,
      label_text: "Not Hired",
      review_status: "rejected_manual",
      notes: "HR tự quyết định không tiếp tục.",
      created_by: "hr_demo",
      created_at: "2026-12-18T08:45:00Z",
      updated_at: "2026-12-18T08:48:00Z",
      is_seed: true
    },
    {
      candidate_code: "UV-0010",
      display_name: "Ứng viên Mô phỏng 10",
      education_level: 4,
      experience_years: 6,
      previous_companies: 2,
      interview_score: 88,
      skill_score: 79,
      personality_score: 62,
      predicted_label: 1,
      label_text: "Hired",
      review_status: "reviewed",
      notes: "HR đã rà soát thông tin mô phỏng.",
      created_by: "admin_demo",
      created_at: "2026-12-18T08:50:00Z",
      updated_at: "2026-12-18T08:52:00Z",
      is_seed: true
    }
  ];

  function cloneSeeds() {
    return SEED_CANDIDATES.map(function (item) {
      return Object.assign({}, item);
    });
  }

  function knownUser(username) {
    return typeof username === "string" && Object.hasOwn(DEMO_USERS, username);
  }

  function validList(list) {
    if (!Array.isArray(list)) return false;
    var codes = new Set();
    return list.every(function (c) {
      if (!c || typeof c.candidate_code !== "string" ||
          !/^[A-Za-z0-9_-]{3,20}$/.test(c.candidate_code)) return false;
      var code = c.candidate_code.toLowerCase();
      if (codes.has(code)) return false;
      codes.add(code);
      if (typeof c.display_name !== "string" || c.display_name.trim().length < 2 ||
          c.display_name.length > 100 || typeof c.notes !== "string" || c.notes.length > 1000 ||
          !knownUser(c.created_by) || typeof c.review_status !== "string" ||
          !Object.hasOwn(REVIEW_STATUS_META, c.review_status) ||
          typeof c.is_seed !== "boolean" || ![0, 1].includes(c.predicted_label) ||
          c.label_text !== (c.predicted_label ? "Hired" : "Not Hired") ||
          ![c.created_at, c.updated_at].every(function (v) {
            return typeof v === "string" && Number.isFinite(Date.parse(v));
          })) return false;
      var seed = c.is_seed && SEED_CANDIDATES.find(function (item) {
        return item.candidate_code === c.candidate_code;
      });
      if (c.is_seed && (!seed || seed.predicted_label !== c.predicted_label)) return false;
      return FEATURES_SPEC.every(function (spec) {
        var n = c[spec.key];
        return Number.isInteger(n) && n >= spec.min && n <= spec.max && (!seed || seed[spec.key] === n);
      });
    });
  }

  function storageError(message) {
    global.dispatchEvent(new CustomEvent("demo-storage-error", { detail: message }));
    return false;
  }

  var readFailed = false;

  function loadCandidates() {
    try {
      var raw = global.localStorage.getItem(STORAGE_KEY_CANDIDATES);
      var parsed = raw === null ? cloneSeeds() : JSON.parse(raw);
      if (!validList(parsed)) throw new Error("Invalid demo data");
      // Preserve past reviews while correcting ownership in existing demo stores.
      parsed.forEach(function (item) {
        if (item.is_seed) {
          item.created_by = SEED_CANDIDATES.find(function (s) {
            return s.candidate_code === item.candidate_code;
          }).created_by;
        }
      });
      readFailed = false;
      return parsed;
    } catch (e) {
      readFailed = true;
      storageError("Không đọc được dữ liệu demo. Đã chặn ghi để giữ dữ liệu cũ. Admin có thể khôi phục mẫu ở Danh sách hồ sơ.");
      return [];
    }
  }

  function saveCandidates(list, reset) {
    if (readFailed && !reset) return false;
    if (!validList(list)) return storageError("Dữ liệu hồ sơ không hợp lệ. Chưa lưu thay đổi.");
    try {
      global.localStorage.setItem(STORAGE_KEY_CANDIDATES, JSON.stringify(list));
      readFailed = false;
      return true;
    } catch (e) {
      return storageError("Không ghi được vào bộ nhớ trình duyệt. Chưa lưu thay đổi.");
    }
  }

  function resetSeedData() {
    var user = getSession();
    return user && user.role === "admin" && saveCandidates(cloneSeeds(), true);
  }

  function findCandidateByCode(code) {
    if (!code) return null;
    var norm = String(code).trim().toLowerCase();
    var list = loadCandidates();
    for (var i = 0; i < list.length; i++) {
      if (String(list[i].candidate_code).trim().toLowerCase() === norm) {
        return list[i];
      }
    }
    return null;
  }

  /**
   * Lightweight UI-flow-only simulation for new candidates in static prototype.
   * NEVER computes confidence/% fit; only returns 0 or 1 to demonstrate UI flow.
   * Real inference uses models/decision_tree_entropy_sk172.pkl via ai_model.py in Flask Stage 11-15.
   */
  function simulateUiFlowPrediction(features) {
    if (features.education_level >= 3 && (features.skill_score >= 60 || features.interview_score >= 70)) {
      return 1;
    }
    if (features.education_level >= 2 && features.experience_years >= 8 && features.skill_score >= 85 && features.interview_score >= 85) {
      return 1;
    }
    return 0;
  }

  function getSession() {
    try {
      var raw = global.localStorage.getItem(STORAGE_KEY_SESSION);
      if (!raw) return null;
      var s = JSON.parse(raw);
      if (s && knownUser(s.username) && s.role === DEMO_USERS[s.username].role &&
          typeof s.loginAt === "string" && Number.isFinite(Date.parse(s.loginAt))) {
        return DEMO_USERS[s.username];
      }
      return null;
    } catch (e) {
      return null;
    }
  }

  function setSession(username) {
    if (!knownUser(username)) return null;
    var user = DEMO_USERS[username];
    try {
      global.localStorage.setItem(STORAGE_KEY_SESSION, JSON.stringify({
        username: user.username,
        role: user.role,
        loginAt: new Date().toISOString()
      }));
    } catch (e) {
      return storageError("Không thể cập nhật phiên demo. Hãy kiểm tra quyền lưu dữ liệu của trình duyệt.");
    }
    return user;
  }

  function clearSession() {
    try {
      global.localStorage.removeItem(STORAGE_KEY_SESSION);
      return true;
    } catch (e) {
      return storageError("Không thể cập nhật phiên demo. Hãy kiểm tra quyền lưu dữ liệu của trình duyệt.");
    }
  }

  global.DTProtoData = {
    DEMO_USERS: DEMO_USERS,
    knownUser: knownUser,
    sessionKey: STORAGE_KEY_SESSION,
    candidatesKey: STORAGE_KEY_CANDIDATES,
    FEATURES_SPEC: FEATURES_SPEC,
    REVIEW_STATUS_META: REVIEW_STATUS_META,
    FEATURE_IMPORTANCE_V1: FEATURE_IMPORTANCE_V1,
    SEED_CANDIDATES: SEED_CANDIDATES,
    loadCandidates: loadCandidates,
    saveCandidates: saveCandidates,
    resetSeedData: resetSeedData,
    findCandidateByCode: findCandidateByCode,
    simulateUiFlowPrediction: simulateUiFlowPrediction,
    getSession: getSession,
    setSession: setSession,
    clearSession: clearSession
  };
})(window);
