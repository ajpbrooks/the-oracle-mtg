// Fake-but-plausible Strixhaven sealed pool data.
// Internally consistent: the deck is buildable from the pool;
// archetype signals match what's in the pool.

window.MTG_DATA = (function() {
  // ---- Color helpers --------------------------------------------------------
  const W = 'W', U = 'U', B = 'B', R = 'R', G = 'G';

  // ---- Pool (~90 cards) -----------------------------------------------------
  // Field key: n=name, c=mana cost (e.g. "1BG"), cmc, t=type, st=subtype,
  // co=colors, r=rarity (C/U/R/M), q=base_quality 0..1, pt="1/2" if creature,
  // tags=[..synergy tags..], arch=[archetype ids it slots into]
  const POOL = [
    // ==================== WITHERBLOOM (BG) — heavy support ==================
    { n: 'Witherbloom Apprentice',  c: 'BG',   cmc: 2, t: 'Creature', st: 'Human Druid', co:[B,G], r:'U', q:0.82, pt:'2/2', tags:['magecraft','drain','payoff'], arch:['witherbloom'] },
    { n: 'Witherbloom Pledgemage',  c: '2BG',  cmc: 4, t: 'Creature', st: 'Human Warlock', co:[B,G], r:'C', q:0.58, pt:'4/4', tags:['payoff','lifegain'], arch:['witherbloom'] },
    { n: 'Eyetwitch',               c: 'B',    cmc: 1, t: 'Creature', st: 'Horror', co:[B], r:'U', q:0.61, pt:'1/1', tags:['sac-fodder','learn'], arch:['witherbloom','silverquill'] },
    { n: 'Pest Summoning',          c: '2BG',  cmc: 4, t: 'Sorcery',  co:[B,G], r:'U', q:0.68, tags:['pests','tokens','sac-fodder'], arch:['witherbloom'] },
    { n: 'Mortality Spear',         c: '3BG',  cmc: 5, t: 'Instant',  co:[B,G], r:'C', q:0.74, tags:['removal','catch-all'], arch:['witherbloom'] },
    { n: 'Bayou Groff',             c: '2BG',  cmc: 4, t: 'Creature', st: 'Beast', co:[B,G], r:'U', q:0.66, pt:'4/4', tags:['threat','sac-fodder'], arch:['witherbloom'] },
    { n: 'Daemogoth Woe-Eater',     c: '2B',   cmc: 3, t: 'Creature', st: 'Demon', co:[B], r:'R', q:0.79, pt:'5/5', tags:['sac-payoff','lifegain'], arch:['witherbloom','silverquill'] },
    { n: 'Plumb the Forbidden',     c: 'XBB',  cmc: 2, t: 'Instant',  co:[B], r:'U', q:0.71, tags:['sac-payoff','draw'], arch:['witherbloom'] },
    { n: 'Hunt for Specimens',      c: '2B',   cmc: 3, t: 'Sorcery',  co:[B], r:'C', q:0.46, tags:['pests','tokens','learn','sac-fodder'], arch:['witherbloom'] },
    { n: 'Necrotic Fumes',          c: '1BB',  cmc: 3, t: 'Sorcery',  co:[B], r:'C', q:0.55, tags:['removal','sac-payoff'], arch:['witherbloom','silverquill'] },
    { n: 'Karok Wrangler',          c: '2G',   cmc: 3, t: 'Creature', st: 'Elf Druid', co:[G], r:'C', q:0.49, pt:'3/2', tags:['learn'], arch:['witherbloom','quandrix'] },
    { n: 'Pestilent Cauldron',      c: '1B',   cmc: 2, t: 'Artifact', co:[B], r:'M', q:0.88, tags:['sac-payoff','lifegain','recursion'], arch:['witherbloom','silverquill'] },
    { n: 'Crawling Infestation',    c: '3B',   cmc: 4, t: 'Enchantment', co:[B], r:'U', q:0.52, tags:['pests','tokens','mill'], arch:['witherbloom'] },
    { n: 'Devouring Tendrils',      c: '2G',   cmc: 3, t: 'Instant',  co:[G], r:'C', q:0.43, tags:['fight','removal'], arch:['witherbloom','quandrix'] },
    { n: 'Springmane Cervin',       c: '2G',   cmc: 3, t: 'Creature', st: 'Elk', co:[G], r:'C', q:0.38, pt:'3/3', tags:['vanilla'], arch:['witherbloom','quandrix'] },
    { n: 'Field Trip',              c: '1G',   cmc: 2, t: 'Sorcery',  co:[G], r:'C', q:0.47, tags:['ramp','learn'], arch:['witherbloom','quandrix','lorehold'] },
    { n: 'Beledros Witherbloom',    c: '4BG',  cmc: 6, t: 'Creature', st: 'Demon', co:[B,G], r:'M', q:0.94, pt:'6/6', tags:['bomb','lifegain','ramp'], arch:['witherbloom'] },

    // ==================== SILVERQUILL (WB) — secondary support ==============
    { n: 'Silverquill Apprentice',  c: 'WB',   cmc: 2, t: 'Creature', st: 'Human Cleric', co:[W,B], r:'U', q:0.69, pt:'2/1', tags:['magecraft','counters','aggro'], arch:['silverquill'] },
    { n: 'Silverquill Pledgemage',  c: '1WB',  cmc: 3, t: 'Creature', st: 'Human Warlock', co:[W,B], r:'C', q:0.55, pt:'2/3', tags:['flying','lifelink-cond'], arch:['silverquill'] },
    { n: 'Inkling Summoning',       c: '3WB',  cmc: 5, t: 'Sorcery',  co:[W,B], r:'U', q:0.61, tags:['inklings','tokens','learn','flying'], arch:['silverquill'] },
    { n: 'Tenured Inkcaster',       c: '2WB',  cmc: 4, t: 'Creature', st: 'Human Wizard', co:[W,B], r:'U', q:0.64, pt:'3/3', tags:['counters','payoff'], arch:['silverquill','quandrix'] },
    { n: 'Vanishing Verse',         c: 'WB',   cmc: 2, t: 'Instant',  co:[W,B], r:'R', q:0.86, tags:['removal','catch-all'], arch:['silverquill'] },
    { n: 'Spiteful Squad',          c: '2WB',  cmc: 4, t: 'Enchantment', co:[W,B], r:'C', q:0.42, tags:['anthem-cond'], arch:['silverquill'] },
    { n: 'Closing Statement',       c: '4WB',  cmc: 6, t: 'Sorcery',  co:[W,B], r:'U', q:0.56, tags:['removal','lifegain'], arch:['silverquill'] },

    // ==================== LOREHOLD (RW) — weak support ======================
    { n: 'Lorehold Apprentice',     c: 'RW',   cmc: 2, t: 'Creature', st: 'Human Cleric', co:[R,W], r:'U', q:0.63, pt:'2/2', tags:['magecraft','spirits','tokens'], arch:['lorehold'] },
    { n: 'Lorehold Pledgemage',     c: '1RW',  cmc: 3, t: 'Creature', st: 'Spirit Warrior', co:[R,W], r:'C', q:0.51, pt:'3/2', tags:['lifelink','haste'], arch:['lorehold'] },
    { n: 'Confront the Past',       c: '3R',   cmc: 4, t: 'Sorcery',  co:[R], r:'U', q:0.48, tags:['planeswalker-payoff'], arch:['lorehold','prismari'] },
    { n: 'Spectacle Mage',          c: '2R',   cmc: 3, t: 'Creature', st: 'Human Wizard', co:[R], r:'C', q:0.44, pt:'2/3', tags:['noncreature-payoff'], arch:['lorehold','prismari'] },
    { n: 'Star Pupil',              c: 'R',    cmc: 1, t: 'Creature', st: 'Elemental', co:[R], r:'C', q:0.50, pt:'1/1', tags:['recursion','counters','sac-fodder'], arch:['lorehold','prismari','quandrix'] },
    { n: 'Hall Monitor',            c: 'R',    cmc: 1, t: 'Creature', st: 'Human Warrior', co:[R], r:'C', q:0.41, pt:'1/2', tags:['aggro'], arch:['lorehold'] },
    { n: 'Reduce to Memory',        c: '3W',   cmc: 4, t: 'Sorcery',  co:[W], r:'C', q:0.45, tags:['removal','learn'], arch:['lorehold','silverquill'] },

    // ==================== QUANDRIX (GU) — moderate support ==================
    { n: 'Quandrix Apprentice',     c: 'GU',   cmc: 2, t: 'Creature', st: 'Human Druid', co:[G,U], r:'U', q:0.64, pt:'2/2', tags:['magecraft','counters'], arch:['quandrix'] },
    { n: 'Quandrix Pledgemage',     c: '1GU',  cmc: 3, t: 'Creature', st: 'Human Wizard', co:[G,U], r:'C', q:0.54, pt:'3/3', tags:['counters','tokens'], arch:['quandrix'] },
    { n: 'Decisive Denial',         c: 'GU',   cmc: 2, t: 'Instant',  co:[G,U], r:'U', q:0.72, tags:['counter','fight'], arch:['quandrix'] },
    { n: 'Eureka Moment',           c: '3U',   cmc: 4, t: 'Instant',  co:[U], r:'C', q:0.58, tags:['draw','ramp'], arch:['quandrix','prismari'] },
    { n: 'Curate',                  c: '1U',   cmc: 2, t: 'Instant',  co:[U], r:'C', q:0.53, tags:['draw','filter'], arch:['quandrix','prismari'] },
    { n: 'Test of Talents',         c: '1U',   cmc: 2, t: 'Instant',  co:[U], r:'R', q:0.39, tags:['counter','narrow'], arch:['quandrix','prismari'] },
    { n: 'Make Your Mark',          c: 'G',    cmc: 1, t: 'Sorcery',  co:[G], r:'C', q:0.36, tags:['counters','token'], arch:['quandrix'] },

    // ==================== PRISMARI (UR) — minimal support ===================
    { n: 'Prismari Apprentice',     c: 'UR',   cmc: 2, t: 'Creature', st: 'Human Wizard', co:[U,R], r:'U', q:0.59, pt:'2/2', tags:['magecraft','treasure'], arch:['prismari'] },
    { n: 'Big Play',                c: '4UR',  cmc: 6, t: 'Sorcery',  co:[U,R], r:'U', q:0.48, tags:['copy','spells'], arch:['prismari'] },
    { n: 'Pop Quiz',                c: '1U',   cmc: 2, t: 'Instant',  co:[U], r:'C', q:0.47, tags:['draw','learn'], arch:['prismari','quandrix'] },

    // ==================== MONO-COLOR DEPTH ===================================
    { n: 'Beaming Defiance',        c: 'W',    cmc: 1, t: 'Instant',  co:[W], r:'C', q:0.42, tags:['protection','counters'], arch:['silverquill','lorehold'] },
    { n: 'Strict Proctor',          c: '1W',   cmc: 2, t: 'Creature', st: 'Spirit Cleric', co:[W], r:'R', q:0.61, pt:'1/3', tags:['flying','hate'], arch:['silverquill','lorehold'] },
    { n: 'Pilgrim of the Ages',     c: '4W',   cmc: 5, t: 'Creature', st: 'Spirit Warrior', co:[W], r:'C', q:0.40, pt:'3/3', tags:['mana-fix'], arch:['silverquill','lorehold'] },
    { n: 'Detention Vortex',        c: '2W',   cmc: 3, t: 'Enchantment', co:[W], r:'U', q:0.57, tags:['removal-soft'], arch:['silverquill','lorehold'] },
    { n: 'Mavinda, Students\u2019 Advocate', c:'2W', cmc:3, t:'Creature', st:'Bird Soldier', co:[W], r:'M', q:0.78, pt:'2/3', tags:['flying','recursion'], arch:['silverquill','lorehold'] },
    { n: 'Specter of the Fens',     c: '4B',   cmc: 5, t: 'Creature', st: 'Specter', co:[B], r:'C', q:0.41, pt:'3/3', tags:['flying','pests'], arch:['witherbloom','silverquill'] },
    { n: 'Tempted by the Oriq',     c: '2B',   cmc: 3, t: 'Sorcery',  co:[B], r:'U', q:0.50, tags:['steal'], arch:['witherbloom','silverquill'] },
    { n: 'Crushing Disappointment', c: '4B',   cmc: 5, t: 'Sorcery',  co:[B], r:'C', q:0.34, tags:['removal','learn'], arch:['witherbloom','silverquill'] },
    { n: 'Bookwurm',                c: '4GG',  cmc: 6, t: 'Creature', st: 'Wurm', co:[G], r:'C', q:0.46, pt:'5/5', tags:['lifegain','top-end'], arch:['witherbloom','quandrix'] },
    { n: 'Reckless Amplimancer',    c: '2G',   cmc: 3, t: 'Creature', st: 'Elf Druid', co:[G], r:'C', q:0.45, pt:'3/3', tags:['ramp','sac-fodder'], arch:['quandrix','witherbloom'] },
    { n: 'Bookwurm Reservist',      c: '3G',   cmc: 4, t: 'Creature', st: 'Wurm', co:[G], r:'C', q:0.39, pt:'4/3', tags:['vanilla'], arch:['quandrix','witherbloom'] },
    { n: 'Verdant Mastery',         c: '4G',   cmc: 5, t: 'Sorcery',  co:[G], r:'R', q:0.51, tags:['ramp'], arch:['quandrix','witherbloom'] },

    // ==================== ARTIFACTS / COLORLESS =============================
    { n: 'Letter of Acceptance',    c: '2',    cmc: 2, t: 'Artifact', co:[], r:'C', q:0.32, tags:['mana-fix','learn'], arch:['*'] },
    { n: 'Spell Satchel',           c: '3',    cmc: 3, t: 'Artifact', co:[], r:'U', q:0.44, tags:['mana-fix','utility'], arch:['*'] },
    { n: 'Excavated Wall',          c: '3',    cmc: 3, t: 'Artifact Creature', st:'Wall', co:[], r:'C', q:0.37, pt:'1/5', tags:['defender','mana-fix'], arch:['*'] },
    { n: 'Cogwork Archivist',       c: '6',    cmc: 6, t: 'Artifact Creature', st:'Construct', co:[], r:'R', q:0.42, pt:'4/4', tags:['top-end','draw'], arch:['*'] },
    { n: 'Codie, Vociferous Codex', c: '2',    cmc: 2, t: 'Legendary Artifact Creature', st:'Construct', co:[], r:'M', q:0.55, pt:'1/4', tags:['noncreature-payoff'], arch:['prismari','lorehold'] },

    // ==================== LANDS =============================================
    { n: 'Witherbloom Campus',      c: '',     cmc: 0, t: 'Land', co:[], r:'C', q:0.78, tags:['fixing','cycle'], arch:['witherbloom'] },
    { n: 'Silverquill Campus',      c: '',     cmc: 0, t: 'Land', co:[], r:'C', q:0.62, tags:['fixing','cycle'], arch:['silverquill'] },
    { n: 'Quandrix Campus',         c: '',     cmc: 0, t: 'Land', co:[], r:'C', q:0.55, tags:['fixing','cycle'], arch:['quandrix'] },
    { n: 'Lorehold Campus',         c: '',     cmc: 0, t: 'Land', co:[], r:'C', q:0.48, tags:['fixing','cycle'], arch:['lorehold'] },
    { n: 'Prismari Campus',         c: '',     cmc: 0, t: 'Land', co:[], r:'C', q:0.45, tags:['fixing','cycle'], arch:['prismari'] },
    { n: 'Strixhaven Stadium',      c: '',     cmc: 0, t: 'Land', co:[], r:'R', q:0.36, tags:['utility','win-con'], arch:['*'] },

    // ==================== FILLER (the chaff every pool has) =================
    { n: 'Igneous Inspiration',     c: '3R',   cmc: 4, t: 'Sorcery',  co:[R], r:'C', q:0.33, tags:['removal-cond','learn'], arch:['lorehold','prismari'] },
    { n: 'Frost Trickster',         c: '1U',   cmc: 2, t: 'Creature', st:'Spirit', co:[U], r:'C', q:0.49, pt:'2/1', tags:['flying','tap'], arch:['quandrix','prismari'] },
    { n: 'Mentor\u2019s Guidance',  c: '3U',   cmc: 4, t: 'Sorcery',  co:[U], r:'U', q:0.46, tags:['draw'], arch:['quandrix','prismari'] },
    { n: 'Solve the Equation',      c: '2U',   cmc: 3, t: 'Sorcery',  co:[U], r:'U', q:0.51, tags:['tutor','draw'], arch:['quandrix','prismari'] },
    { n: 'Rip Apart',               c: 'RW',   cmc: 2, t: 'Sorcery',  co:[R,W], r:'U', q:0.59, tags:['removal'], arch:['lorehold'] },
    { n: 'Heated Debate',           c: '2R',   cmc: 3, t: 'Instant',  co:[R], r:'C', q:0.43, tags:['burn'], arch:['lorehold','prismari'] },
    { n: 'Cinderclasm',             c: '1R',   cmc: 2, t: 'Sorcery',  co:[R], r:'U', q:0.47, tags:['sweeper-small'], arch:['lorehold','prismari'] },
    { n: 'Pilgrim\u2019s Eye',      c: '3',    cmc: 3, t: 'Artifact Creature', st:'Thopter', co:[], r:'C', q:0.34, pt:'1/1', tags:['mana-fix','flying'], arch:['*'] },
    { n: 'Returned Pastcaller',     c: '4W',   cmc: 5, t: 'Creature', st:'Spirit Cleric', co:[W], r:'U', q:0.44, pt:'2/4', tags:['recursion','flash'], arch:['silverquill','lorehold'] },
    { n: 'Sparring Regimen',        c: '2W',   cmc: 3, t: 'Enchantment', co:[W], r:'R', q:0.50, tags:['counters','draw'], arch:['silverquill','quandrix'] },
    { n: 'Hofri Ghostforge',        c: '2RW',  cmc: 4, t: 'Legendary Creature', st:'Spirit Cleric', co:[R,W], r:'M', q:0.81, pt:'3/3', tags:['recursion','spirits','bomb'], arch:['lorehold'] },
    { n: 'Devastating Mastery',     c: '5WW',  cmc: 7, t: 'Sorcery',  co:[W], r:'R', q:0.54, tags:['wrath'], arch:['silverquill','lorehold'] },
    { n: 'Square Up',               c: 'G',    cmc: 1, t: 'Instant',  co:[G], r:'C', q:0.35, tags:['pump','counters'], arch:['quandrix','witherbloom'] },
    { n: 'Tend the Pests',          c: '2B',   cmc: 3, t: 'Sorcery',  co:[B], r:'U', q:0.40, tags:['pests','sac-payoff','tokens'], arch:['witherbloom'] },
    { n: 'Baleful Mastery',         c: '1B',   cmc: 2, t: 'Instant',  co:[B], r:'R', q:0.76, tags:['removal'], arch:['witherbloom','silverquill'] },
    { n: 'Professor of Symbology',  c: 'W',    cmc: 1, t: 'Creature', st:'Human Cleric', co:[W], r:'U', q:0.54, pt:'1/2', tags:['learn'], arch:['silverquill','lorehold'] },
    { n: 'Ageless Guardian',        c: '1W',   cmc: 2, t: 'Creature', st:'Spirit Warrior', co:[W], r:'C', q:0.32, pt:'1/4', tags:['defender'], arch:['silverquill','lorehold'] },
    { n: 'Bury in Books',           c: '4U',   cmc: 5, t: 'Sorcery',  co:[U], r:'C', q:0.31, tags:['removal-soft'], arch:['quandrix','prismari'] },
    { n: 'Snow Day',                c: '2UU',  cmc: 4, t: 'Instant',  co:[U], r:'U', q:0.38, tags:['draw'], arch:['quandrix','prismari'] },
    { n: 'Symmetry Matrix',         c: '3',    cmc: 3, t: 'Artifact', co:[], r:'C', q:0.30, tags:['draw'], arch:['*'] },
    { n: 'Codespell Cleric',        c: 'WB',   cmc: 2, t: 'Creature', st:'Human Cleric', co:[W,B], r:'C', q:0.46, pt:'2/2', tags:['lifelink','learn'], arch:['silverquill','witherbloom'] },
    { n: 'Sedgemoor Witch',         c: '1BB',  cmc: 3, t: 'Creature', st:'Human Warlock', co:[B], r:'M', q:0.91, pt:'3/2', tags:['magecraft','pests','tokens','bomb'], arch:['witherbloom','silverquill'] },
    { n: 'Blood Researcher',        c: '1B',   cmc: 2, t: 'Creature', st:'Vampire', co:[B], r:'U', q:0.62, pt:'2/2', tags:['counters','magecraft'], arch:['witherbloom','silverquill'] },
    { n: 'Bloodchief\u2019s Thirst',c: 'B',    cmc: 1, t: 'Sorcery',  co:[B], r:'U', q:0.68, tags:['removal'], arch:['witherbloom','silverquill'] },
    { n: 'Eliminate',               c: '1B',   cmc: 2, t: 'Instant',  co:[B], r:'U', q:0.70, tags:['removal'], arch:['witherbloom','silverquill'] },
    { n: 'Owlin Shieldmage',        c: '3W',   cmc: 4, t: 'Creature', st:'Bird Wizard', co:[W], r:'C', q:0.41, pt:'2/3', tags:['flying','protection'], arch:['silverquill','lorehold'] },
    { n: 'Mage Duel',               c: 'R',    cmc: 1, t: 'Instant',  co:[R], r:'C', q:0.39, tags:['burn-small'], arch:['lorehold','prismari'] },
  ];

  // ---- Archetypes -----------------------------------------------------------
  const ARCHETYPES = {
    witherbloom: {
      id: 'witherbloom', name: 'Witherbloom', colors: [B, G], symbol: 'WB',
      tag: 'sacrifice / lifegain / value attrition',
      score: 87,
      signals: [
        { label: 'sac enablers',   v: 12, of: 'spells that consume' },
        { label: 'sac payoffs',    v: 4,  of: 'cards that reward sacrifice' },
        { label: 'removal density',v: 0.32, of: 'removal per nonland' },
        { label: 'pest producers', v: 5,  of: 'cards that spawn tokens' },
        { label: 'bombs',          v: 2,  of: 'rare/mythic in colors' },
      ],
      curve: [0,4,7,8,5,3,2,1],
      depth: 'strong',
    },
    silverquill: {
      id: 'silverquill', name: 'Silverquill', colors: [W, B], symbol: 'WB',
      tag: 'inspired aggro / lifelink',
      score: 71,
      signals: [
        { label: 'aggressive 2-3 drops', v: 9, of: 'curve fillers' },
        { label: 'evasion',              v: 5, of: 'flying / unblockable' },
        { label: '+1/+1 counter payoffs',v: 3, of: 'counter synergy' },
        { label: 'removal density',      v: 0.29, of: 'removal per nonland' },
        { label: 'bombs',                v: 1, of: 'rare/mythic in colors' },
      ],
      curve: [0,5,7,8,4,2,1,0],
      depth: 'moderate',
    },
    quandrix: {
      id: 'quandrix', name: 'Quandrix', colors: [G, U], symbol: 'GU',
      tag: '+1/+1 counters / tokens / value',
      score: 58,
      signals: [
        { label: 'counter payoffs',  v: 4, of: 'cards that scale' },
        { label: 'card draw',        v: 5, of: 'selection / draw' },
        { label: 'ramp',             v: 3, of: 'mana acceleration' },
        { label: 'removal density',  v: 0.18, of: 'removal per nonland' },
        { label: 'bombs',            v: 0, of: 'rare/mythic in colors' },
      ],
      curve: [0,3,6,7,5,3,1,0],
      depth: 'thin',
    },
    lorehold: {
      id: 'lorehold', name: 'Lorehold', colors: [R, W], symbol: 'RW',
      tag: 'spells-matter / spirits / aggro',
      score: 46,
      signals: [
        { label: 'spirit / token producers', v: 3, of: 'tribal pieces' },
        { label: 'noncreature payoffs',      v: 2, of: 'spells-matter' },
        { label: 'reach (burn + air)',       v: 4, of: 'closer tools' },
        { label: 'removal density',          v: 0.22, of: 'removal per nonland' },
        { label: 'bombs',                    v: 1, of: 'rare/mythic in colors' },
      ],
      curve: [0,4,5,5,3,2,0,0],
      depth: 'thin',
    },
    prismari: {
      id: 'prismari', name: 'Prismari', colors: [U, R], symbol: 'UR',
      tag: 'instants & sorceries / treasure',
      score: 38,
      signals: [
        { label: 'magecraft creatures',  v: 2, of: 'payoffs' },
        { label: 'instants & sorceries', v: 8, of: 'pool count' },
        { label: 'treasure / ramp',      v: 1, of: 'mana value' },
        { label: 'removal density',      v: 0.20, of: 'removal per nonland' },
        { label: 'bombs',                v: 0, of: 'rare/mythic in colors' },
      ],
      curve: [0,2,5,6,4,2,1,0],
      depth: 'lacking',
    },
  };

  // ---- Recommended deck (Witherbloom, 40 cards) ----------------------------
  // Each entry references a pool card name + count (most cards 1x; lands have x).
  const DECK = {
    archetype: 'witherbloom',
    spells: [
      'Witherbloom Apprentice',
      'Eyetwitch',
      'Blood Researcher',
      'Bloodchief\u2019s Thirst',
      'Baleful Mastery',
      'Eliminate',
      'Plumb the Forbidden',
      'Hunt for Specimens',
      'Tend the Pests',
      'Necrotic Fumes',
      'Daemogoth Woe-Eater',
      'Pest Summoning',
      'Witherbloom Pledgemage',
      'Bayou Groff',
      'Crawling Infestation',
      'Mortality Spear',
      'Devouring Tendlrils?',  // intentional swap candidate—see fixup below
      'Reckless Amplimancer',
      'Sedgemoor Witch',
      'Pestilent Cauldron',
      'Karok Wrangler',
      'Beledros Witherbloom',
      'Springmane Cervin',
    ],
    lands: [
      { name: 'Witherbloom Campus', n: 1 },
      { name: 'Swamp', n: 9 },
      { name: 'Forest', n: 7 },
    ],
    swap_candidates: [
      { out: 'Springmane Cervin',     in: 'Tempted by the Oriq',  delta: '+0.06', why: 'better topdeck vs midrange; vanilla 3/3 is curve-only' },
      { out: 'Crawling Infestation',  in: 'Codespell Cleric',     delta: '+0.04', why: 'slow vs the room; lifelink + learn adds reach' },
      { out: 'Devouring Tendrils',    in: 'Excavated Wall',       delta: '-0.01', why: 'only on heavy-aggro days; not a default swap' },
    ],
  };
  // Fix the intentional typo placeholder above:
  DECK.spells[DECK.spells.indexOf('Devouring Tendlrils?')] = 'Devouring Tendrils';

  // ---- Synergy edges (subset for graph view) -------------------------------
  // Edges expressed as [a, b, weight 0..1]
  const SYNERGY = [
    ['Witherbloom Apprentice','Plumb the Forbidden', 0.92],
    ['Witherbloom Apprentice','Pestilent Cauldron',  0.78],
    ['Witherbloom Apprentice','Sedgemoor Witch',     0.81],
    ['Pest Summoning','Tend the Pests',              0.95],
    ['Pest Summoning','Hunt for Specimens',          0.71],
    ['Pest Summoning','Plumb the Forbidden',         0.84],
    ['Hunt for Specimens','Plumb the Forbidden',     0.80],
    ['Hunt for Specimens','Daemogoth Woe-Eater',     0.73],
    ['Eyetwitch','Daemogoth Woe-Eater',              0.69],
    ['Eyetwitch','Plumb the Forbidden',              0.62],
    ['Sedgemoor Witch','Plumb the Forbidden',        0.86],
    ['Sedgemoor Witch','Bloodchief\u2019s Thirst',   0.55],
    ['Daemogoth Woe-Eater','Tend the Pests',         0.74],
    ['Daemogoth Woe-Eater','Bayou Groff',            0.61],
    ['Bayou Groff','Pestilent Cauldron',             0.58],
    ['Beledros Witherbloom','Pestilent Cauldron',    0.70],
    ['Blood Researcher','Witherbloom Apprentice',    0.75],
    ['Blood Researcher','Sedgemoor Witch',           0.66],
    ['Karok Wrangler','Field Trip',                  0.52],
    ['Reckless Amplimancer','Pest Summoning',        0.49],
  ];

  // ---- Bridge cards (multi-archetype flex picks) ---------------------------
  const BRIDGES = [
    { name:'Eyetwitch',           in:['witherbloom','silverquill'], flex:0.78, why:'cheap sac-fodder for both shells; learn gives reach' },
    { name:'Daemogoth Woe-Eater', in:['witherbloom','silverquill'], flex:0.71, why:'5/5 body; eats your sac-fodder or counters your removal' },
    { name:'Pestilent Cauldron',  in:['witherbloom','silverquill'], flex:0.83, why:'late-game inevitability in any BX shell' },
    { name:'Necrotic Fumes',      in:['witherbloom','silverquill'], flex:0.68, why:'unconditional removal at the cost of a body' },
    { name:'Karok Wrangler',      in:['witherbloom','quandrix'],    flex:0.55, why:'fixes mana; lessons fill bench in either deck' },
    { name:'Sedgemoor Witch',     in:['witherbloom','silverquill'], flex:0.79, why:'magecraft engine in any creature shell' },
    { name:'Field Trip',          in:['witherbloom','quandrix','lorehold'], flex:0.61, why:'ramp + learn; slots into any green pile' },
    { name:'Star Pupil',          in:['lorehold','prismari','quandrix'], flex:0.49, why:'returns w/ counter; bridges three RX shells' },
    { name:'Codespell Cleric',    in:['silverquill','witherbloom'], flex:0.58, why:'2-drop lifelink with learn; cheap stabilizer' },
    { name:'Blood Researcher',    in:['witherbloom','silverquill'], flex:0.64, why:'counter-snowball that thrives in either shell' },
  ];

  // ---- PPR Scanner (top picks pre-community-data) --------------------------
  const PPR = [
    { rank:1,  name:'Sedgemoor Witch',     rarity:'M', score:0.91, why:'engine creature; pests + ward + magecraft stack non-linearly' },
    { rank:2,  name:'Pestilent Cauldron',  rarity:'M', score:0.88, why:'mythic with two modes; late-game inevitability for any BX shell' },
    { rank:3,  name:'Vanishing Verse',     rarity:'R', score:0.86, why:'unconditional 2-mana removal; corrects for the format\u2019s bomb density' },
    { rank:4,  name:'Hofri Ghostforge',    rarity:'M', score:0.81, why:'recursion engine; pairs with any ETB or sac outlet' },
    { rank:5,  name:'Beledros Witherbloom',rarity:'M', score:0.79, why:'splashy threat with mana untap; BG only but format-warping' },
    { rank:6,  name:'Daemogoth Woe-Eater', rarity:'R', score:0.78, why:'5/5 for 3 with a real downside; rewards sac-heavy builds' },
    { rank:7,  name:'Witherbloom Apprentice',rarity:'U',score:0.74, why:'uncommon engine; format ceiling depends on instant/sorcery density' },
    { rank:8,  name:'Mavinda, Students\u2019 Advocate', rarity:'M', score:0.72, why:'recursion w/ flying body; soft constraint on noncreature density' },
    { rank:9,  name:'Plumb the Forbidden', rarity:'U', score:0.70, why:'X-cost draw; scales with format speed (faster format = better)' },
    { rank:10, name:'Decisive Denial',     rarity:'U', score:0.68, why:'flexible counter / fight at 2 mana; punishes greedy decks' },
    { rank:11, name:'Eliminate',           rarity:'U', score:0.67, why:'reliable early removal; misses the format\u2019s bombs' },
    { rank:12, name:'Baleful Mastery',     rarity:'R', score:0.66, why:'cycle-able removal w/ tempo cost; flexible by phase of game' },
    { rank:13, name:'Bloodchief\u2019s Thirst',rarity:'U',score:0.62, why:'1-mana removal w/ scaling ceiling; format depends on 2-drop density' },
    { rank:14, name:'Blood Researcher',    rarity:'U', score:0.59, why:'snowball threat in any spell-heavy deck; counter scaling' },
    { rank:15, name:'Tenured Inkcaster',   rarity:'U', score:0.57, why:'rewards counters strategy; depth depends on Quandrix presence' },
  ];

  // ---- Cross-engine ratings (sampled rows) ---------------------------------
  const ENGINES = ['ORACLE-v3.2','LIMITS','LR/Bot','17Lands GIH','MTGAZone'];
  const CROSS = [
    { name:'Sedgemoor Witch',      r:'M', s:[0.91,0.93,0.89,0.88,0.92] },
    { name:'Pestilent Cauldron',   r:'M', s:[0.88,0.84,0.80,0.81,0.83] },
    { name:'Vanishing Verse',      r:'R', s:[0.86,0.88,0.85,0.84,0.86] },
    { name:'Hofri Ghostforge',     r:'M', s:[0.81,0.79,0.82,0.78,0.80] },
    { name:'Beledros Witherbloom', r:'M', s:[0.94,0.91,0.92,0.90,0.93] },
    { name:'Daemogoth Woe-Eater',  r:'R', s:[0.79,0.71,0.74,0.66,0.72] },
    { name:'Witherbloom Apprentice',r:'U',s:[0.82,0.74,0.78,0.71,0.76] },
    { name:'Eliminate',            r:'U', s:[0.70,0.72,0.69,0.71,0.71] },
    { name:'Plumb the Forbidden',  r:'U', s:[0.71,0.61,0.55,0.50,0.58] },
    { name:'Baleful Mastery',      r:'R', s:[0.76,0.74,0.72,0.70,0.74] },
    { name:'Decisive Denial',      r:'U', s:[0.72,0.68,0.70,0.67,0.69] },
    { name:'Blood Researcher',     r:'U', s:[0.62,0.49,0.55,0.45,0.51] },
    { name:'Bloodchief\u2019s Thirst',r:'U',s:[0.68,0.66,0.65,0.62,0.65] },
    { name:'Eyetwitch',            r:'U', s:[0.61,0.52,0.55,0.49,0.54] },
    { name:'Mavinda, Students\u2019 Advocate',r:'M',s:[0.78,0.81,0.80,0.79,0.79] },
    { name:'Karok Wrangler',       r:'C', s:[0.49,0.42,0.44,0.40,0.43] },
    { name:'Star Pupil',           r:'C', s:[0.50,0.41,0.38,0.36,0.40] },
    { n:'Pest Summoning',          r:'U', s:[0.68,0.62,0.61,0.59,0.62] },
  ];

  // ---- Confidence ----------------------------------------------------------
  const CONFIDENCE = {
    level: 'HIGH',
    score: 0.84,
    rationale: 'Pool depth strong in BG; sac engine + 2-drop density resolves the build.',
    sub: [
      { k:'archetype delta',      v:'+16 over Silverquill' },
      { k:'2-drop density',       v:'5 in BG'              },
      { k:'removal count',        v:'7 unconditional'      },
      { k:'bombs in colors',      v:'2 (Beledros, Sedgemoor)' },
      { k:'mana-fixing',          v:'WB Campus + Spell Satchel' },
    ],
  };

  return { POOL, ARCHETYPES, DECK, SYNERGY, BRIDGES, PPR, ENGINES, CROSS, CONFIDENCE };
})();
