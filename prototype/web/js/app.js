/* ==========================================================================
   Shared UI Logic & Page Controllers — DecisionTree_Recruitment Prototype
   Pure Vanilla JS, offline-only, zero external requests, safe DOM escaping.
   ========================================================================== */
(function (global, doc) {
  "use strict";

  var Data = global.DTProtoData;

  function escapeHtml(str) {
    if (str === null || str === undefined) return "";
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatDateTimeVi(isoStr) {
    if (!isoStr) return "—";
    try {
      var d = new Date(isoStr);
      if (isNaN(d.getTime())) return escapeHtml(isoStr);
      var pad = function (n) { return n < 10 ? "0" + n : String(n); };
      return (
        pad(d.getDate()) + "/" + pad(d.getMonth() + 1) + "/" + d.getFullYear() +
        " " + pad(d.getHours()) + ":" + pad(d.getMinutes())
      );
    } catch (e) {
      return escapeHtml(isoStr);
    }
  }

  function getActiveUser() {
    return Data.getSession();
  }

  function showProblem(message) {
    var alert = doc.getElementById("demoProblem");
    if (!alert) {
      alert = doc.createElement("div");
      alert.id = "demoProblem";
      alert.className = "banner banner--danger";
      alert.setAttribute("role", "alert");
      doc.getElementById("mainContent").prepend(alert);
    }
    alert.textContent = message;
    alert.scrollIntoView({ block: "center" });
  }

  global.addEventListener("demo-storage-error", function (event) {
    showProblem(event.detail);
  });

  function deleteCandidate(code) {
    var list = Data.loadCandidates();
    var index = list.findIndex(function (item) { return item.candidate_code === code; });
    if (index < 0 || !canDeleteCandidate(list[index], getActiveUser())) {
      showProblem("Không tìm thấy hồ sơ hoặc bạn không có quyền xóa.");
      return false;
    }
    list.splice(index, 1);
    return Data.saveCandidates(list);
  }

  function trapTab(event, panel) {
    if (event.key !== "Tab") return;
    var items = panel.querySelectorAll("a[href], button:not(:disabled)");
    var first = items[0], last = items[items.length - 1];
    if (event.shiftKey && doc.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && doc.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  }

  function canDeleteCandidate(candidate, user) {
    if (!candidate || !user) return false;
    if (user.role === "admin") return true;
    return candidate.created_by === user.username;
  }

  function renderPredictedBadge(label, compact) {
    if (Number(label) === 1) {
      return '<span class="badge badge--hired">' + (compact ? "Hired (1)" : "Hired (1) — Nhãn mô phỏng") + "</span>";
    }
    return '<span class="badge badge--not-hired">' + (compact ? "Not Hired (0)" : "Not Hired (0) — Nhãn mô phỏng") + "</span>";
  }

  function renderReviewBadge(status) {
    var meta = Data.REVIEW_STATUS_META[status] || Data.REVIEW_STATUS_META.pending_review;
    return '<span class="badge badge--' + escapeHtml(meta.value) + '">' + escapeHtml(meta.labelVi) + "</span>";
  }

  /* ------------------------------------------------------------------------
     Shell Setup: User Pill, Logout, Mobile Drawer, Accessible Confirm Modal
     ------------------------------------------------------------------------ */
  function initShell() {
    var user = getActiveUser();
    var userNameEl = doc.getElementById("sidebarUserName");
    var userRoleEl = doc.getElementById("sidebarUserRole");
    if (userNameEl) userNameEl.textContent = user.username;
    if (userRoleEl) userRoleEl.textContent = user.role === "admin" ? "ADMIN" : "HR";

    var logoutBtn = doc.getElementById("logoutBtn");
    if (logoutBtn) {
      logoutBtn.addEventListener("click", function () {
        if (Data.clearSession()) global.location.replace("login.html");
      });
    }

    initMobileDrawer();
  }

  function initMobileDrawer() {
    var menuBtn = doc.getElementById("mobileMenuBtn");
    var closeBtn = doc.getElementById("sidebarCloseBtn");
    var sidebar = doc.getElementById("appSidebar");
    var backdrop = doc.getElementById("sidebarBackdrop");
    if (!menuBtn || !sidebar || !backdrop) return;

    var mobile = global.matchMedia("(max-width: 900px)");
    mobile.addEventListener("change", closeDrawer);
    closeDrawer();

    function openDrawer() {
      sidebar.inert = false;
      doc.querySelector(".main-column").inert = true;
      sidebar.classList.add("is-open");
      backdrop.classList.add("is-open");
      menuBtn.setAttribute("aria-expanded", "true");
      if (closeBtn) closeBtn.focus();
    }

    function closeDrawer() {
      sidebar.inert = mobile.matches;
      doc.querySelector(".main-column").inert = false;
      sidebar.classList.remove("is-open");
      backdrop.classList.remove("is-open");
      menuBtn.setAttribute("aria-expanded", "false");
    }

    menuBtn.addEventListener("click", function () {
      if (sidebar.classList.contains("is-open")) {
        closeDrawer();
      } else {
        openDrawer();
      }
    });

    if (closeBtn) {
      closeBtn.addEventListener("click", function () {
        closeDrawer();
        menuBtn.focus();
      });
    }

    backdrop.addEventListener("click", function () {
      closeDrawer();
      menuBtn.focus();
    });

    doc.addEventListener("keydown", function (e) {
      if (sidebar.classList.contains("is-open")) trapTab(e, sidebar);
      if (e.key === "Escape" && sidebar.classList.contains("is-open")) {
        closeDrawer();
        menuBtn.focus();
      }
    });
  }

  var modalState = {
    onConfirm: null,
    returnFocusEl: null
  };

  function openConfirmModal(options) {
    var backdrop = doc.getElementById("confirmModal");
    if (!backdrop) {
      showProblem("Không mở được hộp xác nhận. Thao tác đã bị hủy.");
      return;
    }
    var titleEl = doc.getElementById("confirmModalTitle");
    var bodyEl = doc.getElementById("confirmModalBody");
    var confirmBtn = doc.getElementById("confirmModalAccept");
    var cancelBtn = doc.getElementById("confirmModalCancel");

    if (titleEl) titleEl.textContent = options.title || "Xác nhận thao tác";
    if (bodyEl) bodyEl.textContent = options.message || "";
    if (confirmBtn) {
      confirmBtn.textContent = options.confirmText || "Xác nhận";
      confirmBtn.className = options.isDanger ? "btn btn--danger" : "btn btn--primary";
    }

    modalState.onConfirm = options.onConfirm || null;
    modalState.returnFocusEl = doc.activeElement;

    backdrop.classList.add("is-open");
    backdrop.setAttribute("aria-hidden", "false");
    if (cancelBtn) cancelBtn.focus();
  }

  function closeConfirmModal() {
    var backdrop = doc.getElementById("confirmModal");
    if (!backdrop) return;
    backdrop.classList.remove("is-open");
    backdrop.setAttribute("aria-hidden", "true");
    modalState.onConfirm = null;
    if (modalState.returnFocusEl && typeof modalState.returnFocusEl.focus === "function") {
      modalState.returnFocusEl.focus();
    }
  }

  function initConfirmModal() {
    var backdrop = doc.getElementById("confirmModal");
    if (!backdrop) return;
    var confirmBtn = doc.getElementById("confirmModalAccept");
    var cancelBtn = doc.getElementById("confirmModalCancel");

    if (cancelBtn) {
      cancelBtn.addEventListener("click", closeConfirmModal);
    }
    if (confirmBtn) {
      confirmBtn.addEventListener("click", function () {
        var cb = modalState.onConfirm;
        closeConfirmModal();
        if (typeof cb === "function") cb();
      });
    }
    backdrop.addEventListener("click", function (e) {
      if (e.target === backdrop) closeConfirmModal();
    });
    doc.addEventListener("keydown", function (e) {
      if (backdrop.classList.contains("is-open")) trapTab(e, backdrop);
      if (e.key === "Escape" && backdrop.classList.contains("is-open")) {
        closeConfirmModal();
      }
    });
  }

  /* ------------------------------------------------------------------------
     Page: Login (login.html)
     ------------------------------------------------------------------------ */
  function initLoginPage() {
    var form = doc.getElementById("loginForm");
    if (!form) return;

    var usernameInput = doc.getElementById("loginUsername");
    var passwordInput = doc.getElementById("loginPassword");
    var errBox = doc.getElementById("loginErrorBox");
    var fillHrBtn = doc.getElementById("fillHrBtn");
    var fillAdminBtn = doc.getElementById("fillAdminBtn");

    function showError(msg) {
      if (errBox) {
        errBox.hidden = false;
        errBox.textContent = msg;
      }
    }

    function clearError() {
      if (errBox) {
        errBox.hidden = true;
        errBox.textContent = "";
      }
      if (usernameInput) usernameInput.removeAttribute("aria-invalid");
      if (passwordInput) passwordInput.removeAttribute("aria-invalid");
    }

    if (fillHrBtn) {
      fillHrBtn.addEventListener("click", function () {
        clearError();
        usernameInput.value = "hr_demo";
        passwordInput.value = "demo-hr-local";
        usernameInput.focus();
      });
    }

    if (fillAdminBtn) {
      fillAdminBtn.addEventListener("click", function () {
        clearError();
        usernameInput.value = "admin_demo";
        passwordInput.value = "demo-admin-local";
        usernameInput.focus();
      });
    }

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      clearError();

      var uname = String(usernameInput.value || "").trim();
      var pwd = String(passwordInput.value || "").trim();

      if (!uname) {
        usernameInput.setAttribute("aria-invalid", "true");
        showError("Vui lòng nhập tên đăng nhập demo (hr_demo hoặc admin_demo).");
        usernameInput.focus();
        return;
      }
      if (!pwd) {
        passwordInput.setAttribute("aria-invalid", "true");
        showError("Vui lòng nhập mật khẩu minh họa (bất kỳ chuỗi không rỗng trên prototype tĩnh).");
        passwordInput.focus();
        return;
      }
      if (!Data.knownUser(uname)) {
        usernameInput.setAttribute("aria-invalid", "true");
        showError("Tài khoản không thuộc danh sách demo tĩnh (chỉ hỗ trợ hr_demo hoặc admin_demo).");
        usernameInput.focus();
        return;
      }

      if (!Data.setSession(uname)) return;
      global.location.href = "dashboard.html";
    });
  }

  /* ------------------------------------------------------------------------
     Page: Dashboard (dashboard.html)
     ------------------------------------------------------------------------ */
  function initDashboardPage() {
    var list = Data.loadCandidates();
    var total = list.length;
    var hiredCount = 0;
    var notHiredCount = 0;
    var countsByStatus = {
      pending_review: 0,
      reviewed: 0,
      shortlisted: 0,
      rejected_manual: 0
    };

    for (var i = 0; i < list.length; i++) {
      var item = list[i];
      if (Number(item.predicted_label) === 1) hiredCount++;
      else notHiredCount++;
      if (countsByStatus.hasOwnProperty(item.review_status)) {
        countsByStatus[item.review_status]++;
      }
    }

    var pct = function (n) {
      if (!total) return "0,0%";
      return ((n / total) * 100).toFixed(1).replace(".", ",") + "%";
    };

    var setText = function (id, val) {
      var el = doc.getElementById(id);
      if (el) el.textContent = val;
    };

    setText("kpiTotal", String(total));
    setText("kpiHired", String(hiredCount));
    setText("kpiHiredRate", pct(hiredCount) + " tổng hồ sơ mô phỏng");
    setText("kpiNotHired", String(notHiredCount));
    setText("kpiNotHiredRate", pct(notHiredCount) + " tổng hồ sơ mô phỏng");
    setText("kpiPending", String(countsByStatus.pending_review));
    setText("kpiPendingRate", pct(countsByStatus.pending_review) + " chờ HR xem xét");

    var labelBarsEl = doc.getElementById("labelDistributionBars");
    if (labelBarsEl) {
      var hiredW = total ? Math.round((hiredCount / total) * 100) : 0;
      var notHiredW = total ? Math.round((notHiredCount / total) * 100) : 0;
      labelBarsEl.innerHTML =
        '<div class="bar-item">' +
          '<div class="bar-item-head">' +
            '<span class="bar-item-label">Hired (1) — Được tuyển (mô phỏng)</span>' +
            '<span class="bar-item-val">' + hiredCount + ' hồ sơ (' + pct(hiredCount) + ')</span>' +
          '</div>' +
          '<progress aria-hidden="true" class="bar-track bar-fill bar-fill--hired" max="100" value="' + hiredW + '"></progress>' +
        '</div>' +
        '<div class="bar-item">' +
          '<div class="bar-item-head">' +
            '<span class="bar-item-label">Not Hired (0) — Không được tuyển (mô phỏng)</span>' +
            '<span class="bar-item-val">' + notHiredCount + ' hồ sơ (' + pct(notHiredCount) + ')</span>' +
          '</div>' +
          '<progress aria-hidden="true" class="bar-track bar-fill bar-fill--not-hired" max="100" value="' + notHiredW + '"></progress>' +
        '</div>';
    }

    var reviewBarsEl = doc.getElementById("reviewDistributionBars");
    if (reviewBarsEl) {
      var statusOrder = [
        { key: "pending_review", cls: "bar-fill--pending" },
        { key: "reviewed", cls: "bar-fill--reviewed" },
        { key: "shortlisted", cls: "bar-fill--shortlisted" },
        { key: "rejected_manual", cls: "bar-fill--rejected" }
      ];
      var html = "";
      for (var s = 0; s < statusOrder.length; s++) {
        var st = statusOrder[s];
        var meta = Data.REVIEW_STATUS_META[st.key];
        var cnt = countsByStatus[st.key] || 0;
        var w = total ? Math.round((cnt / total) * 100) : 0;
        html +=
          '<div class="bar-item">' +
            '<div class="bar-item-head">' +
              '<span class="bar-item-label">' + escapeHtml(meta.labelVi) + '</span>' +
              '<span class="bar-item-val">' + cnt + ' hồ sơ (' + pct(cnt) + ')</span>' +
            '</div>' +
            '<progress aria-hidden="true" class="bar-track bar-fill ' + st.cls + '" max="100" value="' + w + '"></progress>' +
          '</div>';
      }
      reviewBarsEl.innerHTML = html;
    }

    var tbody = doc.getElementById("recentCandidatesBody");
    if (tbody) {
      var sorted = list.slice().sort(function (a, b) {
        return String(b.created_at).localeCompare(String(a.created_at));
      });
      var recent = sorted.slice(0, 5);
      if (recent.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6"><div class="empty-state">Chưa có hồ sơ mô phỏng nào.</div></td></tr>';
      } else {
        tbody.innerHTML = recent.map(function (c) {
          var codeUrl = "candidate_detail.html?code=" + encodeURIComponent(c.candidate_code);
          return (
            "<tr>" +
              '<td><span class="code-chip">' + escapeHtml(c.candidate_code) + "</span></td>" +
              "<td>" + escapeHtml(c.display_name) + "</td>" +
              '<td class="num-col">Mã ' + escapeHtml(c.education_level) + " · " + escapeHtml(c.experience_years) + " năm</td>" +
              "<td>" + renderPredictedBadge(c.predicted_label, true) + "</td>" +
              "<td>" + renderReviewBadge(c.review_status) + "</td>" +
              '<td><a class="btn btn--secondary btn--sm" href="' + codeUrl + '">Xem chi tiết</a></td>' +
            "</tr>"
          );
        }).join("");
      }
    }
  }

  /* ------------------------------------------------------------------------
     Page: New Candidate (candidate_new.html)
     ------------------------------------------------------------------------ */
  function initCandidateNewPage() {
    var form = doc.getElementById("candidateNewForm");
    if (!form) return;

    var codeInput = doc.getElementById("candidate_code");
    var nameInput = doc.getElementById("display_name");
    var notesInput = doc.getElementById("notes");
    var errorSummary = doc.getElementById("formErrorSummary");
    var resetBtn = doc.getElementById("resetFormBtn");

    // Suggest next available UV-code cleanly
    if (codeInput && !codeInput.value) {
      var list = Data.loadCandidates();
      var nextNum = list.length + 1;
      var candidateGuess = "UV-" + String(nextNum).padStart(4, "0");
      while (Data.findCandidateByCode(candidateGuess)) {
        nextNum++;
        candidateGuess = "UV-" + String(nextNum).padStart(4, "0");
      }
      codeInput.placeholder = "Ví dụ: " + candidateGuess;
    }

    function setFieldError(inputEl, errId, msg) {
      var errEl = doc.getElementById(errId);
      if (msg) {
        if (inputEl) inputEl.setAttribute("aria-invalid", "true");
        if (errEl) errEl.textContent = msg;
      } else {
        if (inputEl) inputEl.removeAttribute("aria-invalid");
        if (errEl) errEl.textContent = "";
      }
    }

    function validateStrictInteger(rawStr, min, max, labelVi) {
      var trimmed = String(rawStr || "").trim();
      if (trimmed === "") {
        return { ok: false, msg: "Vui lòng nhập " + labelVi + "." };
      }
      if (!/^[0-9]+$/.test(trimmed)) {
        return { ok: false, msg: labelVi + " phải là số nguyên (không nhập chữ hoặc số thập phân)." };
      }
      var num = Number(trimmed);
      if (!Number.isSafeInteger(num) || num < min || num > max) {
        return { ok: false, msg: labelVi + " phải nằm trong khoảng [" + min + ", " + max + "]." };
      }
      return { ok: true, value: num };
    }

    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        form.reset();
        var invalids = form.querySelectorAll('[aria-invalid="true"]');
        for (var i = 0; i < invalids.length; i++) invalids[i].removeAttribute("aria-invalid");
        var errs = form.querySelectorAll(".form-error");
        for (var j = 0; j < errs.length; j++) errs[j].textContent = "";
        if (errorSummary) {
          errorSummary.hidden = true;
          errorSummary.textContent = "";
        }
      });
    }

    Data.FEATURES_SPEC.forEach(function (spec) {
      var input = doc.getElementById(spec.key);
      input.addEventListener("blur", function () {
        var result = validateStrictInteger(input.value, spec.min, spec.max, spec.labelVi);
        setFieldError(input, "err-" + spec.key, result.ok ? "" : result.msg);
      });
    });

    var submitted = false;
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      if (submitted) return;
      if (errorSummary) {
        errorSummary.hidden = true;
        errorSummary.textContent = "";
      }

      var firstInvalidEl = null;
      var errorCount = 0;

      var markInvalid = function (el, errId, msg) {
        setFieldError(el, errId, msg);
        if (msg) {
          errorCount++;
          if (!firstInvalidEl) firstInvalidEl = el;
        }
      };

      // 1. Validate candidate_code
      var rawCode = String(codeInput.value || "").trim();
      if (rawCode.length < 3 || rawCode.length > 20) {
        markInvalid(codeInput, "err-candidate_code", "Mã hồ sơ phải dài từ 3 đến 20 ký tự.");
      } else if (!/^[A-Za-z0-9_-]+$/.test(rawCode)) {
        markInvalid(codeInput, "err-candidate_code", "Mã hồ sơ chỉ được chứa chữ cái không dấu, số, '-' hoặc '_'.");
      } else if (Data.findCandidateByCode(rawCode)) {
        markInvalid(codeInput, "err-candidate_code", "Mã hồ sơ '" + rawCode + "' đã tồn tại. Vui lòng dùng mã khác.");
      } else {
        setFieldError(codeInput, "err-candidate_code", "");
      }

      // 2. Validate display_name
      var rawName = String(nameInput.value || "").trim();
      if (rawName.length < 2 || rawName.length > 100) {
        markInvalid(nameInput, "err-display_name", "Tên hiển thị giả lập phải dài từ 2 đến 100 ký tự.");
      } else {
        setFieldError(nameInput, "err-display_name", "");
      }

      // 3. Validate 6 features in exact metadata order
      var parsedFeatures = {};
      for (var i = 0; i < Data.FEATURES_SPEC.length; i++) {
        var spec = Data.FEATURES_SPEC[i];
        var inputEl = doc.getElementById(spec.key);
        var res = validateStrictInteger(inputEl ? inputEl.value : "", spec.min, spec.max, spec.labelVi);
        if (!res.ok) {
          markInvalid(inputEl, "err-" + spec.key, res.msg);
        } else {
          setFieldError(inputEl, "err-" + spec.key, "");
          parsedFeatures[spec.key] = res.value;
        }
      }

      // 4. Validate notes
      var rawNotes = String(notesInput ? notesInput.value : "");
      if (rawNotes.length > 1000) {
        markInvalid(notesInput, "err-notes", "Ghi chú không được vượt quá 1.000 ký tự (hiện tại: " + rawNotes.length + ").");
      } else {
        setFieldError(notesInput, "err-notes", "");
      }

      if (errorCount > 0) {
        if (errorSummary) {
          errorSummary.hidden = false;
          errorSummary.textContent = "Có " + errorCount + " trường chưa hợp lệ. Vui lòng kiểm tra các mục được đánh dấu đỏ bên dưới.";
        }
        if (firstInvalidEl) firstInvalidEl.focus();
        return;
      }

      var activeUser = getActiveUser();
      if (!activeUser) return global.location.replace("login.html");
      var predLabel = Data.simulateUiFlowPrediction(parsedFeatures);
      var nowIso = new Date().toISOString();

      var newRecord = {
        candidate_code: rawCode,
        display_name: rawName,
        education_level: parsedFeatures.education_level,
        experience_years: parsedFeatures.experience_years,
        previous_companies: parsedFeatures.previous_companies,
        interview_score: parsedFeatures.interview_score,
        skill_score: parsedFeatures.skill_score,
        personality_score: parsedFeatures.personality_score,
        predicted_label: predLabel,
        label_text: predLabel === 1 ? "Hired" : "Not Hired",
        review_status: "pending_review",
        notes: rawNotes.trim(),
        created_by: activeUser.username,
        created_at: nowIso,
        updated_at: nowIso,
        is_seed: false
      };

      var currentList = Data.loadCandidates();
      currentList.unshift(newRecord);
      if (!Data.saveCandidates(currentList)) return;
      submitted = true;

      global.location.href = "result.html?code=" + encodeURIComponent(rawCode);
    });
  }

  /* ------------------------------------------------------------------------
     Page: Prediction Result (result.html)
     ------------------------------------------------------------------------ */
  function initResultPage() {
    var container = doc.getElementById("resultPageContent");
    if (!container) return;

    var params = new URLSearchParams(global.location.search);
    var code = params.get("code");
    var candidate = Data.findCandidateByCode(code);

    if (!candidate) {
      container.innerHTML =
        '<div class="card">' +
          '<div class="empty-state">' +
            '<h3>Không tìm thấy hồ sơ mô phỏng</h3>' +
            '<p>Mã hồ sơ được yêu cầu không tồn tại trong bộ nhớ trình duyệt cục bộ.</p>' +
            '<div class="empty-actions">' +
              '<a class="btn btn--primary" href="candidate_new.html">Nhập hồ sơ mới</a>' +
              '<a class="btn btn--secondary" href="candidates.html">Danh sách hồ sơ</a>' +
            '</div>' +
          '</div>' +
        '</div>';
      return;
    }

    var isHired = Number(candidate.predicted_label) === 1;
    var labelHeadline = isHired
      ? "Hired (1) — Được tuyển (Nhãn mô phỏng)"
      : "Not Hired (0) — Không được tuyển (Nhãn mô phỏng)";

    var sourceNote = candidate.is_seed
      ? "Hồ sơ mẫu chuẩn thuộc tập hạt giống (nhãn đã xác thực với mô hình V1 đóng băng)."
      : "Hồ sơ vừa tạo trên prototype tĩnh (sử dụng quy tắc minh họa luồng giao diện cục bộ; suy luận thật qua ai_model.py sẽ chạy trên Flask ở giai đoạn 11–15).";

    var featuresHtml = Data.FEATURES_SPEC.map(function (spec) {
      var val = candidate[spec.key];
      var displayVal = spec.key === "education_level" ? ("Mã " + val) : String(val);
      return (
        '<div class="kv-item">' +
          '<div class="kv-label">' + escapeHtml(spec.labelVi) + ' <span class="kv-code">(' + escapeHtml(spec.metaName) + ")</span></div>" +
          '<div class="kv-value">' + escapeHtml(displayVal) + "</div>" +
        "</div>"
      );
    }).join("");

    var detailUrl = "candidate_detail.html?code=" + encodeURIComponent(candidate.candidate_code);

    container.innerHTML =
      '<div class="banner banner--warning" role="note">' +
        '<div>' +
          '<div class="banner-title">Lưu ý học thuật &amp; Minh họa luồng Prototype</div>' +
          '<div>Kết quả minh họa luồng giao diện trên prototype tĩnh; mô hình <code>models/decision_tree_entropy_sk172.pkl</code> sẽ được gọi qua <code>ai_model.py</code> ở giai đoạn Flask 11–15. Nhãn <strong>0 / 1</strong> chỉ mang tính minh họa học thuật — <strong>không phải</strong> % phù hợp, không phải điểm tin cậy và không tự động tuyển dụng hay loại bỏ ứng viên thật.</div>' +
        '</div>' +
      '</div>' +

      '<section class="ai-result-panel" aria-labelledby="resultHeading">' +
        '<div class="card-header">' +
          '<div>' +
            '<h3 id="resultHeading" class="card-title">Kết quả dự đoán mô phỏng</h3>' +
            '<p class="card-subtitle">' + escapeHtml(sourceNote) + '</p>' +
          '</div>' +
          '<span class="code-chip">' + escapeHtml(candidate.candidate_code) + '</span>' +
        '</div>' +

        '<div class="result-hero">' +
          '<div>' +
            '<div class="page-subtitle">Hồ sơ: <strong>' + escapeHtml(candidate.display_name) + '</strong></div>' +
            '<div class="result-label-large">' + escapeHtml(labelHeadline) + '</div>' +
            '<div class="page-subtitle">Trạng thái xét duyệt HR hiện tại (độc lập với AI): ' + renderReviewBadge(candidate.review_status) + '</div>' +
          '</div>' +
          '<div>' + renderPredictedBadge(candidate.predicted_label) + '</div>' +
        '</div>' +

        '<h4 class="form-section-title">Tóm tắt 6 thuộc tính đầu vào (Đúng thứ tự metadata)</h4>' +
        '<div class="kv-grid">' + featuresHtml + '</div>' +

        '<div class="form-actions">' +
          '<a class="btn btn--secondary" href="candidates.html">Danh sách hồ sơ</a>' +
          '<a class="btn btn--secondary" href="candidate_new.html">Nhập hồ sơ mới khác</a>' +
          '<a class="btn btn--primary" href="' + detailUrl + '">Xem chi tiết &amp; Xét duyệt HR</a>' +
        '</div>' +
      '</section>';
  }

  /* ------------------------------------------------------------------------
     Page: Candidates List (candidates.html)
     ------------------------------------------------------------------------ */
  function initCandidatesPage() {
    var tableBody = doc.getElementById("candidatesTableBody");
    if (!tableBody) return;

    var searchInput = doc.getElementById("filterSearch");
    var labelSelect = doc.getElementById("filterPredictedLabel");
    var statusSelect = doc.getElementById("filterReviewStatus");
    var clearBtn = doc.getElementById("clearFiltersBtn");
    var resetSeedBtn = doc.getElementById("resetSeedBtn");
    if (resetSeedBtn) resetSeedBtn.hidden = getActiveUser().role !== "admin";
    var countInfoEl = doc.getElementById("candidatesCountInfo");
    var paginationEl = doc.getElementById("paginationControls");
    var feedbackEl = doc.getElementById("listFeedback");

    var state = {
      q: "",
      predicted_label: "",
      review_status: "",
      page: 1,
      pageSize: 6
    };

    function showFeedback(msg) {
      if (!feedbackEl) return;
      feedbackEl.hidden = false;
      feedbackEl.textContent = msg;
    }

    function applyFiltersAndRender() {
      var user = getActiveUser();
      var all = Data.loadCandidates().sort(function (a, b) {
        return b.created_at.localeCompare(a.created_at);
      });
      var qLower = state.q.trim().toLowerCase();

      var filtered = all.filter(function (c) {
        if (qLower) {
          var codeMatch = String(c.candidate_code).toLowerCase().indexOf(qLower) !== -1;
          var nameMatch = String(c.display_name).toLowerCase().indexOf(qLower) !== -1;
          if (!codeMatch && !nameMatch) return false;
        }
        if (state.predicted_label !== "" && String(c.predicted_label) !== state.predicted_label) {
          return false;
        }
        if (state.review_status !== "" && c.review_status !== state.review_status) {
          return false;
        }
        return true;
      });

      var totalItems = filtered.length;
      var totalPages = Math.max(1, Math.ceil(totalItems / state.pageSize));
      if (state.page > totalPages) state.page = totalPages;

      var startIdx = (state.page - 1) * state.pageSize;
      var pageItems = filtered.slice(startIdx, startIdx + state.pageSize);

      if (countInfoEl) {
        countInfoEl.textContent =
          "Hiển thị " + (totalItems ? (startIdx + 1) : 0) + "–" + (startIdx + pageItems.length) +
          " trên tổng " + totalItems + " hồ sơ phù hợp (tổng kho: " + all.length + ").";
      }

      if (pageItems.length === 0) {
        tableBody.innerHTML =
          '<tr><td colspan="7"><div class="empty-state">Không tìm thấy hồ sơ nào khớp bộ lọc hiện tại.</div></td></tr>';
      } else {
        tableBody.innerHTML = pageItems.map(function (c) {
          var detailUrl = "candidate_detail.html?code=" + encodeURIComponent(c.candidate_code);
          var allowedDelete = canDeleteCandidate(c, user);
          var deleteBtnHtml = allowedDelete
            ? '<button type="button" class="btn btn--danger-outline btn--sm js-delete-btn" data-code="' + escapeHtml(c.candidate_code) + '">Xóa</button>'
            : '<button type="button" class="btn btn--secondary btn--sm" disabled title="Tài khoản HR chỉ xóa hồ sơ do chính mình tạo">Khóa xóa</button>';

          return (
            "<tr>" +
              '<td><span class="code-chip">' + escapeHtml(c.candidate_code) + "</span></td>" +
              "<td><strong>" + escapeHtml(c.display_name) + "</strong></td>" +
              '<td class="num-col">Mã ' + escapeHtml(c.education_level) + " · " + escapeHtml(c.experience_years) + " năm · " + escapeHtml(c.skill_score) + " đ</td>" +
              "<td>" + renderPredictedBadge(c.predicted_label, true) + "</td>" +
              "<td>" + renderReviewBadge(c.review_status) + "</td>" +
              "<td>" + escapeHtml(formatDateTimeVi(c.updated_at)) + "</td>" +
              '<td><div class="table-actions">' +
                '<a class="btn btn--secondary btn--sm" href="' + detailUrl + '">Chi tiết</a>' +
                deleteBtnHtml +
              "</div></td>" +
            "</tr>"
          );
        }).join("");
      }

      if (paginationEl) {
        paginationEl.innerHTML =
          '<button type="button" class="btn btn--secondary btn--sm" id="prevPageBtn" ' + (state.page <= 1 ? "disabled" : "") + ">Trang trước</button>" +
          '<span>Trang <strong>' + state.page + "</strong> / " + totalPages + "</span>" +
          '<button type="button" class="btn btn--secondary btn--sm" id="nextPageBtn" ' + (state.page >= totalPages ? "disabled" : "") + ">Trang sau</button>";

        var prevBtn = doc.getElementById("prevPageBtn");
        var nextBtn = doc.getElementById("nextPageBtn");
        if (prevBtn) {
          prevBtn.addEventListener("click", function () {
            if (state.page > 1) {
              state.page--;
              applyFiltersAndRender();
            }
          });
        }
        if (nextBtn) {
          nextBtn.addEventListener("click", function () {
            if (state.page < totalPages) {
              state.page++;
              applyFiltersAndRender();
            }
          });
        }
      }

      // Bind delete buttons
      var delBtns = tableBody.querySelectorAll(".js-delete-btn");
      for (var i = 0; i < delBtns.length; i++) {
        delBtns[i].addEventListener("click", function (ev) {
          var targetCode = ev.currentTarget.getAttribute("data-code");
          openConfirmModal({
            title: "Xác nhận xóa hồ sơ mô phỏng",
            message: "Bạn có chắc muốn xóa hồ sơ " + targetCode + " khỏi bộ nhớ trình duyệt cục bộ?",
            confirmText: "Xóa hồ sơ",
            isDanger: true,
            onConfirm: function () {
              if (!deleteCandidate(targetCode)) return;
              showFeedback("Đã xóa hồ sơ " + targetCode + ".");
              applyFiltersAndRender();
            }
          });
        });
      }
    }

    if (searchInput) {
      searchInput.addEventListener("input", function () {
        state.q = searchInput.value;
        state.page = 1;
        applyFiltersAndRender();
      });
    }

    if (labelSelect) {
      labelSelect.addEventListener("change", function () {
        state.predicted_label = labelSelect.value;
        state.page = 1;
        applyFiltersAndRender();
      });
    }

    if (statusSelect) {
      statusSelect.addEventListener("change", function () {
        state.review_status = statusSelect.value;
        state.page = 1;
        applyFiltersAndRender();
      });
    }

    if (clearBtn) {
      clearBtn.addEventListener("click", function () {
        state.q = "";
        state.predicted_label = "";
        state.review_status = "";
        state.page = 1;
        if (searchInput) searchInput.value = "";
        if (labelSelect) labelSelect.value = "";
        if (statusSelect) statusSelect.value = "";
        applyFiltersAndRender();
      });
    }

    if (resetSeedBtn) {
      resetSeedBtn.addEventListener("click", function () {
        openConfirmModal({
          title: "Khôi phục 10 hồ sơ mẫu chuẩn",
          message: "Thao tác này sẽ đưa danh sách về đúng 10 hồ sơ hạt giống UV-0001..UV-0010 từ hợp đồng thiết kế. Các hồ sơ bạn mới thêm trong trình duyệt sẽ bị xóa.",
          confirmText: "Khôi phục dữ liệu mẫu",
          isDanger: false,
          onConfirm: function () {
            if (!Data.resetSeedData()) return;
            var warning = doc.getElementById("demoProblem");
            if (warning) warning.remove();
            clearBtn.click();
            showFeedback("Đã khôi phục 10 hồ sơ mô phỏng chuẩn (UV-0001..UV-0010).");
          }
        });
      });
    }

    applyFiltersAndRender();
  }

  /* ------------------------------------------------------------------------
     Page: Candidate Detail & HR Independent Review (candidate_detail.html)
     ------------------------------------------------------------------------ */
  function initCandidateDetailPage() {
    var root = doc.getElementById("candidateDetailRoot");
    if (!root) return;

    var params = new URLSearchParams(global.location.search);
    var code = params.get("code") || "";
    var candidate = Data.findCandidateByCode(code);

    if (!candidate) {
      root.innerHTML =
        '<div class="card"><div class="empty-state">' +
          '<h3>Không tìm thấy hồ sơ "' + escapeHtml(code) + '"</h3>' +
          '<p>Hồ sơ có thể đã bị xóa hoặc chưa tồn tại trong localStorage.</p>' +
          '<p class="mt-4"><a class="btn btn--primary" href="candidates.html">Quay lại danh sách</a></p>' +
        '</div></div>';
      return;
    }

    var user = getActiveUser();
    var allowedDelete = canDeleteCandidate(candidate, user);

    var featuresHtml = Data.FEATURES_SPEC.map(function (spec) {
      var val = candidate[spec.key];
      var displayVal = spec.key === "education_level" ? ("Mã " + val + " (gốc)") : String(val);
      return (
        '<div class="kv-item">' +
          '<div class="kv-label">' + escapeHtml(spec.labelVi) + ' <span class="kv-code">(' + escapeHtml(spec.metaName) + ")</span></div>" +
          '<div class="kv-value">' + escapeHtml(displayVal) + "</div>" +
        "</div>"
      );
    }).join("");

    var reviewOptionsHtml = Object.keys(Data.REVIEW_STATUS_META).map(function (k) {
      var meta = Data.REVIEW_STATUS_META[k];
      var selected = candidate.review_status === k ? " selected" : "";
      return '<option value="' + escapeHtml(k) + '"' + selected + ">" + escapeHtml(meta.labelVi) + "</option>";
    }).join("");

    root.innerHTML =
      '<div id="detailFeedback" class="banner banner--success" role="status" hidden></div>' +

      '<div class="card">' +
        '<div class="card-header">' +
          '<div>' +
            '<h3 class="card-title">' + escapeHtml(candidate.display_name) + '</h3>' +
            '<p class="card-subtitle">Mã hồ sơ: <span class="code-chip">' + escapeHtml(candidate.candidate_code) + '</span> · Người tạo: <strong>' + escapeHtml(candidate.created_by) + '</strong> · Cập nhật: <span id="detailUpdatedAt">' + escapeHtml(formatDateTimeVi(candidate.updated_at)) + '</span></p>' +
          '</div>' +
          '<div class="page-actions">' +
            '<a class="btn btn--secondary btn--sm" href="result.html?code=' + encodeURIComponent(candidate.candidate_code) + '">Xem trang kết quả</a>' +
            (allowedDelete
              ? '<button type="button" class="btn btn--danger-outline btn--sm" id="detailDeleteBtn">Xóa hồ sơ</button>'
              : '<button type="button" class="btn btn--secondary btn--sm" disabled title="Tài khoản HR chỉ xóa hồ sơ do chính mình tạo">Khóa xóa (của Admin)</button>') +
          '</div>' +
        '</div>' +

        '<h4 class="form-section-title mt-0">6 Thuộc tính đầu vào mô phỏng (Đúng thứ tự metadata)</h4>' +
        '<div class="kv-grid">' + featuresHtml + '</div>' +
      '</div>' +

      '<div class="grid-2">' +
        '<section class="ai-result-panel" aria-labelledby="aiReadOnlyTitle">' +
          '<div class="card-header">' +
            '<div>' +
              '<h3 id="aiReadOnlyTitle" class="card-title">Khối 1: Nhãn AI mô phỏng (Chỉ đọc)</h3>' +
              '<p class="card-subtitle">Tách biệt hoàn toàn khỏi quyết định xét duyệt của HR</p>' +
            '</div>' +
            '<span class="badge badge--primary">' + (candidate.is_seed ? 'Mẫu V1' : 'Minh họa JS') + '</span>' +
          '</div>' +
          '<div class="mb-3">' + renderPredictedBadge(candidate.predicted_label) + '</div>' +
          '<p class="page-subtitle label-note">Nhãn <code>' + escapeHtml(candidate.predicted_label) + ' (' + escapeHtml(candidate.label_text) + ')</code> chỉ là kết quả phân loại minh họa học thuật, không kèm xác suất hay điểm tin cậy.</p>' +
          '<div class="banner banner--warning mb-0" role="note">' +
            '<div>Hệ thống không tự động thay đổi <code>review_status</code> theo nhãn AI và không dùng nhãn này để loại/tuyển ứng viên thật.</div>' +
          '</div>' +
        '</section>' +

        '<section class="hr-review-panel" aria-labelledby="hrReviewTitle">' +
          '<div class="card-header">' +
            '<div>' +
              '<h3 id="hrReviewTitle" class="card-title">Khối 2: Xét duyệt của HR (Độc lập)</h3>' +
              '<p class="card-subtitle">Cập nhật trạng thái và ghi chú thủ công</p>' +
            '</div>' +
            '<span id="currentReviewBadgeWrap">' + renderReviewBadge(candidate.review_status) + '</span>' +
          '</div>' +
          '<form id="hrReviewForm" method="post" novalidate>' +
            '<div class="form-group">' +
              '<label class="form-label" for="reviewStatusSelect">Trạng thái xét duyệt HR</label>' +
              '<select class="form-control" id="reviewStatusSelect" name="review_status">' +
                reviewOptionsHtml +
              '</select>' +
            '</div>' +
            '<div class="form-group">' +
              '<label class="form-label" for="reviewNotesInput">Ghi chú chuyên môn của HR <span class="form-label-meta">Tối đa 1.000 ký tự</span></label>' +
              '<textarea class="form-control" id="reviewNotesInput" name="notes" maxlength="1000" aria-describedby="err-reviewNotes">' + escapeHtml(candidate.notes) + '</textarea>' +
              '<p class="form-error" id="err-reviewNotes"></p>' +
            '</div>' +
            '<div class="form-actions review-actions">' +
              '<button type="submit" class="btn btn--primary">Lưu đánh giá HR</button>' +
            '</div>' +
          '</form>' +
        '</section>' +
      '</div>';

    var reviewForm = doc.getElementById("hrReviewForm");
    var statusSelect = doc.getElementById("reviewStatusSelect");
    var notesInput = doc.getElementById("reviewNotesInput");
    var errNotes = doc.getElementById("err-reviewNotes");
    var feedbackEl = doc.getElementById("detailFeedback");
    var updatedAtEl = doc.getElementById("detailUpdatedAt");
    var badgeWrap = doc.getElementById("currentReviewBadgeWrap");

    if (reviewForm) {
      reviewForm.addEventListener("submit", function (e) {
        e.preventDefault();
        if (!getActiveUser()) return global.location.replace("login.html");
        if (feedbackEl) feedbackEl.hidden = true;
        var nextStatus = statusSelect.value;
        if (!Object.hasOwn(Data.REVIEW_STATUS_META, nextStatus)) {
          showProblem("Trạng thái xét duyệt không hợp lệ.");
          return;
        }
        var nextNotes = String(notesInput.value || "");
        if (nextNotes.length > 1000) {
          notesInput.setAttribute("aria-invalid", "true");
          errNotes.textContent = "Ghi chú không được vượt quá 1.000 ký tự.";
          notesInput.focus();
          return;
        }
        notesInput.removeAttribute("aria-invalid");
        errNotes.textContent = "";

        var list = Data.loadCandidates();
        var nowIso = new Date().toISOString();
        var current = list.find(function (item) { return item.candidate_code === candidate.candidate_code; });
        if (!current || current.updated_at !== candidate.updated_at) {
          showProblem("Hồ sơ đã thay đổi hoặc bị xóa. Hãy tải lại trang.");
          return;
        }
        current.review_status = nextStatus;
        current.notes = nextNotes.trim();
        current.updated_at = nowIso;
        if (!Data.saveCandidates(list)) return;
        candidate = current;

        if (badgeWrap) badgeWrap.innerHTML = renderReviewBadge(nextStatus);
        if (updatedAtEl) updatedAtEl.textContent = formatDateTimeVi(nowIso);
        if (feedbackEl) {
          feedbackEl.hidden = false;
          feedbackEl.textContent = "Đã lưu trạng thái xét duyệt HR và cập nhật thời gian sửa đổi.";
        }
      });
    }

    var deleteBtn = doc.getElementById("detailDeleteBtn");
    if (deleteBtn) {
      deleteBtn.addEventListener("click", function () {
        openConfirmModal({
          title: "Xác nhận xóa hồ sơ " + candidate.candidate_code,
          message: "Hồ sơ mô phỏng và kết quả liên quan sẽ bị xóa khỏi localStorage trình duyệt.",
          confirmText: "Xóa hồ sơ",
          isDanger: true,
          onConfirm: function () {
            if (!deleteCandidate(candidate.candidate_code)) return;
            global.location.href = "candidates.html";
          }
        });
      });
    }
  }

  /* ------------------------------------------------------------------------
     Page: Model Analysis (model_analysis.html)
     ------------------------------------------------------------------------ */
  function initModelAnalysisPage() {
    var impEl = doc.getElementById("featureImportanceBars");
    if (!impEl) return;

    impEl.innerHTML = Data.FEATURE_IMPORTANCE_V1.map(function (item) {
      var widthPct = (item.value * 100).toFixed(2);
      return (
        '<div class="bar-item">' +
          '<div class="bar-item-head">' +
            '<span class="bar-item-label">' + escapeHtml(item.labelVi) + ' <span class="kv-code">(' + escapeHtml(item.name) + ')</span></span>' +
            '<span class="bar-item-val">' + escapeHtml(item.pct) + "</span>" +
          "</div>" +
          '<progress aria-hidden="true" class="bar-track bar-fill" max="100" value="' + widthPct + '"></progress>' +
        "</div>"
      );
    }).join("");
  }

  /* ------------------------------------------------------------------------
     Bootstrap
     ------------------------------------------------------------------------ */
  doc.addEventListener("DOMContentLoaded", function () {
    var page = doc.body.getAttribute("data-page");
    if (page === "index") {
      global.location.replace(getActiveUser() ? "dashboard.html" : "login.html");
      return;
    }
    initConfirmModal();

    if (page === "login") {
      initLoginPage();
      return;
    }

    var user = getActiveUser();
    if (!user) return global.location.replace("login.html");
    global.addEventListener("pageshow", function (event) {
      if (event.persisted) global.location.reload();
    });
    global.addEventListener("storage", function (event) {
      if (event.key === null || event.key === Data.sessionKey) {
        global.location.replace(getActiveUser() ? "dashboard.html" : "login.html");
      } else if (event.key === Data.candidatesKey && (page === "dashboard" || page === "candidates")) {
        global.location.reload();
      }
    });
    initShell();

    if (page === "dashboard") initDashboardPage();
    else if (page === "candidate_new") initCandidateNewPage();
    else if (page === "result") initResultPage();
    else if (page === "candidates") initCandidatesPage();
    else if (page === "candidate_detail") initCandidateDetailPage();
    else if (page === "model_analysis") initModelAnalysisPage();
  });
})(window, document);
