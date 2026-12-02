import type { KeyLabel } from "../keypad/types";

const SVG_NS = "http://www.w3.org/2000/svg";

function createSvgElement<K extends keyof SVGElementTagNameMap>(
  doc: Document,
  tag: K,
  attrs: Readonly<Record<string, string>>,
): SVGElementTagNameMap[K] {
  const node = doc.createElementNS(SVG_NS, tag);
  for (const [name, value] of Object.entries(attrs)) {
    node.setAttribute(name, value);
  }
  return node;
}

export function createKeyGlyphElement(doc: Document, label: KeyLabel): HTMLElement | SVGSVGElement {
  switch (label.glyphId) {
    case "backspace": {
      const svg = createSvgElement(doc, "svg", {
        viewBox: "0 0 24 24",
        width: "20",
        height: "20",
        fill: "none",
        "aria-hidden": "true",
        class: "keypad-glyph-svg",
      });
      svg.append(
        createSvgElement(doc, "path", {
          d: "M9 5H20a1.5 1.5 0 0 1 1.5 1.5v11A1.5 1.5 0 0 1 20 19H9l-6-7 6-7Z",
          stroke: "currentColor",
          "stroke-width": "1.8",
          "stroke-linejoin": "round",
        }),
        createSvgElement(doc, "line", {
          x1: "12",
          y1: "9.5",
          x2: "17",
          y2: "14.5",
          stroke: "currentColor",
          "stroke-width": "1.8",
          "stroke-linecap": "round",
        }),
        createSvgElement(doc, "line", {
          x1: "17",
          y1: "9.5",
          x2: "12",
          y2: "14.5",
          stroke: "currentColor",
          "stroke-width": "1.8",
          "stroke-linecap": "round",
        }),
      );
      return svg;
    }
    case "nav_left": {
      const svg = createSvgElement(doc, "svg", {
        viewBox: "0 0 24 24",
        width: "20",
        height: "20",
        fill: "none",
        "aria-hidden": "true",
        class: "keypad-glyph-svg",
      });
      svg.append(
        createSvgElement(doc, "path", {
          d: "M19 12H5m6-6-6 6 6 6",
          stroke: "currentColor",
          "stroke-width": "1.9",
          "stroke-linecap": "round",
          "stroke-linejoin": "round",
        }),
      );
      return svg;
    }
    case "nav_right": {
      const svg = createSvgElement(doc, "svg", {
        viewBox: "0 0 24 24",
        width: "20",
        height: "20",
        fill: "none",
        "aria-hidden": "true",
        class: "keypad-glyph-svg",
      });
      svg.append(
        createSvgElement(doc, "path", {
          d: "M5 12h14m-6-6 6 6-6 6",
          stroke: "currentColor",
          "stroke-width": "1.9",
          "stroke-linecap": "round",
          "stroke-linejoin": "round",
        }),
      );
      return svg;
    }
    case "enter_row": {
      const svg = createSvgElement(doc, "svg", {
        viewBox: "0 0 24 24",
        width: "20",
        height: "20",
        fill: "none",
        "aria-hidden": "true",
        class: "keypad-glyph-svg",
      });
      svg.append(
        createSvgElement(doc, "path", {
          d: "M19 5v7a2 2 0 0 1-2 2H6m4-4-4 4 4 4",
          stroke: "currentColor",
          "stroke-width": "1.9",
          "stroke-linecap": "round",
          "stroke-linejoin": "round",
        }),
      );
      return svg;
    }
    case "fraction": {
      const svg = createSvgElement(doc, "svg", {
        viewBox: "0 0 24 24",
        width: "20",
        height: "22",
        fill: "none",
        "aria-hidden": "true",
        class: "keypad-glyph-svg",
      });
      svg.append(
        createSvgElement(doc, "rect", {
          x: "8.5",
          y: "3",
          width: "7",
          height: "6",
          rx: "1.2",
          class: "keypad-slot-rect",
          "stroke-width": "1.5",
        }),
        createSvgElement(doc, "line", {
          x1: "5",
          y1: "12",
          x2: "19",
          y2: "12",
          stroke: "currentColor",
          "stroke-width": "1.8",
          "stroke-linecap": "round",
        }),
        createSvgElement(doc, "rect", {
          x: "8.5",
          y: "15",
          width: "7",
          height: "6",
          rx: "1.2",
          class: "keypad-slot-rect",
          "stroke-width": "1.5",
        }),
      );
      return svg;
    }
    case "sqrt": {
      const svg = createSvgElement(doc, "svg", {
        viewBox: "0 0 24 24",
        width: "22",
        height: "20",
        fill: "none",
        "aria-hidden": "true",
        class: "keypad-glyph-svg",
      });
      svg.append(
        createSvgElement(doc, "path", {
          d: "M3 13h3l3 7 4-14h8",
          stroke: "currentColor",
          "stroke-width": "1.8",
          "stroke-linecap": "round",
          "stroke-linejoin": "round",
        }),
        createSvgElement(doc, "rect", {
          x: "14.5",
          y: "10.5",
          width: "5.5",
          height: "5.5",
          rx: "1",
          class: "keypad-slot-rect",
          "stroke-width": "1.4",
        }),
      );
      return svg;
    }
    case "abs": {
      const svg = createSvgElement(doc, "svg", {
        viewBox: "0 0 24 24",
        width: "20",
        height: "20",
        fill: "none",
        "aria-hidden": "true",
        class: "keypad-glyph-svg",
      });
      svg.append(
        createSvgElement(doc, "line", {
          x1: "6.5",
          y1: "4",
          x2: "6.5",
          y2: "20",
          stroke: "currentColor",
          "stroke-width": "1.9",
          "stroke-linecap": "round",
        }),
        createSvgElement(doc, "rect", {
          x: "9.2",
          y: "8.5",
          width: "5.6",
          height: "7",
          rx: "1",
          class: "keypad-slot-rect",
          "stroke-width": "1.4",
        }),
        createSvgElement(doc, "line", {
          x1: "17.5",
          y1: "4",
          x2: "17.5",
          y2: "20",
          stroke: "currentColor",
          "stroke-width": "1.9",
          "stroke-linecap": "round",
        }),
      );
      return svg;
    }
    case "int_dx":
    case "int_dvar":
    case "int_def": {
      const wrap = doc.createElement("span");
      wrap.className = "keypad-glyph-row";
      wrap.setAttribute("aria-hidden", "true");
      const svg = createSvgElement(doc, "svg", {
        viewBox: "0 0 16 24",
        width: "14",
        height: "20",
        fill: "none",
        class: "keypad-glyph-svg",
      });
      svg.append(
        createSvgElement(doc, "path", {
          d: "M11 4c-2 0-2.5 1.8-2.8 5l-.4 6c-.3 3.2-.8 5-2.8 5",
          stroke: "currentColor",
          "stroke-width": "1.8",
          "stroke-linecap": "round",
        }),
      );
      const text = doc.createElement("span");
      text.className = "keypad-glyph-text is-compact";
      text.textContent =
        label.glyphId === "int_def" ? "ₐᵇdx" : label.glyphId === "int_dvar" ? "□d□" : "□dx";
      wrap.append(svg, text);
      return wrap;
    }
    default: {
      const span = doc.createElement("span");
      span.className = label.text.length >= 4 ? "keypad-glyph-text is-compact" : "keypad-glyph-text";
      span.setAttribute("aria-hidden", "true");
      span.textContent = label.text;
      return span;
    }
  }
}
