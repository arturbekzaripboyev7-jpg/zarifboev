/*
 * Dasturchi blogi — frontend qismi (Client Side Rendering).
 *
 * Server brauzerga deyarli bo'sh HTML sahifa yuboradi. Ma'lumotlarni esa
 * shu skript REST API'dan fetch() orqali oladi va sahifani brauzerning
 * o'zida chizadi. API manzillari: /api/posts/, /api/categories/, /api/auth/...
 */
"use strict";

const API = "/api";
const ENDPOINT = API + "/posts/";

// Maydonlar tavsifi: kartochka va formalar shu ro'yxat asosida chiziladi
const FIELDS = [
  {
    "name": "title",
    "label": "Sarlavha",
    "type": "char"
  },
  {
    "name": "body",
    "label": "Matn",
    "type": "text"
  },
  {
    "name": "likes",
    "label": "Yoqtirishlar",
    "type": "int",
    "ro": true
  }
];
const F = Object.fromEntries(FIELDS.map((f) => [f.name, f]));
const PARENT = {"key": "category", "url": "/api/categories/", "label": "Ruknlar", "all": "Barcha ruknlar"};

const state = {
  user: null,
  parents: [],
  posts: [],
  filters: {},
  cursor: null,
};

// ---------------------------------------------------------------- yordamchilar
const $ = (selector) => document.querySelector(selector);
const esc = (value) =>
  String(value ?? "").replace(/[&<>"']/g, (ch) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[ch]);

function num(value) {
  const [whole, frac] = String(Number(value)).split(".");
  return whole.replace(/\B(?=(\d{3})+(?!\d))/g, " ") + (frac ? "." + frac : "");
}

// Maydon qiymatini o'qishga qulay ko'rinishga keltiradi
function show(field, item) {
  const value = item[field.name];
  switch (field.type) {
    case "int":
    case "dec":
      return (field.prefix || "") + (field.plain ? value : num(value)) + (field.unit ? " " + field.unit : "");
    default:
      return value ?? "";
  }
}

function toast(message, isError = false) {
  const box = $("#toast");
  box.textContent = message;
  box.className = "toast show" + (isError ? " error" : "");
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => (box.className = "toast"), 3200);
}

// ---------------------------------------------------------------- autentifikatsiya
// JWT: login paytida access va refresh tokenlar olinadi. Access token har
// so'rovda "Authorization: Bearer ..." sarlavhasida yuboriladi.
const tokens = {
  get access() {
    return localStorage.getItem("access");
  },
  save(data) {
    if (data.access) localStorage.setItem("access", data.access);
    if (data.refresh) localStorage.setItem("refresh", data.refresh);
  },
  clear() {
    localStorage.removeItem("access");
    localStorage.removeItem("refresh");
  },
};

const hasCredentials = () => Boolean(tokens.access);
const authHeaders = () => (tokens.access ? { Authorization: "Bearer " + tokens.access } : {});

// Access token muddati tugasa, refresh token bilan yangisini olamiz
async function refreshAccess() {
  const refresh = localStorage.getItem("refresh");
  if (!refresh) return tokens.clear(), false;
  const response = await fetch(API + "/auth/token/refresh/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh }),
  });
  if (!response.ok) return tokens.clear(), false;
  tokens.save(await response.json());
  return true;
}

async function login(username, password) {
  const response = await fetch(API + "/auth/token/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!response.ok) throw new Error("Login yoki parol noto'g'ri.");
  tokens.save(await response.json());
}

async function logout() {
  tokens.clear();
}

// ---------------------------------------------------------------- API so'rovlari
function send(url, method, body) {
  const headers = { Accept: "application/json", ...authHeaders(method) };
  if (body && !(body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(body);
  }
  return fetch(url, { method, headers, body, credentials: "same-origin" });
}

async function request(url, method = "GET", body = undefined) {
  let response = await send(url, method, body);
  if (response.status === 401 && hasCredentials()) {
    // Token eskirgan: yangilab, so'rovni qaytaramiz
    if (!(await refreshAccess())) state.user = null;
    response = await send(url, method, body);
  }
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(errorText(response.status, data));
    error.status = response.status;
    throw error;
  }
  return data;
}

// DRF xatolarini ({"maydon": ["xabar"]}) tushunarli matnga aylantiradi
function errorText(status, data) {
  if (status === 429) return "Juda ko'p so'rov yuborildi (throttling). Biroz kutib, qayta urinib ko'ring.";
  if (data && data.detail) return data.detail;
  if (data && typeof data === "object" && Object.keys(data).length) {
    return Object.entries(data)
      .map(([key, value]) => {
        const label = F[key] ? F[key].label : key === PARENT.key ? PARENT.label : "";
        return (label ? label + ": " : "") + [].concat(value).join(" ");
      })
      .join("\n");
  }
  return `Xatolik yuz berdi (${status}).`;
}

async function loadMe() {
  if (!hasCredentials()) {
    state.user = null;
    return renderUser();
  }
  try {
    state.user = await request(API + "/auth/me/");
  } catch {
    state.user = null;
  }
  renderUser();
}

// ---------------------------------------------------------------- ruxsatlar (faqat interfeys uchun)
// Haqiqiy tekshiruv serverda (permissions.py). Bu yerda faqat tugmalarni yashiramiz.
const canCreate = () => Boolean(state.user);
const canEdit = (item) => Boolean(state.user && item.owner === state.user.username);

// ---------------------------------------------------------------- ro'yxatni yuklash
async function loadParents() {
  state.parents = await request(PARENT.url);
  $("#chips").innerHTML =
    `<button class="chip active" data-chip="">Hammasi</button>` +
    state.parents.map((p) => `<button class="chip" data-chip="${p.id}">${esc(p.name)}</button>`).join("");
}

async function loadPosts(append = false) {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(state.filters)) if (value !== "") params.set(key, value);
  if (append && state.cursor) params.set("cursor", state.cursor);
  $("#list").classList.add("loading");
  try {
    const data = await request(ENDPOINT + "?" + params);
    state.posts = append ? state.posts.concat(data.results) : data.results;
    renderPosts();
    renderPager(data);
  } catch (error) {
    $("#list").innerHTML = `<p class="empty">${esc(error.message)}</p>`;
  } finally {
    $("#list").classList.remove("loading");
  }
}

function refresh() {
  loadPosts();
}

// ---------------------------------------------------------------- chizish (render)
// Lentadagi bitta yozuv
function postCard(post) {
  const date = post.created.slice(0, 10).split("-").reverse().join(".");
  return `<article class="post" data-open="${post.id}">
    <div class="post-meta"><span class="tag">${esc(post.category_name)}</span><span>${date}</span><span class="owner">@${esc(post.owner)}</span></div>
    <h2>${esc(post.title)}</h2>
    
    <p class="excerpt">${esc(post.excerpt)}</p>
    <div class="post-foot">${actionButton(post)}</div>
  </article>`;
}

function renderPosts() {
  const box = $("#list");
  const items = state.posts;
  if (!items.length) {
    box.innerHTML = `<p class="empty">Hech narsa topilmadi. Qidiruv yoki filtrni o'zgartirib ko'ring.</p>`;
    return;
  }
  box.innerHTML = items.map(postCard).join("");
}

// Kursorli sahifalash: keyingi sahifa manzili "next" ichidagi cursor parametrida
function renderPager(data) {
  state.cursor = data.next ? new URL(data.next).searchParams.get("cursor") : null;
  $("#pager").innerHTML = state.cursor ? `<button class="more" data-more>Yana ko'rsatish ↓</button>` : "";
}

// "like" amali: POST /api/posts/<id>/like/
function actionButton(post) {
  return `<button class="btn act" data-action="like" data-id="${post.id}">♥ Yoqdi <b>${num(post.likes)}</b></button>`;
}

async function runAction(id) {
  if (!state.user) return openLogin();
  try {
    const updated = await request(`${ENDPOINT}${id}/like/`, "POST");
    state.posts = state.posts.map((x) => (x.id === id ? updated : x));
    renderPosts();
    if ($("#modal").open) openDetail(id);
    toast("Rahmat!");
  } catch (error) {
    toast(error.message, true);
  }
}

// Yozuvning to'liq ma'lumoti (modal oynada yoki yon panelda)
function detailHtml(item) {
  const rows = FIELDS.filter((f) => !["title"].includes(f.name) && !["text", "image", "file"].includes(f.type))
    .map((f) => `<dt>${esc(f.label)}</dt><dd>${esc(show(f, item))}</dd>`)
    .join("");
  const texts = FIELDS.filter((f) => f.type === "text" && item[f.name])
    .map((f) => `<h4>${esc(f.label)}</h4><p>${esc(item[f.name]).replace(/\n/g, "<br>")}</p>`)
    .join("");
  const picture = "";
  const file = "";
  const player = "";
  const owner = item.owner ? `<dt>Qo'shgan</dt><dd>${esc(item.owner)}</dd>` : "";
  const manage = canEdit(item)
    ? `<button class="btn ghost" data-edit="${item.id}">✎ Tahrirlash</button>
       <button class="btn danger" data-delete="${item.id}">O'chirish</button>`
    : "";
  return `
    ${picture}
    <h2 class="detail-title">${esc(item.title)}</h2>
    <dl class="facts"><dt>${esc(PARENT.label)}</dt><dd>${esc(item.category_name)}</dd>${rows}${owner}</dl>
    ${player}
    ${texts}
    <div class="detail-actions">${actionButton(item)}${file}${manage}</div>`;
}

// ---------------------------------------------------------------- modal oyna
function openModal(html) {
  $("#modalBody").innerHTML = html;
  const dialog = $("#modal");
  if (!dialog.open) dialog.showModal();
}

function closeModal() {
  $("#modal").close();
}

function openDetail(id) {
  const item = state.posts.find((x) => x.id === id);
  if (item) openModal(detailHtml(item));
}

function openLogin(mode = "login") {
  const isLogin = mode === "login";
  openModal(`
    <h2>${isLogin ? "Tizimga kirish" : "Ro'yxatdan o'tish"}</h2>
    <form class="form" data-auth="${mode}">
      <label>Login <input name="username" required autocomplete="username"></label>
      <label>Parol <input name="password" type="password" required minlength="${isLogin ? 1 : 8}"
        autocomplete="${isLogin ? "current-password" : "new-password"}"></label>
      <p class="form-error"></p>
      <button class="btn primary">${isLogin ? "Kirish" : "Ro'yxatdan o'tish"}</button>
    </form>
    <p class="hint">${isLogin ? `Hisobingiz yo'qmi? <a href="#" data-register>Ro'yxatdan o'ting</a>` : `Hisobingiz bormi? <a href="#" data-login>Kirish</a>`}</p>
    <p class="hint">Sinov uchun: <b>demo</b> / <b>demo12345</b></p>`);
}

async function submitAuth(form) {
  const username = form.username.value.trim();
  const password = form.password.value;
  try {
    if (form.dataset.auth === "register") await request(API + "/auth/register/", "POST", { username, password });
    await login(username, password);
    await loadMe();
    closeModal();
    toast(`Xush kelibsiz, ${state.user.username}!`);
    refresh();
  } catch (error) {
    form.querySelector(".form-error").textContent = error.message;
  }
}

// ---------------------------------------------------------------- qo'shish va tahrirlash formasi
function fieldInput(f, item) {
  const value = item ? item[f.name] : f.default ?? "";
  switch (f.type) {
    case "text":
      return `<label class="wide">${esc(f.label)}<textarea name="${f.name}" rows="4">${esc(value)}</textarea></label>`;
    default: {
      const type = { int: "number", dec: "number", date: "date", email: "email" }[f.type] || "text";
      const extra = f.type === "dec" ? ` step="${f.step}" min="0"` : f.type === "int" ? ' step="1" min="0"' : "";
      return `<label>${esc(f.label)}<input type="${type}" name="${f.name}" value="${esc(value)}"${extra} ${f.type === "email" ? "" : "required"}></label>`;
    }
  }
}

function openForm(item = null) {
  const parentOptions = state.parents
    .map((p) => `<option value="${p.id}" ${item && item.category === p.id ? "selected" : ""}>${esc(p.name)}</option>`)
    .join("");
  openModal(`
    <h2>${item ? "Tahrirlash" : "Yangi: Maqola"}</h2>
    <form class="form grid-form" data-form="${item ? item.id : ""}">
      <label>${esc(PARENT.label)}<select name="${PARENT.key}" required>${parentOptions}</select></label>
      ${FIELDS.filter((f) => !f.ro).map((f) => fieldInput(f, item)).join("")}
      <p class="form-error wide"></p>
      <button class="btn primary wide">${item ? "Saqlash" : "Qo'shish"}</button>
    </form>`);
}

// Formadagi qiymatlarni API'ga yuboriladigan ko'rinishga yig'adi
function collectForm(form) {
  const data = { [PARENT.key]: form.elements[PARENT.key].value };
  for (const f of FIELDS.filter((x) => !x.ro)) {
    const input = form.elements[f.name];
    data[f.name] = f.type === "bool" ? input.checked : input.value;
  }
  return data;
}

async function submitForm(form) {
  const id = form.dataset.form;
  try {
    if (id) await request(`${ENDPOINT}${id}/`, "PATCH", collectForm(form));
    else await request(ENDPOINT, "POST", collectForm(form));
    closeModal();
    toast(id ? "O'zgarishlar saqlandi." : "Muvaffaqiyatli qo'shildi.");
    refresh();
  } catch (error) {
    form.querySelector(".form-error").textContent = error.message;
  }
}

async function removeItem(id) {
  if (!confirm("Rostdan ham o'chirmoqchimisiz?")) return;
  try {
    await request(`${ENDPOINT}${id}/`, "DELETE");
    if ($("#modal").open) closeModal();
    toast("O'chirildi.");
    refresh();
  } catch (error) {
    toast(error.message, true);
  }
}

// ---------------------------------------------------------------- foydalanuvchi bloki
function renderUser() {
  const box = $("#userBox");
  if (!state.user) {
    box.innerHTML = `<button class="btn primary" data-login>Kirish</button>`;
    return;
  }
  box.innerHTML = `
    <span class="who" title="${state.user.is_staff ? "Administrator" : "Foydalanuvchi"}">👤 ${esc(state.user.username)}</span>
    ${canCreate() ? `<button class="btn primary" data-new>+ Maqola</button>` : ""}
    <button class="btn ghost" data-logout>Chiqish</button>`;
}

// ---------------------------------------------------------------- hodisalar
function readFilters() {
  const form = $("#filters");
  state.filters = Object.fromEntries(new FormData(form));
  state.filters[PARENT.key] = document.querySelector(".chip.active")?.dataset.chip ?? "";
  refresh();
}

let searchTimer;
$("#filters").addEventListener("input", (event) => {
  clearTimeout(searchTimer);
  searchTimer = setTimeout(readFilters, event.target.type === "search" ? 350 : 0);
});
$("#filters").addEventListener("submit", (event) => event.preventDefault());

document.addEventListener("submit", (event) => {
  const form = event.target;
  if (form.dataset.auth) {
    event.preventDefault();
    submitAuth(form);
  } else if (form.dataset.form !== undefined) {
    event.preventDefault();
    submitForm(form);
  }
});

document.addEventListener("click", async (event) => {
  const target = event.target.closest("button, a, [data-open], [data-select]");
  if (!target) return;
  const data = target.dataset;
  if (data.login !== undefined) return event.preventDefault(), openLogin("login");
  if (data.register !== undefined) return event.preventDefault(), openLogin("register");
  if (data.logout !== undefined) {
    await logout();
    state.user = null;
    renderUser();
    toast("Tizimdan chiqdingiz.");
    return refresh();
  }
  if (data.close !== undefined) return closeModal();
  if (data.new !== undefined) return openForm();
  if (data.action) return event.stopPropagation(), runAction(Number(data.id));
  if (data.edit) return openForm(state.posts.find((x) => x.id === Number(data.edit)));
  if (data.delete) return removeItem(Number(data.delete));
  if (data.chip !== undefined) {
    document.querySelectorAll(".chip").forEach((chip) => chip.classList.toggle("active", chip === target));
    return readFilters();
  }
  if (data.more !== undefined) return loadPosts(true);
  if (data.open) return openDetail(Number(data.open));
});

$("#modal").addEventListener("click", (event) => {
  if (event.target.id === "modal") closeModal(); // fon ustiga bosilganda yopiladi
});

// ---------------------------------------------------------------- ishga tushirish
(async function start() {
  await loadMe();
  try {
    await loadParents();
  } catch (error) {
    toast(error.message, true);
  }
  readFilters();
})();
