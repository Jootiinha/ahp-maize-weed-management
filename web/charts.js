import { esc, num, pct } from "./ui.js";

const colors = [
  "#267453",
  "#4b85b2",
  "#cc8538",
  "#986ca5",
  "#498e93",
  "#ad675c",
  "#768f3b",
  "#7776ab",
  "#8a7760",
  "#687f92",
];

export function bars(values, labels) {
  const max = Math.max(...values, 0.01);
  return values
    .map((v, i) => [v, i])
    .sort((a, b) => b[0] - a[0])
    .map(
      ([v, i]) =>
        `<div class="bar-row"><span>${esc(labels[i])}</span><span class="bar-track"><svg viewBox="0 0 100 20" preserveAspectRatio="none" aria-hidden="true"><rect width="${(v / max) * 100}" height="20" fill="${colors[i % colors.length]}"></rect></svg></span><strong>${pct(v)}</strong></div>`,
    )
    .join("");
}

export function curve(xs, series, labels, xlabel = "Peso do critério (%)") {
  const minX = Math.min(...xs),
    maxX = Math.max(...xs),
    maxY = Math.max(...series.flat(), 0.01) * 1.1;
  const px = (x) => 48 + ((x - minX) / (maxX - minX || 1)) * 540,
    py = (y) => 230 - (y / maxY) * 205;
  const svg = `<svg class="chart" viewBox="0 0 620 280" role="img" aria-label="Curvas de sensibilidade"><title>Prioridade das alternativas em função de ${esc(xlabel)}</title>${[0, 0.25, 0.5, 0.75, 1].map((f) => `<line class="axis" x1="48" x2="588" y1="${py(f * maxY)}" y2="${py(f * maxY)}"/><text x="7" y="${py(f * maxY) + 4}">${num(f * maxY * 100, 0)}%</text><text text-anchor="middle" x="${48 + 540 * f}" y="251">${num(minX + (maxX - minX) * f, 1)}</text>`).join("")}${labels.map((_, i) => `<polyline class="line" stroke="${colors[i % colors.length]}" points="${xs.map((x, j) => `${px(x)},${py(series[j][i])}`).join(" ")}"/>`).join("")}<text text-anchor="middle" x="318" y="274">${esc(xlabel)}</text></svg>`;
  return (
    svg +
    `<div class="legend">${labels.map((label, i) => `<span><svg width="9" height="9" aria-hidden="true"><rect width="8" height="8" fill="${colors[i % colors.length]}"/></svg> ${esc(label)}</span>`).join("")}</div>`
  );
}
