// NoteNest - Client-side UX enhancements
document.addEventListener("DOMContentLoaded", () => {
  // 1. Auto-dismiss flash alerts after 5 seconds
  const alerts = document.querySelectorAll(".nn-auto-dismiss");
  alerts.forEach((alertEl) => {
    setTimeout(() => {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(alertEl);
      bsAlert.close();
    }, 5000);
  });

  // 2. Drag-and-drop & file name preview on the Upload Notes page
  const dropzone = document.getElementById("pdfDropzone");
  const fileInput = document.getElementById("pdf_file");
  const fileLabel = document.getElementById("selectedFileName");

  if (dropzone && fileInput && fileLabel) {
    const updateFileLabel = (file) => {
      if (!file) return;
      const sizeMb = (file.size / (1024 * 1024)).toFixed(2);
      fileLabel.innerHTML = `<i class="bi bi-file-earmark-pdf text-danger me-1"></i> <strong>${file.name}</strong> (${sizeMb} MB)`;
      fileLabel.classList.remove("text-secondary");
      fileLabel.classList.add("text-dark");
    };

    dropzone.addEventListener("click", () => fileInput.click());

    fileInput.addEventListener("change", () => {
      if (fileInput.files.length > 0) {
        updateFileLabel(fileInput.files[0]);
      }
    });

    dropzone.addEventListener("dragover", (e) => {
      e.preventDefault();
      dropzone.classList.add("dragover");
    });

    dropzone.addEventListener("dragleave", () => {
      dropzone.classList.remove("dragover");
    });

    dropzone.addEventListener("drop", (e) => {
      e.preventDefault();
      dropzone.classList.remove("dragover");
      if (e.dataTransfer.files.length > 0) {
        fileInput.files = e.dataTransfer.files;
        updateFileLabel(e.dataTransfer.files[0]);
      }
    });
  }

  // 3. Delete confirmation modal handler (My Uploads page)
  const deleteModal = document.getElementById("deleteConfirmModal");
  if (deleteModal) {
    deleteModal.addEventListener("show.bs.modal", (event) => {
      const triggerBtn = event.relatedTarget;
      const deleteUrl = triggerBtn.getAttribute("data-delete-url");
      const noteTitle = triggerBtn.getAttribute("data-note-title");

      const form = document.getElementById("deleteConfirmForm");
      const titleSpan = document.getElementById("deleteNoteTitle");

      if (form && deleteUrl) {
        form.setAttribute("action", deleteUrl);
      }
      if (titleSpan && noteTitle) {
        titleSpan.textContent = noteTitle;
      }
    });
  }

  // 4. Client-side password match validation on Register page
  const registerForm = document.getElementById("registerForm");
  if (registerForm) {
    const passwordInput = document.getElementById("password");
    const confirmInput = document.getElementById("confirm_password");
    const mismatchMsg = document.getElementById("passwordMismatchMsg");

    const validateMatch = () => {
      if (!confirmInput.value) {
        mismatchMsg.classList.add("d-none");
        confirmInput.setCustomValidity("");
        return;
      }
      if (passwordInput.value !== confirmInput.value) {
        mismatchMsg.classList.remove("d-none");
        confirmInput.setCustomValidity("Passwords do not match");
      } else {
        mismatchMsg.classList.add("d-none");
        confirmInput.setCustomValidity("");
      }
    };

    passwordInput.addEventListener("input", validateMatch);
    confirmInput.addEventListener("input", validateMatch);
  }
});
