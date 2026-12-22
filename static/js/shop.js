// Helper for toast notifications
function showToast(message, isError = false) {
  const toast = document.getElementById("toast");
  if (!toast) return;
  const text = toast.querySelector(".toast-text");
  const icon = toast.querySelector("i");
  if (text) text.textContent = message;
  else toast.textContent = message;
  if (icon) {
    icon.className = isError ? "bi bi-exclamation-circle-fill text-warning" : "bi bi-check-circle-fill text-success";
  }
  toast.classList.toggle("error", isError);
  toast.classList.add("show");
  clearTimeout(window.__toastTimer);
  window.__toastTimer = setTimeout(() => toast.classList.remove("show"), 2200);
}

// Add to cart without reloading the page
document.querySelectorAll(".ajax-add").forEach(form => form.addEventListener("submit", async e => {
  e.preventDefault();
  const btn = form.querySelector("button");
  const original = btn ? btn.innerHTML : "";
  if (btn) {
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner-border spinner-border-sm" role="status" aria-hidden="true"></span>';
  }
  try {
    const res = await fetch(form.action, {
      method: "POST",
      body: new FormData(form),
      headers: { "X-Requested-With": "fetch" }
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Request failed");
    const badge = document.getElementById("cart-count");
    if (badge) badge.textContent = data.count;
    showToast("Added to your cart");
  } catch (err) {
    showToast(err.message || "Could not add item. Please try again.", true);
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = original;
    }
  }
}));

// Toggle wishlist without reloading the page
document.querySelectorAll(".ajax-wish").forEach(form => form.addEventListener("submit", async e => {
  e.preventDefault();
  const btn = form.querySelector(".wish-btn");
  const icon = btn ? btn.querySelector("i") : null;
  try {
    const res = await fetch(form.action, {
      method: "POST",
      body: new FormData(form),
      headers: { "X-Requested-With": "fetch" }
    });
    if (!res.ok) throw new Error("Request failed");
    const data = await res.json();
    const badge = document.getElementById("wishlist-count");
    if (badge) badge.textContent = data.count;
    if (btn && icon) {
      btn.classList.toggle("saved", data.saved);
      icon.className = data.saved ? "bi bi-heart-fill" : "bi bi-heart";
      btn.title = data.saved ? "Remove from wishlist" : "Save to wishlist";
    }
    showToast(data.message || (data.saved ? "Saved to wishlist" : "Removed from wishlist"));
  } catch (err) {
    showToast("Could not update wishlist. Please log in.", true);
  }
}));

// Filter cards while typing & update count
const live = document.getElementById("live");
const resultCount = document.getElementById("result-count");
if (live) {
  live.addEventListener("input", () => {
    const term = live.value.trim().toLowerCase();
    let visible = 0;
    document.querySelectorAll(".item").forEach(card => {
      const match = card.dataset.name.includes(term);
      card.hidden = !match;
      if (match) visible += 1;
    });
    if (resultCount) resultCount.textContent = `${visible} product${visible === 1 ? "" : "s"}`;
  });
}

// Sort cards by price
const sort = document.getElementById("sort");
if (sort) {
  sort.addEventListener("change", () => {
    const way = Number(sort.value);
    const grid = document.getElementById("grid");
    if (way && grid) {
      [...document.querySelectorAll(".item")]
        .sort((a, b) => way * (Number(a.dataset.price) - Number(b.dataset.price)))
        .forEach(card => grid.appendChild(card));
    }
  });
}

// Plus and minus buttons in the cart (auto-submits, respects stock max)
document.querySelectorAll(".step-btn:not(.detail-step)").forEach(button => button.addEventListener("click", () => {
  const form = button.closest("form");
  const input = form.querySelector(".qty");
  const max = Number(input.dataset.max || input.max || 10);
  const next = Math.min(max, Math.max(1, Number(input.value) + Number(button.dataset.step)));
  if (next === Number(input.value)) return;
  input.value = next;
  const updateBtn = form.querySelector('[value="update"]');
  if (updateBtn) updateBtn.click();
}));

// Plus and minus buttons on product detail page (local only, respects stock max)
document.querySelectorAll(".detail-step").forEach(button => button.addEventListener("click", () => {
  const input = button.closest(".qty-stepper").querySelector(".qty");
  const max = Number(input.dataset.max || input.max || 10);
  input.value = Math.min(max, Math.max(1, Number(input.value) + Number(button.dataset.step)));
}));

// Live image preview in Admin product form (supports both URL/filename and file upload)
const imgInput = document.getElementById("image-input");
const imgFile = document.getElementById("image-file");
const imgPreview = document.getElementById("image-preview");
if (imgPreview) {
  const baseStatic = imgPreview.dataset.staticBase || "/static/images/";
  const fallback = imgPreview.dataset.fallback || (baseStatic + "default.svg");
  const updateFromText = () => {
    const val = imgInput ? imgInput.value.trim() : "";
    if (!val) {
      imgPreview.src = fallback;
    } else if (/^https?:\/\//i.test(val)) {
      imgPreview.src = val;
    } else {
      imgPreview.src = baseStatic + val;
    }
  };
  if (imgInput) imgInput.addEventListener("input", updateFromText);
  if (imgFile) {
    imgFile.addEventListener("change", () => {
      const file = imgFile.files && imgFile.files[0];
      if (file) {
        imgPreview.src = URL.createObjectURL(file);
      } else {
        updateFromText();
      }
    });
  }
  imgPreview.addEventListener("error", () => { imgPreview.src = fallback; });
}
