import { useLayoutEffect, useRef, useState } from "react";

type Props = {
  x: number;
  y: number;
  size: number;
  width: number;
  children: string;
  fill?: string;
  weight?: number;
  minSize?: number;
  letterSpacing?: number;
  textAnchor?: "end";
  fontFamily?: string;
  fallbackFamily?: string;
  tabularNumbers?: boolean;
};

// SVG coordinates scale with the card itself, including in narrow desktop panels.
export function CardFittedText({
  x, y, size, width, children, fill = "#ffffff", weight = 400, minSize = 16,
  letterSpacing, textAnchor, fontFamily, fallbackFamily = "sans-serif", tabularNumbers,
}: Props) {
  const ref = useRef<SVGTextElement>(null);
  const [fitted, setFitted] = useState({ text: children, size });

  useLayoutEffect(() => {
    const node = ref.current;
    if (!node || typeof node.getComputedTextLength !== "function") return;
    const fit = () => {
      node.textContent = children;
      node.setAttribute("font-size", String(size));
      // Leave space for glyph overhang and fractional font metrics.
      const targetWidth = width - 8;
      const measured = node.getComputedTextLength();
      const nextSize = Math.max(minSize, Math.min(size, size * targetWidth / Math.max(measured, 1)));
      node.setAttribute("font-size", String(nextSize));
      let nextText = children;
      if (node.getComputedTextLength() > width + 0.5) {
        while (nextText.length > 1 && node.getComputedTextLength() > targetWidth) {
          nextText = nextText.slice(0, -1);
          node.textContent = `${nextText}…`;
        }
        nextText += "…";
      }
      setFitted({ text: nextText, size: nextSize });
    };

    fit();
    if (!fontFamily || !document.fonts) return;
    let active = true;
    // Measure again once the local font replaces the browser's fallback.
    void document.fonts.load(`${weight} ${size}px "${fontFamily}"`, children).then(() => {
      if (active) fit();
    }, () => {});
    return () => { active = false; };
  }, [children, size, width, minSize, weight, fontFamily, letterSpacing]);

  return (
    <text
      ref={ref}
      x={x}
      y={y}
      fontSize={fitted.size}
      fontFamily={fontFamily ? `"${fontFamily}", ${fallbackFamily}` : undefined}
      fontWeight={weight}
      letterSpacing={letterSpacing}
      textAnchor={textAnchor}
      style={tabularNumbers ? { fontVariantNumeric: "tabular-nums" } : undefined}
      fill={fill}
    >
      {fitted.text}
    </text>
  );
}
