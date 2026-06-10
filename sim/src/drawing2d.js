const NS = "http://www.w3.org/2000/svg";

const points = [
  { no: 1, id: "J1 NEMA", kind: "nema", x: 8.0, y: 8.0, z: 10.0, note: "Taban yaw eksen merkezi" },
  { no: 2, id: "J2 NEMA", kind: "nema", x: 8.0, y: 8.0, z: 15.0, note: "Omuz eksen merkezi" },
  { no: 3, id: "J3 NEMA", kind: "nema", x: 8.0, y: 12.5, z: 33.0, note: "Dirsek eksen merkezi" },
  { no: 4, id: "J4 NEMA", kind: "nema", x: 8.0, y: 8.0, z: 51.0, note: "Bilek / 4. NEMA eksen merkezi" },
  { no: 5, id: "S1 servo", kind: "servo", x: 8.0, y: 6.0, z: 65.0, note: "Servo 1 horn / saft referansi" },
  { no: 6, id: "S2 servo", kind: "servo", x: 9.5, y: 6.0, z: 70.5, note: "Servo 2 horn / saft referansi" },
  { no: 7, id: "Tutacak", kind: "wood", x: 9.5, y: 6.0, z: 76.0, note: "Ahsap / yesil tutacak baglanti noktasi" },
  { no: 8, id: "Tepsi uc orta", kind: "tray", x: 8.0, y: 16.0, z: 79.0, note: "Olculen yesil tepsi on uc orta hatti" },
];

const vectors = [
  ["J1 -> J2", "J1 NEMA", "J2 NEMA"],
  ["J2 -> J3", "J2 NEMA", "J3 NEMA"],
  ["J3 -> J4", "J3 NEMA", "J4 NEMA"],
  ["J4 -> S1", "J4 NEMA", "S1 servo"],
  ["S1 -> S2", "S1 servo", "S2 servo"],
  ["S2 -> Tutacak", "S2 servo", "Tutacak"],
  ["Tutacak -> Tepsi ucu", "Tutacak", "Tepsi uc orta"],
];

const tray = {
  widthX: 19.5,
  depthY: 10.0,
  heightZ: 2.5,
  rear: point("Tutacak"),
  tip: point("Tepsi uc orta"),
};

drawSideView();
drawTopView();
renderTables();

function point(id) {
  return points.find((p) => p.id === id);
}

function drawSideView() {
  const svg = setupSvg("side-view");
  const view = {
    originX: 260,
    originY: 690,
    yZero: 8,
    yScale: 30,
    zScale: 8,
  };
  const toSide = (p) => ({
    x: view.originX + (p.y - view.yZero) * view.yScale,
    y: view.originY - p.z * view.zScale,
  });

  drawSideGrid(svg, view);
  drawSideAxes(svg, view);
  drawTraySide(svg, toSide(tray.rear), toSide(tray.tip));
  drawCenterChain(svg, points.map(toSide));

  drawSideYOffset(svg, toSide, "J2 NEMA", "J3 NEMA", "+4.5 cm Y");
  drawSideYOffset(svg, toSide, "J3 NEMA", "J4 NEMA", "-4.5 cm Y");
  drawSideYOffset(svg, toSide, "J4 NEMA", "S1 servo", "-2 cm Y");
  drawSideYOffset(svg, toSide, "Tutacak", "Tepsi uc orta", "+10 cm Y");

  for (const p of points) {
    drawSidePart(svg, toSide(p), p);
  }

  drawZStack(svg, view);
  drawPointLegend(svg, 560, 82);
  drawVectorLegend(svg, 560, 380);
}

function drawTopView() {
  const svg = setupSvg("top-view");
  const view = {
    originX: 78,
    originY: 548,
    scale: 23,
  };
  const toTop = (p) => ({
    x: view.originX + p.x * view.scale,
    y: view.originY - p.y * view.scale,
  });

  drawTopGrid(svg, view);
  drawTopAxes(svg, view);
  drawPlatformTop(svg, view);
  drawTrayTop(svg, toTop(tray.tip), view);
  drawCenterChain(svg, points.map(toTop));
  drawTopFootprints(svg, toTop);
  drawTopLegend(svg, 550, 96);
}

function drawSideGrid(svg, view) {
  for (let z = 0; z <= 80; z += 10) {
    const y = view.originY - z * view.zScale;
    line(svg, 28, y, 1080, y, "grid");
    drawText(svg, 42, y - 4, `Z${z}`, "grid-label");
  }
  for (let yCm = 2; yCm <= 18; yCm += 2) {
    const x = view.originX + (yCm - view.yZero) * view.yScale;
    line(svg, x, 48, x, 704, "grid");
    drawText(svg, x - 12, 720, `Y${yCm}`, "grid-label");
  }
}

function drawSideAxes(svg, view) {
  line(svg, view.originX, view.originY, view.originX + 330, view.originY, "axis");
  line(svg, view.originX, view.originY, view.originX, 36, "axis");
  drawText(svg, view.originX + 338, view.originY + 5, "+Y", "axis-text");
  drawText(svg, view.originX + 10, 48, "+Z", "axis-text");
}

function drawTopGrid(svg, view) {
  for (let xCm = 0; xCm <= 22; xCm += 2) {
    const x = view.originX + xCm * view.scale;
    line(svg, x, view.originY, x, view.originY - 18 * view.scale, "grid");
    drawText(svg, x - 11, view.originY + 18, `${xCm}`, "grid-label");
  }
  for (let yCm = 0; yCm <= 18; yCm += 2) {
    const y = view.originY - yCm * view.scale;
    line(svg, view.originX, y, view.originX + 22 * view.scale, y, "grid");
    drawText(svg, view.originX - 28, y + 4, `${yCm}`, "grid-label");
  }
}

function drawTopAxes(svg, view) {
  line(svg, view.originX, view.originY, view.originX + 535, view.originY, "axis");
  line(svg, view.originX, view.originY, view.originX, view.originY - 450, "axis");
  drawText(svg, view.originX + 542, view.originY + 5, "+X", "axis-text");
  drawText(svg, view.originX - 14, view.originY - 462, "+Y", "axis-text");
}

function drawPlatformTop(svg, view) {
  rect(svg, view.originX, view.originY - 18 * view.scale, 22 * view.scale, 18 * view.scale, "platform");

  const j1 = point("J1 NEMA");
  const j1x = view.originX + j1.x * view.scale;
  const j1y = view.originY - j1.y * view.scale;
  drawDim(svg, view.originX, j1y + 32, j1x, j1y + 32, "J1 x 8");
  drawDim(svg, j1x - 34, view.originY, j1x - 34, j1y, "J1 y 8");
}

function drawTrayTop(svg, tip, view) {
  const w = tray.widthX * view.scale;
  const d = tray.depthY * view.scale;
  rect(svg, tip.x - w / 2, tip.y, w, d, "tray");
  drawDim(svg, tip.x - w / 2, tip.y - 26, tip.x + w / 2, tip.y - 26, "yesil genislik X 19.5 cm");
  drawDim(svg, tip.x - w / 2 - 28, tip.y, tip.x - w / 2 - 28, tip.y + d, "Y 10 cm");
  drawText(svg, tip.x - 52, tip.y + d - 18, "yesil tepsi", "inside-label");
}

function drawTraySide(svg, rear, tip) {
  const height = tray.heightZ * 8;
  rect(svg, rear.x, tip.y, tip.x - rear.x, height, "tray");
  drawDim(svg, rear.x, tip.y - 24, tip.x, tip.y - 24, "Y derinlik 10 cm");
  drawDim(svg, tip.x + 24, tip.y + height, tip.x + 24, tip.y, "Z 2.5 cm");
}

function drawCenterChain(svg, screenPoints) {
  const d = screenPoints.map((p) => `${p.x},${p.y}`).join(" ");
  svg.appendChild(el("polyline", { points: d, class: "center-chain" }));
}

function drawSidePart(svg, p, modelPoint) {
  const size = modelPoint.kind === "nema" ? 36 : modelPoint.kind === "servo" ? 28 : 18;
  const className = modelPoint.kind === "nema" ? "motor" : modelPoint.kind === "servo" ? "servo" : modelPoint.kind;
  rect(svg, p.x - size / 2, p.y - size / 2, size, size, className);
  circle(svg, p.x, p.y, 5, "shaft");
  drawNumber(svg, p.x, p.y, modelPoint.no);
}

function drawSideYOffset(svg, toSide, aId, bId, label) {
  const a = toSide(point(aId));
  const b = toSide(point(bId));
  const y = (a.y + b.y) / 2;
  const x1 = a.x;
  const x2 = b.x;
  if (Math.abs(x2 - x1) < 6) return;
  drawDim(svg, x1, y, x2, y, label);
}

function drawZStack(svg, view) {
  const x = 1010;
  const rows = [
    ["1-2", point("J1 NEMA").z, point("J2 NEMA").z],
    ["2-3", point("J2 NEMA").z, point("J3 NEMA").z],
    ["3-4", point("J3 NEMA").z, point("J4 NEMA").z],
    ["4-5", point("J4 NEMA").z, point("S1 servo").z],
    ["5-6", point("S1 servo").z, point("S2 servo").z],
    ["6-7", point("S2 servo").z, point("Tutacak").z],
  ];

  drawText(svg, 960, 78, "Z olcu zinciri", "legend-title");
  for (const [name, za, zb] of rows) {
    const ya = view.originY - za * view.zScale;
    const yb = view.originY - zb * view.zScale;
    drawDim(svg, x, ya, x, yb, `${name}: ${fmt(zb - za)} cm`);
  }
  drawText(svg, 936, 96, "7-8 uc farki: +3 cm", "note");
}

function drawPointLegend(svg, x, y) {
  const width = 342;
  const rowH = 30;
  rect(svg, x - 14, y - 28, width, rowH * points.length + 52, "legend-box");
  drawText(svg, x, y, "Numarali merkezler (cm)", "legend-title");
  points.forEach((p, index) => {
    const yy = y + 28 + index * rowH;
    drawNumber(svg, x + 12, yy - 5, p.no, "legend-number");
    drawText(svg, x + 34, yy, `${p.id}`, "legend-label");
    drawText(svg, x + 155, yy, `X${fmt(p.x)} Y${fmt(p.y)} Z${fmt(p.z)}`, "legend-coord");
  });
}

function drawVectorLegend(svg, x, y) {
  const width = 412;
  const rowH = 25;
  rect(svg, x - 14, y - 28, width, rowH * vectors.length + 54, "legend-box");
  drawText(svg, x, y, "Baglanti vektorleri", "legend-title");
  vectors.forEach(([name, aId, bId], index) => {
    const a = point(aId);
    const b = point(bId);
    const dx = b.x - a.x;
    const dy = b.y - a.y;
    const dz = b.z - a.z;
    const length = Math.hypot(dx, dy, dz);
    const yy = y + 28 + index * rowH;
    drawText(svg, x, yy, name, "legend-label");
    drawText(svg, x + 132, yy, `dX ${signed(dx)}  dY ${signed(dy)}  dZ ${signed(dz)}`, "legend-coord");
    drawText(svg, x + 328, yy, `L ${fmt(length)}`, "legend-coord");
  });
}

function drawTopFootprints(svg, toTop) {
  const groups = groupTopPoints();
  for (const group of groups) {
    const p = toTop(group.anchor);
    circle(svg, p.x, p.y, 6, "top-dot");
    const label = group.items.map((item) => item.no).join("/");
    const bx = p.x + group.badge.dx;
    const by = p.y + group.badge.dy;
    line(svg, p.x, p.y, bx, by, "leader");
    drawBadge(svg, bx, by, label);
  }
}

function groupTopPoints() {
  return [
    { anchor: { x: 8.0, y: 8.0 }, items: [point("J1 NEMA"), point("J2 NEMA"), point("J4 NEMA")], badge: { dx: 48, dy: -32 } },
    { anchor: { x: 8.0, y: 12.5 }, items: [point("J3 NEMA")], badge: { dx: 42, dy: -8 } },
    { anchor: { x: 8.0, y: 6.0 }, items: [point("S1 servo")], badge: { dx: 44, dy: 18 } },
    { anchor: { x: 9.5, y: 6.0 }, items: [point("S2 servo"), point("Tutacak")], badge: { dx: 78, dy: 44 } },
    { anchor: { x: 8.0, y: 16.0 }, items: [point("Tepsi uc orta")], badge: { dx: 88, dy: -8 } },
  ];
}

function drawTopLegend(svg, x, y) {
  const groups = groupTopPoints();
  rect(svg, x - 14, y - 30, 180, 236, "legend-box");
  drawText(svg, x, y, "X-Y cakisan noktalar", "legend-title");
  groups.forEach((group, index) => {
    const yy = y + 30 + index * 36;
    const label = group.items.map((item) => item.no).join("/");
    drawBadge(svg, x + 16, yy - 6, label);
    drawText(svg, x + 46, yy, `X${fmt(group.anchor.x)} Y${fmt(group.anchor.y)}`, "legend-coord");
    drawText(svg, x + 46, yy + 14, group.items.map((item) => item.id.replace(" NEMA", "")).join(", "), "legend-small");
  });
}

function renderTables() {
  const pointBody = document.querySelector("#point-table tbody");
  pointBody.innerHTML = points
    .map((p) => `<tr><td>${p.no}</td><td>${p.id}</td><td>${fmt(p.x)}</td><td>${fmt(p.y)}</td><td>${fmt(p.z)}</td><td>${p.note}</td></tr>`)
    .join("");

  const vectorBody = document.querySelector("#vector-table tbody");
  vectorBody.innerHTML = vectors
    .map(([name, aId, bId]) => {
      const a = point(aId);
      const b = point(bId);
      const dx = b.x - a.x;
      const dy = b.y - a.y;
      const dz = b.z - a.z;
      const len = Math.hypot(dx, dy, dz);
      return `<tr><td>${name}</td><td>${signed(dx)}</td><td>${signed(dy)}</td><td>${signed(dz)}</td><td>${fmt(len)}</td></tr>`;
    })
    .join("");
}

function setupSvg(id) {
  const svg = document.getElementById(id);
  svg.replaceChildren();
  const defs = el("defs");
  const marker = el("marker", {
    id: `${id}-arrow`,
    markerWidth: 8,
    markerHeight: 8,
    refX: 4,
    refY: 4,
    orient: "auto",
  });
  marker.appendChild(el("path", { d: "M0,0 L8,4 L0,8 Z", class: "arrow-fill" }));
  defs.appendChild(marker);
  svg.appendChild(defs);
  return svg;
}

function drawDim(svg, x1, y1, x2, y2, label) {
  const guide = line(svg, x1, y1, x2, y2, "dim");
  const markerUrl = `url(#${svg.id}-arrow)`;
  guide.setAttribute("marker-start", markerUrl);
  guide.setAttribute("marker-end", markerUrl);

  const tx = (x1 + x2) / 2;
  const ty = (y1 + y2) / 2;
  const isVertical = Math.abs(x1 - x2) < Math.abs(y1 - y2);
  drawText(svg, isVertical ? tx + 8 : tx - 30, isVertical ? ty + 4 : ty - 8, label, "dim-text");
}

function drawNumber(svg, x, y, number, className = "point-number") {
  circle(svg, x, y, className === "legend-number" ? 9 : 11, className);
  drawText(svg, x - (number >= 10 ? 6 : 3), y + 4, String(number), "point-number-text");
}

function drawBadge(svg, x, y, textValue) {
  const width = textValue.length > 1 ? 38 : 24;
  rect(svg, x - width / 2, y - 13, width, 24, "badge");
  drawText(svg, x - width / 2 + 6, y + 4, textValue, "badge-text");
}

function drawText(svg, x, y, textValue, className) {
  const t = el("text", { x, y, class: className });
  t.textContent = textValue;
  svg.appendChild(t);
  return t;
}

function rect(svg, x, y, width, height, className) {
  svg.appendChild(el("rect", { x, y, width, height, class: className }));
}

function circle(svg, cx, cy, r, className) {
  svg.appendChild(el("circle", { cx, cy, r, class: className }));
}

function line(svg, x1, y1, x2, y2, className) {
  const l = el("line", { x1, y1, x2, y2, class: className });
  svg.appendChild(l);
  return l;
}

function el(name, attrs = {}) {
  const node = document.createElementNS(NS, name);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, String(value));
  return node;
}

function fmt(value) {
  const rounded = Math.round(value * 10) / 10;
  return Number.isInteger(rounded) ? String(rounded) : rounded.toFixed(1);
}

function signed(value) {
  return value > 0 ? `+${fmt(value)}` : fmt(value);
}
