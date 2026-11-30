"use strict";

const SVG = "http://www.w3.org/2000/svg";
const money = new Intl.NumberFormat("es-CO", { style: "currency", currency: "COP", notation: "compact", maximumFractionDigits: 1 });
const number = new Intl.NumberFormat("es-CO");
const shortDate = new Intl.DateTimeFormat("es-CO", { day: "numeric", month: "short" });
const $ = (selector) => document.querySelector(selector);

let days = 30;

async function api(path, options) {
  const response = await fetch(path, options);
  const body = await response.json();
  if (!response.ok) throw new Error(typeof body.detail === "string" ? body.detail : "Datos no válidos");
  return body;
}

// Crea elementos con textContent: los datos nunca se interpretan como HTML.
function el(tag, attributes = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  node.append(...children);
  return node;
}

function svg(tag, attributes, parent) {
  const node = document.createElementNS(SVG, tag);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  parent.append(node);
  return node;
}

const parseDay = (iso) => new Date(`${iso}T00:00:00`);

async function loadSummary() {
  const data = await api(`/api/summary?days=${days}`);
  $("#k-value").textContent = money.format(data.inventory_value);
  $("#k-products").textContent = `${data.products} productos activos`;
  $("#k-in").textContent = number.format(data.units_in);
  $("#k-out").textContent = number.format(data.units_out);
  $("#k-low").textContent = data.low_stock;
  $("#k-low-note").textContent = data.low_stock ? "⚠ conviene reabastecer" : "✓ todo en orden";
}

// Barra con esquinas redondeadas solo arriba, apoyada en la línea base.
function barPath(x, y, width, height) {
  const r = Math.min(3, width / 2, height);
  return `M${x},${y + height}V${y + r}Q${x},${y} ${x + r},${y}H${x + width - r}Q${x + width},${y} ${x + width},${y + r}V${y + height}Z`;
}

async function loadDaily() {
  let data = await api(`/api/movements/daily?days=${days}`);
  const byWeek = days > 45;
  if (byWeek) {
    // En 90 días las barras diarias no se leen: se agrupan de siete en siete.
    const weeks = [];
    for (let i = data.length; i > 0; i -= 7) {
      const slice = data.slice(Math.max(0, i - 7), i);
      weeks.unshift({ date: slice[0].date, in: slice.reduce((s, d) => s + d.in, 0), out: slice.reduce((s, d) => s + d.out, 0) });
    }
    data = weeks;
  }
  $("#chart-daily").closest(".card").querySelector("h2").textContent = byWeek ? "Movimientos por semana" : "Movimientos por día";

  const width = 760, height = 260, left = 34, bottom = 24, top = 8;
  const plot = height - bottom - top;
  const max = Math.max(4, ...data.flatMap((d) => [d.in, d.out]));
  const step = Math.ceil(max / 4);
  const scale = plot / (step * 4);
  const slot = (width - left) / data.length;
  const bar = Math.max(2, Math.min(14, slot / 2 - 2));

  const chart = document.createElementNS(SVG, "svg");
  chart.setAttribute("viewBox", `0 0 ${width} ${height}`);
  chart.setAttribute("role", "img");
  chart.setAttribute("aria-label", "Entradas y salidas de inventario en el tiempo");

  for (let i = 0; i <= 4; i++) {
    const y = top + plot - i * step * scale;
    svg("line", { x1: left, x2: width, y1: y, y2: y, class: "gridline" }, chart);
    svg("text", { x: left - 8, y: y + 4, "text-anchor": "end" }, chart).textContent = i * step;
  }

  const every = Math.ceil(data.length / 7);
  data.forEach((d, i) => {
    const x = left + i * slot;
    const center = x + slot / 2;
    for (const [key, offset] of [["in", -bar - 1], ["out", 1]]) {
      if (!d[key]) continue;
      const h = d[key] * scale;
      svg("path", { d: barPath(center + offset, top + plot - h, bar, h), class: `bar-${key}` }, chart);
    }
    if (i % every === 0) {
      svg("text", { x: center, y: height - 6, "text-anchor": "middle" }, chart).textContent = shortDate.format(parseDay(d.date));
    }
    // Zona sensible más ancha que las barras para mostrar el detalle.
    const hit = svg("rect", { x, y: top, width: slot, height: plot, class: "hit" }, chart);
    const label = `${byWeek ? "Semana del " : ""}${shortDate.format(parseDay(d.date))}\nEntradas: ${d.in}\nSalidas: ${d.out}`;
    hit.addEventListener("pointermove", (event) => showTooltip(event, label));
    hit.addEventListener("pointerleave", hideTooltip);
  });
  $("#chart-daily").replaceChildren(chart);

  $("#table-daily").replaceChildren(
    el("tr", {}, el("th", {}, byWeek ? "Semana del" : "Día"), el("th", { class: "num" }, "Entradas"), el("th", { class: "num" }, "Salidas")),
    ...data.map((d) => el("tr", {}, el("td", {}, d.date), el("td", { class: "num" }, String(d.in)), el("td", { class: "num" }, String(d.out))))
  );
}

function showTooltip(event, text) {
  const tooltip = $("#tooltip");
  tooltip.textContent = text;
  tooltip.hidden = false;
  tooltip.style.left = `${Math.min(event.clientX + 14, window.innerWidth - tooltip.offsetWidth - 8)}px`;
  tooltip.style.top = `${event.clientY - 10}px`;
}

function hideTooltip() {
  $("#tooltip").hidden = true;
}

async function loadCategories() {
  const data = await api("/api/categories");
  const max = Math.max(1, ...data.map((d) => d.value));
  $("#categories").replaceChildren(...data.map((d) => {
    const fill = el("div", { class: "fill" });
    fill.style.width = `${(d.value / max) * 100}%`;
    return el("li", {},
      el("div", { class: "label" }, el("span", {}, d.category), el("span", {}, money.format(d.value))),
      el("div", { class: "track" }, fill));
  }));
}

function status(product) {
  if (product.stock === 0) return ["empty", "✕ Agotado"];
  if (product.stock <= product.min_stock) return ["low", "⚠ Bajo"];
  return ["ok", "✓ Disponible"];
}

async function loadProducts() {
  const search = $("#search").value.trim();
  const products = await api(`/api/products?search=${encodeURIComponent(search)}`);
  // Primero lo que necesita atención.
  products.sort((a, b) => (a.stock - a.min_stock) - (b.stock - b.min_stock));
  $("#products").replaceChildren(...products.map((p) => {
    const [kind, text] = status(p);
    return el("tr", {},
      el("td", {}, p.name, el("br"), el("small", {}, p.sku)),
      el("td", {}, p.category),
      el("td", { class: "num" }, String(p.stock)),
      el("td", { class: "num" }, String(p.min_stock)),
      el("td", {}, el("span", { class: `status ${kind}` }, text)));
  }));

  const select = $("#form select[name=product_id]");
  if (!search) {
    const current = select.value;
    const sorted = [...products].sort((a, b) => a.name.localeCompare(b.name, "es"));
    select.replaceChildren(...sorted.map((p) => el("option", { value: p.id }, `${p.name} (${p.stock})`)));
    if (current) select.value = current;
  }
}

async function loadRecent() {
  const movements = await api("/api/movements");
  $("#recent").replaceChildren(...movements.map((m) => el("li", {},
    el("span", {}, m.product, el("small", {}, new Date(m.created_at).toLocaleString("es-CO", { dateStyle: "medium", timeStyle: "short" }))),
    el("b", {}, m.kind === "in" ? `+${m.quantity} entrada` : `−${m.quantity} salida`))));
}

const refresh = () => Promise.all([loadSummary(), loadDaily(), loadCategories(), loadProducts(), loadRecent()]);

document.querySelectorAll("[data-days]").forEach((button) => button.addEventListener("click", () => {
  days = Number(button.dataset.days);
  document.querySelectorAll("[data-days]").forEach((b) => b.classList.toggle("active", b === button));
  Promise.all([loadSummary(), loadDaily()]);
}));

$("#theme").addEventListener("click", () => {
  const root = document.documentElement;
  root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
});

$("#search").addEventListener("input", loadProducts);

$("#form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = new FormData(event.target);
  const message = $("#message");
  try {
    await api("/api/movements", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ product_id: Number(data.get("product_id")), kind: data.get("kind"), quantity: Number(data.get("quantity")) }),
    });
    message.className = "success";
    message.textContent = "✓ Movimiento guardado";
    await refresh();
  } catch (error) {
    message.className = "error";
    message.textContent = `✕ ${error.message}`;
  }
});

refresh();
