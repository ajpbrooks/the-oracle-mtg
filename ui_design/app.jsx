// Main app — header, tabs, view dispatch, status bar.

const { useState: aUseState, useEffect: aUseEffect, useMemo: aUseMemo,
        useHotkeys: aUseHotkeys, useClock: aUseClock, fmtClock: aFmtClock } = window;

const TABS = [
  { id: 'console',  label: 'CONSOLE',       hint: '1', view: 'ConsoleView',     desc: 'pool · signals · deck' },
  { id: 'synergy',  label: 'SYNERGY',       hint: '2', view: 'SynergyView',     desc: 'card synergy graph'    },
  { id: 'bridge',   label: 'BRIDGE',        hint: '3', view: 'BridgeView',      desc: 'multi-arch flex cards' },
  { id: 'ppr',      label: 'PPR SCANNER',   hint: '4', view: 'PPRView',         desc: 'pre-data set rank'     },
  { id: 'database', label: 'DATABASE',      hint: '5', view: 'DatabaseView',    desc: 'full set browser'      },
  { id: 'cross',    label: 'CROSS-ENGINE',  hint: '6', view: 'CrossEngineView', desc: 'model comparison'      },
  { id: 'builder',  label: 'DECK BUILDER',  hint: '7', view: 'BuilderView',     desc: 'manual override'       },
];

function Header({ tab, mode, setMode, conf }) {
  return (
    <header className="app-header">
      <div className="brand-block">
        <div className="brand-mark">◇</div>
        <div className="brand-text">
          <div className="brand-name">THE ORACLE</div>
          <div className="brand-sub mono">sealed deck optimization · v3.2.1</div>
        </div>
      </div>

      <div className="set-block">
        <div className="set-eyebrow mono">SET</div>
        <div className="set-name">STRIXHAVEN: SCHOOL OF MAGES</div>
        <div className="set-code mono">[SOS] · sealed · 90 cards</div>
      </div>

      <div className="mode-toggle" role="tablist" aria-label="Mode">
        <button
          className={`mode-btn ${mode === 'B' ? 'active' : ''}`}
          onClick={() => setMode('B')}
        >
          <span className="mode-glyph">B</span>
          <span className="mode-name">SIGNALS</span>
          <span className="mode-sub">show me the data</span>
        </button>
        <button
          className={`mode-btn ${mode === 'A' ? 'active' : ''}`}
          onClick={() => setMode('A')}
        >
          <span className="mode-glyph">A</span>
          <span className="mode-name">BUILD</span>
          <span className="mode-sub">build for me</span>
        </button>
      </div>

      <div className={`conf-block-h conf-${conf.level.toLowerCase()}`}>
        <div className="cb-label mono">CONFIDENCE</div>
        <div className="cb-row">
          <span className="cb-dot" />
          <span className="cb-level">{conf.level}</span>
          <span className="cb-score mono">{conf.score.toFixed(2)}</span>
        </div>
        <div className="cb-rationale">{conf.rationale}</div>
      </div>
    </header>
  );
}

function TabBar({ tab, setTab }) {
  return (
    <nav className="tab-bar">
      <ul>
        {TABS.map(t => (
          <li
            key={t.id}
            className={`tab ${tab === t.id ? 'active' : ''}`}
            onClick={() => setTab(t.id)}
          >
            <span className="tab-hint mono">[{t.hint}]</span>
            <span className="tab-label">{t.label}</span>
            <span className="tab-desc">{t.desc}</span>
          </li>
        ))}
      </ul>
      <div className="tab-bar-right mono small">
        <span className="dim">stage</span>
        <span className="stage-chip">1 score</span>
        <span className="stage-chip">2 select</span>
        <span className="stage-chip">3 solve</span>
        <span className="stage-status pos">● solved</span>
      </div>
    </nav>
  );
}

function StatusBar({ data, tab, mode }) {
  const now = aUseClock(1000);
  const conn = '127.0.0.1:7717';
  return (
    <footer className="status-bar mono">
      <span className="sb-cell"><span className="sb-k">SET</span> <span className="sb-v">SOS</span></span>
      <span className="sb-cell"><span className="sb-k">POOL</span> <span className="sb-v">{data.POOL.length}</span></span>
      <span className="sb-cell"><span className="sb-k">MODE</span> <span className="sb-v">{mode === 'B' ? 'B · SIGNALS' : 'A · BUILD'}</span></span>
      <span className="sb-cell"><span className="sb-k">VIEW</span> <span className="sb-v">{tab.toUpperCase()}</span></span>
      <span className="sb-cell"><span className="sb-k">MODEL</span> <span className="sb-v">oracle-v3.2.1</span></span>
      <span className="sb-cell"><span className="sb-k">CONN</span> <span className="sb-v">{conn}</span> <span className="sb-dot ok" /></span>
      <span className="sb-spacer" />
      <span className="sb-cell"><span className="sb-k">LAST</span> <span className="sb-v">{aFmtClock(now)}</span></span>
    </footer>
  );
}

function App() {
  const data = window.MTG_DATA;
  const [tab, setTab] = aUseState('console');
  const [mode, setMode] = aUseState('B');

  // Hotkeys: 1..7 for tabs, A/B for modes
  aUseHotkeys({
    '1': () => setTab('console'),
    '2': () => setTab('synergy'),
    '3': () => setTab('bridge'),
    '4': () => setTab('ppr'),
    '5': () => setTab('database'),
    '6': () => setTab('cross'),
    '7': () => setTab('builder'),
    'a': () => setMode('A'),
    'A': () => setMode('A'),
    'b': () => setMode('B'),
    'B': () => setMode('B'),
  });

  const ActiveView = window[TABS.find(t => t.id === tab).view];

  return (
    <div className="app-root" data-mode={mode}>
      <Header tab={tab} mode={mode} setMode={setMode} conf={data.CONFIDENCE} />
      {mode === 'B' && <TabBar tab={tab} setTab={setTab} />}
      <main className="app-main" data-screen-label={`${mode}-${tab}`}>
        {mode === 'B'
          ? <ActiveView data={data} />
          : <window.ModeAView data={data} />}
      </main>
      <StatusBar data={data} tab={tab} mode={mode} />
    </div>
  );
}

ReactDOM.createRoot(document.getElementById('root')).render(<App />);
