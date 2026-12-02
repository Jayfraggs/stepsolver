import React, { useMemo } from "react";
import { ScrollView, StyleSheet, View } from "react-native";
import { isRtlLocale, type SupportedLocale } from "../a11y/locale";
import { evaluateKeyState } from "../capabilities/gating";
import { splitKeysIntoTwoColumns, type KeypadLayoutMetrics } from "../keypad/layout";
import type { KeyDef, KeypadPageId } from "../keypad/types";
import type { KeypadThemeTokens } from "../theme/tokens";
import type { CapabilitiesPayload, FeatureMap } from "../types/generated/contracts";
import { KeypadKeyButton, type HapticKind } from "./KeypadKeyButton";

export interface KeypadPageGridProps {
  readonly page: KeypadPageId;
  readonly keys: readonly KeyDef[];
  readonly layout: KeypadLayoutMetrics;
  readonly capabilities: CapabilitiesPayload | null;
  readonly devOverrides?: FeatureMap;
  readonly theme: KeypadThemeTokens;
  readonly hapticsEnabled: boolean;
  readonly locale?: SupportedLocale;
  readonly onTriggerKey: (keyDef: KeyDef) => void;
  readonly onOpenAlternates: (keyDef: KeyDef) => void;
  readonly onHaptic?: (kind: HapticKind) => void;
}

export const KeypadPageGrid = React.memo(function KeypadPageGrid({
  page,
  keys,
  layout,
  capabilities,
  devOverrides,
  theme,
  hapticsEnabled,
  locale = "en",
  onTriggerKey,
  onOpenAlternates,
  onHaptic,
}: KeypadPageGridProps): React.ReactElement {
  const columnsSplit = useMemo(() => {
    if (!layout.twoColumnGroups) {
      return null;
    }
    return splitKeysIntoTwoColumns(keys);
  }, [keys, layout.twoColumnGroups]);

  const computeKeyWidth = (keyDef: KeyDef): number => {
    const span = keyDef.span ?? 1;
    if (span <= 1) {
      return layout.keyMinWidth;
    }
    const maxCols = layout.twoColumnGroups ? Math.max(2, Math.floor(layout.columns / 2)) : layout.columns;
    const clampedSpan = Math.min(span, maxCols);
    return layout.keyMinWidth * clampedSpan + layout.gap * (clampedSpan - 1);
  };

  const ltrOverride = isRtlLocale(locale) ? ({ direction: "ltr" } as const) : null;

  const renderKeys = (subset: readonly KeyDef[]): React.ReactElement => (
    <View style={[styles.grid, { gap: layout.gap }, ...(ltrOverride ? [ltrOverride] : [])]}>
      {subset.map((keyDef) => {
        const evaluation = evaluateKeyState(keyDef, capabilities, devOverrides);
        return (
          <KeypadKeyButton
            key={keyDef.id}
            keyDef={keyDef}
            evaluation={evaluation}
            width={computeKeyWidth(keyDef)}
            height={layout.keyHeight}
            theme={theme}
            hapticsEnabled={hapticsEnabled}
            {...(locale !== "en" ? { locale } : {})}
            onTriggerKey={onTriggerKey}
            onOpenAlternates={onOpenAlternates}
            {...(onHaptic ? { onHaptic } : {})}
          />
        );
      })}
    </View>
  );

  return (
    <ScrollView
      testID={`keypad-page-${page}`}
      accessibilityLabel={`${page} keypad page`}
      contentContainerStyle={[
        styles.scrollContent,
        {
          paddingHorizontal: layout.horizontalPadding,
          paddingBottom: layout.bottomPadding,
        },
      ]}
      showsVerticalScrollIndicator={false}
    >
      {columnsSplit ? (
        <View testID={`keypad-tablet-split-${page}`} style={[styles.twoColumnRow, { gap: layout.gap * 2 }]}>
          <View style={styles.column}>{renderKeys(columnsSplit[0])}</View>
          <View style={styles.column}>{renderKeys(columnsSplit[1])}</View>
        </View>
      ) : (
        renderKeys(keys)
      )}
    </ScrollView>
  );
});

const styles = StyleSheet.create({
  scrollContent: {
    paddingTop: 8,
  },
  grid: {
    flexDirection: "row",
    flexWrap: "wrap",
    alignItems: "center",
  },
  twoColumnRow: {
    flexDirection: "row",
    alignItems: "flex-start",
  },
  column: {
    flex: 1,
  },
});
