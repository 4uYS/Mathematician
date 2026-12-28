/* ===========================================================================
 * Mathematician Pro · v0.0.1 preview
 * 结构化语义层：分句 → (量名, 数值, 单位, 量纲, 角色, 锚点) → 语序归一 → 规则匹配
 *
 * 与 Flash 的区别（也是本次优化的核心）：
 *   A. 槽位语义绑定：规则的关键槽位不再只由正则位置决定，还要与数字在题干里的
 *      「角色」（总份数 / 总腿脚数 / 总钱数…）一致；角色不符即拒绝命中，
 *      并自动尝试下一条规则。可根治「把 94 只脚当总只数」这类语义错配。
 *   B. 句级语序归一：只重排条件句（句子内部原样不动），问句保持最后；
 *      数字集合守恒，原语序优先，改写命中显式标注。
 *   C. 守卫 A/B 继续生效；未覆盖时给「最接近规则 + 缺哪个条件」，不猜测答案。
 * =========================================================================== */
const PRO = { version: 'Mathematician Pro v0.0.1 preview', lastMetas: [] };

const PRO_ANCHORS = [
  /相距|两地|全程|路程/, /比例尺|图上|实际/, /周长|半径|直径|面积|体积|表面积/,
  /共|一共|共有|合计|总共/, /每|单价|速度|每小时|每分钟|每秒/,
  /比|倍|占|分率|百分|折|利率|税/, /还剩|剩下|余下|用去|节约|减少|增加/,
  /相遇|追上|相向|同向|反向|合作|同时/, /各|分别/, /高|长|宽|底|棱长/
];
const PRO_DIM = {};
for (const u of CONST.UNIT_TABLE) {
  if (/平方|公顷/.test(u)) PRO_DIM[u] = '面积';
  else if (/立方|升|毫升/.test(u)) PRO_DIM[u] = '体积';
  else if (/千米\/|米\/分/.test(u)) PRO_DIM[u] = '速度';
  else if (/千米|米|分米|厘米|毫米/.test(u)) PRO_DIM[u] = '长度';
  else if (/千克|克|吨/.test(u)) PRO_DIM[u] = '质量';
  else if (/元|角|分|万元/.test(u)) PRO_DIM[u] = '货币';
  else if (/小时|时|分钟|秒|天|年|周|岁/.test(u)) PRO_DIM[u] = '时间';
  else PRO_DIM[u] = '计数';
}
const PRO_UNIT_RE = new RegExp('(' + [...CONST.UNIT_TABLE]
  .sort((a, b) => b.length - a.length).join('|') + ')');
const PRO_FILLER = /^(?:共有|一共|共|有|是|为|了|得|长|宽|高|量|到|约|大约|正好|已经|还要|需要|要|把|从|在|和|与|的)*/;

/* 数字的角色：由「数字紧邻的量纲词」判定，而非出现位置 */
const PRO_ROLE = {
  units: /腿|脚|轮子|轮|足/,
  count: /个头|头|只|辆|本|张|题|天|次|人|个|朵|棵|支|袋|箱|件|套|台|根|排|层|包|盒|瓶|枚|间|桌/,
  money: /元|角|块钱|万元/,
  score: /得分|扣|分/,
  amount: /千克|克|吨|千米|厘米|分米|毫米|米|升|毫升|页|个松果/
};
/* 规则关键槽位要求的角色（只登记容易前后颠倒的规则） */
const PRO_SLOT_ROLE = {
  mix_implied_units: { n: 'count', T: 'units' },
  chicken_rabbit: { h: 'count', f: 'units' },
  chicken_rabbit_v2: { h: 'count', f: 'units' },
  chicken_rabbit_v3: { h: 'count', f: 'units' },
  chicken_rabbit_variant: { h: 'count', f: 'units' },
  // foot_diff 的 f 是「脚数差」而非总脚数，不做 units 绑定
  mix_count_diff: { d: 'count', T: 'units' },
  mix_price_two: { n: 'count', T: 'money' },
  mix_score_deduct: { n: 'count', T: 'score' },
  mix_damage_fee: { n: 'count', T: 'money' },
  mix_daily_work: { n: 'count' }
};

function proSegments(text) {
  const raw = String(text || '').replace(/[【】\[\]]/g, '');
  const chunks = raw.replace(/[？?]/g, '？\n')
    .split(/[，,。；;！!\n]+/).map(s => s.trim()).filter(Boolean);
  const conds = [], qs = [];
  for (const c of chunks) {
    if (c.includes('？') || /多少|几[时天个本只棵辆题排段次倍]|求|吗|够不够|是什么/.test(c)) qs.push(c);
    else conds.push(c);
  }
  return { chunks, conds, qs, question: qs.join('？') };
}

function proRoleOf(seg, num, unit, after, before) {
  // 只看紧邻窗口：数字前的量名 + 数字后 3 字 + 单位；避免跨句把「轮子」串到别的量上
  const near = String(before || '').slice(-4) + '|' + String(after || '').slice(0, 3) + (unit || '');
  // 「轮子/脚/腿」常离数字较远（轮子一共有72个），用宽窗口；
  // 货币/计数等易误伤的词只用紧邻窗口，避免把「20张」读成「5元」
  const wide = String(before || '').slice(-6) + '|' + String(after || '').slice(0, 3) + (unit || '');
  if (PRO_ROLE.units.test(wide)) return 'units';
  if (PRO_ROLE.units.test(near)) return 'units';
  if (PRO_ROLE.money.test(near)) return 'money';
  if (PRO_ROLE.score.test(near) && /竞赛|答对|答错|得分|得了/.test(seg)) return 'score';
  if (PRO_ROLE.count.test(near)) return 'count';
  if (PRO_ROLE.amount.test(near)) return 'amount';
  return 'other';
}

function proQuantities(seg) {
  const out = [];
  const re = new RegExp(NUM_S + '\\s*' + PRO_UNIT_RE.source + '?', 'g');
  let m;
  while ((m = re.exec(seg)) !== null) {
    const num = (m[0].match(new RegExp(NUM_S)) || [''])[0];
    const unit = m[1] || '';
    const before = seg.slice(0, m.index).replace(PRO_FILLER, '').slice(-8);
    const after = seg.slice(m.index + m[0].length, m.index + m[0].length + 6);
    const name = (before || after).replace(/[，,。；;：:（）()]/g, '').trim();
    const hitAnchors = [];
    for (let i = 0; i < PRO_ANCHORS.length; i++)
      if (PRO_ANCHORS[i].test(seg)) hitAnchors.push(i);
    out.push({ value: num, unit, dim: unit ? (PRO_DIM[unit] || '计数') : '无量纲',
               role: proRoleOf(seg, num, unit, after, before),
               name: name || '（未标量名）', anchors: hitAnchors, raw: m[0] });
    if (m[0].length === 0) re.lastIndex++;
  }
  return out;
}

function proAnchorRank(seg) {
  for (let i = 0; i < PRO_ANCHORS.length; i++) if (PRO_ANCHORS[i].test(seg)) return i;
  return PRO_ANCHORS.length;
}

/** 句级语序归一：只重排条件句，句子内部一字不动，问句恒在最后。 */
function proNormalize(text) {
  const { conds, qs } = proSegments(text);
  const tail = qs.length ? '，' + qs.join('？') : '';
  const baseNums = numsOf(text).sort().join('|');
  const baseAsk = askType(text);
  const sorted = conds.slice().sort((a, b) => proAnchorRank(a) - proAnchorRank(b));
  const cands = [{ text, kind: '原语序' }];
  if (conds.length > 1) {
    cands.push({ text: sorted.join('，') + tail, kind: '锚点句优先' });
    // 逐句提到首位：覆盖「问句在前」「条件顺序颠倒」等真实表述
    for (let i = 1; i < conds.length && i <= 4; i++) {
      const rot = conds.slice(i).concat(conds.slice(0, i));
      cands.push({ text: rot.join('，') + tail, kind: '条件句轮转' + i });
    }
  } else if (qs.length && conds.length) {
    cands.push({ text: conds.join('，') + tail, kind: '问句后置' });
  }
  const seen = new Set(), out = [];
  for (const c of cands) {
    if (seen.has(c.text)) continue;
    seen.add(c.text);
    if (numsOf(c.text).sort().join('|') !== baseNums) continue;   // 数字守恒，硬约束
    const va = askType(c.text);
    // 原串判不出所求时，允许变体给出明确所求（守卫 B 会在变体上更严格地拦截）
    if (baseAsk !== null && va !== baseAsk) continue;
    out.push({ index: out.length, text: c.text, kind: c.kind });
  }
  return out;
}

/** 槽位角色复核：规则要求的角色必须与「同值数字在题干里的角色」一致。 */
function proValidateSlots(rule, slots, text) {
  const need = PRO_SLOT_ROLE[rule.id];
  if (!need) return [true, []];
  const qs = proSegments(text).conds.reduce((a, s) => a.concat(proQuantities(s)), []);
  const bad = [];
  for (const [slot, role] of Object.entries(need)) {
    const v = String(slots[slot] === undefined ? '' : slots[slot]);
    if (!v) continue;
    const hit = qs.find(q => q.value === v);
    if (hit && hit.role !== role) bad.push({ slot, need: role, got: hit.role, value: v });
  }
  return [bad.length === 0, bad];
}

const _proOrigMatch = matchRuleWithTrace;
function proStructuredMatch(text) {
  const variants = proNormalize(text);
  const tried = [], rejects = [];
  for (const v of variants) {
    let r = _proOrigMatch(v.text);
    // 原语序若能命中并通过角色核对，立即返回，不启用改写：
    // 避免「语序归一」改变 Flash 已能正确解答的题，保证零回退
    if (v.index === 0 && r[0]) {
      const [ok0] = proValidateSlots(r[0], r[1], text);
      if (ok0) {
        tried.push({ variant: v.index, kind: v.kind, text: v.text, trace: r[2] });
        return [r[0], r[1], r[2],
                { variant: 0, kind: v.kind, variants, tried, rejects, hit: true }];
      }
    }
    let guard = 0;
    while (r[0] && guard++ < 6) {
      const [ok, bad] = proValidateSlots(r[0], r[1], text);
      if (ok) {
        return [r[0], r[1], r[2],
                { variant: v.index, kind: v.kind, variants, tried, rejects, hit: true }];
      }
      rejects.push({ rule: r[0].id, bad, variant: v.kind });
      // 临时把错配规则移出规则表，让推理机继续尝试下一条
      const idx = RULES.findIndex(x => x.id === r[0].id);
      if (idx < 0) break;
      const tmp = RULES.splice(idx, 1)[0];
      try { r = _proOrigMatch(v.text); } finally { RULES.splice(idx, 0, tmp); }
    }
    tried.push({ variant: v.index, kind: v.kind, text: v.text, trace: r[2] });
  }
  return [null, {}, [], { variant: -1, kind: '', variants, tried, rejects, hit: false }];
}

/** 未覆盖时给出「最接近的规则 + 缺哪个条件」，不猜测答案。 */
function proNearest(text) {
  const sg = proSegments(text);
  const qs = sg.conds.reduce((a, s) => a.concat(proQuantities(s)), []);
  const out = [];
  for (const r of RULES) {
    const set = new Set((String(r.pattern).match(/[\u4e00-\u9fa5]{2,}/g) || [])
      .filter(w => w.length >= 2 && w.length <= 8));
    const hit = [...set].filter(w => text.includes(w));
    const need = [...new Set([...String(r.expr).matchAll(/\{(\w+)\}/g)].map(m => m[1]))];
    const kw = set.size ? hit.length / set.size : 0;
    const numFit = need.length ? Math.min(1, qs.length / need.length) : 0;
    const roleFit = PRO_SLOT_ROLE[r.id]
      ? (PRO_SLOT_ROLE[r.id] && Object.keys(PRO_SLOT_ROLE[r.id]).length ? 0.6 : 0) : 0.3;
    let score = 0.6 * kw + 0.4 * numFit + 0.05 * roleFit;
    if (ASK_TAG[r.id] === askType(text)) score += 0.08;
    score = +Math.min(1, score).toFixed(2);
    const missingWords = [...set].filter(w => !text.includes(w)).slice(0, 4);
    const missing = missingWords.slice();
    if (qs.length < need.length) missing.push(`还需 ${need.length - qs.length} 个条件量`);
    if (PRO_SLOT_ROLE[r.id]) missing.push('需核对各数字的角色（总份数 / 总腿脚数 / 总钱数）');
    out.push({ id: r.id, name: r.name, grade: r.grade || '', score,
               missing, need_slots: need.length, found_quantities: qs.length });
  }
  return out.sort((a, b) => b.score - a.score).slice(0, 3);
}

function proSemantic(problem, out, metas) {
  const sg = proSegments(problem);
  const quantities = sg.conds.reduce((a, s) => a.concat(proQuantities(s)), []);
  const anchors = [...new Set((problem.match(/相距|两地|比例尺|周长|半径|直径|面积|体积|一共|共|每|比|倍|占|还剩|剩下|相遇|追上|合作|各|分别|每小时|每分钟|单价|平均|折|利率|利息|节约|减少|增加|中点|外沿|两端|在两边/g) || []))];
  const hitMeta = metas.filter(m => m && m.hit).pop() || metas[metas.length - 1] || null;
  const hitTrace = hitMeta ? (hitMeta.tried.find(t => (t.trace || []).some(x => x.status === 'hit')) || {}) : {};
  const hitRec = (hitTrace.trace || []).find(t => t.status === 'hit') || {};
  const rules = String(out.rule || '').split('|').filter(Boolean);
  const grades = [...new Set(rules.map(id => (RULES.find(r => r.id === id) || {}).grade || ''))].filter(Boolean);
  const rewritten = hitMeta && hitMeta.hit && hitMeta.variant > 0;
  let confidence = 0;
  if (out.ok) {
    confidence = rewritten ? Math.max(0.75, 0.88 - 0.03 * hitMeta.variant) : 0.95;
    if (out.multi) confidence = +(confidence - 0.02).toFixed(2);
  }
  const guards = [], rejects = [];
  for (const m of metas) {
    for (const rj of (m.rejects || [])) rejects.push(rj);
    for (const t of (m.tried || []))
      for (const x of (t.trace || []))
        if (/^(outside_digits|ask_mismatch|unused_digits|split_digit|cross_question)$/.test(x.status))
          guards.push(x.status);
  }
  return {
    version: PRO.version,
    segments: sg.chunks, conditions: sg.conds, questions: sg.qs,
    quantities, anchors, grades,
    variant: hitMeta ? hitMeta.variant : -1,
    variant_kind: hitMeta ? hitMeta.kind : '',
    rewritten: !!rewritten, confidence,
    used_digits: hitRec.used_digits || [],
    unused_digits: hitRec.unused_digits || [],
    guards_fired: [...new Set(guards)],
    role_rejects: rejects,
    trace: hitRec.trace ? (hitTrace.trace || []) : [],
    tried: hitMeta ? hitMeta.tried : [],
    nearest: out.ok ? [] : proNearest(problem),
    note: rewritten
      ? '原语序未匹配，经结构化语序归一后命中；规则库与书写规范未改动。'
      : (out.ok ? '原语序直接命中；已核对槽位角色与全部题干条件数字。'
                : '未找到通过全部守卫与角色核对的规则，系统不猜测条件；下列为最接近规则与缺失条件。')
  };
}

/** Pro 求解入口：临时把规则匹配切到结构化层，渲染与答句仍走 Flash 同一套。 */
function solvePro(problem, opts) {
  const orig = matchRuleWithTrace;
  PRO.lastMetas = [];
  matchRuleWithTrace = function (t) {
    const r = proStructuredMatch(t);
    PRO.lastMetas.push(r[3]);
    return [r[0], r[1], r[2]];
  };
  let out;
  try { out = solve(problem, opts); }
  finally { matchRuleWithTrace = orig; }
  const sem = proSemantic(problem, out, PRO.lastMetas.slice());
  out.semantic = sem;
  out.trace = sem.trace;
  out.confidence = sem.confidence;
  out.nearest = sem.nearest;
  return out;
}

/* 语序改写变体检测：只换说法不改数值关系，错答必须为 0 */
const PRO_PARAPHRASES = [
  ['鸡兔同笼，共有35个头，94只脚，鸡和兔各有多少只？',
   '鸡和兔一共有94只脚，头共有35个，鸡兔同笼，鸡和兔各有多少只？', '12|23'],
  ['鸡兔同笼，共有头20个，腿56条。笼子里鸡和兔各有多少只？',
   '笼子里鸡和兔一共有56条腿，头有20个，鸡兔同笼，鸡和兔各有多少只？', '8|12'],
  ['甲乙两城相距360千米，两车同时从两地相向开出，客车每小时60千米，货车每小时40千米，几小时相遇？',
   '客车每小时60千米，货车每小时40千米，甲乙两城相距360千米，两车同时相向开出，几小时相遇？', '3.6'],
  ['一个圆的半径是3厘米，它的周长是多少厘米？',
   '周长是多少厘米？一个圆的半径是3厘米。', '6π'],
  ['学校买来60本笔记本，发给8个班每班6本，还剩多少本？',
   '发给8个班每班6本，学校买来60本笔记本，还剩多少本？', '12'],
  ['小明上山每分钟走40米，下山每分钟走60米，原路返回，他往返的平均速度是每分钟多少米？',
   '下山每分钟走60米，上山每分钟走40米，小明原路返回，他往返的平均速度是每分钟多少米？', '48']
];
function proParaphraseCheck() {
  const recs = [];
  for (const [orig, para, exp] of PRO_PARAPHRASES) {
    const a = solvePro(orig), b = solvePro(para);
    const parts = exp.split('|');
    const good = r => r.ok && (String(r.result) === exp ||
                 (r.answer && parts.every(x => r.answer.includes(x))));
    const base_ok = good(a), para_ok = good(b);
    recs.push({ orig, para, expect: exp, baseline: a.ok ? String(a.result) : 'MISS',
                paraphrase: b.ok ? String(b.result) : 'MISS',
                base_ok, para_ok, variant_kind: b.semantic.variant_kind,
                confidence: b.confidence, wrong: b.ok && !para_ok });
  }
  return { total: recs.length,
           pass: recs.filter(r => r.base_ok && r.para_ok).length,
           wrong: recs.filter(r => r.wrong).length,
           rewritten: recs.filter(r => r.variant_kind && r.variant_kind !== '原语序').length,
           recs };
}

/* Pro 高级版：内存级规则编辑（不落盘、不影响已发布 Flash 版） */
const PRO_CUSTOM = [];
function proAddRule(obj) {
  const r = typeof obj === 'string' ? JSON.parse(obj) : obj;
  if (!r || !r.id || !r.pattern || !r.expr || !r.answer) throw new Error('规则需含 id / pattern / expr / answer');
  if (RULES.some(x => x.id === r.id)) throw new Error('规则 id 已存在：' + r.id);
  r.priority = Number(r.priority || 120);
  r.model = r.model || '';
  RULES.push(r);
  RULES.sort((a, b) => -((+a.priority) || 0) + ((+b.priority) || 0));
  PRO_CUSTOM.push(r.id);
  return { added: r.id, ruleCount: RULES.length, custom: PRO_CUSTOM.slice() };
}
function proRemoveRule(id) {
  const i = RULES.findIndex(r => r.id === id);
  if (i < 0) throw new Error('未找到规则 ' + id);
  RULES.splice(i, 1);
  const j = PRO_CUSTOM.indexOf(id); if (j >= 0) PRO_CUSTOM.splice(j, 1);
  return { removed: id, ruleCount: RULES.length, custom: PRO_CUSTOM.slice() };
}

root.SJ.pro = {
  version: PRO.version, solve: solvePro, normalize: proNormalize,
  addRule: proAddRule, removeRule: proRemoveRule, customRules: () => PRO_CUSTOM.slice(),
  ruleCount: () => RULES.length,
  segments: proSegments, quantities: proQuantities, nearest: proNearest,
  paraphraseCheck: proParaphraseCheck, paraphrases: PRO_PARAPHRASES,
  anchors: PRO_ANCHORS.map(a => String(a)), dims: PRO_DIM,
  slotRoles: PRO_SLOT_ROLE
};
