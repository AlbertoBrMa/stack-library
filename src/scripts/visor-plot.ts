import { formatTime, VISOR_RC_T_MAX, VISOR_RC_T_MIN, VISOR_RC_VS } from "../lib/visor-rc";

const SVG_NS = "http://www.w3.org/2000/svg";
export const PLOT = { width: 600, height: 260, left: 52, right: 16, top: 16, bottom: 40 };

function svgEl(tag: string, attrs: Record<string, string | number>): SVGElement {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [name, value] of Object.entries(attrs)) {
    node.setAttribute(name, String(value));
  }
  return node;
}

// Eje X logarítmico en tiempo (fijo) y Y lineal en tensión: al cambiar τ la curva se desplaza.
export function plotScale(): { x: (t: number) => number; y: (v: number) => number } {
  const innerW = PLOT.width - PLOT.left - PLOT.right;
  const innerH = PLOT.height - PLOT.top - PLOT.bottom;
  const logMin = Math.log10(VISOR_RC_T_MIN);
  const logSpan = Math.log10(VISOR_RC_T_MAX) - logMin;
  return {
    x: (t) => PLOT.left + ((Math.log10(t) - logMin) / logSpan) * innerW,
    y: (v) => PLOT.top + innerH - (v / VISOR_RC_VS) * innerH,
  };
}

// Marcas por décadas (de 10 µs a 1000 s) y de tensión; se redibujan con cada cambio por si cambian.
export function drawAxes(group: SVGElement): void {
  const scale = plotScale();
  const baseline = PLOT.height - PLOT.bottom;
  const parts: SVGElement[] = [
    svgEl("line", { x1: PLOT.left, y1: baseline, x2: PLOT.width - PLOT.right, y2: baseline, class: "visor-axis" }),
    svgEl("line", { x1: PLOT.left, y1: PLOT.top, x2: PLOT.left, y2: baseline, class: "visor-axis" }),
  ];
  for (const volts of [0, VISOR_RC_VS / 2, VISOR_RC_VS]) {
    const y = scale.y(volts);
    parts.push(svgEl("line", { x1: PLOT.left - 4, y1: y, x2: PLOT.left, y2: y, class: "visor-axis" }));
    const label = svgEl("text", { x: PLOT.left - 8, y: y + 4, "text-anchor": "end", class: "visor-tick" });
    label.textContent = `${volts.toString().replace(".", ",")} V`;
    parts.push(label);
  }
  for (let exp = Math.log10(VISOR_RC_T_MIN); exp <= Math.log10(VISOR_RC_T_MAX) + 1e-9; exp += 1) {
    const t = 10 ** exp;
    const x = scale.x(t);
    parts.push(svgEl("line", { x1: x, y1: baseline, x2: x, y2: baseline + 4, class: "visor-axis" }));
    // La última marca (1000 s) quedaría cortada en el borde derecho: solo lleva línea, sin rótulo.
    if (exp < Math.log10(VISOR_RC_T_MAX) - 0.5) {
      const label = svgEl("text", { x, y: baseline + 18, "text-anchor": "middle", class: "visor-tick" });
      label.textContent = formatTime(t);
      parts.push(label);
    }
  }
  group.replaceChildren(...parts);
}

