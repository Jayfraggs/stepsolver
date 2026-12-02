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

interface FlatListMockProps<T> {
  readonly data?: readonly T[];
  readonly renderItem?: (info: { item: T; index: number }) => React.ReactNode;
  readonly keyExtractor?: (item: T, index: number) => string;
  readonly ListHeaderComponent?: React.ReactNode;
  readonly ListFooterComponent?: React.ReactNode;
  readonly ListEmptyComponent?: React.ReactNode;
  readonly testID?: string;
}

export function FlatList<T>(props: FlatListMockProps<T>): React.ReactElement {
  const items = props.data ?? [];
  const children: React.ReactNode[] = [];
  if (props.ListHeaderComponent) {
    children.push(props.ListHeaderComponent);
  }
  if (items.length === 0 && props.ListEmptyComponent) {
    children.push(props.ListEmptyComponent);
  } else {
    items.forEach((item, index) => {
      const key = props.keyExtractor ? props.keyExtractor(item, index) : String(index);
      const rendered = props.renderItem ? props.renderItem({ item, index }) : null;
      children.push(React.createElement(React.Fragment, { key }, rendered));
    });
  }
  if (props.ListFooterComponent) {
    children.push(props.ListFooterComponent);
  }
  return React.createElement("FlatList", { testID: props.testID }, ...children);
}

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
