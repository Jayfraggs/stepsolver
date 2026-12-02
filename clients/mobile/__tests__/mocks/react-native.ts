import React from "react";

interface MockProps {
  readonly children?: React.ReactNode;
  readonly onPress?: () => void;
  readonly onPressIn?: () => void;
  readonly onPressOut?: () => void;
  readonly onLongPress?: () => void;
  readonly accessibilityLabel?: string;
  readonly accessibilityRole?: string;
  readonly accessibilityHint?: string;
  readonly accessibilityState?: Readonly<Record<string, unknown>>;
  readonly testID?: string;
  readonly style?: unknown;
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
export const ActivityIndicator = createHostComponent("ActivityIndicator");

export const AccessibilityInfo = {
  announceForAccessibility(): void {},
};

export const BackHandler = {
  addEventListener(): { remove: () => void } {
    return { remove: () => {} };
  },
};

export const PanResponder = {
  create(): { panHandlers: Record<string, unknown> } {
    return { panHandlers: {} };
  },
};

export const StyleSheet = {
  absoluteFill: { position: "absolute", top: 0, right: 0, bottom: 0, left: 0 },
  absoluteFillObject: { position: "absolute", top: 0, right: 0, bottom: 0, left: 0 },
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
