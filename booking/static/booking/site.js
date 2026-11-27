(() => {
  "use strict";
  const $ = selector => document.querySelector(selector);
  const escape = text => String(text ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const money = value => Number(value).toLocaleString("ru-RU", { maximumFractionDigits: 0 }) + " ₽";
  const dateLabel = value => new Date(value + "T12:00:00").toLocaleDateString("ru-RU", { day: "numeric", month: "long", weekday: "short" });
  const list = data => Array.isArray(data) ? data : data.results || [];
  let services = [], slots = [], selected = null, request = null, receipt = null;
  const referenceImageInput = $('[name="reference_images"]');
  const referenceImageError = $("#reference-image-error");
  const referenceImagePreview = $("#reference-image-preview");
  const allowedImageTypes = new Set(["image/jpeg", "image/png", "image/webp"]);
  let referenceImageErrorMessage = "", referenceImageUrls = [];
  const examples = [
    ["Окрашивание / тонирование", "Глубокий цвет и мягкие переходы. Оттенок, который отражает вас.", [["Short", "9 000–12 000 ₽"], ["Medium", "12 000–14 000 ₽"], ["Long", "13 000–15 000 ₽"]]],
    ["Обесцвечивание + окрашивание", "Выход в светлый и чистый цвет. Работа с вашей индивидуальной базой.", [["Short", "13 000–16 000 ₽"], ["Medium", "16 000–22 000 ₽"], ["Long", "19 000–27 000 ₽"]]],
    ["Дизайн", "Цветовые блоки, рисунки и смелые сочетания. Никаких правил — только вы.", [["Стоимость", "По консультации"]]],
    ["Стрижка", "Форма, которая работает на вас. Мытьё, консультация и укладка включены.", [["Любая форма", "7 000 ₽"]]],
    ["Укладка", "Текстура, объём или гладкость. Для особенного дня или просто для себя.", [["Укладка", "4 000–15 000 ₽"]]],
    ["Mystery Box", "Доверьтесь мастеру. Образ-сюрприз для тех, кто готов к переменам.", [["Стоимость", "По консультации"]]]
  ];
  async function api(url, options = {}) {
    const response = await fetch(url, { credentials: "same-origin", ...options });
    let data;
    try { data = await response.json(); } catch { throw new Error("Не удалось прочитать ответ сервера."); }
    if (!response.ok) {
      const error = new Error(typeof data.detail === "string" ? data.detail : Object.values(data).flat().join(" "));
      error.fields = data;
      throw error;
    }
    return data;
  }
  function renderReferenceImages() {
    referenceImageUrls.forEach(url => URL.revokeObjectURL(url));
    referenceImageUrls = [];
    const files = Array.from(referenceImageInput.files);
    referenceImageErrorMessage = "";
    if (files.length > 5) {
      referenceImageErrorMessage = "Можно прикрепить не больше 5 фотографий.";
    } else if (files.some(file => !allowedImageTypes.has(file.type))) {
      referenceImageErrorMessage = "Поддерживаются только JPG, PNG и WebP.";
    } else if (files.some(file => file.size > 10 * 1024 * 1024)) {
      referenceImageErrorMessage = "Размер каждой фотографии не должен превышать 10 МБ.";
    }

    referenceImagePreview.innerHTML = files.map(file => {
      const url = URL.createObjectURL(file);
      referenceImageUrls.push(url);
      return `<figure><img src="${url}" alt=""><figcaption>${escape(file.name)}<small>${(file.size / 1048576).toFixed(1)} МБ</small></figcaption></figure>`;
    }).join("");
    referenceImageInput.setCustomValidity(referenceImageErrorMessage);
    referenceImageError.textContent = referenceImageErrorMessage;
    referenceImageError.hidden = !referenceImageErrorMessage;
    $("#submit").disabled = Boolean(referenceImageErrorMessage) || !$("#time-select");
  }
  function route() {
    const page = location.hash.slice(1).split("?")[0] || "home";
    const target = page === "about" ? "home" : ["home", "services", "booking", "success"].includes(page) ? page : "home";
    document.querySelectorAll("[data-page]").forEach(el => el.hidden = el.dataset.page !== target);
    document.querySelectorAll("nav a").forEach(a => {
      if (a.hash === "#" + page) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current");
    });
    const service = new URLSearchParams(location.hash.split("?")[1]).get("service");
    if (target === "booking" && service) {
      const radio = Array.from(document.querySelectorAll('[name="service"]')).find(el => el.value === service);
      if (radio && !radio.checked) { radio.checked = true; selectService(service); }
    }
    if (target === "success" && !receipt) {
      location.replace("#booking");
      return;
    }
    if (page === "about") $("#about-section").scrollIntoView(); else window.scrollTo(0, 0);
  }
  function renderCatalog(failed = false) {
    const cards = services.length ? services.map(s => [s.title, s.description, [["Стоимость от", money(s.price)], ["Длительность", s.duration_minutes + " мин."]], s.id]) : examples;
    $("#catalog-status").hidden = !!services.length;
    $("#catalog-status").textContent = failed ? "Актуальный каталог временно недоступен. Ниже — ориентиры из прототипа, не действующее предложение." : "Каталог ещё не опубликован. Ниже — ориентиры из прототипа; актуальные цены появятся после добавления услуг мастером.";
    $("#catalog").innerHTML = cards.map((card, i) => `<article class="price-card"><span class="eyebrow">0${i + 1} / HAIR SERVICE</span><h3>${escape(card[0])}</h3><div class="details">${card[2].map(row => `<div class="price-line"><span>${escape(row[0])}</span><strong>${escape(row[1])}</strong></div>`).join("")}</div><p>${escape(card[1])}</p><a class="button outline" href="#booking${card[3] ? "?service=" + card[3] : ""}">Выбрать услугу ↗</a></article>`).join("");
    if (!services.length) {
      $("#service-options").innerHTML = `<div class="status">${failed ? "Не удалось загрузить услуги." : "Мастер пока не добавил услуги для онлайн-записи."}<br><button type="button" class="button outline compact" id="retry">Обновить каталог</button></div>`;
      $("#retry").onclick = loadServices;
      $("#slots").innerHTML = `<div class="status">Доступные даты появятся после публикации услуг.</div>`;
      updateSummary();
      return;
    }
    $("#service-options").innerHTML = services.map((s, i) => `<label class="choice"><input type="radio" name="service" value="${s.id}" ${i === 0 ? "checked" : ""} required><span>${escape(s.title)}<small>от ${money(s.price)} · ${escape(s.duration_minutes)} мин.</small></span></label>`).join("");
    document.querySelectorAll('[name="service"]').forEach(input => input.addEventListener("change", () => selectService(input.value)));
    const requested = new URLSearchParams(location.hash.split("?")[1]).get("service");
    const requestedRadio = Array.from(document.querySelectorAll('[name="service"]')).find(el => el.value === requested);
    if (requestedRadio) requestedRadio.checked = true;
    selectService(requestedRadio?.value || services[0].id);
  }
  function updateSummary() {
    const slot = slots.find(s => String(s.id) === $("#time-select")?.value);
    $("#summary").innerHTML = `<span class="eyebrow">Ваш будущий образ</span><h3>${escape(selected?.title || "Выберите услугу")}</h3><div class="price-line"><span>Консультация</span><strong>Включена</strong></div><div class="price-line"><span>Длительность</span><strong>${selected ? escape(selected.duration_minutes) + " мин." : "—"}</strong></div>${slot ? `<div class="price-line"><span>${escape(dateLabel(slot.date))}</span><strong>${escape(slot.start_time.slice(0, 5))}</strong></div>` : ""}<div class="total">${selected ? money(selected.price) : "—"}</div><p>Предварительная стоимость. Точную цену согласуем после консультации.</p><div class="hint">Заявка — ещё не подтверждённая запись. Я свяжусь с вами, чтобы обсудить детали.</div>`;
  }
  async function selectService(id) {
    if (request) request.abort();
    request = new AbortController();
    const signal = request.signal;
    selected = services.find(s => String(s.id) === String(id));
    slots = [];
    $("#submit").disabled = true;
    $("#slots").innerHTML = `<p role="status">Ищем свободное время…</p>`;
    updateSummary();
    try {
      const result = list(await api(`/api/slots/?service_id=${encodeURIComponent(id)}`, { signal }));
      const now = new Date();
      slots = result.filter(s => s.is_available && new Date(`${s.date}T${s.start_time}`) > now);
      if (!slots.length) {
        $("#slots").innerHTML = `<div class="status">Пока нет свободных окошек для этой услуги. Выберите другую услугу или загляните позже.</div>`;
        return;
      }
      const dates = [...new Set(slots.map(s => s.date))].sort();
      $("#slots").innerHTML = `<div class="two-col"><label>Дата *<select id="date-select" name="date" required>${dates.map(d => `<option value="${escape(d)}">${escape(dateLabel(d))}</option>`).join("")}</select></label><label>Время *<select id="time-select" name="slot" required></select></label></div>`;
      const updateTimes = () => {
        $("#time-select").innerHTML = slots.filter(s => s.date === $("#date-select").value).map(s => `<option value="${s.id}">${escape(s.start_time.slice(0, 5))} — ${escape(s.end_time.slice(0, 5))}</option>`).join("");
        updateSummary();
      };
      $("#date-select").onchange = updateTimes;
      $("#time-select").onchange = updateSummary;
      updateTimes();
      $("#submit").disabled = Boolean(referenceImageErrorMessage);
    } catch (error) {
      if (error.name === "AbortError") return;
      $("#slots").innerHTML = `<div class="status">Не удалось загрузить расписание.<br><button type="button" class="button outline compact" id="retry-slots">Попробовать ещё</button></div>`;
      $("#retry-slots").onclick = () => selectService(id);
    }
  }
  async function loadServices() {
    try { services = list(await api("/api/services/")); renderCatalog(); }
    catch { services = []; renderCatalog(true); }
  }
  async function loadPortfolio() {
    try {
      const items = list(await api("/api/portfolio/"));
      if (!items.length) return;
      $("#portfolio-heading").textContent = "Работы";
      $("#portfolio-note").hidden = true;
      $("#portfolio").innerHTML = items.map((item, i) => {
        const url = item.image || item.image_url || "";
        const valid = /^https?:\/\//i.test(url) || /^\/(?!\/)/.test(url);
        return `<figure>${valid ? `<img src="${escape(url)}" alt="${escape(item.title)}" loading="lazy">` : `<div class="status">Фото скоро появится</div>`}<figcaption>${escape(item.title)}<span>${String(i + 1).padStart(2, "0")} / HAIR ART</span></figcaption></figure>`;
      }).join("");
    } catch { $("#portfolio-note").textContent = "Портфолио временно недоступно. Сейчас показаны фотографии для вдохновения, не работы мастера."; }
  }
  $("#booking-form").addEventListener("submit", async event => {
    event.preventDefault();
    const form = event.currentTarget;
    if (!form.reportValidity() || !$("#time-select")) return;
    const data = new FormData(form);
    const slot = slots.find(s => String(s.id) === data.get("slot"));
    const service = selected;
    if (!slot || !service) return;
    $("#submit").disabled = true;
    $("#submit").textContent = "Отправляем…";
    $("#form-error").hidden = true;
    try {
      const payload = new FormData();
      payload.set("service", service.id);
      payload.set("slot", slot.id);
      payload.set("guest_name", data.get("guest_name").trim());
      payload.set("guest_phone", data.get("guest_phone").trim());
      payload.set("guest_comment", data.get("guest_comment").trim());
      data.getAll("reference_images").forEach(file => {
        if (file instanceof File && file.name) payload.append("reference_images", file);
      });
      receipt = await api("/api/applications/", { method: "POST", body: payload });
      $("#receipt").innerHTML = `<h3>${escape(service.title)}</h3><p>${escape(dateLabel(slot.date))} · ${escape(slot.start_time.slice(0, 5))}<br>Контакт: ${escape(payload.guest_phone)}<br>Заявка № ${escape(receipt.id)}</p>`;
      form.reset();
      renderReferenceImages();
      location.hash = "success";
      await loadServices();
    } catch (error) {
      $("#form-error").hidden = false;
      $("#form-error").className = "error";
      $("#form-error").textContent = error.message || "Не удалось отправить заявку. Попробуйте ещё раз.";
      if (error.fields?.slot) await selectService(service.id);
    } finally {
      $("#submit").textContent = "Отправить заявку ↗";
      $("#submit").disabled = !$("#time-select") || Boolean(referenceImageErrorMessage);
    }
  });
  referenceImageInput.addEventListener("change", renderReferenceImages);
  window.addEventListener("hashchange", route);
  route();
  loadServices();
  loadPortfolio();
})();
