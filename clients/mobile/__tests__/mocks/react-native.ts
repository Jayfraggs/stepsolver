import React from "react";

interface MockProps {
  readonly children?: React.ReactNode;
  readonly onPress?: () => void;
  readonly accessibilityLabel?: string;
  readonly accessibilityRole?: string;
  readonly accessibilityHint?: string;
  readonly accessibilityState?: Readonly<Record<string, unknown>>;
  readonly testID?: string;
}

function createHostComponent(name: string) {
  return function HostComponent(props: MockProps): React.ReactElement {
    return React.createElement(name, props, props.children);
  };
}

export const View = createHostComponent("View");
export const Text = createHostComponent("Text");
export const TextInput = createHostComponent("TextInput");
export const ScrollView = createHostComponent("ScrollView");
export const Pressable = createHostComponent("Pressable");
export const Image = createHostComponent("Image");
export const Switch = createHostComponent("Switch");
export const Modal = createHostComponent("Modal");

export const StyleSheet = {
  create<T extends Record<string, Record<string, unknown>>>(styles: T): T {
    return styles;
  },
  flatten(style: unknown): Record<string, unknown> {
    if (!style) {
      return {};
    }
    if (Array.isArray(style)) {
      return Object.assign({}, ...style.map((item) => StyleSheet.flatten(item))) as Record<
        string,
        unknown
      >;
    }
    return typeof style === "object" ? (style as Record<string, unknown>) : {};
  },
};
