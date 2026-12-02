function parseHexChannel(hex: string, offset: number): number {
  const value = Number.parseInt(hex.slice(offset, offset + 2), 16);
  if (Number.isNaN(value)) {
    throw new Error(`Invalid hex color: ${hex}`);
  }
  return value / 255;
}

function linearizeChannel(srgb: number): number {
  return srgb <= 0.03928 ? srgb / 12.92 : ((srgb + 0.055) / 1.055) ** 2.4;
}

export function relativeLuminance(hexColor: string): number {
  const hex = hexColor.trim().replace(/^#/, "");
  if (hex.length !== 6) {
    throw new Error(`Expected 6-digit hex color, received: ${hexColor}`);
  }
  return (
    0.2126 * linearizeChannel(parseHexChannel(hex, 0)) +
    0.7152 * linearizeChannel(parseHexChannel(hex, 2)) +
    0.0722 * linearizeChannel(parseHexChannel(hex, 4))
  );
}

export function contrastRatio(hexA: string, hexB: string): number {
  const l1 = relativeLuminance(hexA);
  const l2 = relativeLuminance(hexB);
  return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
}

export function meetsWcagAA(
  foregroundHex: string,
  backgroundHex: string,
  isLargeText = false,
): boolean {
  return contrastRatio(foregroundHex, backgroundHex) >= (isLargeText ? 3.0 : 4.5);
}
