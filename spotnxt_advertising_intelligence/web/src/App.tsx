import { useEffect, useMemo, useState } from "react";
import rawBundle from "./data/intelligence.json";
import { CanvasScatter } from "./components/CanvasScatter";
import { CommandPalette, type CommandItem } from "./components/CommandPalette";
import { DottedNote } from "./components/DottedNote";
import {
  DivergingShapChart,
  ParetoDumbbellChart,
  SpendInflectionChart,
} from "./components/SvgCharts";
import type { IntelligenceBundle } from "./types";
import { predictPreLaunchRoas } from "./utils/predictor";

const data = rawBundle as IntelligenceBundle;

const CHAPTERS = [
  { id: 0, idx: "01", title: "Portfolio Asymmetry" },
  { id: 1, idx: "02", title: "Inflection Curve" },
  { id: 2, idx: "03", title: "Competitor Archive" },
  { id: 3, idx: "04", title: "Pre-Launch Oracle" },
  { id: 4, idx: "05", title: "Action Playbook" },
];

const QUADRANT_COLORS: Record<string, string> = {
  "High Spend / High ROAS (Scalable Winners)": "#175E4F",
  "Low Spend / High ROAS (Untapped Gems)": "#2B6CB0",
  "High Spend / Low ROAS (Efficiency Drain)": "#B83A24",
  "Low Spend / Low ROAS (Underperformers)": "#A09A8E",
};

const INDUSTRIES = ["Beauty", "Electronics", "Fashion", "Food & Beverage", "Home & Living"];
const PLATFORMS = ["Meta", "Google"];
const FORMATS = ["Carousel", "Collection", "Image", "Video"];
const ANGLES = ["Discount", "Lifestyle", "Problem-Solution", "Product Benefit", "Social Proof", "Urgency"];
const FUNNELS = ["Awareness", "Consideration", "Conversion"];

export default function App() {
  const [chapter, setChapter] = useState(0);
  const [cmdOpen, setCmdOpen] = useState(false);

  // Chapter 2 filters & Split-vs-Scale slider
  const [fInd, setFInd] = useState("All");
  const [fPlat, setFPlat] = useState("All");
  const [fFunnel, setFFunnel] = useState("All");
  const [fFormat, setFFormat] = useState("All");
  const [splitBudget, setSplitBudget] = useState(12000);

  // Chapter 3 archetype inspector & whitespace toggle
  const [selectedArch, setSelectedArch] = useState(0);
  const [wsOnlyUnderexplored, setWsOnlyUnderexplored] = useState(true);

  // Chapter 4 Pre-Launch Oracle state
  const [pInd, setPInd] = useState("Fashion");
  const [pPlat, setPPlat] = useState("Meta");
  const [pFunnel, setPFunnel] = useState("Conversion");
  const [pFormat, setPFormat] = useState("Video");
  const [pAngle, setPAngle] = useState("Social Proof");
  const [pSpend, setPSpend] = useState(6000);
  const [pAov, setPAov] = useState(3600);
  const [pDow, setPDow] = useState(2);

  // Chapter 5 Financial Impact Simulator
  const [monthlyBudget, setMonthlyBudget] = useState(1000000);
  const [liftPct, setLiftPct] = useState(5);
  const [marginPct, setMarginPct] = useState(30);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setCmdOpen((v) => !v);
        return;
      }
      if (cmdOpen) return;
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLSelectElement) return;
      if (e.key >= "1" && e.key <= "5") setChapter(Number(e.key) - 1);
      if (e.key === "ArrowRight") setChapter((c) => Math.min(4, c + 1));
      if (e.key === "ArrowLeft") setChapter((c) => Math.max(0, c - 1));
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [cmdOpen]);

  const commands: CommandItem[] = useMemo(
    () => [
      ...CHAPTERS.map((ch) => ({
        id: `ch-${ch.id}`,
        group: "Chapter",
        label: ch.title,
        hint: `KEY ${ch.id + 1}`,
        action: () => setChapter(ch.id),
      })),
      ...INDUSTRIES.map((ind) => ({
        id: `ind-${ind}`,
        group: "Filter",
        label: `Filter Inflection Curve: ${ind}`,
        hint: "CH.02",
        action: () => {
          setFInd(ind);
          setChapter(1);
        },
      })),
      {
        id: "reset-filters",
        group: "Action",
        label: "Reset all campaign filters",
        hint: "RESET",
        action: () => {
          setFInd("All");
          setFPlat("All");
          setFFunnel("All");
          setFFormat("All");
        },
      },
    ],
    []
  );

  const filteredCampaigns = useMemo(() => {
    return data.campaigns.filter(
      (r) =>
        (fInd === "All" || r.industry === fInd) &&
        (fPlat === "All" || r.platform === fPlat) &&
        (fFunnel === "All" || r.funnel_stage === fFunnel) &&
        (fFormat === "All" || r.creative_format === fFormat)
    );
  }, [fInd, fPlat, fFunnel, fFormat]);

  const scatterPoints = useMemo(() => {
    return filteredCampaigns.map((r) => ({
      x: r.daily_spend,
      y: r.revenue,
      color: QUADRANT_COLORS[r.efficiency_quadrant] || "#66625A",
      title: `${r.campaign_id} · ${r.platform} (${r.funnel_stage})`,
      subtitle: `Spend ₹${r.daily_spend.toLocaleString()} → Rev ₹${r.revenue.toLocaleString()} (${r.roas}x)`,
    }));
  }, [filteredCampaigns]);

  const quadrantRows = useMemo(() => {
    const totalSpend = data.summary.total_spend;
    const totalRev = data.summary.total_revenue;
    const map = new Map<string, { spend: number; rev: number; n: number }>();
    for (const r of data.campaigns) {
      const cur = map.get(r.efficiency_quadrant) || { spend: 0, rev: 0, n: 0 };
      cur.spend += r.daily_spend;
      cur.rev += r.revenue;
      cur.n += 1;
      map.set(r.efficiency_quadrant, cur);
    }
    return Array.from(map.entries())
      .map(([label, v]) => ({
        label,
        spendPct: (100 * v.spend) / totalSpend,
        revPct: (100 * v.rev) / totalRev,
        roas: v.rev / v.spend,
        n: v.n,
      }))
      .sort((a, b) => b.roas - a.roas);
  }, []);

  const triageList = useMemo(() => {
    const byCamp = new Map<string, { spend: number; rev: number; n: number }>();
    for (const r of filteredCampaigns) {
      const cur = byCamp.get(r.campaign_id) || { spend: 0, rev: 0, n: 0 };
      cur.spend += r.daily_spend;
      cur.rev += r.revenue;
      cur.n += 1;
      byCamp.set(r.campaign_id, cur);
    }
    return Array.from(byCamp.entries())
      .map(([id, v]) => ({ id, ...v, roas: v.rev / v.spend }))
      .filter((r) => r.spend >= 45000)
      .sort((a, b) => a.roas - b.roas)
      .slice(0, 8);
  }, [filteredCampaigns]);

  const oraclePred = useMemo(() => {
    const base = predictPreLaunchRoas(data.ridge_model, {
      daily_spend: pSpend,
      average_order_value: pAov,
      day_of_week: pDow,
      industry: pInd,
      platform: pPlat,
      creative_format: pFormat,
      message_angle: pAngle,
      funnel_stage: pFunnel,
    });
    const altPlat = pPlat === "Meta" ? "Google" : "Meta";
    const altPlatRoas = predictPreLaunchRoas(data.ridge_model, {
      daily_spend: pSpend,
      average_order_value: pAov,
      day_of_week: pDow,
      industry: pInd,
      platform: altPlat,
      creative_format: pFormat,
      message_angle: pAngle,
      funnel_stage: pFunnel,
    });
    const convRoas = predictPreLaunchRoas(data.ridge_model, {
      daily_spend: pSpend,
      average_order_value: pAov,
      day_of_week: pDow,
      industry: pInd,
      platform: pPlat,
      creative_format: pFormat,
      message_angle: pAngle,
      funnel_stage: "Conversion",
    });
    return { base, altPlat, altPlatRoas, convRoas };
  }, [pInd, pPlat, pFunnel, pFormat, pAngle, pSpend, pAov, pDow]);

  const s1 = splitBudget / 1000;
  const s2 = splitBudget / 2 / 1000;
  const roasSingle = Math.expm1(1.95 + 0.17578 * s1 - 0.01172 * s1 * s1);
  const roasSplit = Math.expm1(1.95 + 0.17578 * s2 - 0.01172 * s2 * s2);

  const activeArch = data.competitor_archetypes[selectedArch] || data.competitor_archetypes[0];
  const visibleWhitespace = useMemo(() => {
    const list = wsOnlyUnderexplored
      ? data.whitespace.filter((w) => w.is_underexplored_competitor)
      : data.whitespace;
    return list.slice(0, 12);
  }, [wsOnlyUnderexplored]);

  const baseMonthlyRev = monthlyBudget * data.summary.blended_roas;
  const projMonthlyRev = baseMonthlyRev * (1 + liftPct / 100);
  const incMonthlyRev = projMonthlyRev - baseMonthlyRev;
  const incMonthlyGp = incMonthlyRev * (marginPct / 100);

  return (
    <div className="shell">
      <header className="masthead">
        <div className="brand-lockup">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#0E6251" strokeWidth="1.5">
            <rect x="3" y="3" width="18" height="18" rx="2" />
            <path d="M7 15l3-4 3 2 4-5" />
          </svg>
          <span className="brand-title">Spotnxt Advertising Intelligence</span>
        </div>
        <div className="masthead-right">
          <span className="masthead-meta">1,800 1P ROWS · 600 COMPETITOR ADS</span>
          <button type="button" className="cmd-trigger" onClick={() => setCmdOpen(true)}>
            <span>Quick Jump</span>
            <kbd className="kbd-badge">⌘K</kbd>
          </button>
        </div>
      </header>

      <CommandPalette open={cmdOpen} onClose={() => setCmdOpen(false)} commands={commands} />

      <nav className="nav-strip" aria-label="Chapters">
        {CHAPTERS.map((ch) => (
          <button
            key={ch.id}
            type="button"
            className={`nav-tab ${chapter === ch.id ? "active" : ""}`}
            onClick={() => setChapter(ch.id)}
          >
            <span className="nav-idx">{ch.idx}</span>
            <span>{ch.title}</span>
          </button>
        ))}
      </nav>

      {/* CHAPTER 1 */}
      {chapter === 0 && (
        <section>
          <div className="hero">
            <div className="kicker">01 / Portfolio Diagnosis</div>
            <h1 className="hero-title">
              Blended ROAS conceals a 35% capital leak—and a 15x untapped tier.
            </h1>
            <p className="hero-deck">
              Across {data.summary.n_campaigns} campaigns, portfolio blended ROAS averages{" "}
              <strong>{data.summary.blended_roas.toFixed(2)}x</strong>. Yet{" "}
              <DottedNote
                term="35.3% of total ad spend"
                note="440 observations in the High Spend / Low ROAS quadrant consume ₹40.52L of ₹114.89L total spend while returning ₹1.36Cr (12.9% of revenue, 3.35x blended ROAS)."
              />{" "}
              runs barely above an assumed{" "}
              <DottedNote
                term="30%-margin breakeven"
                note="Product COGS and margins are unobserved in the dataset. Under an illustrative 30% gross-margin assumption, breakeven ROAS = 1 / 0.30 = 3.33x."
              />{" "}
              while low-spend high-efficiency cells return 15.01x.
            </p>
          </div>

          <div className="stat-strip">
            <div className="stat-cell">
              <div className="stat-label">Total Ad Spend</div>
              <div className="stat-num">₹{(data.summary.total_spend / 1e5).toFixed(2)}L</div>
              <div className="stat-sub">{data.summary.n_campaigns} campaigns · {data.summary.n_rows.toLocaleString()} rows</div>
            </div>
            <div className="stat-cell">
              <div className="stat-label">Total Revenue</div>
              <div className="stat-num">₹{(data.summary.total_revenue / 1e7).toFixed(2)}Cr</div>
              <div className="stat-sub">{data.summary.total_conversions.toLocaleString()} conversions</div>
            </div>
            <div className="stat-cell">
              <div className="stat-label">Blended ROAS</div>
              <div className="stat-num">{data.summary.blended_roas.toFixed(2)}x</div>
              <div className="stat-sub">CTR {data.summary.avg_ctr_pct}% · CVR {data.summary.avg_cvr_pct}%</div>
            </div>
            <div className="stat-cell">
              <div className="stat-label">Efficiency Drain Share</div>
              <div className="stat-num warn">35.3%</div>
              <div className="stat-sub">₹40.52L spend at 3.35x ROAS</div>
            </div>
          </div>

          <div className="split-grid">
            <div>
              <h2 className="section-head">
                <span>Spend vs. Revenue Share Gap</span>
                <span className="mono" style={{ color: "#66625A" }}>DUMBBELL COMPARISON</span>
              </h2>
              <div className="surface-panel">
                <ParetoDumbbellChart rows={quadrantRows} />
              </div>
            </div>

            <div>
              <h2 className="section-head">
                <span>FDR-Corrected Inference</span>
                <span className="mono" style={{ color: "#66625A" }}>BENJAMINI–HOCHBERG</span>
              </h2>
              <table className="ed-table">
                <thead>
                  <tr>
                    <th>Factor → Metric</th>
                    <th className="num">Statistic</th>
                    <th className="num">p (FDR)</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td>Funnel Stage → CVR</td>
                    <td className="num">H = 136.24</td>
                    <td className="num">6.25e-29</td>
                  </tr>
                  <tr>
                    <td>Funnel Stage → ROAS</td>
                    <td className="num">H = 39.57</td>
                    <td className="num">3.06e-08</td>
                  </tr>
                  <tr>
                    <td>Spend Tier → ROAS</td>
                    <td className="num">H = 25.29</td>
                    <td className="num">8.07e-05</td>
                  </tr>
                  <tr>
                    <td>Message Angle → CVR</td>
                    <td className="num">H = 26.65</td>
                    <td className="num">3.21e-04</td>
                  </tr>
                  <tr>
                    <td>Creative Format → CTR</td>
                    <td className="num">H = 11.66</td>
                    <td className="num">0.0345</td>
                  </tr>
                  <tr>
                    <td>
                      <DottedNote
                        term="Industry × Angle (Interaction)"
                        note="Raw subgroup cells vary (e.g., Fashion + Social Proof = 11.29x), yet formal partial F-testing across 6 interaction families yields p_fdr = 0.112. Treated as an A/B test hypothesis, not a rule."
                      />
                    </td>
                    <td className="num">F = 1.77</td>
                    <td className="num">0.1122 (NS)</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </section>
      )}

      {/* CHAPTER 2 */}
      {chapter === 1 && (
        <section>
          <div className="hero">
            <div className="kicker">02 / Diminishing Returns</div>
            <h1 className="hero-title">
              Marginal efficiency peaks near ₹7,500/day—then bends downward.
            </h1>
            <p className="hero-deck">
              Campaign-clustered quadratic OLS confirms an{" "}
              <DottedNote
                term="inverted-U spend curve (p = 1.44e-09)"
                note="log1p(ROAS) ~ +0.17578*(spend_k) - 0.01172*(spend_k^2) with campaign-clustered standard errors. Turning point = 0.17578 / (2 * 0.01172) = 7.50k INR/day."
              />. Filter all 1,800 rows below or test splitting concentrated ad-set budgets.
            </p>
          </div>

          <div className="controls-row">
            <div className="ctrl">
              <label>Industry</label>
              <select value={fInd} onChange={(e) => setFInd(e.target.value)}>
                <option value="All">All Industries</option>
                {INDUSTRIES.map((x) => <option key={x} value={x}>{x}</option>)}
              </select>
            </div>
            <div className="ctrl">
              <label>Platform</label>
              <select value={fPlat} onChange={(e) => setFPlat(e.target.value)}>
                <option value="All">All Platforms</option>
                {PLATFORMS.map((x) => <option key={x} value={x}>{x}</option>)}
              </select>
            </div>
            <div className="ctrl">
              <label>Funnel Stage</label>
              <select value={fFunnel} onChange={(e) => setFFunnel(e.target.value)}>
                <option value="All">All Funnels</option>
                {FUNNELS.map((x) => <option key={x} value={x}>{x}</option>)}
              </select>
            </div>
            <div className="ctrl">
              <label>Creative Format</label>
              <select value={fFormat} onChange={(e) => setFFormat(e.target.value)}>
                <option value="All">All Formats</option>
                {FORMATS.map((x) => <option key={x} value={x}>{x}</option>)}
              </select>
            </div>
          </div>

          <div className="split-grid">
            <div>
              <h2 className="section-head">
                <span>Spend vs. Revenue Matrix</span>
                <span className="mono" style={{ color: "#66625A" }}>{filteredCampaigns.length.toLocaleString()} ROWS</span>
              </h2>
              <CanvasScatter
                points={scatterPoints}
                xLabel="Daily Spend (₹)"
                yLabel="Daily Revenue (₹)"
                xMedian={6463}
                formatX={(v) => `₹${(v / 1000).toFixed(0)}k`}
                formatY={(v) => `₹${(v / 1000).toFixed(0)}k`}
                height={330}
              />
            </div>

            <div>
              <h2 className="section-head">
                <span>Empirical Inflection & Split Allocator</span>
                <span className="mono" style={{ color: "#66625A" }}>₹{splitBudget.toLocaleString()}/DAY</span>
              </h2>
              <div className="surface-panel">
                <SpendInflectionChart bins={data.spend_curve} selectedBudget={splitBudget} />
                <div className="ctrl" style={{ marginTop: 10, marginBottom: 14 }}>
                  <label>Proposed Single Ad-Set Budget: ₹{splitBudget.toLocaleString()}/day</label>
                  <input
                    type="range"
                    min={4000}
                    max={16000}
                    step={500}
                    value={splitBudget}
                    onChange={(e) => setSplitBudget(Number(e.target.value))}
                  />
                </div>
                <div className="stat-strip" style={{ marginBottom: 0, gridTemplateColumns: "repeat(3, 1fr)" }}>
                  <div className="stat-cell" style={{ padding: "10px 12px 10px 0" }}>
                    <div className="stat-label">1 Ad Set</div>
                    <div className="stat-num warn" style={{ fontSize: "1.25rem" }}>{roasSingle.toFixed(2)}x</div>
                  </div>
                  <div className="stat-cell" style={{ padding: "10px 12px" }}>
                    <div className="stat-label">2 Split Sets</div>
                    <div className="stat-num" style={{ fontSize: "1.25rem" }}>{roasSplit.toFixed(2)}x</div>
                  </div>
                  <div className="stat-cell" style={{ padding: "10px 0 10px 12px" }}>
                    <div className="stat-label">Est. Lift</div>
                    <div className="stat-num" style={{ fontSize: "1.25rem", color: "#175E4F" }}>
                      +{(((roasSplit / roasSingle) - 1) * 100).toFixed(1)}%
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <h2 className="section-head">
            <span>Monday-Morning Audit: Top High-Spend / Low-ROAS Campaigns</span>
            <span className="mono" style={{ color: "#66625A" }}>TOP 8 BY LOWEST ROAS</span>
          </h2>
          <table className="ed-table">
            <thead>
              <tr>
                <th>Campaign ID</th>
                <th className="num">Rows</th>
                <th className="num">Total Spend</th>
                <th className="num">Total Revenue</th>
                <th className="num">Blended ROAS</th>
              </tr>
            </thead>
            <tbody>
              {triageList.map((r) => (
                <tr key={r.id}>
                  <td className="mono">{r.id}</td>
                  <td className="num">{r.n}</td>
                  <td className="num">₹{Math.round(r.spend).toLocaleString()}</td>
                  <td className="num">₹{Math.round(r.rev).toLocaleString()}</td>
                  <td className="num" style={{ color: r.roas < 4 ? "#B83A24" : "#111110", fontWeight: 600 }}>
                    {r.roas.toFixed(2)}x
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}

      {/* CHAPTER 3 */}
      {chapter === 2 && (
        <section>
          <div className="hero">
            <div className="kicker">03 / Competitor Landscape</div>
            <h1 className="hero-title">
              Five creative archetypes—and why longevity is not profitability.
            </h1>
            <p className="hero-deck">
              Competitor observations (600 ads across 60 brands) lack spend, clicks, and conversions.{" "}
              <DottedNote
                term="observed_active_days does not vary significantly by discount or funnel"
                note="Kruskal-Wallis FDR p = 0.996 for both funnel_stage and discount_tier. Observed longevity reflects run duration only—never equate it with profitability."
              />
            </p>
          </div>

          <div className="specimen-strip">
            {data.competitor_archetypes.map((a, idx) => (
              <button
                key={a.archetype_id}
                type="button"
                className={`specimen-btn ${selectedArch === idx ? "selected" : ""}`}
                onClick={() => setSelectedArch(idx)}
              >
                <div className="mono" style={{ fontSize: "0.68rem", color: "#66625A" }}>
                  ARCHETYPE 0{idx + 1} · {a.pct_ads}%
                </div>
                <div style={{ fontWeight: 600, fontSize: "0.84rem", margin: "4px 0" }}>
                  {a.archetype_name}
                </div>
                <div className="mono" style={{ fontSize: "0.72rem", color: "#175E4F" }}>
                  {a.n_ads} ads · {a.mean_active_days.toFixed(1)}d avg
                </div>
              </button>
            ))}
          </div>

          <div className="even-grid">
            <div>
              <h2 className="section-head">
                <span>Specimen Dossier</span>
                <span className="mono" style={{ color: "#66625A" }}>{activeArch.top_format.toUpperCase()} · {activeArch.top_funnel.toUpperCase()}</span>
              </h2>
              <table className="ed-table">
                <tbody>
                  <tr><td>Archetype</td><td className="num"><strong>{activeArch.archetype_name}</strong></td></tr>
                  <tr><td>Dominant Angle</td><td className="num">{activeArch.top_angle}</td></tr>
                  <tr><td>Mean Discount</td><td className="num">{activeArch.mean_discount}%</td></tr>
                  <tr><td>Social Proof Cue</td><td className="num">{activeArch.pct_social_proof.toFixed(0)}%</td></tr>
                  <tr><td>Price Mention Cue</td><td className="num">{activeArch.pct_price_mention.toFixed(0)}%</td></tr>
                  <tr><td>Urgency Language</td><td className="num">{activeArch.pct_urgency.toFixed(0)}%</td></tr>
                </tbody>
              </table>
            </div>

            <div>
              <h2 className="section-head">
                <span>Brand Diversity vs. Discount Posture</span>
                <span className="mono" style={{ color: "#66625A" }}>60 BRANDS</span>
              </h2>
              <CanvasScatter
                points={data.brand_diversity.map((b) => ({
                  x: b.diversity_composite_index,
                  y: b.mean_discount_pct,
                  color: b.strategy_style === "Diversified Multi-Angle" ? "#175E4F" : "#B83A24",
                  title: `${b.brand_id} (${b.primary_industry})`,
                  subtitle: `Diversity ${b.diversity_composite_index} · Discount ${b.mean_discount_pct}% · ${b.n_ads} ads`,
                }))}
                xLabel="Creative Diversity Index (0–1)"
                yLabel="Mean Discount (%)"
                formatX={(v) => v.toFixed(2)}
                formatY={(v) => `${v.toFixed(0)}%`}
                height={230}
              />
            </div>
          </div>

          <h2 className="section-head">
            <span>Whitespace Opportunity Hypotheses (Competitor Scarcity × 1P ROAS)</span>
            <label className="mono" style={{ fontSize: "0.72rem", cursor: "pointer", color: "#66625A" }}>
              <input
                type="checkbox"
                checked={wsOnlyUnderexplored}
                onChange={(e) => setWsOnlyUnderexplored(e.target.checked)}
                style={{ marginRight: 6 }}
              />
              Underexplored only (&le; 2 ads)
            </label>
          </h2>
          <table className="ed-table">
            <thead>
              <tr>
                <th>Industry</th>
                <th>Format</th>
                <th>Message Angle</th>
                <th className="num">Comp. Ads</th>
                <th className="num">1P Rows</th>
                <th className="num">1P Med ROAS</th>
                <th className="num">Score</th>
              </tr>
            </thead>
            <tbody>
              {visibleWhitespace.map((w, i) => (
                <tr key={i}>
                  <td>{w.industry}</td>
                  <td>{w.creative_format}</td>
                  <td>{w.message_angle}</td>
                  <td className="num">{w.competitor_ad_count}</td>
                  <td className="num">{w.first_party_rows}</td>
                  <td className="num">{w.first_party_median_roas.toFixed(2)}x</td>
                  <td className="num" style={{ fontWeight: 600, color: "#175E4F" }}>
                    {w.whitespace_hypothesis_score.toFixed(3)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}

      {/* CHAPTER 4 */}
      {chapter === 3 && (
        <section>
          <div className="hero">
            <div className="kicker">04 / Leakage-Free Prediction</div>
            <h1 className="hero-title">
              Pre-launch AOV and funnel stage explain 34% of log-ROAS variance.
            </h1>
            <p className="hero-deck">
              Evaluated on a{" "}
              <DottedNote
                term={`temporal holdout (post-${data.split_meta.cutoff_date}) & 5-fold GroupKFold`}
                note="Trained strictly on pre-launch inputs (zero clicks/impressions/conversions leakage) with campaign_id grouping so no campaign leaks across CV folds."
              />. Run live counterfactuals below using our exported Ridge weights.
            </p>
          </div>

          <div className="even-grid">
            <div>
              <h2 className="section-head">
                <span>Temporal Holdout Benchmark</span>
                <span className="mono" style={{ color: "#66625A" }}>N = {data.split_meta.test_rows}</span>
              </h2>
              <table className="ed-table">
                <thead>
                  <tr>
                    <th>Model</th>
                    <th className="num">GroupCV RMSE</th>
                    <th className="num">Test RMSE</th>
                    <th className="num">Test R²</th>
                    <th className="num">Rev R²</th>
                  </tr>
                </thead>
                <tbody>
                  {data.model_comparison.map((m) => (
                    <tr key={m.model} style={{ fontWeight: m.model === "RandomForest" ? 600 : 400 }}>
                      <td>{m.model}</td>
                      <td className="num">{m.cv_group_rmse_log.toFixed(4)}</td>
                      <td className="num">{m.test_rmse_log_roas.toFixed(4)}</td>
                      <td className="num">{m.test_r2_log_roas.toFixed(4)}</td>
                      <td className="num">{m.test_r2_implied_revenue.toFixed(4)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div>
              <h2 className="section-head">
                <span>SHAP Feature Attributions</span>
                <span className="mono" style={{ color: "#66625A" }}>MEAN |SHAP| (DIRECTION)</span>
              </h2>
              <div className="surface-panel">
                <DivergingShapChart items={data.shap_top.slice(0, 7)} />
              </div>
            </div>
          </div>

          <h2 className="section-head">
            <span>Pre-Launch Counterfactual Simulator</span>
            <span className="mono" style={{ color: "#66625A" }}>0MS RIDGE INFERENCE</span>
          </h2>
          <div className="controls-row">
            <div className="ctrl">
              <label>Industry</label>
              <select value={pInd} onChange={(e) => setPInd(e.target.value)}>
                {INDUSTRIES.map((x) => <option key={x} value={x}>{x}</option>)}
              </select>
            </div>
            <div className="ctrl">
              <label>Platform</label>
              <select value={pPlat} onChange={(e) => setPPlat(e.target.value)}>
                {PLATFORMS.map((x) => <option key={x} value={x}>{x}</option>)}
              </select>
            </div>
            <div className="ctrl">
              <label>Funnel Stage</label>
              <select value={pFunnel} onChange={(e) => setPFunnel(e.target.value)}>
                {FUNNELS.map((x) => <option key={x} value={x}>{x}</option>)}
              </select>
            </div>
            <div className="ctrl">
              <label>Creative Format</label>
              <select value={pFormat} onChange={(e) => setPFormat(e.target.value)}>
                {FORMATS.map((x) => <option key={x} value={x}>{x}</option>)}
              </select>
            </div>
          </div>

          <div className="controls-row">
            <div className="ctrl">
              <label>Message Angle</label>
              <select value={pAngle} onChange={(e) => setPAngle(e.target.value)}>
                {ANGLES.map((x) => <option key={x} value={x}>{x}</option>)}
              </select>
            </div>
            <div className="ctrl">
              <label>Daily Spend: ₹{pSpend.toLocaleString()}</label>
              <input type="range" min={1000} max={15000} step={500} value={pSpend} onChange={(e) => setPSpend(Number(e.target.value))} />
            </div>
            <div className="ctrl">
              <label>Expected AOV: ₹{pAov.toLocaleString()}</label>
              <input type="range" min={1000} max={6500} step={100} value={pAov} onChange={(e) => setPAov(Number(e.target.value))} />
            </div>
            <div className="ctrl">
              <label>Day of Week (0=Mon..6=Sun): {pDow}</label>
              <input type="range" min={0} max={6} step={1} value={pDow} onChange={(e) => setPDow(Number(e.target.value))} />
            </div>
          </div>

          <div className="stat-strip" style={{ marginBottom: 0 }}>
            <div className="stat-cell">
              <div className="stat-label">Predicted ROAS</div>
              <div className="stat-num">{oraclePred.base.toFixed(2)}x</div>
              <div className="stat-sub">Advisory pre-launch QA</div>
            </div>
            <div className="stat-cell">
              <div className="stat-label">Expected Daily Revenue</div>
              <div className="stat-num">₹{Math.round(oraclePred.base * pSpend).toLocaleString()}</div>
              <div className="stat-sub">30% margin proxy: ₹{Math.round(oraclePred.base * pSpend * 0.3 - pSpend).toLocaleString()}</div>
            </div>
            <div className="stat-cell">
              <div className="stat-label">If Switched to {oraclePred.altPlat}</div>
              <div className="stat-num">{oraclePred.altPlatRoas.toFixed(2)}x</div>
              <div className="stat-sub">Delta: {(oraclePred.altPlatRoas - oraclePred.base >= 0 ? "+" : "")}{(oraclePred.altPlatRoas - oraclePred.base).toFixed(2)}x</div>
            </div>
            <div className="stat-cell">
              <div className="stat-label">If Funnel = Conversion</div>
              <div className="stat-num">{oraclePred.convRoas.toFixed(2)}x</div>
              <div className="stat-sub">Delta: {(oraclePred.convRoas - oraclePred.base >= 0 ? "+" : "")}{(oraclePred.convRoas - oraclePred.base).toFixed(2)}x</div>
            </div>
          </div>
        </section>
      )}

      {/* CHAPTER 5 */}
      {chapter === 4 && (
        <section>
          <div className="hero">
            <div className="kicker">05 / Experimentation & Impact</div>
            <h1 className="hero-title">
              Five controlled experiments—and their hypothetical upside.
            </h1>
            <p className="hero-deck">
              Every recommendation pairs observational evidence with a falsifiable A/B test protocol and primary evaluation metric.
            </p>
          </div>

          <h2 className="section-head">
            <span>Hypothetical Monthly Financial Impact Simulator</span>
            <span className="mono" style={{ color: "#66625A" }}>NON-CAUSAL SENSITIVITY</span>
          </h2>
          <div className="controls-row" style={{ gridTemplateColumns: "repeat(3, minmax(0, 1fr))" }}>
            <div className="ctrl">
              <label>Monthly Ad Spend (₹)</label>
              <input
                type="number"
                min={100000}
                max={50000000}
                step={100000}
                value={monthlyBudget}
                onChange={(e) => setMonthlyBudget(Number(e.target.value) || 1000000)}
              />
            </div>
            <div className="ctrl">
              <label>Efficiency Lift Scenario: +{liftPct}%</label>
              <input type="range" min={1} max={15} step={0.5} value={liftPct} onChange={(e) => setLiftPct(Number(e.target.value))} />
            </div>
            <div className="ctrl">
              <label>Assumed Gross Margin: {marginPct}%</label>
              <input type="range" min={15} max={60} step={5} value={marginPct} onChange={(e) => setMarginPct(Number(e.target.value))} />
            </div>
          </div>

          <div className="stat-strip">
            <div className="stat-cell">
              <div className="stat-label">Baseline Monthly Revenue</div>
              <div className="stat-num">₹{Math.round(baseMonthlyRev).toLocaleString()}</div>
              <div className="stat-sub">At {data.summary.blended_roas.toFixed(2)}x blended ROAS</div>
            </div>
            <div className="stat-cell">
              <div className="stat-label">Projected Revenue (+{liftPct}%)</div>
              <div className="stat-num">₹{Math.round(projMonthlyRev).toLocaleString()}</div>
              <div className="stat-sub">+₹{Math.round(incMonthlyRev).toLocaleString()}/mo incremental</div>
            </div>
            <div className="stat-cell">
              <div className="stat-label">Incremental Gross Profit</div>
              <div className="stat-num">₹{Math.round(incMonthlyGp).toLocaleString()}</div>
              <div className="stat-sub">Per month at {marginPct}% margin</div>
            </div>
            <div className="stat-cell">
              <div className="stat-label">Annualized Incremental GP</div>
              <div className="stat-num">₹{Math.round(incMonthlyGp * 12).toLocaleString()}</div>
              <div className="stat-sub">Illustrative scenario only</div>
            </div>
          </div>

          <h2 className="section-head">
            <span>Prioritized Recommendation Ledger</span>
            <span className="mono" style={{ color: "#66625A" }}>5 PROTOCOLS</span>
          </h2>
          {data.recommendations.map((rec) => (
            <div key={rec.id} className="ledger-row">
              <div className={`ledger-id ${rec.priority === "High" ? "tag-high" : "tag-med"}`}>
                {rec.id} · {rec.priority.toUpperCase()}
              </div>
              <div>
                <div style={{ fontWeight: 600, marginBottom: 4 }}>{rec.recommendation}</div>
                <div style={{ fontSize: "0.85rem", color: "#4A4740", marginBottom: 4 }}>
                  <strong>Evidence:</strong> {rec.evidence}
                </div>
                <div style={{ fontSize: "0.82rem", color: "#66625A" }}>
                  <strong>Experiment:</strong> {rec.experiment} · <strong>Measure:</strong> {rec.measurement}
                </div>
              </div>
            </div>
          ))}
        </section>
      )}

      <footer className="footer-bar">
        <span>Spotnxt Data Scientist Intern Prototype · Synthetic & Observational Data</span>
        <span>
          Chapter {chapter + 1} / 5 ·{" "}
          <button
            type="button"
            className="dotted-trigger"
            onClick={() => setChapter((c) => (c + 1) % 5)}
          >
            Advance to Next Chapter →
          </button>
        </span>
      </footer>
    </div>
  );
}
