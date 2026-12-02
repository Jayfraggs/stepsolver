import React from "react";

let reducedMotionMock = false;

export function __setReducedMotionMock(value: boolean): void {
  reducedMotionMock = value;
}

export function useReducedMotion(): boolean {
  return reducedMotionMock;
}

export function useSharedValue<T>(initial: T): { value: T } {
  return { value: initial };
}

export function useAnimatedStyle<T extends Record<string, unknown>>(updater: () => T): T {
  return updater();
}

export function withTiming<T>(toValue: T): T {
  return toValue;
}

const AnimatedView = function AnimatedView(props: {
  readonly children?: React.ReactNode;
  readonly [key: string]: unknown;
}): React.ReactElement {
  return React.createElement("AnimatedView", props, props.children);
};

export default {
  View: AnimatedView,
};
