import React, { useEffect, useRef, useState } from "react";
import { Pressable, StyleSheet, View } from "react-native";
import {
  formatKeyAccessibilityLabel,
  getLocalizedKeyDisplayText,
  type SupportedLocale,
} from "../a11y/locale";
import type { KeyEvaluation } from "../capabilities/gating";
import { createHoldRepeatController } from "../keypad/holdRepeat";
import type { KeyDef } from "../keypad/types";
import type { KeypadThemeTokens } from "../theme/tokens";
import { MathKeyGlyph } from "./MathKeyGlyph";

export type HapticKind = "tap" | "longPress" | "stub";

export interface KeypadKeyButtonProps {
  readonly keyDef: KeyDef;
  readonly evaluation: KeyEvaluation;
  readonly width: number;
  readonly height: number;
  readonly theme: KeypadThemeTokens;
  readonly hapticsEnabled: boolean;
  readonly locale?: SupportedLocale;
  readonly onTriggerKey: (keyDef: KeyDef) => void;
  readonly onOpenAlternates?: (keyDef: KeyDef) => void;
  readonly onHaptic?: (kind: HapticKind) => void;
}

export const KeypadKeyButton = React.memo(function KeypadKeyButton({
  keyDef,
  evaluation,
  width,
  height,
  theme,
  hapticsEnabled,
  locale = "en",
  onTriggerKey,
  onOpenAlternates,
  onHaptic,
}: KeypadKeyButtonProps): React.ReactElement {
  const [isPressed, setIsPressed] = useState(false);
  const holdControllerRef = useRef(createHoldRepeatController());
  const didLongPressRef = useRef(false);
  const didRepeatRef = useRef(false);

  useEffect(() => {
    const controller = holdControllerRef.current;
    return () => {
      controller.stop();
    };
  }, []);

  const hasAlternates = (keyDef.longPress?.length ?? 0) > 0;
  const isAccent = keyDef.id === "enter_row";
  const isOperator = keyDef.group === "operators" || keyDef.group === "editing" || keyDef.group === "relations";

  const backgroundColor = evaluation.isStub
    ? theme.stubBg
    : isPressed
      ? theme.keyPressedBg
      : isAccent
        ? theme.keyAccentBg
        : isOperator
          ? theme.keyOperatorBg
          : theme.keyBg;

  const borderColor = evaluation.isStub ? theme.stubBorder : isPressed ? theme.focusRing : theme.keyBorder;
  const glyphColor = evaluation.isStub
    ? theme.stubText
    : isAccent
      ? theme.keyOnAccentText
      : theme.keyText;

  const fireHaptic = (kind: HapticKind): void => {
    if (hapticsEnabled) {
      onHaptic?.(kind);
    }
  };

  const handlePressIn = (): void => {
    setIsPressed(true);
    didLongPressRef.current = false;
    didRepeatRef.current = false;

    if (keyDef.repeatOnHold && evaluation.enabled) {
      holdControllerRef.current.start(() => {
        didRepeatRef.current = true;
        fireHaptic("tap");
        onTriggerKey(keyDef);
      });
    }
  };

  const handlePressOut = (): void => {
    setIsPressed(false);
    holdControllerRef.current.stop();
  };

  const handlePress = (): void => {
    if (didLongPressRef.current || didRepeatRef.current) {
      didLongPressRef.current = false;
      didRepeatRef.current = false;
      return;
    }
    fireHaptic(evaluation.isStub ? "stub" : "tap");
    onTriggerKey(keyDef);
  };

  const handleLongPress = (): void => {
    if (!hasAlternates) {
      return;
    }
    didLongPressRef.current = true;
    holdControllerRef.current.stop();
    fireHaptic("longPress");
    onOpenAlternates?.(keyDef);
  };

  const resolvedA11yLabel =
    locale === "en" ? keyDef.a11yLabel : formatKeyAccessibilityLabel(keyDef, evaluation, locale);
  const resolvedA11yHint =
    locale === "en" ? evaluation.a11yHint : resolvedA11yLabel;
  const displayLabel =
    locale === "en"
      ? keyDef.label
      : { ...keyDef.label, text: getLocalizedKeyDisplayText(keyDef, locale) };

  return (
    <Pressable
      testID={`keypad-key-${keyDef.id}`}
      accessible
      focusable={false}
      accessibilityRole="button"
      accessibilityLabel={resolvedA11yLabel}
      accessibilityHint={resolvedA11yHint}
      accessibilityState={{ disabled: evaluation.a11yStateDisabled }}
      delayLongPress={420}
      onPressIn={handlePressIn}
      onPressOut={handlePressOut}
      onPress={handlePress}
      onLongPress={hasAlternates ? handleLongPress : undefined}
      style={[
        styles.button,
        {
          width,
          height,
          backgroundColor,
          borderColor,
        },
        evaluation.isStub ? styles.stubBorderStyle : null,
      ]}
    >
      <MathKeyGlyph label={displayLabel} color={glyphColor} mutedColor={theme.stubText} />
      {hasAlternates ? (
        <View
          accessibilityElementsHidden
          importantForAccessibility="no-hide-descendants"
          style={[styles.altIndicator, { backgroundColor: evaluation.isStub ? theme.stubText : theme.focusRing }]}
        />
      ) : null}
    </Pressable>
  );
});

const styles = StyleSheet.create({
  button: {
    borderRadius: 10,
    borderWidth: 1,
    alignItems: "center",
    justifyContent: "center",
    paddingHorizontal: 4,
    position: "relative",
  },
  stubBorderStyle: {
    borderStyle: "dashed",
  },
  altIndicator: {
    position: "absolute",
    top: 5,
    right: 5,
    width: 4,
    height: 4,
    borderRadius: 2,
  },
});
