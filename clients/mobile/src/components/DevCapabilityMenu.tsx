import React from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { FEATURE_IDS, type FeatureId, type FeatureMap } from "../types/generated/contracts";
import type { DevOverrideController } from "../capabilities/devOverrides";

export interface DevCapabilityMenuProps {
  readonly isDev: boolean;
  readonly controller: DevOverrideController;
  readonly effectiveFeatures: FeatureMap;
  readonly overrides: FeatureMap;
}

export function DevCapabilityMenu(props: DevCapabilityMenuProps): React.ReactElement | null {
  if (!props.isDev) {
    return null;
  }

  const cycleFeature = (featureId: FeatureId): void => {
    const hasOverride = Object.prototype.hasOwnProperty.call(props.overrides, featureId);
    const currentOverride = props.overrides[featureId];
    if (!hasOverride) {
      props.controller.setOverride(featureId, true);
    } else if (currentOverride) {
      props.controller.setOverride(featureId, false);
    } else {
      props.controller.setOverride(featureId, undefined);
    }
  };

  return (
    <View accessibilityLabel="Developer capability overrides" style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.title}>Dev Capability Overrides</Text>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Reset capability overrides"
          hitSlop={{ top: 8, bottom: 8, left: 8, right: 8 }}
          onPress={() => {
            props.controller.reset();
          }}
          style={styles.resetButton}
        >
          <Text style={styles.resetText}>Reset</Text>
        </Pressable>
      </View>
      <ScrollView style={styles.list}>
        {FEATURE_IDS.map((featureId) => {
          const hasOverride = Object.prototype.hasOwnProperty.call(props.overrides, featureId);
          const enabled = props.effectiveFeatures[featureId] === true;
          const badge = hasOverride ? (enabled ? "FORCED ON" : "FORCED OFF") : enabled ? "ON" : "OFF";
          return (
            <Pressable
              key={featureId}
              accessibilityRole="button"
              accessibilityLabel={`Toggle ${featureId}, currently ${badge}`}
              onPress={() => {
                cycleFeature(featureId);
              }}
              style={styles.row}
            >
              <Text style={styles.featureName}>{featureId}</Text>
              <Text style={styles.badge}>{badge}</Text>
            </Pressable>
          );
        })}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    padding: 12,
    borderRadius: 8,
    backgroundColor: "#1F2937",
  },
  header: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 8,
  },
  title: {
    color: "#F9FAFB",
    fontSize: 16,
    fontWeight: "600",
  },
  resetButton: {
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: 6,
    backgroundColor: "#374151",
  },
  resetText: {
    color: "#F9FAFB",
    fontSize: 13,
    fontWeight: "500",
  },
  list: {
    maxHeight: 280,
  },
  row: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    paddingVertical: 10,
    minHeight: 44,
    borderBottomWidth: 1,
    borderBottomColor: "#374151",
  },
  featureName: {
    color: "#E5E7EB",
    fontSize: 14,
  },
  badge: {
    color: "#93C5FD",
    fontSize: 12,
    fontWeight: "600",
  },
});
