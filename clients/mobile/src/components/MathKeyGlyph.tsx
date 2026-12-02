import React from "react";
import { StyleSheet, Text, View } from "react-native";
import Svg, { Line, Path, Rect } from "react-native-svg";
import type { KeyLabel } from "../keypad/types";

export interface MathKeyGlyphProps {
  readonly label: KeyLabel;
  readonly color: string;
  readonly mutedColor: string;
  readonly size?: number;
}

export const MathKeyGlyph = React.memo(function MathKeyGlyph({
  label,
  color,
  mutedColor,
  size = 20,
}: MathKeyGlyphProps): React.ReactElement {
  switch (label.glyphId) {
    case "backspace":
      return (
        <Svg width={size + 2} height={size} viewBox="0 0 24 24" fill="none" accessible={false}>
          <Path
            d="M9 5H20a1.5 1.5 0 0 1 1.5 1.5v11A1.5 1.5 0 0 1 20 19H9l-6-7 6-7Z"
            stroke={color}
            strokeWidth={1.8}
            strokeLinejoin="round"
          />
          <Line x1={12} y1={9.5} x2={17} y2={14.5} stroke={color} strokeWidth={1.8} strokeLinecap="round" />
          <Line x1={17} y1={9.5} x2={12} y2={14.5} stroke={color} strokeWidth={1.8} strokeLinecap="round" />
        </Svg>
      );
    case "nav_left":
      return (
        <Svg width={size} height={size} viewBox="0 0 24 24" fill="none" accessible={false}>
          <Path
            d="M19 12H5m6-6-6 6 6 6"
            stroke={color}
            strokeWidth={1.9}
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </Svg>
      );
    case "nav_right":
      return (
        <Svg width={size} height={size} viewBox="0 0 24 24" fill="none" accessible={false}>
          <Path
            d="M5 12h14m-6-6 6 6-6 6"
            stroke={color}
            strokeWidth={1.9}
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </Svg>
      );
    case "enter_row":
      return (
        <Svg width={size + 2} height={size} viewBox="0 0 24 24" fill="none" accessible={false}>
          <Path
            d="M19 5v7a2 2 0 0 1-2 2H6m4-4-4 4 4 4"
            stroke={color}
            strokeWidth={1.9}
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </Svg>
      );
    case "fraction":
      return (
        <Svg width={size} height={size + 2} viewBox="0 0 24 24" fill="none" accessible={false}>
          <Rect x={8.5} y={3} width={7} height={6} rx={1.2} stroke={mutedColor} strokeWidth={1.5} />
          <Line x1={5} y1={12} x2={19} y2={12} stroke={color} strokeWidth={1.8} strokeLinecap="round" />
          <Rect x={8.5} y={15} width={7} height={6} rx={1.2} stroke={mutedColor} strokeWidth={1.5} />
        </Svg>
      );
    case "sqrt":
      return (
        <Svg width={size + 2} height={size} viewBox="0 0 24 24" fill="none" accessible={false}>
          <Path
            d="M3 13h3l3 7 4-14h8"
            stroke={color}
            strokeWidth={1.8}
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <Rect x={14.5} y={10.5} width={5.5} height={5.5} rx={1} stroke={mutedColor} strokeWidth={1.4} />
        </Svg>
      );
    case "abs":
      return (
        <Svg width={size} height={size} viewBox="0 0 24 24" fill="none" accessible={false}>
          <Line x1={6.5} y1={4} x2={6.5} y2={20} stroke={color} strokeWidth={1.9} strokeLinecap="round" />
          <Rect x={9.2} y={8.5} width={5.6} height={7} rx={1} stroke={mutedColor} strokeWidth={1.4} />
          <Line x1={17.5} y1={4} x2={17.5} y2={20} stroke={color} strokeWidth={1.9} strokeLinecap="round" />
        </Svg>
      );
    case "int_dx":
    case "int_dvar":
    case "int_def":
      return (
        <View style={styles.rowGlyph}>
          <Svg width={14} height={size + 2} viewBox="0 0 16 24" fill="none" accessible={false}>
            <Path
              d="M11 4c-2 0-2.5 1.8-2.8 5l-.4 6c-.3 3.2-.8 5-2.8 5"
              stroke={color}
              strokeWidth={1.8}
              strokeLinecap="round"
            />
          </Svg>
          <Text style={[styles.text, styles.compactText, { color }]} maxFontSizeMultiplier={1.2}>
            {label.glyphId === "int_def" ? "ₐᵇdx" : label.glyphId === "int_dvar" ? "□d□" : "□dx"}
          </Text>
        </View>
      );
    default: {
      const isCompact = label.text.length >= 4;
      return (
        <Text
          numberOfLines={1}
          maxFontSizeMultiplier={1.25}
          style={[styles.text, isCompact ? styles.compactText : null, { color }]}
        >
          {label.text}
        </Text>
      );
    }
  }
});

const styles = StyleSheet.create({
  rowGlyph: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
  },
  text: {
    fontSize: 18,
    fontWeight: "600",
    letterSpacing: -0.2,
    textAlign: "center",
  },
  compactText: {
    fontSize: 13.5,
    fontWeight: "600",
  },
});
