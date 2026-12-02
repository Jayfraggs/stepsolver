import React from "react";

interface SvgMockProps {
  readonly children?: React.ReactNode;
  readonly [key: string]: unknown;
}

function createSvgElement(name: string) {
  return function SvgElement(props: SvgMockProps): React.ReactElement {
    return React.createElement(name, props, props.children);
  };
}

export default createSvgElement("Svg");
export const Svg = createSvgElement("Svg");
export const Path = createSvgElement("Path");
export const Rect = createSvgElement("Rect");
export const Line = createSvgElement("Line");
export const Polyline = createSvgElement("Polyline");
export const Circle = createSvgElement("Circle");
export const G = createSvgElement("G");
