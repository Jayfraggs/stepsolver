import React, { useMemo } from "react";
import { FlatList, Pressable, StyleSheet, Text, TextInput, View } from "react-native";
import type { HistoryEntry } from "../history/historyStore";
import { getKeypadTheme, SPACING, type ThemeMode } from "../theme/tokens";

export interface HistorySheetProps {
  readonly entries: readonly HistoryEntry[];
  readonly searchQuery: string;
  readonly themeMode?: ThemeMode;
  readonly offline?: boolean;
  readonly onSearchChange: (query: string) => void;
  readonly onOpenEntry: (entry: HistoryEntry) => void;
  readonly onTogglePin: (id: string) => void;
  readonly onDeleteEntry: (id: string) => void;
}

export const HistorySheet = React.memo(function HistorySheet({
  entries,
  searchQuery,
  themeMode = "light",
  offline = false,
  onSearchChange,
  onOpenEntry,
  onTogglePin,
  onDeleteEntry,
}: HistorySheetProps): React.ReactElement {
  const theme = useMemo(() => getKeypadTheme(themeMode), [themeMode]);

  const header = (
    <View style={styles.header}>
      <View style={styles.titleRow}>
        <Text style={[styles.title, { color: theme.keyText }]}>History</Text>
        {offline ? (
          <View testID="history-offline-badge" style={[styles.badge, { backgroundColor: theme.tabBg }]}>
            <Text style={[styles.badgeText, { color: theme.keyText }]}>Offline Ready</Text>
          </View>
        ) : null}
      </View>
      <TextInput
        testID="history-search-input"
        value={searchQuery}
        onChangeText={onSearchChange}
        placeholder="Search solved problems"
        accessibilityLabel="Search solved problems"
        style={[
          styles.searchInput,
          { backgroundColor: theme.bg, borderColor: theme.keyBorder, color: theme.keyText },
        ]}
      />
    </View>
  );

  return (
    <FlatList
      testID="history-list"
      data={entries}
      keyExtractor={(item) => item.id}
      ListHeaderComponent={header}
      ListEmptyComponent={
        <Text testID="history-empty-text" style={[styles.emptyText, { color: theme.stubText }]}>
          No matching problems in saved history.
        </Text>
      }
      renderItem={({ item }) => (
        <View
          testID={`history-item-${item.id}`}
          style={[styles.card, { backgroundColor: theme.bg, borderColor: theme.trayBorder }]}
        >
          <Pressable
            testID={`history-open-${item.id}`}
            accessibilityRole="button"
            accessibilityLabel={`Open problem ${item.latex || item.formatted_ascii}`}
            onPress={() => {
              onOpenEntry(item);
            }}
            style={styles.openArea}
          >
            <Text style={[styles.exprText, { color: theme.keyText }]}>
              {item.latex || item.formatted_ascii}
            </Text>
            <Text style={[styles.resultText, { color: theme.stubText }]}>
              {item.result_latex ? `= ${item.result_latex}` : item.status} ·{" "}
              {String(item.steps.length)} steps
            </Text>
          </Pressable>

          <View style={styles.actionsRow}>
            <Pressable
              testID={`history-pin-${item.id}`}
              accessibilityRole="button"
              accessibilityState={{ selected: item.pinned }}
              onPress={() => {
                onTogglePin(item.id);
              }}
              style={[styles.actionBtn, { backgroundColor: theme.tabBg, borderColor: theme.keyBorder }]}
            >
              <Text style={[styles.actionText, { color: theme.keyText }]}>
                {item.pinned ? "Unpin" : "Pin"}
              </Text>
            </Pressable>

            <Pressable
              testID={`history-delete-${item.id}`}
              accessibilityRole="button"
              onPress={() => {
                onDeleteEntry(item.id);
              }}
              style={[styles.actionBtn, { backgroundColor: theme.tabBg, borderColor: theme.keyBorder }]}
            >
              <Text style={[styles.actionText, { color: theme.keyText }]}>Delete</Text>
            </Pressable>
          </View>
        </View>
      )}
    />
  );
});

const styles = StyleSheet.create({
  header: {
    padding: SPACING.md,
    gap: SPACING.xs,
  },
  titleRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
  },
  title: {
    fontSize: 18,
    fontWeight: "700",
  },
  badge: {
    borderRadius: 6,
    paddingHorizontal: 8,
    paddingVertical: 4,
  },
  badgeText: {
    fontSize: 11,
    fontWeight: "700",
  },
  searchInput: {
    minHeight: 48,
    borderWidth: 1,
    borderRadius: 10,
    paddingHorizontal: SPACING.sm,
    fontSize: 14,
  },
  emptyText: {
    padding: SPACING.md,
    fontSize: 13,
  },
  card: {
    borderWidth: 1,
    borderRadius: 12,
    marginHorizontal: SPACING.md,
    marginBottom: SPACING.sm,
    padding: SPACING.sm,
    flexDirection: "row",
    alignItems: "center",
    gap: SPACING.xs,
  },
  openArea: {
    flex: 1,
    minHeight: 48,
    justifyContent: "center",
  },
  exprText: {
    fontSize: 15,
    fontWeight: "700",
  },
  resultText: {
    fontSize: 12,
    marginTop: 2,
  },
  actionsRow: {
    flexDirection: "row",
    gap: SPACING.xs,
  },
  actionBtn: {
    minHeight: 48,
    minWidth: 56,
    borderWidth: 1,
    borderRadius: 10,
    paddingHorizontal: SPACING.xs,
    alignItems: "center",
    justifyContent: "center",
  },
  actionText: {
    fontSize: 12,
    fontWeight: "600",
  },
});
