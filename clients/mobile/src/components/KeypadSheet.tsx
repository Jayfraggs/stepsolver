import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  AccessibilityInfo,
  PanResponder,
  Pressable,
  StyleSheet,
  Text,
  View,
} from "react-native";
import Animated, {
  useAnimatedStyle,
  useReducedMotion,
  useSharedValue,
  withTiming,
} from "react-native-reanimated";
import { handleKeyPress } from "../capabilities/gating";
import { computeKeypadLayout, type ViewportMetrics } from "../keypad/layout";
import { KEYPAD_REGISTRY } from "../keypad/registry";
import { getLastKeypadPage, setLastKeypadPage } from "../keypad/sessionState";
import { KEYPAD_PAGES, type KeyAction, type KeyDef, type KeypadPageId } from "../keypad/types";
import { MOTION, getKeypadTheme, type ThemeMode } from "../theme/tokens";
import type { CapabilitiesPayload, FeatureMap } from "../types/generated/contracts";
import { AlternatesPopover } from "./AlternatesPopover";
import type { HapticKind } from "./KeypadKeyButton";
import { KeypadPageGrid } from "./KeypadPageGrid";

const PAGE_LABELS: Readonly<Record<KeypadPageId, { readonly short: string; readonly spoken: string }>> = {
  basic: { short: "123", spoken: "Basic keypad page" },
  functions: { short: "f(x)", spoken: "Functions keypad page" },
  trig: { short: "sin", spoken: "Trigonometry keypad page" },
  calculus: { short: "∫ dx", spoken: "Calculus keypad page" },
};

export interface KeypadSheetProps {
  readonly visible: boolean;
  readonly viewport: ViewportMetrics;
  readonly capabilities: CapabilitiesPayload | null;
  readonly devOverrides?: FeatureMap;
  readonly themeMode?: ThemeMode;
  readonly leftHanded?: boolean;
  readonly hapticsEnabled?: boolean;
  readonly initialPage?: KeypadPageId;
  readonly onExecuteAction: (action: KeyAction, keyDef: KeyDef) => void;
  readonly onPageChange?: (page: KeypadPageId) => void;
  readonly onHaptic?: (kind: HapticKind) => void;
}

export function KeypadSheet({
  visible,
  viewport,
  capabilities,
  devOverrides,
  themeMode = "light",
  leftHanded = false,
  hapticsEnabled = false,
  initialPage,
  onExecuteAction,
  onPageChange,
  onHaptic,
}: KeypadSheetProps): React.ReactElement | null {
  const [activePage, setActivePage] = useState<KeypadPageId>(() => initialPage ?? getLastKeypadPage());
  const [alternatesKey, setAlternatesKey] = useState<KeyDef | null>(null);
  const [stubToast, setStubToast] = useState<string | null>(null);
  const toastTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const theme = useMemo(() => getKeypadTheme(themeMode), [themeMode]);
  const reducedMotion = useReducedMotion();

  const keys = KEYPAD_REGISTRY[activePage];
  const layout = useMemo(
    () => computeKeypadLayout(viewport, activePage, keys.length),
    [viewport, activePage, keys.length],
  );

  const translateY = useSharedValue(visible ? 0 : layout.trayHeight);
  const opacity = useSharedValue(visible ? 1 : 0);

  useEffect(() => {
    const duration = reducedMotion ? 0 : MOTION.sheetMs;
    translateY.value = withTiming(visible ? 0 : layout.trayHeight, { duration });
    opacity.value = withTiming(visible ? 1 : 0, { duration });
  }, [visible, layout.trayHeight, reducedMotion, translateY, opacity]);

  useEffect(() => {
    return () => {
      if (toastTimerRef.current !== null) {
        clearTimeout(toastTimerRef.current);
      }
    };
  }, []);

  const animatedSheetStyle = useAnimatedStyle(() => ({
    transform: [{ translateY: translateY.value }],
    opacity: opacity.value,
  }));

  const selectPage = useCallback(
    (nextPage: KeypadPageId): void => {
      setActivePage(nextPage);
      setLastKeypadPage(nextPage);
      setAlternatesKey(null);
      onPageChange?.(nextPage);
      AccessibilityInfo.announceForAccessibility(PAGE_LABELS[nextPage].spoken);
    },
    [onPageChange],
  );

  const stepPage = useCallback(
    (delta: -1 | 1): void => {
      const idx = KEYPAD_PAGES.indexOf(activePage);
      const nextIdx = idx + delta;
      const target = KEYPAD_PAGES[nextIdx];
      if (target) {
        selectPage(target);
      }
    },
    [activePage, selectPage],
  );

  const panResponder = useMemo(
    () =>
      PanResponder.create({
        onMoveShouldSetPanResponder: (_evt, gesture) =>
          Math.abs(gesture.dx) > 36 && Math.abs(gesture.dx) > Math.abs(gesture.dy) * 1.5,
        onPanResponderRelease: (_evt, gesture) => {
          if (gesture.dx <= -48) {
            stepPage(1);
          } else if (gesture.dx >= 48) {
            stepPage(-1);
          }
        },
      }),
    [stepPage],
  );

  const triggerKey = useCallback(
    (keyDef: KeyDef): void => {
      if (keyDef.action.kind === "navigatePage") {
        selectPage(keyDef.action.page);
        return;
      }
      handleKeyPress(
        keyDef,
        capabilities,
        {
          onExecute: onExecuteAction,
          onStubPress: (_key, hint) => {
            setStubToast(hint);
            AccessibilityInfo.announceForAccessibility(hint);
            if (toastTimerRef.current !== null) {
              clearTimeout(toastTimerRef.current);
            }
            toastTimerRef.current = setTimeout(() => {
              setStubToast(null);
            }, 2200);
          },
        },
        devOverrides,
      );
    },
    [capabilities, devOverrides, onExecuteAction, selectPage],
  );

  const handleOpenAlternates = useCallback((keyDef: KeyDef): void => {
    setAlternatesKey(keyDef);
  }, []);

  if (!visible && reducedMotion) {
    return null;
  }

  return (
    <Animated.View
      testID="keypad-sheet"
      accessibilityElementsHidden={!visible}
      importantForAccessibility={visible ? "yes" : "no-hide-descendants"}
      style={[
        styles.sheet,
        animatedSheetStyle,
        {
          width: layout.trayWidth,
          height: layout.trayHeight,
          backgroundColor: theme.trayBg,
          borderTopColor: theme.trayBorder,
        },
      ]}
      {...panResponder.panHandlers}
    >
      <View
        accessibilityRole="tablist"
        style={[
          styles.tabBar,
          {
            height: layout.tabBarHeight,
            borderBottomColor: theme.trayBorder,
            flexDirection: leftHanded ? "row-reverse" : "row",
          },
        ]}
      >
        {KEYPAD_PAGES.map((pageId) => {
          const selected = pageId === activePage;
          return (
            <Pressable
              key={pageId}
              testID={`keypad-tab-${pageId}`}
              accessible
              focusable={false}
              accessibilityRole="tab"
              accessibilityLabel={PAGE_LABELS[pageId].spoken}
              accessibilityState={{ selected }}
              onPress={() => {
                selectPage(pageId);
              }}
              style={[
                styles.tabButton,
                {
                  backgroundColor: selected ? theme.tabActiveBg : theme.tabBg,
                  borderColor: selected ? theme.tabActiveBg : theme.keyBorder,
                },
              ]}
            >
              <Text
                maxFontSizeMultiplier={1.2}
                style={[
                  styles.tabText,
                  { color: selected ? theme.tabActiveText : theme.tabText },
                ]}
              >
                {PAGE_LABELS[pageId].short}
              </Text>
            </Pressable>
          );
        })}
      </View>

      {stubToast ? (
        <View
          testID="keypad-stub-toast"
          accessibilityLiveRegion="polite"
          style={[styles.toast, { backgroundColor: theme.toastBg }]}
        >
          <Text style={[styles.toastText, { color: theme.toastText }]}>{stubToast}</Text>
        </View>
      ) : null}

      <KeypadPageGrid
        page={activePage}
        keys={keys}
        layout={layout}
        capabilities={capabilities}
        {...(devOverrides ? { devOverrides } : {})}
        theme={theme}
        hapticsEnabled={hapticsEnabled}
        onTriggerKey={triggerKey}
        onOpenAlternates={handleOpenAlternates}
        {...(onHaptic ? { onHaptic } : {})}
      />

      <AlternatesPopover
        anchorKey={alternatesKey}
        capabilities={capabilities}
        {...(devOverrides ? { devOverrides } : {})}
        theme={theme}
        hapticsEnabled={hapticsEnabled}
        onSelectAlternate={triggerKey}
        onClose={() => {
          setAlternatesKey(null);
        }}
        {...(onHaptic ? { onHaptic } : {})}
      />
    </Animated.View>
  );
}

const styles = StyleSheet.create({
  sheet: {
    alignSelf: "center",
    borderTopWidth: 1,
    overflow: "hidden",
    position: "relative",
  },
  tabBar: {
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: 8,
    gap: 6,
    borderBottomWidth: 1,
  },
  tabButton: {
    flex: 1,
    minHeight: 40,
    borderRadius: 8,
    borderWidth: 1,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: 6,
  },
  tabText: {
    fontSize: 13,
    fontWeight: "700",
  },
  toast: {
    marginHorizontal: 12,
    marginTop: 6,
    borderRadius: 8,
    paddingHorizontal: 12,
    paddingVertical: 6,
  },
  toastText: {
    fontSize: 12.5,
    fontWeight: "600",
    textAlign: "center",
  },
});
