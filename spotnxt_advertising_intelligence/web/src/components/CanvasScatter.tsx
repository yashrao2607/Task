import { useEffect, useMemo, useRef, useState } from "react";

export interface ScatterPoint {
  x: number;
  y: number;
  color: string;
  title: string;
  subtitle: string;
}

interface CanvasScatterProps {
  points: ScatterPoint[];
  xLabel: string;
  yLabel: string;
  xMedian?: number;
  formatX?: (v: number) => string;
  formatY?: (v: number) => string;
  height?: number;
}

export function CanvasScatter({
  points,
  xLabel,
  yLabel,
  xMedian,
  formatX = (v) => v.toFixed(0),
  formatY = (v) => v.toFixed(0),
  height = 360,
}: CanvasScatterProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [hovered, setHovered] = useState<{
    pt: ScatterPoint;
    px: number;
    py: number;
  } | null>(null);

  const bounds = useMemo(() => {
    if (points.length === 0) return { minX: 0, maxX: 1, minY: 0, maxY: 1 };
    let minX = Infinity;
    let maxX = -Infinity;
    let minY = Infinity;
    let maxY = -Infinity;
    for (const p of points) {
      if (p.x < minX) minX = p.x;
      if (p.x > maxX) maxX = p.x;
      if (p.y < minY) minY = p.y;
      if (p.y > maxY) maxY = p.y;
    }
    return {
      minX: Math.min(0, minX),
      maxX: maxX * 1.05 || 1,
      minY: Math.min(0, minY),
      maxY: maxY * 1.08 || 1,
    };
  }, [points]);

  const pad = { top: 18, right: 20, bottom: 42, left: 64 };

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const dpr = window.devicePixelRatio || 1;
    const w = canvas.clientWidth;
    const h = height;
    canvas.width = w * dpr;
    canvas.height = h * dpr;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.scale(dpr, dpr);
    ctx.clearRect(0, 0, w, h);

    const plotW = w - pad.left - pad.right;
    const plotH = h - pad.top - pad.bottom;
    const mapX = (x: number) =>
      pad.left + ((x - bounds.minX) / (bounds.maxX - bounds.minX)) * plotW;
    const mapY = (y: number) =>
      pad.top + plotH - ((y - bounds.minY) / (bounds.maxY - bounds.minY)) * plotH;

    // Gridlines
    ctx.strokeStyle = "#E6E0D4";
    ctx.lineWidth = 1;
    ctx.fillStyle = "#5F5B53";
    ctx.font = "11px 'IBM Plex Mono', monospace";
    for (let i = 0; i <= 4; i++) {
      const yVal = bounds.minY + (i / 4) * (bounds.maxY - bounds.minY);
      const py = mapY(yVal);
      ctx.beginPath();
      ctx.moveTo(pad.left, py);
      ctx.lineTo(w - pad.right, py);
      ctx.stroke();
      ctx.textAlign = "right";
      ctx.fillText(formatY(yVal), pad.left - 8, py + 4);
    }
    for (let i = 0; i <= 4; i++) {
      const xVal = bounds.minX + (i / 4) * (bounds.maxX - bounds.minX);
      const px = mapX(xVal);
      ctx.textAlign = "center";
      ctx.fillText(formatX(xVal), px, h - pad.bottom + 18);
    }

    // Median reference line
    if (xMedian !== undefined) {
      const mx = mapX(xMedian);
      ctx.save();
      ctx.setLineDash([4, 4]);
      ctx.strokeStyle = "#8C8577";
      ctx.beginPath();
      ctx.moveTo(mx, pad.top);
      ctx.lineTo(mx, pad.top + plotH);
      ctx.stroke();
      ctx.restore();
    }

    // Axis titles
    ctx.fillStyle = "#141413";
    ctx.font = "11px 'IBM Plex Mono', monospace";
    ctx.textAlign = "center";
    ctx.fillText(xLabel, pad.left + plotW / 2, h - 4);

    ctx.save();
    ctx.translate(14, pad.top + plotH / 2);
    ctx.rotate(-Math.PI / 2);
    ctx.fillText(yLabel, 0, 0);
    ctx.restore();

    // Points
    for (const p of points) {
      const px = mapX(p.x);
      const py = mapY(p.y);
      ctx.globalAlpha = 0.65;
      ctx.fillStyle = p.color;
      ctx.beginPath();
      ctx.arc(px, py, 3.2, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.globalAlpha = 1.0;

    if (hovered) {
      ctx.strokeStyle = "#141413";
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(hovered.px, hovered.py, 5.5, 0, Math.PI * 2);
      ctx.stroke();
    }
  }, [points, bounds, height, hovered, xMedian, xLabel, yLabel, formatX, formatY]);

  const handleMouseMove = (e: React.MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas || points.length === 0) return;
    const rect = canvas.getBoundingClientRect();
    const mx = e.clientX - rect.left;
    const my = e.clientY - rect.top;
    const plotW = rect.width - pad.left - pad.right;
    const plotH = height - pad.top - pad.bottom;

    let best: { pt: ScatterPoint; px: number; py: number; dist: number } | null = null;
    for (const p of points) {
      const px = pad.left + ((p.x - bounds.minX) / (bounds.maxX - bounds.minX)) * plotW;
      const py = pad.top + plotH - ((p.y - bounds.minY) / (bounds.maxY - bounds.minY)) * plotH;
      const d = (px - mx) ** 2 + (py - my) ** 2;
      if (d < 196 && (!best || d < best.dist)) {
        best = { pt: p, px, py, dist: d };
      }
    }
    setHovered(best ? { pt: best.pt, px: best.px, py: best.py } : null);
  };

  return (
    <div className="canvas-wrap" style={{ height }}>
      <canvas
        ref={canvasRef}
        style={{ width: "100%", height: `${height}px`, display: "block" }}
        onMouseMove={handleMouseMove}
        onMouseLeave={() => setHovered(null)}
      />
      {hovered && (
        <div
          className="canvas-tooltip"
          style={{
            left: Math.min(hovered.px + 12, 420),
            top: Math.max(hovered.py - 44, 8),
          }}
        >
          <div className="tt-title">{hovered.pt.title}</div>
          <div className="tt-sub">{hovered.pt.subtitle}</div>
        </div>
      )}
    </div>
  );
}
