// View implementations for The Oracle MTG demo.
// Each function exports the same prop signature: ({ data, state, set })

const {
  useState: vUseState, useMemo: vUseMemo, useEffect: vUseEffect,
  ManaCost: VManaCost, ColorChips: VColorChips, QualityCell: VQualityCell,
  Pane: VPane, CurveSpark: VCurveSpark, SortHeader: VSortHeader,
  HBar: VHBar, ManaPip: VManaPip, qualityColor: vQColor,
} = window;

// =============================================================================
// CONSOLE — primary 3-pane Mode B view
// =============================================================================
function ConsoleView({ data, state, set }) {
  const { POOL, ARCHETYPES, DECK, CONFIDENCE } = data;
  const [poolFilter, setPoolFilter] = vUseState('');
  const [poolSort, setPoolSort] = vUseState({ key: 'q', dir: 'desc' });
  const [hoverCard, setHoverCard] = vUseState(null);
  // Top archetype expanded by default; toggle on click.
  const [expandedArch, setExpandedArch] = vUseState(() => {
    const arr = Object.values(data.ARCHETYPES).sort((a, b) => b.score - a.score);
    return new Set([arr[0].id]);
  });
  const toggleArch = (id) => setExpandedArch(prev => {
    const s = new Set(prev);
    if (s.has(id)) s.delete(id); else s.add(id);
    return s;
  });

  // Sorting + filtering of the pool table
  const filteredPool = vUseMemo(() => {
    const f = poolFilter.trim().toLowerCase();
    let rows = POOL.filter(c => {
      if (!f) return true;
      // Simple filter syntax: cmc:2 color:bg type:creature  OR free text
      const parts = f.split(/\s+/);
      return parts.every(p => {
        if (p.includes(':')) {
          const [k, v] = p.split(':');
          if (k === 'cmc')   return String(c.cmc) === v;
          if (k === 'color') return v.split('').every(ch => c.co.includes(ch.toUpperCase()));
          if (k === 'type')  return c.t.toLowerCase().includes(v);
          if (k === 'r' || k === 'rarity') return c.r.toLowerCase() === v.toLowerCase();
          if (k === 'tag')   return (c.tags || []).some(t => t.includes(v));
          return true;
        }
        return c.n.toLowerCase().includes(p) || (c.tags || []).some(t => t.includes(p));
      });
    });
    rows = rows.slice().sort((a, b) => {
      const k = poolSort.key;
      let av = a[k], bv = b[k];
      if (k === 'n') return poolSort.dir === 'asc' ? av.localeCompare(bv) : bv.localeCompare(av);
      if (k === 'co') { av = (a.co || []).join(''); bv = (b.co || []).join(''); }
      if (typeof av === 'undefined') av = '';
      if (typeof bv === 'undefined') bv = '';
      return poolSort.dir === 'asc' ? (av > bv ? 1 : av < bv ? -1 : 0) : (av < bv ? 1 : av > bv ? -1 : 0);
    });
    return rows;
  }, [POOL, poolFilter, poolSort]);

  // Top archetype
  const arches = vUseMemo(() => Object.values(ARCHETYPES).sort((a, b) => b.score - a.score), [ARCHETYPES]);
  const topArch = arches[0];

  // Resolve recommended deck cards (look up properties from pool)
  const deckCards = vUseMemo(() => {
    const lookup = new Map(POOL.map(c => [c.n, c]));
    return DECK.spells.map(name => lookup.get(name)).filter(Boolean);
  }, [POOL, DECK]);

  // Deck stats
  const deckStats = vUseMemo(() => {
    const curve = [0,0,0,0,0,0,0,0]; // 0..7+
    const colorCount = { W:0, U:0, B:0, R:0, G:0 };
    let removal = 0, creatures = 0, threats = 0;
    deckCards.forEach(c => {
      const bucket = Math.min(7, c.cmc);
      curve[bucket]++;
      (c.co || []).forEach(co => { colorCount[co] = (colorCount[co]||0)+1; });
      if ((c.tags||[]).some(t => t.includes('removal'))) removal++;
      if (c.t.includes('Creature')) creatures++;
      if (c.q >= 0.65 && c.t.includes('Creature')) threats++;
    });
    return { curve, colorCount, removal, creatures, threats };
  }, [deckCards]);

  return (
    <div className="console-grid">
      {/* LEFT — Archetype Signals + Confidence */}
      <div className="col col-left">
        <VPane title="ARCHETYPE SIGNALS" hint="A" right={<span className="muted mono small">stage 2 / 3</span>}>
          <div className="arch-list">
            {arches.map((a, i) => {
              const isOpen = expandedArch.has(a.id);
              return (
                <div
                  key={a.id}
                  className={`arch-row ${i === 0 ? 'top' : ''} ${isOpen ? 'open' : ''}`}
                  onClick={() => toggleArch(a.id)}
                  role="button"
                  tabIndex={0}
                  onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggleArch(a.id); } }}
                >
                  <div className="arch-row-head">
                    <span className="arch-caret mono">{isOpen ? '▾' : '▸'}</span>
                    <span className="arch-rank">{String(i + 1).padStart(2, '0')}</span>
                    <span className="arch-name">{a.name.toUpperCase()}</span>
                    <span className="arch-colors">
                      {a.colors.map(c => <VManaPip key={c} sym={c} size={11} />)}
                    </span>
                    <span className="arch-score mono">{a.score}</span>
                  </div>
                  <div className="arch-row-bar">
                    <VHBar value={a.score} max={100} color={vQColor(a.score / 100)} w={null} h={3} />
                  </div>
                  <div className="arch-tag">{a.tag}</div>
                  {isOpen && (
                    <div className="arch-signals">
                      {a.signals.map(s => (
                        <div key={s.label} className="sig-row">
                          <span className="sig-k">{s.label}</span>
                          <span className="sig-v mono">{typeof s.v === 'number' && s.v < 1 ? s.v.toFixed(2) : s.v}</span>
                          <span className="sig-of">{s.of}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </VPane>

        <VPane title="CONFIDENCE" hint="C" className="conf-pane">
          <div className="conf-block">
            <div className="conf-headline">
              <span className={`conf-pill conf-${CONFIDENCE.level.toLowerCase()}`}>
                {CONFIDENCE.level}
              </span>
              <span className="conf-num mono">{CONFIDENCE.score.toFixed(2)}</span>
            </div>
            <div className="conf-rationale">{CONFIDENCE.rationale}</div>
            <div className="conf-sub">
              {CONFIDENCE.sub.map(s => (
                <div key={s.k} className="conf-sub-row">
                  <span className="conf-sub-k">{s.k}</span>
                  <span className="conf-sub-v mono">{s.v}</span>
                </div>
              ))}
            </div>
          </div>
        </VPane>
      </div>

      {/* MIDDLE — Deck Construction */}
      <div className="col col-mid">
        <VPane
          title={`RECOMMENDED DECK · ${ARCHETYPES[DECK.archetype].name.toUpperCase()}`}
          hint="D"
          right={<span className="muted mono small">stage 3 / 3 · LP-solved</span>}
        >
          <div className="deck-stats">
            <div className="deck-stat">
              <div className="ds-label">MANA CURVE</div>
              <div className="ds-curve">
                {deckStats.curve.map((v, i) => (
                  <div key={i} className="cv-col">
                    <div className="cv-bar" style={{ height: `${(v / Math.max(...deckStats.curve, 1)) * 100}%` }} />
                    <div className="cv-num mono">{v}</div>
                    <div className="cv-lbl mono">{i === 7 ? '7+' : i}</div>
                  </div>
                ))}
              </div>
            </div>
            <div className="deck-stat">
              <div className="ds-label">COLOR IDENTITY</div>
              <div className="ds-colors">
                {['W','U','B','R','G'].map(c => (
                  <div key={c} className="dc-row">
                    <VManaPip sym={c} size={11} />
                    <span className="dc-bar">
                      <span className="dc-fill" style={{
                        width: `${(deckStats.colorCount[c] / Math.max(1, ...Object.values(deckStats.colorCount))) * 100}%`,
                        background: window.MANA_COLORS[c],
                      }}/>
                    </span>
                    <span className="dc-n mono">{deckStats.colorCount[c]}</span>
                  </div>
                ))}
              </div>
            </div>
            <div className="deck-stat">
              <div className="ds-label">COMPOSITION</div>
              <div className="ds-comp">
                <div className="dscomp-row"><span>creatures</span><span className="mono">{deckStats.creatures}</span></div>
                <div className="dscomp-row"><span>removal</span><span className="mono">{deckStats.removal}</span></div>
                <div className="dscomp-row"><span>threat density</span><span className="mono">{(deckStats.threats / 23).toFixed(2)}</span></div>
                <div className="dscomp-row"><span>spells / lands</span><span className="mono">{deckCards.length} / 17</span></div>
              </div>
            </div>
          </div>

          <div className="deck-list-wrap">
            <div className="deck-list-h">
              <span>40-CARD LIST</span>
              <span className="muted small">{deckCards.length} spells · 17 lands</span>
            </div>
            <table className="deck-table">
              <thead>
                <tr>
                  <th style={{width:24}}>#</th>
                  <th>CARD</th>
                  <th style={{width:64}}>COST</th>
                  <th style={{width:80}}>TYPE</th>
                  <th style={{width:32}}>R</th>
                  <th style={{width:78}}>QUALITY</th>
                </tr>
              </thead>
              <tbody>
                {deckCards.map((c, i) => (
                  <tr key={c.n}
                      className={hoverCard === c.n ? 'hi' : ''}
                      onMouseEnter={() => setHoverCard(c.n)}
                      onMouseLeave={() => setHoverCard(null)}>
                    <td className="mono dim">{String(i + 1).padStart(2, '0')}</td>
                    <td>
                      <span className="card-name">{c.n}</span>
                    </td>
                    <td><VManaCost cost={c.c} /></td>
                    <td className="dim small">{c.t.replace('Legendary ', 'L. ').replace('Artifact Creature', 'Art.Cre.')}</td>
                    <td className="mono dim center">{c.r}</td>
                    <td><VQualityCell q={c.q} /></td>
                  </tr>
                ))}
                <tr className="land-row">
                  <td colSpan={2} className="dim small">— BASIC LAND BASE —</td>
                  <td colSpan={4} className="mono dim small right">
                    {DECK.lands.map(l => `${l.n}× ${l.name}`).join('  ·  ')}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <div className="swap-block">
            <div className="swap-h">SWAP CANDIDATES</div>
            <table className="swap-table">
              <thead>
                <tr><th>OUT</th><th>IN</th><th style={{width:60}}>Δ</th><th>RATIONALE</th></tr>
              </thead>
              <tbody>
                {DECK.swap_candidates.map(s => (
                  <tr key={s.out}>
                    <td className="card-name out">{s.out}</td>
                    <td className="card-name in">{s.in}</td>
                    <td className={`mono ${s.delta.startsWith('+') ? 'pos' : s.delta.startsWith('-') ? 'neg' : ''}`}>{s.delta}</td>
                    <td className="dim small">{s.why}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </VPane>
      </div>

      {/* RIGHT — Pool Viewer */}
      <div className="col col-right">
        <VPane
          title="POOL VIEWER"
          hint="P"
          right={
            <input
              className="filter-in mono"
              placeholder="filter:  cmc:2 color:bg type:creature"
              value={poolFilter}
              onChange={(e) => setPoolFilter(e.target.value)}
            />
          }
        >
          <div className="pool-meta">
            <span><span className="muted">SHOWING</span> <span className="mono">{filteredPool.length}</span> <span className="muted">/ {POOL.length} cards</span></span>
            <span className="muted small">stage 1 · base_quality scored</span>
          </div>
          <table className="pool-table">
            <thead>
              <tr>
                <VSortHeader label="NAME" sortKey="n" sort={poolSort} setSort={setPoolSort} />
                <VSortHeader label="COST" sortKey="cmc" sort={poolSort} setSort={setPoolSort} align="left" w={64} />
                <VSortHeader label="TYPE" sortKey="t" sort={poolSort} setSort={setPoolSort} w={84} />
                <VSortHeader label="COL" sortKey="co" sort={poolSort} setSort={setPoolSort} w={42} />
                <VSortHeader label="R" sortKey="r" sort={poolSort} setSort={setPoolSort} align="center" w={26} />
                <VSortHeader label="QUALITY" sortKey="q" sort={poolSort} setSort={setPoolSort} align="left" w={78} />
              </tr>
            </thead>
            <tbody>
              {filteredPool.map(c => (
                <tr key={c.n}
                    className={hoverCard === c.n ? 'hi' : ''}
                    onMouseEnter={() => setHoverCard(c.n)}
                    onMouseLeave={() => setHoverCard(null)}>
                  <td><span className="card-name">{c.n}</span></td>
                  <td><VManaCost cost={c.c} size={12} /></td>
                  <td className="dim small">{c.t.replace('Legendary ','L. ').replace('Artifact Creature','Art.Cre.')}</td>
                  <td><VColorChips colors={c.co} /></td>
                  <td className={`mono center r-${c.r}`}>{c.r}</td>
                  <td><VQualityCell q={c.q} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </VPane>
      </div>
    </div>
  );
}

// =============================================================================
// SYNERGY — network graph
// =============================================================================
function SynergyView({ data }) {
  const { SYNERGY, POOL } = data;
  const [picked, setPicked] = vUseState(null);

  // Compute layout: deterministic placement using polar coords from node degree.
  const { nodes, edges } = vUseMemo(() => {
    const deg = new Map();
    SYNERGY.forEach(([a, b, w]) => {
      deg.set(a, (deg.get(a) || 0) + w);
      deg.set(b, (deg.get(b) || 0) + w);
    });
    const names = Array.from(deg.keys()).sort((x, y) => deg.get(y) - deg.get(x));
    const N = names.length;
    const cx = 360, cy = 260;
    const nodesArr = names.map((n, i) => {
      // First 3 inner ring, rest outer ring
      const inner = i < 3;
      const ringR = inner ? 70 : 200;
      const angle = inner ? (i / 3) * Math.PI * 2 - Math.PI / 2 : ((i - 3) / Math.max(1, N - 3)) * Math.PI * 2 - Math.PI / 2;
      const card = POOL.find(c => c.n === n);
      return {
        n, x: cx + Math.cos(angle) * ringR, y: cy + Math.sin(angle) * ringR,
        d: deg.get(n) || 0,
        co: card ? card.co : [],
        q: card ? card.q : 0.4,
      };
    });
    const pos = new Map(nodesArr.map(n => [n.n, n]));
    const edgesArr = SYNERGY.map(([a, b, w]) => ({
      a, b, w, pa: pos.get(a), pb: pos.get(b),
    }));
    return { nodes: nodesArr, edges: edgesArr };
  }, [SYNERGY, POOL]);

  const pickedEdges = picked ? edges.filter(e => e.a === picked || e.b === picked) : [];
  const pickedPartners = picked
    ? pickedEdges.map(e => ({
        partner: e.a === picked ? e.b : e.a,
        weight: e.w,
      })).sort((x, y) => y.weight - x.weight)
    : [];

  return (
    <div className="synergy-grid">
      <VPane title="SYNERGY GRAPH" hint="S" right={<span className="muted mono small">{edges.length} edges · {nodes.length} nodes</span>}>
        <svg viewBox="0 0 720 520" className="synergy-svg" preserveAspectRatio="xMidYMid meet">
          {/* Background grid */}
          <defs>
            <pattern id="syngrid" width="40" height="40" patternUnits="userSpaceOnUse">
              <path d="M 40 0 L 0 0 0 40" fill="none" stroke="#1a2230" strokeWidth="1"/>
            </pattern>
          </defs>
          <rect width="720" height="520" fill="url(#syngrid)" />
          {/* Edges */}
          {edges.map((e, i) => {
            const active = picked && (e.a === picked || e.b === picked);
            const opacity = picked ? (active ? 0.95 : 0.08) : 0.25 + e.w * 0.45;
            const stroke = active ? 'var(--accent)' : '#6b7689';
            return (
              <line
                key={i}
                x1={e.pa.x} y1={e.pa.y} x2={e.pb.x} y2={e.pb.y}
                stroke={stroke} strokeWidth={active ? 1 + e.w * 2.5 : 0.5 + e.w * 1.5}
                opacity={opacity}
              />
            );
          })}
          {/* Nodes */}
          {nodes.map(n => {
            const r = 6 + Math.min(14, n.d * 1.6);
            const isPicked = n.n === picked;
            const dim = picked && !isPicked && !pickedEdges.find(e => e.a === n.n || e.b === n.n);
            // Color: blend of card colors
            const colorFill = n.co.length === 0 ? '#9aa3b2' :
              n.co.length === 1 ? window.MANA_COLORS[n.co[0]] :
              `url(#g-${n.co.join('')})`;
            return (
              <g key={n.n} onClick={() => setPicked(p => p === n.n ? null : n.n)} style={{ cursor: 'pointer', opacity: dim ? 0.18 : 1 }}>
                {n.co.length === 2 && (
                  <defs>
                    <linearGradient id={`g-${n.co.join('')}`} x1="0" y1="0" x2="1" y2="0">
                      <stop offset="50%" stopColor={window.MANA_COLORS[n.co[0]]} />
                      <stop offset="50%" stopColor={window.MANA_COLORS[n.co[1]]} />
                    </linearGradient>
                  </defs>
                )}
                <circle cx={n.x} cy={n.y} r={r + 3} fill="#0a0e14" stroke={isPicked ? 'var(--accent)' : '#2a3441'} strokeWidth={isPicked ? 2 : 1} />
                <circle cx={n.x} cy={n.y} r={r} fill={colorFill} opacity={0.85} />
                <text x={n.x} y={n.y + r + 12} textAnchor="middle" className="syn-label" fill={isPicked ? 'var(--text-bright)' : 'var(--text-dim)'}>
                  {n.n.length > 22 ? n.n.slice(0, 21) + '…' : n.n}
                </text>
              </g>
            );
          })}
        </svg>
      </VPane>

      <VPane title="NODE DETAIL" hint="N">
        {!picked && <div className="muted small pad">click a node to inspect its synergy partners.</div>}
        {picked && (
          <div className="syn-detail">
            <div className="syn-detail-name">{picked}</div>
            <div className="syn-detail-meta muted small">{pickedPartners.length} partners · sorted by weight</div>
            <table className="syn-table">
              <thead><tr><th>PARTNER</th><th style={{width:80}}>WEIGHT</th></tr></thead>
              <tbody>
                {pickedPartners.map(p => (
                  <tr key={p.partner} onClick={() => setPicked(p.partner)}>
                    <td className="card-name">{p.partner}</td>
                    <td><VQualityCell q={p.weight} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </VPane>
    </div>
  );
}

// =============================================================================
// BRIDGE — multi-archetype cards
// =============================================================================
function BridgeView({ data }) {
  const { BRIDGES, ARCHETYPES, POOL } = data;
  return (
    <div className="single-pane-wrap">
      <VPane title="BRIDGE CARDS" hint="B" right={<span className="muted mono small">cards that span ≥2 archetypes</span>}>
        <table className="bridge-table">
          <thead>
            <tr>
              <th>CARD</th>
              <th style={{width:64}}>COST</th>
              <th style={{width:240}}>ARCHETYPES</th>
              <th style={{width:96}}>FLEX SCORE</th>
              <th>RATIONALE</th>
            </tr>
          </thead>
          <tbody>
            {BRIDGES.map(b => {
              const card = POOL.find(c => c.n === b.name);
              return (
                <tr key={b.name}>
                  <td><span className="card-name">{b.name}</span></td>
                  <td>{card ? <VManaCost cost={card.c} /> : '—'}</td>
                  <td>
                    <div className="arch-tags">
                      {b.in.map(id => (
                        <span key={id} className="arch-tag-chip">
                          <span className="arch-tag-colors">
                            {ARCHETYPES[id].colors.map(c => <VManaPip key={c} sym={c} size={9} />)}
                          </span>
                          <span className="arch-tag-name">{ARCHETYPES[id].name}</span>
                        </span>
                      ))}
                    </div>
                  </td>
                  <td><VQualityCell q={b.flex} /></td>
                  <td className="dim small">{b.why}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </VPane>
    </div>
  );
}

// =============================================================================
// PPR — pre-pre-release scanner
// =============================================================================
function PPRView({ data }) {
  const { PPR } = data;
  return (
    <div className="single-pane-wrap">
      <VPane
        title="PPR SCANNER · SOS"
        hint="R"
        right={<span className="muted mono small">predictive · no community data ingested</span>}
      >
        <div className="ppr-intro small muted pad-x">
          PPR scores are computed from card text, mana cost, and archetype fit — before any community win-rate data exists.
          Rationale is the model's textual justification; treat scores as priors, not posteriors.
        </div>
        <table className="ppr-table">
          <thead>
            <tr>
              <th style={{width:40}}>#</th>
              <th>CARD</th>
              <th style={{width:32}}>R</th>
              <th style={{width:110}}>PPR SCORE</th>
              <th>RATIONALE</th>
            </tr>
          </thead>
          <tbody>
            {PPR.map(p => (
              <tr key={p.name}>
                <td className="mono dim">{String(p.rank).padStart(2, '0')}</td>
                <td><span className="card-name">{p.name}</span></td>
                <td className={`mono center r-${p.rarity}`}>{p.rarity}</td>
                <td><VQualityCell q={p.score} w={92} /></td>
                <td className="dim small">{p.why}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </VPane>
    </div>
  );
}

// =============================================================================
// DATABASE — set browser with power-user filter
// =============================================================================
function DatabaseView({ data }) {
  const { POOL } = data;
  const [filter, setFilter] = vUseState('');
  const [sort, setSort] = vUseState({ key: 'q', dir: 'desc' });

  const rows = vUseMemo(() => {
    const f = filter.trim().toLowerCase();
    let r = POOL.filter(c => {
      if (!f) return true;
      const parts = f.split(/\s+/);
      return parts.every(p => {
        if (p.includes(':')) {
          const [k, v] = p.split(':');
          if (k === 'cmc') return String(c.cmc) === v;
          if (k === 'color') return v.split('').every(ch => c.co.includes(ch.toUpperCase()));
          if (k === 'type') return c.t.toLowerCase().includes(v);
          if (k === 'r' || k === 'rarity') return c.r.toLowerCase() === v.toLowerCase();
          if (k === 'tag') return (c.tags || []).some(t => t.includes(v));
          if (k === 'q') {
            const m = v.match(/^([<>]=?)(.*)/);
            if (m) {
              const n = parseFloat(m[2]);
              if (m[1] === '>')  return c.q > n;
              if (m[1] === '>=') return c.q >= n;
              if (m[1] === '<')  return c.q < n;
              if (m[1] === '<=') return c.q <= n;
            }
          }
          return true;
        }
        return c.n.toLowerCase().includes(p);
      });
    });
    r = r.slice().sort((a, b) => {
      const k = sort.key;
      let av = a[k], bv = b[k];
      if (k === 'n') return sort.dir === 'asc' ? av.localeCompare(bv) : bv.localeCompare(av);
      if (k === 'co') { av = (a.co || []).join(''); bv = (b.co || []).join(''); }
      return sort.dir === 'asc' ? (av > bv ? 1 : -1) : (av < bv ? 1 : -1);
    });
    return r;
  }, [POOL, filter, sort]);

  return (
    <div className="single-pane-wrap">
      <VPane
        title="CARD DATABASE · STRIXHAVEN"
        hint="D"
        right={
          <input
            className="filter-in mono wide"
            placeholder="cmc:2 color:wb type:creature q:>0.6 tag:lifelink"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
          />
        }
      >
        <div className="db-meta pad-x">
          <span><span className="muted">RESULTS</span> <span className="mono">{rows.length}</span></span>
          <span className="muted small">filter syntax: cmc, color (wubrg), type, r/rarity, q with &gt;/&lt;, tag, free-text matches name</span>
        </div>
        <table className="pool-table db-table">
          <thead>
            <tr>
              <VSortHeader label="NAME" sortKey="n" sort={sort} setSort={setSort} />
              <VSortHeader label="COST" sortKey="cmc" sort={sort} setSort={setSort} w={64} />
              <VSortHeader label="TYPE" sortKey="t" sort={sort} setSort={setSort} w={120} />
              <VSortHeader label="SUBTYPE" sortKey="st" sort={sort} setSort={setSort} w={130} />
              <VSortHeader label="COL" sortKey="co" sort={sort} setSort={setSort} w={50} />
              <VSortHeader label="P/T" sortKey="pt" sort={sort} setSort={setSort} w={50} />
              <VSortHeader label="R" sortKey="r" sort={sort} setSort={setSort} align="center" w={26} />
              <VSortHeader label="QUALITY" sortKey="q" sort={sort} setSort={setSort} w={90} />
              <th>TAGS</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(c => (
              <tr key={c.n}>
                <td><span className="card-name">{c.n}</span></td>
                <td><VManaCost cost={c.c} size={12} /></td>
                <td className="dim small">{c.t}</td>
                <td className="dim small">{c.st || '—'}</td>
                <td><VColorChips colors={c.co} /></td>
                <td className="mono dim small center">{c.pt || '—'}</td>
                <td className={`mono center r-${c.r}`}>{c.r}</td>
                <td><VQualityCell q={c.q} /></td>
                <td className="dim small">{(c.tags || []).slice(0, 3).join(', ')}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </VPane>
    </div>
  );
}

// =============================================================================
// CROSS-ENGINE
// =============================================================================
function CrossEngineView({ data }) {
  const { CROSS, ENGINES } = data;

  // Compute divergence per row (max - min)
  const rows = vUseMemo(() => CROSS.map(r => {
    const arr = r.s;
    const max = Math.max(...arr);
    const min = Math.min(...arr);
    return { ...r, name: r.name || r.n, max, min, div: max - min };
  }).sort((a, b) => b.div - a.div), [CROSS]);

  return (
    <div className="single-pane-wrap">
      <VPane title="CROSS-ENGINE COMPARISON" hint="X" right={<span className="muted mono small">{ENGINES.length} engines · sorted by divergence</span>}>
        <div className="pad-x muted small">
          Rows sorted by max-min divergence. Highlighted cells diverge ≥0.10 from the row mean — points of model disagreement worth examining.
        </div>
        <table className="cross-table">
          <thead>
            <tr>
              <th>CARD</th>
              <th style={{width:32}}>R</th>
              {ENGINES.map(e => <th key={e} className="engine-h">{e}</th>)}
              <th style={{width:80}}>Δ MAX-MIN</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(r => {
              const mean = r.s.reduce((s, v) => s + v, 0) / r.s.length;
              return (
                <tr key={r.name}>
                  <td><span className="card-name">{r.name}</span></td>
                  <td className={`mono center r-${r.r}`}>{r.r}</td>
                  {r.s.map((v, i) => {
                    const dev = Math.abs(v - mean);
                    const div = dev >= 0.10;
                    return (
                      <td key={i} className={`mono num-cell ${div ? 'div' : ''}`}
                          style={{ color: window.qualityColor(v) }}>
                        {v.toFixed(2)}
                      </td>
                    );
                  })}
                  <td className={`mono ${r.div >= 0.10 ? 'warn' : 'dim'}`}>{r.div.toFixed(2)}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </VPane>
    </div>
  );
}

// =============================================================================
// BUILDER — manual deck builder
// =============================================================================
function BuilderView({ data }) {
  const { POOL, DECK } = data;
  // Start with the recommended deck in the build
  const lookup = vUseMemo(() => new Map(POOL.map(c => [c.n, c])), [POOL]);
  const [build, setBuild] = vUseState(() => new Set(DECK.spells));

  const inDeck = (name) => build.has(name);
  const toggle = (name) => {
    setBuild(prev => {
      const s = new Set(prev);
      if (s.has(name)) s.delete(name); else s.add(name);
      return s;
    });
  };

  const buildCards = Array.from(build).map(n => lookup.get(n)).filter(Boolean);
  const curve = [0,0,0,0,0,0,0,0];
  buildCards.forEach(c => { curve[Math.min(7, c.cmc)]++; });
  const total = buildCards.length;
  const colors = { W:0, U:0, B:0, R:0, G:0 };
  buildCards.forEach(c => (c.co || []).forEach(co => colors[co] = (colors[co]||0)+1));

  const totalQ = buildCards.reduce((s, c) => s + c.q, 0);
  const avgQ = total ? totalQ / total : 0;

  return (
    <div className="builder-grid">
      <VPane title="POOL · CLICK TO ADD / REMOVE" hint="L"
             right={<span className="muted mono small">{POOL.filter(c => c.t !== 'Land').length} non-land</span>}>
        <table className="pool-table builder-pool">
          <thead>
            <tr>
              <th style={{width:24}}></th>
              <th>NAME</th>
              <th style={{width:54}}>COST</th>
              <th style={{width:42}}>COL</th>
              <th style={{width:26}}>R</th>
              <th style={{width:78}}>QUALITY</th>
            </tr>
          </thead>
          <tbody>
            {POOL.filter(c => c.t !== 'Land').map(c => (
              <tr key={c.n} className={`builder-row ${inDeck(c.n) ? 'in-deck' : ''}`} onClick={() => toggle(c.n)}>
                <td className="mono center">{inDeck(c.n) ? '●' : '○'}</td>
                <td><span className="card-name">{c.n}</span></td>
                <td><VManaCost cost={c.c} size={11} /></td>
                <td><VColorChips colors={c.co} /></td>
                <td className={`mono center r-${c.r}`}>{c.r}</td>
                <td><VQualityCell q={c.q} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </VPane>

      <VPane title="BUILD"
             hint="K"
             right={<span className="muted mono small">{total} spells · target 23</span>}>
        <div className="builder-stats">
          <div className="bs-row">
            <span className="bs-k">CURVE</span>
            <div className="ds-curve mini">
              {curve.map((v, i) => (
                <div key={i} className="cv-col">
                  <div className="cv-bar" style={{ height: `${(v / Math.max(...curve, 1)) * 100}%` }} />
                  <div className="cv-num mono">{v}</div>
                  <div className="cv-lbl mono">{i === 7 ? '7+' : i}</div>
                </div>
              ))}
            </div>
          </div>
          <div className="bs-row">
            <span className="bs-k">COLORS</span>
            <div className="bs-colors">
              {['W','U','B','R','G'].map(c => (
                <span key={c} className="bs-color">
                  <VManaPip sym={c} size={10}/>
                  <span className="mono">{colors[c]}</span>
                </span>
              ))}
            </div>
          </div>
          <div className="bs-row">
            <span className="bs-k">AVG Q</span>
            <span className="mono" style={{ color: window.qualityColor(avgQ) }}>{avgQ.toFixed(2)}</span>
          </div>
        </div>

        <table className="deck-table builder-list">
          <thead>
            <tr>
              <th style={{width:20}}>×</th>
              <th>CARD</th>
              <th style={{width:54}}>COST</th>
              <th style={{width:78}}>QUALITY</th>
            </tr>
          </thead>
          <tbody>
            {buildCards.sort((a, b) => a.cmc - b.cmc).map(c => (
              <tr key={c.n} onClick={() => toggle(c.n)} className="rm-row">
                <td className="mono center dim">×</td>
                <td><span className="card-name">{c.n}</span></td>
                <td><VManaCost cost={c.c} size={11} /></td>
                <td><VQualityCell q={c.q} /></td>
              </tr>
            ))}
            {total === 0 && (
              <tr><td colSpan={4} className="dim small center pad">click cards in the pool to add them.</td></tr>
            )}
          </tbody>
        </table>
      </VPane>
    </div>
  );
}

// =============================================================================
// MODE A — Build-for-me (simple summary)
// =============================================================================
function ModeAView({ data }) {
  const { POOL, DECK, ARCHETYPES, CONFIDENCE } = data;
  const lookup = new Map(POOL.map(c => [c.n, c]));
  const deckCards = DECK.spells.map(n => lookup.get(n)).filter(Boolean);
  const arch = ARCHETYPES[DECK.archetype];

  return (
    <div className="modea-wrap">
      <div className="modea-card">
        <div className="modea-eyebrow">
          <span className="mono dim">ORACLE / SEALED-SUMMARY</span>
          <span className={`conf-pill conf-${CONFIDENCE.level.toLowerCase()}`}>{CONFIDENCE.level} CONFIDENCE</span>
        </div>
        <div className="modea-headline">
          <span className="modea-arch-pips">
            {arch.colors.map(c => <VManaPip key={c} sym={c} size={22} />)}
          </span>
          <h1>BUILD {arch.name.toUpperCase()}</h1>
        </div>
        <div className="modea-tag">{arch.tag}</div>
        <p className="modea-rationale">{CONFIDENCE.rationale}</p>

        <div className="modea-stats">
          <div><div className="ms-num mono">{deckCards.length}</div><div className="ms-lbl">spells</div></div>
          <div><div className="ms-num mono">17</div><div className="ms-lbl">lands</div></div>
          <div><div className="ms-num mono">{deckCards.filter(c => (c.tags||[]).some(t => t.includes('removal'))).length}</div><div className="ms-lbl">removal</div></div>
          <div><div className="ms-num mono">{deckCards.filter(c => c.t.includes('Creature')).length}</div><div className="ms-lbl">creatures</div></div>
        </div>

        <div className="modea-list">
          {deckCards.sort((a,b) => a.cmc - b.cmc).map(c => (
            <div key={c.n} className="modea-row">
              <VManaCost cost={c.c} size={12} />
              <span className="card-name">{c.n}</span>
              <span className="dim small">{c.t.replace('Legendary ','L. ').replace('Artifact Creature','Art.Cre.')}</span>
              <VQualityCell q={c.q} w={64}/>
            </div>
          ))}
        </div>

        <div className="modea-foot mono small dim">
          switch to <strong>MODE B</strong> in the header to inspect signals, swap candidates, and full pool data.
        </div>
      </div>
    </div>
  );
}

// ---- Export ----------------------------------------------------------------
Object.assign(window, {
  ConsoleView, SynergyView, BridgeView, PPRView,
  DatabaseView, CrossEngineView, BuilderView, ModeAView,
});
