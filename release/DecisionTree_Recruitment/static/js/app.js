/* ==========================================================================
   Shared UI Logic & Progressive Enhancement — DecisionTree_Recruitment
   Pure Vanilla JS, offline-only, zero browser storage mocks, zero eval, CSP-safe.
   ========================================================================== */
(function (global, doc) {
  "use strict";

  var FEATURES_SPEC = [
    { key: "education_level", labelVi: "Mã học vấn", min: 1, max: 4 },
    { key: "experience_years", labelVi: "Số năm kinh nghiệm", min: 0, max: 15 },
    { key: "previous_companies", labelVi: "Số công ty từng làm", min: 1, max: 5 },
    { key: "interview_score", labelVi: "Điểm phỏng vấn", min: 0, max: 100 },
    { key: "skill_score", labelVi: "Điểm kỹ năng", min: 0, max: 100 },
    { key: "personality_score", labelVi: "Điểm tính cách", min: 0, max: 100 }
  ];

  function trapTab(event, panel) {
    if (event.key !== "Tab" || !panel) return;
    var items = panel.querySelectorAll(
      'a[href], button:not(:disabled), input:not([type="hidden"]):not(:disabled), select:not(:disabled), textarea:not(:disabled), [tabindex]:not([tabindex="-1"])'
    );
    if (!items.length) return;
    var first = items[0];
    var last = items[items.length - 1];
    if (event.shiftKey && doc.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && doc.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  }

  /* ------------------------------------------------------------------------
     History Back-Navigation Guard (pairs with Cache-Control: no-store)
     ------------------------------------------------------------------------ */
  function initHistoryGuard() {
    global.addEventListener("pageshow", function (event) {
      if (event.persisted) {
        global.location.reload();
      }
    });
  }

  /* ------------------------------------------------------------------------
     Mobile Off-Canvas Sidebar Drawer
     ------------------------------------------------------------------------ */
  function initMobileDrawer() {
    var menuBtn = doc.getElementById("mobileMenuBtn");
    var closeBtn = doc.getElementById("sidebarCloseBtn");
    var sidebar = doc.getElementById("appSidebar");
    var backdrop = doc.getElementById("sidebarBackdrop");
    var mainCol = doc.querySelector(".main-column");
    if (!menuBtn || !sidebar || !backdrop || !mainCol) return;

    var mobile = global.matchMedia("(max-width: 900px)");

    function closeDrawer() {
      sidebar.inert = mobile.matches;
      mainCol.inert = false;
      sidebar.classList.remove("is-open");
      backdrop.classList.remove("is-open");
      menuBtn.setAttribute("aria-expanded", "false");
    }

    function openDrawer() {
      sidebar.inert = false;
      mainCol.inert = true;
      sidebar.classList.add("is-open");
      backdrop.classList.add("is-open");
      menuBtn.setAttribute("aria-expanded", "true");
      if (closeBtn) closeBtn.focus();
    }

    if (typeof mobile.addEventListener === "function") {
      mobile.addEventListener("change", closeDrawer);
    }
    closeDrawer();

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
      if (sidebar.classList.contains("is-open")) {
        trapTab(e, sidebar);
        if (e.key === "Escape") {
          closeDrawer();
          menuBtn.focus();
        }
      }
    });
  }

  /* ------------------------------------------------------------------------
     Accessible Delete Confirmation Modal (Real POST + CSRF Form)
     ------------------------------------------------------------------------ */
  function initConfirmModal() {
    var backdrop = doc.getElementById("confirmModal");
    var deleteForm = doc.getElementById("confirmDeleteForm");
    if (!backdrop || !deleteForm) return;

    var titleEl = doc.getElementById("confirmModalTitle");
    var bodyEl = doc.getElementById("confirmModalBody");
    var confirmBtn = doc.getElementById("confirmModalAccept");
    var cancelBtn = doc.getElementById("confirmModalCancel");
    var returnFocusEl = null;
    var submitting = false;

    function openDeleteModal(triggerBtn) {
      var deleteUrl = triggerBtn.getAttribute("data-delete-url");
      var code = triggerBtn.getAttribute("data-code") || "";
      if (!deleteUrl) return;

      deleteForm.setAttribute("action", deleteUrl);
      if (titleEl) {
        titleEl.textContent = code ? ("Xác nhận xóa hồ sơ " + code) : "Xác nhận xóa hồ sơ";
      }
      if (bodyEl) {
        bodyEl.textContent = code
          ? ("Bạn có chắc muốn xóa hồ sơ " + code + " và kết quả dự đoán liên quan khỏi cơ sở dữ liệu?")
          : "Bạn có chắc muốn xóa hồ sơ này khỏi cơ sở dữ liệu?";
      }
      submitting = false;
      if (confirmBtn) confirmBtn.disabled = false;

      returnFocusEl = triggerBtn;
      backdrop.classList.add("is-open");
      backdrop.setAttribute("aria-hidden", "false");
      if (cancelBtn) cancelBtn.focus();
    }

    function closeDeleteModal() {
      backdrop.classList.remove("is-open");
      backdrop.setAttribute("aria-hidden", "true");
      if (returnFocusEl && typeof returnFocusEl.focus === "function") {
        returnFocusEl.focus();
      }
      returnFocusEl = null;
    }

    var triggerBtns = doc.querySelectorAll(".js-delete-btn, #detailDeleteBtn");
    for (var i = 0; i < triggerBtns.length; i++) {
      triggerBtns[i].addEventListener("click", function (ev) {
        openDeleteModal(ev.currentTarget);
      });
    }

    if (cancelBtn) {
      cancelBtn.addEventListener("click", closeDeleteModal);
    }

    backdrop.addEventListener("click", function (e) {
      if (e.target === backdrop) {
        closeDeleteModal();
      }
    });

    deleteForm.addEventListener("submit", function (e) {
      if (!deleteForm.getAttribute("action") || submitting) {
        e.preventDefault();
        return;
      }
      submitting = true;
      if (confirmBtn) confirmBtn.disabled = true;
    });

    doc.addEventListener("keydown", function (e) {
      if (!backdrop.classList.contains("is-open")) return;
      trapTab(e, backdrop);
      if (e.key === "Escape") {
        closeDeleteModal();
      }
    });
  }

  /* ------------------------------------------------------------------------
     Page: New Candidate Progressive Enhancement (#candidateNewForm)
     ------------------------------------------------------------------------ */
  var singleLineControl = /[\x00-\x1f\x7f-\x9f]/;
  var notesControl = /[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]/;

  function initCandidateNewPage() {
    var form = doc.getElementById("candidateNewForm");
    if (!form) return;

    var codeInput = doc.getElementById("candidate_code");
    var nameInput = doc.getElementById("display_name");
    var notesInput = doc.getElementById("notes");
    var errorSummary = doc.getElementById("formErrorSummary");
    var resetBtn = doc.getElementById("resetFormBtn");
    var submitting = false;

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
      if (singleLineControl.test(rawStr) || trimmed.length > 20 || !/^[0-9]+$/.test(trimmed)) {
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
        if (codeInput) codeInput.value = "";
        if (nameInput) nameInput.value = "";
        if (notesInput) notesInput.value = "";
        for (var k = 0; k < FEATURES_SPEC.length; k++) {
          var field = doc.getElementById(FEATURES_SPEC[k].key);
          if (field) field.value = "";
        }
        var invalids = form.querySelectorAll('[aria-invalid="true"]');
        for (var i = 0; i < invalids.length; i++) {
          invalids[i].removeAttribute("aria-invalid");
        }
        var errs = form.querySelectorAll(".form-error");
        for (var j = 0; j < errs.length; j++) {
          errs[j].textContent = "";
        }
        if (errorSummary) {
          errorSummary.hidden = true;
          errorSummary.textContent = "";
        }
      });
    }

    FEATURES_SPEC.forEach(function (spec) {
      var input = doc.getElementById(spec.key);
      if (!input) return;
      input.addEventListener("blur", function () {
        var result = validateStrictInteger(input.value, spec.min, spec.max, spec.labelVi);
        setFieldError(input, "err-" + spec.key, result.ok ? "" : result.msg);
      });
    });

    form.addEventListener("submit", function (e) {
      if (submitting) {
        e.preventDefault();
        return;
      }
      if (errorSummary) {
        errorSummary.hidden = true;
        errorSummary.textContent = "";
      }

      var firstInvalidEl = null;
      var errorCount = 0;

      function markInvalid(el, errId, msg) {
        setFieldError(el, errId, msg);
        if (msg) {
          errorCount++;
          if (!firstInvalidEl) firstInvalidEl = el;
        }
      }

      var rawCode = String(codeInput ? codeInput.value : "").trim();
      if (singleLineControl.test(codeInput.value)) {
        markInvalid(codeInput, "err-candidate_code", "Mã hồ sơ chứa ký tự điều khiển.");
      } else if (rawCode.length < 3 || rawCode.length > 20) {
        markInvalid(codeInput, "err-candidate_code", "Mã hồ sơ phải dài từ 3 đến 20 ký tự.");
      } else if (!/^[A-Za-z0-9_-]+$/.test(rawCode)) {
        markInvalid(codeInput, "err-candidate_code", "Mã hồ sơ chỉ được chứa chữ cái không dấu, số, '-' hoặc '_'.");
      } else {
        setFieldError(codeInput, "err-candidate_code", "");
      }

      var rawName = String(nameInput ? nameInput.value : "").trim();
      if (singleLineControl.test(nameInput.value)) {
        markInvalid(nameInput, "err-display_name", "Tên hiển thị chứa ký tự điều khiển.");
      } else if (rawName.length < 2 || rawName.length > 100) {
        markInvalid(nameInput, "err-display_name", "Tên hiển thị giả lập phải dài từ 2 đến 100 ký tự.");
      } else {
        setFieldError(nameInput, "err-display_name", "");
      }

      for (var i = 0; i < FEATURES_SPEC.length; i++) {
        var spec = FEATURES_SPEC[i];
        var inputEl = doc.getElementById(spec.key);
        var res = validateStrictInteger(inputEl ? inputEl.value : "", spec.min, spec.max, spec.labelVi);
        if (!res.ok) {
          markInvalid(inputEl, "err-" + spec.key, res.msg);
        } else {
          setFieldError(inputEl, "err-" + spec.key, "");
        }
      }

      var rawNotes = String(notesInput ? notesInput.value : "").trim();
      if (notesControl.test(notesInput.value)) {
        markInvalid(notesInput, "err-notes", "Ghi chú chứa ký tự điều khiển không hợp lệ.");
      } else if (rawNotes.length > 1000) {
        markInvalid(
          notesInput,
          "err-notes",
          "Ghi chú không được vượt quá 1.000 ký tự (hiện tại: " + rawNotes.length + ")."
        );
      } else {
        setFieldError(notesInput, "err-notes", "");
      }

      if (errorCount > 0) {
        e.preventDefault();
        if (errorSummary) {
          errorSummary.hidden = false;
          errorSummary.textContent =
            "Có " + errorCount + " trường chưa hợp lệ. Vui lòng kiểm tra các mục được đánh dấu đỏ bên dưới.";
        }
        if (firstInvalidEl) firstInvalidEl.focus();
        return;
      }

      submitting = true;
    });
  }

  /* ------------------------------------------------------------------------
     Page: Candidates List Progressive Enhancement (#filterForm)
     ------------------------------------------------------------------------ */
  function initCandidatesPage() {
    var filterForm = doc.getElementById("filterForm");
    if (!filterForm) return;

    var labelSelect = doc.getElementById("filterPredictedLabel");
    var statusSelect = doc.getElementById("filterReviewStatus");

    function submitFilter() {
      if (typeof filterForm.requestSubmit === "function") {
        filterForm.requestSubmit();
      } else {
        filterForm.submit();
      }
    }

    if (labelSelect) {
      labelSelect.addEventListener("change", submitFilter);
    }
    if (statusSelect) {
      statusSelect.addEventListener("change", submitFilter);
    }
  }

  /* ------------------------------------------------------------------------
     Page: Candidate Detail Progressive Enhancement (#hrReviewForm)
     ------------------------------------------------------------------------ */
  function initCandidateDetailPage() {
    var reviewForm = doc.getElementById("hrReviewForm");
    if (!reviewForm) return;

    var notesInput = doc.getElementById("reviewNotesInput");
    var errNotes = doc.getElementById("err-reviewNotes");
    var submitting = false;

    reviewForm.addEventListener("submit", function (e) {
      if (submitting) {
        e.preventDefault();
        return;
      }
      if (notesInput) {
        var val = String(notesInput.value || "").trim();
        if (notesControl.test(notesInput.value) || val.length > 1000) {
          e.preventDefault();
          notesInput.setAttribute("aria-invalid", "true");
          if (errNotes) {
            errNotes.textContent = notesControl.test(notesInput.value)
              ? "Ghi chú chứa ký tự điều khiển không hợp lệ."
              : "Ghi chú không được vượt quá 1.000 ký tự.";
          }
          notesInput.focus();
          return;
        }
        notesInput.removeAttribute("aria-invalid");
        if (errNotes) errNotes.textContent = "";
      }
      submitting = true;
    });
  }

  /* ------------------------------------------------------------------------
     Bootstrap
     ------------------------------------------------------------------------ */
  doc.addEventListener("DOMContentLoaded", function () {
    initHistoryGuard();
    initMobileDrawer();
    initConfirmModal();

    var page = doc.body.getAttribute("data-page");
    if (page === "candidate_new") {
      initCandidateNewPage();
    } else if (page === "candidates") {
      initCandidatesPage();
    } else if (page === "candidate_detail") {
      initCandidateDetailPage();
    }
  });
})(window, document);
