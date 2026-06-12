// Reusable components for The Oracle MTG demo.
// Exposed on `window` so other Babel-transpiled scripts can pick them up.

const { useState, useEffect, useMemo, useRef, useCallback } = React;

// ---------- Mana symbols ----------------------------------------------------
const MANA_COLORS = {
  W: '#F8F6D8',
  U: '#C1D7E9',
  B: '#BAB1AB',
  R: '#E49977',
  G: '#A3C095',
  C: '#9aa3b2', // colorless / generic
};
const MANA_FG = {
  W: '#1a1a16',
  U: '#0e1a26',
  B: '#181614',
  R: '#2a120a',
  G: '#0f1a10',
  C: '#0c0f14',
};

// Parses cost strings like "2BG", "XBB", "3", "WB", "1WB"
// Returns array of pip tokens: "W","U","B","R","G", or generic number string "2","3","X"
function parseCost(cost) {
  if (!cost) return [];
  const out = [];
  let buf = '';
  for (const ch of cost) {
    if (/[WUBRGX]/.test(ch)) {
      if (buf) { out.push(buf); buf = ''; }
      out.push(ch);
    } else if (/[0-9]/.test(ch)) {
      buf += ch;
    }
  }
  if (buf) out.push(buf);
  return out;
}

function ManaPip({ sym, size = 14 }) {
  const isColor = /^[WUBRG]$/.test(sym);
  const bg = isColor ? MANA_COLORS[sym] : MANA_COLORS.C;
  const fg = isColor ? MANA_FG[sym] : MANA_FG.C;
  const label = isColor ? sym : sym;
  return (
    <span
      className="mana-pip"
      style={{
        width: size, height: size, lineHeight: `${size}px`,
        background: bg, color: fg,
        fontSize: size <= 14 ? 9 : Math.round(size * 0.6),
      }}
      title={isColor ? ({W:'White',U:'Blue',B:'Black',R:'Red',G:'Green'})[sym] : `Generic ${sym}`}
    >{label}</span>
  );
}

function ManaCost({ cost, size = 14 }) {
  const pips = parseCost(cost);
  if (pips.length === 0) return <span className="mana-empty">—</span>;
  return (
    <span className="mana-cost">
      {pips.map((p, i) => <ManaPip key={i} sym={p} size={size} />)}
    </span>
  );
}

function ColorChips({ colors, size = 10 }) {
  if (!colors || colors.length === 0) return <span className="color-c" title="Colorless">◇</span>;
  return (
    <span className="color-chips">
      {colors.map((c, i) => (
        <span
          key={i}
          className="color-chip"
          style={{ background: MANA_COLORS[c], width: size, height: size }}
          title={({W:'White',U:'Blue',B:'Black',R:'Red',G:'Green'})[c]}
        />
      ))}
    </span>
  );
}

// ---------- Quality score chip ---------------------------------------------
function qualityColor(q) {
  // Continuous red→amber→green gradient using oklch
  // q is 0..1
  const clamped = Math.max(0, Math.min(1, q));
  // Hue: red(25) → amber(75) → green(140)
  const hue = clamped < 0.5
    ? 25 + (clamped / 0.5) * (75 - 25)
    : 75 + ((clamped - 0.5) / 0.5) * (140 - 75);
  const chroma = 0.12;
  const lightness = 0.62;
  return `oklch(${lightness} ${chroma} ${hue})`;
}

function QualityCell({ q, w = 56 }) {
  const txt = q.toFixed(2);
  const pct = Math.round(q * 100);
  return (
    <span className="q-cell" style={{ width: w }}>
      <span className="q-bar-wrap">
        <span className="q-bar" style={{ width: `${pct}%`, background: qualityColor(q) }} />
      </span>
      <span className="q-num" style={{ color: qualityColor(q) }}>{txt}</span>
    </span>
  );
}

// ---------- Panel ----------------------------------------------------------
function Pane({ title, hint, right, children, className = '', noPad = false, scroll = true }) {
  return (
    <section className={`pane ${className}`}>
      <header className="pane-head">
        <div className="pane-title">
          {hint && <span className="pane-hint">[{hint}]</span>}
          <span>{title}</span>
        </div>
        {right && <div className="pane-right">{right}</div>}
      </header>
      <div className={`pane-body ${noPad ? 'nopad' : ''} ${scroll ? 'scroll' : ''}`}>{children}</div>
    </section>
  );
}

// ---------- Sparkline curve ------------------------------------------------
function CurveSpark({ curve, max, w = 100, h = 28 }) {
  const m = max || Math.max(...curve, 1);
  const step = w / curve.length;
  return (
    <svg width={w} height={h} className="spark" viewBox={`0 0 ${w} ${h}`}>
      {curve.map((v, i) => {
        const bh = Math.max(1, (v / m) * (h - 2));
        return (
          <rect
            key={i}
            x={i * step + 1}
            y={h - bh}
            width={step - 2}
            height={bh}
            fill="currentColor"
          />
        );
      })}
    </svg>
  );
}

// ---------- Table primitives ----------------------------------------------
function SortHeader({ label, sortKey, sort, setSort, align = 'left', w }) {
  const active = sort.key === sortKey;
  const onClick = () => {
    if (active) setSort({ key: sortKey, dir: sort.dir === 'asc' ? 'desc' : 'asc' });
    else setSort({ key: sortKey, dir: 'desc' });
  };
  return (
    <th
      className={`sort-h ${active ? 'active' : ''}`}
      style={{ textAlign: align, width: w }}
      onClick={onClick}
    >
      <span>{label}</span>
      <span className="sort-ind">{active ? (sort.dir === 'asc' ? '▲' : '▼') : '·'}</span>
    </th>
  );
}

// ---------- Confidence indicator ------------------------------------------
function ConfidenceBadge({ conf }) {
  const cls = conf.level.toLowerCase();
  return (
    <div className={`conf-badge conf-${cls}`}>
      <span className="conf-dot" />
      <span className="conf-label">CONFIDENCE</span>
      <span className="conf-level">{conf.level}</span>
      <span className="conf-score">{conf.score.toFixed(2)}</span>
    </div>
  );
}

// ---------- Small utilities ------------------------------------------------
function fmtPct(v) { return `${Math.round(v * 100)}%`; }
function fmtNum(v, d = 0) { return v.toFixed(d); }

function HBar({ value, max = 100, color, w = 120, h = 6 }) {
  const pct = Math.max(0, Math.min(1, value / max));
  return (
    <span className="hbar" style={{ width: w, height: h }}>
      <span className="hbar-fill" style={{ width: `${pct * 100}%`, background: color || 'var(--accent)' }} />
    </span>
  );
}

// Hook: keyboard shortcuts
function useHotkeys(map) {
  useEffect(() => {
    const onKey = (e) => {
      if (e.target && /(INPUT|TEXTAREA)/.test(e.target.tagName)) return;
      const fn = map[e.key];
      if (fn) { e.preventDefault(); fn(e); }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [map]);
}

// Hook: ticking clock for status bar
function useClock(intervalMs = 1000) {
  const [now, setNow] = useState(() => new Date());
  useEffect(() => {
    const id = setInterval(() => setNow(new Date()), intervalMs);
    return () => clearInterval(id);
  }, [intervalMs]);
  return now;
}

function fmtClock(d) {
  const pad = (n) => String(n).padStart(2, '0');
  return `${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())}:${pad(d.getUTCSeconds())} UTC`;
}

// ---------- Export ---------------------------------------------------------
Object.assign(window, {
  React, useState, useEffect, useMemo, useRef, useCallback,
  MANA_COLORS, MANA_FG, parseCost,
  ManaPip, ManaCost, ColorChips,
  qualityColor, QualityCell,
  Pane, CurveSpark, SortHeader,
  ConfidenceBadge, HBar,
  fmtPct, fmtNum, fmtClock,
  useHotkeys, useClock,
});
