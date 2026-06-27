const menuToggle = document.querySelector("[data-menu-toggle]");
const nav = document.querySelector("[data-nav]");
const lightbox = document.querySelector("[data-lightbox]");
const lightboxImage = document.querySelector("[data-lightbox-image]");
const lightboxCaption = document.querySelector("[data-lightbox-caption-output]");
const lightboxClose = document.querySelector("[data-lightbox-close]");
const toast = document.querySelector("[data-toast]");

const galleryState = new Map();
const initialGalleryLimit = 8;
const galleryStep = 8;
const transparentPixel = "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAUwAOw==";

function showToast(message) {
  if (!toast) return;
  toast.textContent = message;
  toast.hidden = false;
  window.clearTimeout(showToast.timeout);
  showToast.timeout = window.setTimeout(() => {
    toast.hidden = true;
  }, 4600);
}

function openLightbox(src, caption = "") {
  if (!lightbox || !lightboxImage || !lightboxCaption) return;
  lightboxImage.src = src;
  lightboxImage.alt = caption || "Фотография работы Кедр-Плюс";
  lightboxCaption.textContent = caption;
  lightbox.hidden = false;
  document.body.style.overflow = "hidden";
}

function closeLightbox() {
  if (!lightbox || !lightboxImage) return;
  lightbox.hidden = true;
  lightboxImage.src = transparentPixel;
  document.body.style.overflow = "";
}

function renderGallery(block, items) {
  const grid = block.querySelector("[data-gallery-grid]");
  const count = block.querySelector("[data-gallery-count]");
  const more = block.querySelector("[data-gallery-more]");
  const category = block.dataset.gallery;
  const state = galleryState.get(category) || { limit: initialGalleryLimit };
  const visible = items.slice(0, state.limit);

  if (!grid || !more) return;

  if (count) count.textContent = `${items.length} ${pluralRu(items.length, "снимок", "снимка", "снимков")}`;
  grid.innerHTML = "";

  visible.forEach((item, index) => {
    const button = document.createElement("button");
    const image = document.createElement("img");
    const caption = `${item.categoryTitle || "Работа Кедр-Плюс"} · снимок ${index + 1}`;

    button.type = "button";
    button.dataset.lightboxSrc = item.file;
    button.dataset.lightboxCaption = caption;
    image.src = item.file;
    image.alt = caption;
    image.loading = "lazy";
    image.decoding = "async";
    button.append(image);
    grid.append(button);
  });

  more.hidden = visible.length >= items.length;
}

function pluralRu(value, one, few, many) {
  const mod10 = value % 10;
  const mod100 = value % 100;
  if (mod10 === 1 && mod100 !== 11) return one;
  if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return few;
  return many;
}

async function loadGalleries() {
  const blocks = [...document.querySelectorAll("[data-gallery]")];
  if (!blocks.length) return;

  try {
    const response = await fetch("assets/manifest.json", { cache: "no-store" });
    if (!response.ok) throw new Error(`manifest ${response.status}`);
    const manifest = await response.json();
    const yandexItems = (manifest.items || []).filter((item) => item.source === "yandex-disk");
    const total = document.querySelector("[data-total-count]");

    if (total) total.textContent = String(yandexItems.length);

    blocks.forEach((block) => {
      const category = block.dataset.gallery;
      const items = yandexItems.filter((item) => item.category === category);
      galleryState.set(category, { limit: initialGalleryLimit, items });
      renderGallery(block, items);
    });
  } catch (error) {
    blocks.forEach((block) => {
      const grid = block.querySelector("[data-gallery-grid]");
      const more = block.querySelector("[data-gallery-more]");
      if (grid) grid.innerHTML = "";
      if (more) more.hidden = true;
    });
    showToast("Галереи появятся после запуска импорта assets/manifest.json.");
  }
}

function setupEstimate() {
  const form = document.querySelector("[data-estimate-form]");
  const output = document.querySelector("[data-price-output]");
  if (!form || !output) return;

  const base = {
    door: 45000,
    entrance: 85000,
    window: 55000,
    stairs: 180000,
    interior: 140000,
  };
  const wood = {
    pine: 1,
    alder: 1.2,
    ash: 1.45,
    oak: 1.7,
  };
  const complexity = {
    standard: 1,
    custom: 1.35,
    premium: 1.8,
  };

  const format = new Intl.NumberFormat("ru-RU");

  function update() {
    const data = new FormData(form);
    const value = Math.round(
      (base[data.get("product")] || base.door) *
        (wood[data.get("wood")] || 1) *
        (complexity[data.get("complexity")] || 1)
    );
    output.textContent = `от ${format.format(value)} ₽`;
  }

  form.addEventListener("change", update);
  update();
}

function setupContactForm() {
  const form = document.querySelector("[data-contact-form]");
  if (!form) return;

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    const data = new FormData(form);
    const body = [
      `Имя: ${data.get("name") || ""}`,
      `Телефон: ${data.get("phone") || ""}`,
      `Изделие: ${data.get("product") || ""}`,
      `Комментарий: ${data.get("message") || ""}`,
      `Согласие на обработку данных: ${data.get("privacy") ? "да" : "нет"}`,
    ].join("\n");
    const href = `mailto:kedrpluz@ya.ru?subject=${encodeURIComponent("Заявка на консультацию с сайта Кедр-Плюс")}&body=${encodeURIComponent(body)}`;
    window.location.href = href;
    showToast("Открываем почтовый клиент с заявкой на консультацию.");
  });
}

menuToggle?.addEventListener("click", () => {
  const isOpen = nav?.classList.toggle("is-open");
  menuToggle.setAttribute("aria-expanded", String(Boolean(isOpen)));
});

nav?.addEventListener("click", (event) => {
  if (event.target instanceof HTMLAnchorElement) {
    nav.classList.remove("is-open");
    menuToggle?.setAttribute("aria-expanded", "false");
  }
});

document.addEventListener("click", (event) => {
  if (!(event.target instanceof Element)) return;
  const target = event.target.closest("[data-lightbox-src]");
  if (!target) return;
  event.preventDefault();
  openLightbox(target.dataset.lightboxSrc, target.dataset.lightboxCaption);
});

document.addEventListener("click", (event) => {
  if (!(event.target instanceof Element)) return;
  const more = event.target.closest("[data-gallery-more]");
  if (!more) return;
  const block = more.closest("[data-gallery]");
  const category = block?.dataset.gallery;
  const state = category ? galleryState.get(category) : null;
  if (!block || !category || !state) return;
  state.limit += galleryStep;
  galleryState.set(category, state);
  renderGallery(block, state.items || []);
});

lightboxClose?.addEventListener("click", closeLightbox);
lightbox?.addEventListener("click", (event) => {
  if (event.target === lightbox) closeLightbox();
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") closeLightbox();
});

loadGalleries();
setupEstimate();
setupContactForm();
setupCaseImageFallbacks();

function setupCaseImageFallbacks() {
  document.querySelectorAll(".case-card img").forEach((image) => {
    const card = image.closest(".case-card");
    const markMissing = () => card?.classList.add("is-image-missing");
    const markLoaded = () => card?.classList.remove("is-image-missing");

    image.addEventListener("error", markMissing);
    image.addEventListener("load", markLoaded);

    if (image.complete && image.naturalWidth === 0) {
      markMissing();
    }
  });
}
