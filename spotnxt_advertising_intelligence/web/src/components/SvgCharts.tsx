import type { ShapRow, SpendBin } from "../types";

interface DumbbellRow {
  label: string;
  spendPct: number;
  revPct: number;
  roas: number;
  n: number;
}

export function ParetoDumbbellChart({ rows }: { rows: DumbbellRow[] }) {
  const w = 560;
  const h = 236;
  const left = 188;
  const right = 52;
  const plotW = w - left - right;
  const mapX = (pct: number) => left + (Math.min(Math.max(pct, 0), 65) / 65) * plotW;

  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="svg-chart" role="img" aria-label="Spend vs Revenue Dumbbell Chart">
      {[0, 20, 40, 60].map((tick) => {
        const x = mapX(tick);
        return (
          <g key={tick}>
            <line x1={x} y1={24} x2={x} y2={h - 24} stroke="#E4DFD3" strokeWidth="1" />
            <text x={x} y={h - 8} textAnchor="middle" className="svg-tick">
              {tick}%
            </text>
          </g>
        );
      })}

      {/* Legend */}
      <g transform={`translate(${left}, 12)`}>
        <circle cx="0" cy="0" r="4" fill="#B83A24" />
        <text x="8" y="3.5" className="svg-tick">Spend Share</text>
        <circle cx="96" cy="0" r="4" fill="#175E4F" />
        <text x="104" y="3.5" className="svg-tick">Revenue Share</text>
      </g>

      {rows.map((r, i) => {
        const y = 48 + i * 44;
        const x1 = mapX(r.spendPct);
        const x2 = mapX(r.revPct);
        const isSurplus = r.revPct >= r.spendPct;
        const shortName = r.label.replace(/\s*\(.*?\)/, "");

        return (
          <g key={r.label}>
            <text x={0} y={y + 4} className="svg-label">
              {shortName}
            </text>
            <text x={0} y={y + 17} className="svg-sublabel">
              {r.roas.toFixed(2)}x ROAS · {r.n} rows
            </text>
            <line
              x1={x1}
              y1={y}
              x2={x2}
              y2={y}
              stroke={isSurplus ? "#175E4F" : "#B83A24"}
              strokeWidth="2.5"
              strokeOpacity="0.65"
            />
            <circle cx={x1} cy={y} r="5" fill="#B83A24" />
            <circle cx={x2} cy={y} r="5" fill="#175E4F" />
            <text
              x={Math.max(x1, x2) + 9}
              y={y + 3.5}
              className="svg-tick"
              fill={isSurplus ? "#175E4F" : "#B83A24"}
            >
              {isSurplus ? "+" : ""}
              {(r.revPct - r.spendPct).toFixed(1)}pp
            </text>
          </g>
        );
      })}
    </svg>
  );
}

export function SpendInflectionChart({
  bins,
  selectedBudget,
}: {
  bins: SpendBin[];
  selectedBudget: number;
}) {
  const w = 540;
  const h = 250;
  const pad = { top: 24, right: 20, bottom: 34, left: 42 };
  const plotW = w - pad.left - pad.right;
  const plotH = h - pad.top - pad.bottom;

  const minX = 500;
  const maxX = 12500;
  const minY = 3;
  const maxY = 12;

  const mapX = (x: number) => pad.left + ((x - minX) / (maxX - minX)) * plotW;
  const mapY = (y: number) => pad.top + plotH - ((y - minY) / (maxY - minY)) * plotH;

  // Smooth quadratic fitted curve (scaled to match median ROAS level)
  const curvePts: string[] = [];
  for (let s = 1000; s <= 12000; s += 400) {
    const sk = s / 1000;
    const roas = Math.expm1(1.38 + 0.17578 * sk - 0.01172 * sk * sk);
    curvePts.push(`${mapX(s).toFixed(1)},${mapY(roas).toFixed(1)}`);
  }

  const peakX = mapX(7500);
  const selX = mapX(Math.min(Math.max(selectedBudget, minX), maxX));

  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="svg-chart" role="img" aria-label="Spend Inflection Curve">
      {/* Shaded diminishing returns zone (> 7500) */}
      <rect
        x={peakX}
        y={pad.top}
        width={w - pad.right - peakX}
        height={plotH}
        fill="#B83A24"
        fillOpacity="0.06"
      />
      <text x={peakX + 8} y={pad.top + 14} className="svg-tick" fill="#B83A24">
        DIMINISHING RETURNS ZONE
      </text>

      {[4, 6, 8, 10].map((tick) => {
        const y = mapY(tick);
        return (
          <g key={tick}>
            <line x1={pad.left} y1={y} x2={w - pad.right} y2={y} stroke="#E4DFD3" strokeWidth="1" />
            <text x={pad.left - 8} y={y + 3.5} textAnchor="end" className="svg-tick">
              {tick}x
            </text>
          </g>
        );
      })}

      {[2000, 5000, 7500, 10000, 12000].map((xVal) => (
        <text key={xVal} x={mapX(xVal)} y={h - 10} textAnchor="middle" className="svg-tick">
          ₹{(xVal / 1000).toFixed(1).replace(".0", "")}k
        </text>
      ))}

      <line x1={peakX} y1={pad.top} x2={peakX} y2={pad.top + plotH} stroke="#B83A24" strokeDasharray="3 3" />
      <line x1={selX} y1={pad.top} x2={selX} y2={pad.top + plotH} stroke="#111110" strokeWidth="1.5" />

      <polyline fill="none" stroke="#175E4F" strokeWidth="2.5" points={curvePts.join(" ")} />

      {bins.map((b, i) => (
        <circle
          key={i}
          cx={mapX(b.mid_spend)}
          cy={mapY(b.median_roas)}
          r="3.8"
          fill="#111110"
          fillOpacity="0.75"
        />
      ))}
    </svg>
  );
}

export function DivergingShapChart({ items }: { items: ShapRow[] }) {
  const w = 520;
  const rowH = 34;
  const h = items.length * rowH + 28;
  const labelW = 196;
  const maxVal = Math.max(...items.map((d) => d.mean_abs_shap), 0.4);
  const barArea = w - labelW - 58;

  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="svg-chart" role="img" aria-label="SHAP Feature Drivers">
      {items.map((item, i) => {
        const y = 14 + i * rowH;
        const barW = (item.mean_abs_shap / maxVal) * barArea;
        const cleanName = item.transformed_feature.replace(/^(num__|cat__)/, "").replace(/_/g, " ");
        const isPos = item.direction_corr >= 0;

        return (
          <g key={item.transformed_feature}>
            <text x={0} y={y + 13} className="svg-label">
              {cleanName.length > 26 ? `${cleanName.slice(0, 25)}…` : cleanName}
            </text>
            <rect
              x={labelW}
              y={y + 3}
              width={Math.max(barW, 2)}
              height={12}
              fill={isPos ? "#175E4F" : "#B83A24"}
              rx="1"
            />
            <text x={labelW + barW + 8} y={y + 13} className="svg-tick">
              {item.mean_abs_shap.toFixed(3)} ({isPos ? "+" : "−"})
            </text>
          </g>
        );
      })}
    </svg>
  );
}
