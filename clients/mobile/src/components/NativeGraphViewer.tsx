import React, { useEffect, useMemo, useRef, useState } from "react";
import { PanResponder, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from "react-native";
import Svg, { Circle, G, Line, Polyline, Rect } from "react-native-svg";
import { GraphViewerController, type GraphViewerState } from "../graph/graphController";
import type { GraphResampleFn, GraphViewport } from "../graph/types";
import type { PerfMonitor } from "../perf/perfMonitor";
import { LIGHT_THEME, type KeypadThemeTokens } from "../theme/tokens";

const SVG_W = 320;
const SVG_H = 220;
const SERIES_COLORS = ["#c91f32", "#1d4ed8", "#047857", "#9333ea", "#b45309"] as const;

function mapX(x: number, vp: GraphViewport): number {
  return ((x - vp.x_min) / (vp.x_max - vp.x_min)) * SVG_W;
}

function mapY(y: number, vp: GraphViewport): number {
  return SVG_H - ((y - vp.y_min) / (vp.y_max - vp.y_min)) * SVG_H;
}

export interface NativeGraphViewerProps {
  readonly initialExpressions?: readonly string[];
  readonly fetchGraph?: GraphResampleFn;
  readonly perfMonitor?: PerfMonitor;
  readonly controller?: GraphViewerController;
  readonly theme?: KeypadThemeTokens;
  readonly onClose?: () => void;
}

export function NativeGraphViewer({
  initialExpressions = ["y=x^2-4"],
  fetchGraph,
  perfMonitor,
  controller: externalController,
  theme = LIGHT_THEME,
  onClose,
}: NativeGraphViewerProps): React.ReactElement {
  const controller = useMemo(
    () =>
      externalController ??
      new GraphViewerController({
        expressions: initialExpressions,
        ...(fetchGraph ? { fetchGraph } : {}),
        ...(perfMonitor ? { perfMonitor } : {}),
      }),
    [externalController, fetchGraph, initialExpressions, perfMonitor],
  );

  const [state, setState] = useState<GraphViewerState>(() => controller.getState());
  const [overlayInput, setOverlayInput] = useState("");
  const lastPanRef = useRef<{ dx: number; dy: number }>({ dx: 0, dy: 0 });
  const initialPinchDistRef = useRef<number | null>(null);

  const activeController = externalController ?? controller;

  useEffect(() => {
    setState(activeController.getState());
    const unsub = activeController.subscribe(setState);
    if (!externalController && fetchGraph) {
      void activeController.resampleNow();
    }
    return () => {
      unsub();
      if (!externalController) {
        activeController.dispose();
      }
    };
  }, [activeController, externalController, fetchGraph]);

  const syncState = (): void => {
    setState(activeController.getState());
  };

  const panResponder = useMemo(
    () =>
      PanResponder.create({
        onStartShouldSetPanResponder: () => true,
        onMoveShouldSetPanResponder: () => true,
        onPanResponderGrant: () => {
          lastPanRef.current = { dx: 0, dy: 0 };
          initialPinchDistRef.current = null;
        },
        onPanResponderMove: (evt, gestureState) => {
          const touches = evt.nativeEvent.touches;
          if (touches.length >= 2) {
            const t0 = touches[0];
            const t1 = touches[1];
            if (t0 && t1) {
              const dx = t0.pageX - t1.pageX;
              const dy = t0.pageY - t1.pageY;
              const dist = Math.hypot(dx, dy);
              if (initialPinchDistRef.current !== null && dist > 10) {
                const factor = initialPinchDistRef.current / dist;
                activeController.zoomBy(Math.max(0.5, Math.min(2, factor)));
                syncState();
              }
              initialPinchDistRef.current = dist;
              return;
            }
          }
          const deltaX = gestureState.dx - lastPanRef.current.dx;
          const deltaY = gestureState.dy - lastPanRef.current.dy;
          lastPanRef.current = { dx: gestureState.dx, dy: gestureState.dy };
          if (Math.abs(deltaX) > 0 || Math.abs(deltaY) > 0) {
            activeController.panByFraction(-deltaX / SVG_W, deltaY / SVG_H);
            syncState();
          }
        },
      }),
    [activeController],
  );

  const vp = state.viewport;
  const xZero = mapX(0, vp);
  const yZero = mapY(0, vp);

  return (
    <View
      style={[styles.container, { backgroundColor: theme.trayBg, borderColor: theme.trayBorder }]}
      testID="native-graph-viewer"
    >
      <View style={styles.headerRow}>
        <Text style={[styles.heading, { color: theme.keyText }]}>Graph</Text>
        {onClose ? (
          <Pressable
            accessibilityRole="button"
            accessibilityLabel="Close graph"
            onPress={onClose}
            style={[styles.btn, { borderColor: theme.keyBorder, backgroundColor: theme.keyBg }]}
            testID="graph-close-btn"
          >
            <Text style={{ color: theme.keyText }}>Close</Text>
          </Pressable>
        ) : null}
      </View>

      <View style={styles.toolbar}>
        <TextInput
          accessibilityLabel="Add overlay function"
          onChangeText={setOverlayInput}
          placeholder="Overlay e.g. 2*x"
          placeholderTextColor={theme.stubText}
          style={[
            styles.input,
            { backgroundColor: theme.keyBg, borderColor: theme.keyBorder, color: theme.keyText },
          ]}
          testID="graph-overlay-input"
          value={overlayInput}
        />
        <Pressable
          accessibilityRole="button"
          onPress={() => {
            if (overlayInput.trim()) {
              activeController.addOverlayExpression(overlayInput);
              setOverlayInput("");
              syncState();
            }
          }}
          style={[styles.btn, { borderColor: theme.keyBorder, backgroundColor: theme.keyBg }]}
          testID="graph-overlay-add"
        >
          <Text style={{ color: theme.keyText }}>+ Overlay</Text>
        </Pressable>
        <Pressable
          accessibilityRole="button"
          onPress={() => {
            activeController.zoomBy(0.6);
            syncState();
          }}
          style={[styles.btn, { borderColor: theme.keyBorder, backgroundColor: theme.keyBg }]}
          testID="graph-zoom-in"
        >
          <Text style={{ color: theme.keyText }}>Zoom +</Text>
        </Pressable>
        <Pressable
          accessibilityRole="button"
          onPress={() => {
            activeController.zoomBy(1.6);
            syncState();
          }}
          style={[styles.btn, { borderColor: theme.keyBorder, backgroundColor: theme.keyBg }]}
          testID="graph-zoom-out"
        >
          <Text style={{ color: theme.keyText }}>Zoom -</Text>
        </Pressable>
        <Pressable
          accessibilityRole="button"
          onPress={() => {
            activeController.panByFraction(-0.2, 0);
            syncState();
          }}
          style={[styles.btn, { borderColor: theme.keyBorder, backgroundColor: theme.keyBg }]}
          testID="graph-pan-left"
        >
          <Text style={{ color: theme.keyText }}>Pan ←</Text>
        </Pressable>
        <Pressable
          accessibilityRole="button"
          onPress={() => {
            activeController.panByFraction(0.2, 0);
            syncState();
          }}
          style={[styles.btn, { borderColor: theme.keyBorder, backgroundColor: theme.keyBg }]}
          testID="graph-pan-right"
        >
          <Text style={{ color: theme.keyText }}>Pan →</Text>
        </Pressable>
        <Pressable
          accessibilityRole="button"
          onPress={() => {
            activeController.resetViewport();
            syncState();
          }}
          style={[styles.btn, { borderColor: theme.keyBorder, backgroundColor: theme.keyBg }]}
          testID="graph-reset"
        >
          <Text style={{ color: theme.keyText }}>Reset</Text>
        </Pressable>
        <Pressable
          accessibilityRole="button"
          onPress={() => {
            activeController.toggleValueTable();
            syncState();
          }}
          style={[
            styles.btn,
            {
              borderColor: theme.keyBorder,
              backgroundColor: state.showTable ? theme.tabActiveBg : theme.keyBg,
            },
          ]}
          testID="graph-table-toggle"
        >
          <Text style={{ color: state.showTable ? theme.tabActiveText : theme.keyText }}>Table</Text>
        </Pressable>
        <Pressable
          accessibilityRole="button"
          onPress={() => {
            activeController.setUseSvgFallback(!state.useSvgFallback);
            syncState();
          }}
          style={[
            styles.btn,
            {
              borderColor: theme.keyBorder,
              backgroundColor: state.useSvgFallback ? theme.tabActiveBg : theme.keyBg,
            },
          ]}
          testID="graph-svg-fallback-toggle"
        >
          <Text style={{ color: state.useSvgFallback ? theme.tabActiveText : theme.keyText }}>
            SVG fallback
          </Text>
        </Pressable>
      </View>

      <View style={styles.legendRow}>
        {state.expressions.map((expr, idx) => (
          <View
            key={expr}
            style={[
              styles.legendChip,
              {
                borderColor: theme.keyBorder,
                borderLeftColor: SERIES_COLORS[idx % SERIES_COLORS.length] ?? "#c91f32",
                backgroundColor: theme.keyBg,
              },
            ]}
          >
            <Text style={{ color: theme.keyText, fontSize: 12 }}>{expr}</Text>
          </View>
        ))}
      </View>

      {state.errorMessage ? (
        <Text style={{ color: "#c91f32", marginBottom: 6 }} testID="graph-error">
          {state.errorMessage}
        </Text>
      ) : null}

      {state.useSvgFallback ? (
        <View
          style={[styles.fallbackBox, { backgroundColor: theme.keyBg, borderColor: theme.keyBorder }]}
          testID="graph-svg-fallback-box"
        >
          <Text style={{ color: theme.keyText, fontWeight: "600", marginBottom: 4 }}>
            Deterministic Engine SVG Fallback
          </Text>
          <Text style={{ color: theme.stubText, fontSize: 11 }} numberOfLines={6}>
            {state.fallbackSvg || "<svg />"}
          </Text>
        </View>
      ) : (
        <View
          style={[styles.canvasBox, { backgroundColor: theme.bg, borderColor: theme.keyBorder }]}
          testID="graph-canvas"
          {...panResponder.panHandlers}
        >
          <Svg width="100%" height={SVG_H} viewBox={`0 0 ${String(SVG_W)} ${String(SVG_H)}`}>
            <Rect x={0} y={0} width={SVG_W} height={SVG_H} fill="transparent" />
            {yZero >= 0 && yZero <= SVG_H ? (
              <Line x1={0} y1={yZero} x2={SVG_W} y2={yZero} stroke={theme.keyBorder} strokeWidth={1.2} />
            ) : null}
            {xZero >= 0 && xZero <= SVG_W ? (
              <Line x1={xZero} y1={0} x2={xZero} y2={SVG_H} stroke={theme.keyBorder} strokeWidth={1.2} />
            ) : null}

            {state.scene?.annotations.map((ann, idx) => {
              if (
                ann.x1 === null ||
                ann.x1 === undefined ||
                ann.y1 === null ||
                ann.y1 === undefined ||
                ann.x2 === null ||
                ann.x2 === undefined ||
                ann.y2 === null ||
                ann.y2 === undefined
              ) {
                return null;
              }
              return (
                <Line
                  key={`ann-${String(idx)}`}
                  x1={mapX(ann.x1, vp)}
                  y1={mapY(ann.y1, vp)}
                  x2={mapX(ann.x2, vp)}
                  y2={mapY(ann.y2, vp)}
                  stroke="#9333ea"
                  strokeDasharray="5,4"
                  strokeWidth={1.4}
                />
              );
            })}

            {state.scene?.series.map((series, sIdx) => {
              const color = SERIES_COLORS[series.style_key % SERIES_COLORS.length] ?? "#c91f32";
              return (
                <G key={`${series.expression}-${String(sIdx)}`}>
                  {series.segments.map((seg, segIdx) => (
                    <Polyline
                      key={`seg-${String(segIdx)}`}
                      fill="none"
                      points={seg
                        .map(([px, py]) => `${mapX(px, vp).toFixed(2)},${mapY(py, vp).toFixed(2)}`)
                        .join(" ")}
                      stroke={color}
                      strokeWidth={2.2}
                    />
                  ))}
                </G>
              );
            })}

            {state.scene?.markers.map((marker, mIdx) => (
              <Circle
                key={`marker-${marker.kind}-${String(mIdx)}`}
                cx={mapX(marker.x, vp)}
                cy={mapY(marker.y, vp)}
                r={state.selectedMarkerIndex === mIdx ? 6 : 4.5}
                fill={marker.kind === "hole" ? theme.bg : "#c91f32"}
                onPress={() => {
                  activeController.selectMarker(mIdx);
                  syncState();
                }}
                stroke="#ffffff"
                strokeWidth={1.5}
              />
            ))}

            {state.traceX !== null ? (
              <Line
                x1={mapX(state.traceX, vp)}
                y1={0}
                x2={mapX(state.traceX, vp)}
                y2={SVG_H}
                stroke="#6b7280"
                strokeDasharray="3,3"
                strokeWidth={1}
              />
            ) : null}
          </Svg>
        </View>
      )}

      {state.scene && state.scene.markers.length > 0 ? (
        <View style={styles.markerRow}>
          {state.scene.markers.map((marker, idx) => (
            <Pressable
              key={`marker-chip-${String(idx)}`}
              accessibilityRole="button"
              onPress={() => {
                activeController.selectMarker(idx);
                syncState();
              }}
              style={[
                styles.btn,
                {
                  borderColor: theme.keyBorder,
                  backgroundColor: state.selectedMarkerIndex === idx ? theme.tabActiveBg : theme.keyBg,
                },
              ]}
              testID={`graph-marker-${String(idx)}`}
            >
              <Text
                style={{
                  color: state.selectedMarkerIndex === idx ? theme.tabActiveText : theme.keyText,
                  fontSize: 12,
                }}
              >
                {marker.kind} ({marker.x.toFixed(1)}, {marker.y.toFixed(1)})
              </Text>
            </Pressable>
          ))}
        </View>
      ) : null}

      <View style={styles.traceControls}>
        <Pressable
          accessibilityRole="button"
          onPress={() => {
            activeController.stepTraceFraction(-0.1);
            syncState();
          }}
          style={[styles.btn, { borderColor: theme.keyBorder, backgroundColor: theme.keyBg }]}
          testID="graph-trace-left"
        >
          <Text style={{ color: theme.keyText }}>Trace ◀</Text>
        </Pressable>
        <Pressable
          accessibilityRole="button"
          onPress={() => {
            activeController.stepTraceFraction(0);
            syncState();
          }}
          style={[styles.btn, { borderColor: theme.keyBorder, backgroundColor: theme.keyBg }]}
          testID="graph-trace-center"
        >
          <Text style={{ color: theme.keyText }}>Trace Center</Text>
        </Pressable>
        <Pressable
          accessibilityRole="button"
          onPress={() => {
            activeController.stepTraceFraction(0.1);
            syncState();
          }}
          style={[styles.btn, { borderColor: theme.keyBorder, backgroundColor: theme.keyBg }]}
          testID="graph-trace-right"
        >
          <Text style={{ color: theme.keyText }}>Trace ▶</Text>
        </Pressable>
      </View>

      {state.traceReadout ? (
        <Text style={{ color: theme.keyText, fontSize: 12, marginTop: 6 }} testID="graph-trace-readout">
          {`x = ${state.traceReadout.x.toFixed(3)} · ${state.traceReadout.values
            .map((v) => `${v.expression}: ${v.y === null ? "undefined" : v.y.toFixed(3)}`)
            .join(" | ")}`}
        </Text>
      ) : null}

      {state.markerExplanation ? (
        <Text style={{ color: theme.keyText, fontSize: 12, marginTop: 6 }} testID="graph-marker-explanation">
          {state.markerExplanation}
        </Text>
      ) : null}

      {state.showTable && state.valueTable.length > 0 ? (
        <ScrollView style={styles.tableBox} testID="graph-value-table">
          {state.valueTable.map((row, idx) => (
            <Text key={`row-${String(idx)}`} style={{ color: theme.keyText, fontSize: 12 }}>
              {`x=${row.x.toFixed(2)}: ${row.values.map((v) => (v === null ? "—" : v.toFixed(3))).join(", ")}`}
            </Text>
          ))}
        </ScrollView>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    borderWidth: 1,
    borderRadius: 14,
    padding: 12,
  },
  headerRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 8,
  },
  heading: {
    fontSize: 16,
    fontWeight: "700",
  },
  toolbar: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 6,
    marginBottom: 8,
  },
  input: {
    minWidth: 110,
    flexGrow: 1,
    borderWidth: 1,
    borderRadius: 8,
    paddingHorizontal: 8,
    paddingVertical: 5,
    fontSize: 13,
  },
  btn: {
    borderWidth: 1,
    borderRadius: 8,
    paddingHorizontal: 9,
    paddingVertical: 6,
  },
  legendRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 6,
    marginBottom: 8,
  },
  legendChip: {
    borderWidth: 1,
    borderLeftWidth: 4,
    borderRadius: 8,
    paddingHorizontal: 8,
    paddingVertical: 3,
  },
  canvasBox: {
    borderWidth: 1,
    borderRadius: 10,
    overflow: "hidden",
  },
  fallbackBox: {
    borderWidth: 1,
    borderRadius: 10,
    padding: 10,
  },
  markerRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 6,
    marginTop: 8,
  },
  traceControls: {
    flexDirection: "row",
    gap: 6,
    marginTop: 8,
  },
  tableBox: {
    maxHeight: 140,
    marginTop: 8,
  },
});
