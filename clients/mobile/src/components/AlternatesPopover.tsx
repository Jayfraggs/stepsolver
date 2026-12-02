import React, { useEffect } from "react";
import { BackHandler, Pressable, StyleSheet, Text, View } from "react-native";
import type { SupportedLocale } from "../a11y/locale";
import { evaluateKeyState } from "../capabilities/gating";
import type { KeyDef } from "../keypad/types";
import type { KeypadThemeTokens } from "../theme/tokens";
import type { CapabilitiesPayload, FeatureMap } from "../types/generated/contracts";
import { KeypadKeyButton, type HapticKind } from "./KeypadKeyButton";

export interface AlternatesPopoverProps {
  readonly anchorKey: KeyDef | null;
  readonly capabilities: CapabilitiesPayload | null;
  readonly devOverrides?: FeatureMap;
  readonly theme: KeypadThemeTokens;
  readonly hapticsEnabled: boolean;
  readonly locale?: SupportedLocale;
  readonly onSelectAlternate: (altKey: KeyDef) => void;
  readonly onClose: () => void;
  readonly onHaptic?: (kind: HapticKind) => void;
}

export function AlternatesPopover({
  anchorKey,
  capabilities,
  devOverrides,
  theme,
  hapticsEnabled,
  locale = "en",
  onSelectAlternate,
  onClose,
  onHaptic,
}: AlternatesPopoverProps): React.ReactElement | null {
  useEffect(() => {
    if (!anchorKey) {
      return;
    }
    const subscription = BackHandler.addEventListener("hardwareBackPress", () => {
      onClose();
      return true;
    });
    return () => {
      subscription.remove();
    };
  }, [anchorKey, onClose]);

  if (!anchorKey?.longPress?.length) {
    return null;
  }

  return (
    <View
      testID="keypad-alternates-popover"
      accessibilityViewIsModal
      style={[styles.overlay, { backgroundColor: theme.popoverScrim }]}
    >
      <Pressable
        accessibilityRole="button"
        accessibilityLabel="Close alternate keys"
        onPress={onClose}
        style={StyleSheet.absoluteFill}
      />
      <View
        style={[
          styles.card,
          {
            backgroundColor: theme.popoverBg,
            borderColor: theme.popoverBorder,
          },
        ]}
      >
        <Text style={[styles.caption, { color: theme.stubText }]}>
          {anchorKey.a11yLabel} alternates
        </Text>
        <View style={styles.row}>
          {anchorKey.longPress.map((altKey) => {
            const evaluation = evaluateKeyState(altKey, capabilities, devOverrides);
            return (
              <KeypadKeyButton
                key={altKey.id}
                keyDef={altKey}
                evaluation={evaluation}
                width={56}
                height={48}
                theme={theme}
                hapticsEnabled={hapticsEnabled}
                {...(locale !== "en" ? { locale } : {})}
                onTriggerKey={(chosen) => {
                  onSelectAlternate(chosen);
                  onClose();
                }}
                {...(onHaptic ? { onHaptic } : {})}
              />
            );
          })}
        </View>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  overlay: {
    ...StyleSheet.absoluteFillObject,
    justifyContent: "center",
    alignItems: "center",
    zIndex: 20,
    padding: 16,
  },
  card: {
    borderRadius: 12,
    borderWidth: 1,
    padding: 12,
    minWidth: 180,
    shadowColor: "#000000",
    shadowOpacity: 0.16,
    shadowRadius: 8,
    elevation: 6,
  },
  caption: {
    fontSize: 12,
    fontWeight: "600",
    marginBottom: 8,
    textAlign: "center",
  },
  row: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 8,
    justifyContent: "center",
  },
});
