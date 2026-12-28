/* ===========================================================================
 * M1 · 条件 IR v2 观测层（旁路，零行为变化）
 * 与 _m1_ir.py 完全对称：同一规范化串 → 同一 ir_hash。
 * 不参与任何求解决策，只产出观察供报告与 CI 使用。
 * =========================================================================== */
(function () {
  const M1_VERSION = '2.0-m1', M1_STAGE = 'M1';
  const M1_NOTE = '观测层不参与求解决策；legacy 500 条规则路径保持原样';
  const NUM = '\\d+(?:\\.\\d+)?';
  const UNITS = ['平方厘米','平方分米','平方米','平方千米','公顷','立方厘米','立方分米','立方米',
    '毫升','升','千米','分米','厘米','毫米','米','千克','克','吨','万元','元','角','分',
    '小时','分钟','秒','天','周','年','岁','千米/时','米/分','米/秒','每小时','每分钟',
    '页','本','只','个','头','辆','棵','支','袋','箱','件','套','台','根','排','层','包',
    '盒','瓶','枚','间','桌','题','次','人','朵','块','张','条','幅','颗','株','度'];
  const UNIT_RE = new RegExp('(' + UNITS.slice().sort((a,b)=>b.length-a.length)
    .map(u=>u.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')).join('|') + ')');
  const ANCHORS = ['相距','两地','比例尺','图上','实际','周长','半径','直径','面积','体积','表面积',
    '一共','共','每','比','倍','占','还剩','剩下','相遇','追上','合作','各','分别',
    '每小时','每分钟','单价','平均','折','利率','利息','节约','减少','增加','中点',
    '外沿','两端','在两边','阴影','之间','最大','内切','内接','无盖','展开','削成','全长'];
  const SCENE = /科技节|展板|星期天|放学后|在家|去超市|小明家|爸爸用|卷尺|量了量|秋天|收割|学校|商场|商店/;
  const FILLER = /^(?:共有|一共|共|有|是|为|了|得|长|宽|高|量|到|约|大约|正好|已经|还要|需要|要|把|从|在|和|与|的)*/;

  function m1Hash(s) {
    // 与既有 irHash 完全一致：UTF-16 码元 + Math.imul（避免双精度乘法丢精度）
    const t = String(s); let h = 2166136261;
    for (let i = 0; i < t.length; i++) { h ^= t.charCodeAt(i); h = Math.imul(h, 16777619); }
    return (h >>> 0).toString(16).padStart(8, '0');
  }
  function dim(u) {
    if (/平方|公顷/.test(u)) return 'L2';
    if (/立方|升|毫升/.test(u)) return 'L3';
    if (/千米\/|米\/分|米\/秒|每小时|每分钟/.test(u)) return 'V';
    if (/千米|米|分米|厘米|毫米/.test(u)) return 'L';
    if (/千克|克|吨/.test(u)) return 'M';
    if (/元|角|万元/.test(u)) return 'C';
    if (/小时|分钟|秒|天|周|年|岁/.test(u)) return 'T';
    return 'N';
  }
  function role(before, after, unit) {
    const near = (before||'').slice(-6) + '|' + (after||'').slice(0,3) + (unit||'');
    if (/腿|脚|轮子|轮|足/.test(near)) return 'units';
    if (/元|角|块钱|万元/.test(near)) return 'money';
    if (/个头|头|只|辆|本|张|题|天|次|人|个|朵|棵|支|袋|箱|件|套|台|根|排|层|包|盒|瓶|枚|间|桌/.test(near)) return 'count';
    if (/千克|克|吨|千米|厘米|分米|毫米|米|升|毫升|页/.test(near)) return 'amount';
    return 'other';
  }
  function ask(qs, text) {
    const q = qs.join(' ') || text;
    if (/阴影|之间(?:的部分)?|边角料|挖去/.test(q)) return {target:'阴影面积',dim:'L2'};
    if (/比例尺/.test(q)) return {target:'比例尺',dim:'R'};
    if (/百分之几|几分之几|占/.test(q)) return {target:'分率',dim:'P'};
    if (/表面积|至少.*材料|无盖/.test(q)) return {target:'表面积',dim:'L2'};
    if (/体积|容积|多少立方/.test(q)) return {target:'体积',dim:'L3'};
    if (/周长|走一圈|绕.*一圈|针尖/.test(q)) return {target:'周长',dim:'L'};
    if (/面积|占地|铺|覆盖|多少平方/.test(q)) return {target:'面积',dim:'L2'};
    if (/各(?:有多少|有|多少|需|要)|分别/.test(q)) return {target:'各量',dim:'N'};
    if (/够吗|够不够/.test(q)) return {target:'比较结论',dim:'N'};
    return {target:'其他',dim:'N'};
  }
  function sortKeys(o) {
    if (Array.isArray(o)) return o.map(sortKeys);
    if (o && typeof o === 'object') {
      const r = {};
      for (const k of Object.keys(o).sort()) r[k] = sortKeys(o[k]);
      return r;
    }
    return o;
  }
  function canonical(ir) { return JSON.stringify(sortKeys(ir)); }

  function compile(text) {
    text = String(text == null ? '' : text);
    const raw = text.replace(/[【】\[\]]/g, '');
    const chunks = raw.replace(/？/g,'？\n').replace(/\?/g,'？\n')
      .split(/[，,。；;！!\n]+/).map(c=>c.trim()).filter(Boolean);
    const clauses = [], qs = [], sceneDropped = [], quantities = [];
    let idx = 0;
    for (const c of chunks) {
      const isQ = c.includes('？') || /多少|几[时天个本只棵辆题排段次倍]|求|吗|够不够|是什么/.test(c);
      const anchor = ANCHORS.find(a=>c.includes(a)) || '';
      const isScene = SCENE.test(c) && !new RegExp(NUM).test(c);
      clauses.push({idx, text:c, anchor, is_question:isQ, is_scene:isScene});
      const clause = idx; idx++;
      if (isQ) { qs.push(c); continue; }
      if (isScene) { sceneDropped.push(c); continue; }
      const re = new RegExp('(' + NUM + ')\\s*' + UNIT_RE.source + '?', 'g');
      let m;
      while ((m = re.exec(c)) !== null) {
        const val = m[1], unit = m[2] || '';
        const before = c.slice(0, m.index).replace(FILLER,'').slice(-8);
        const after = c.slice(m.index + m[0].length, m.index + m[0].length + 6);
        quantities.push({
          id:'q' + (quantities.length + 1), value:val, unit,
          dim:dim(unit), role:role(before, after, unit),
          anchor: anchor || (before || after).replace(/，/g,'').trim().slice(0,8),
          clause, source:'explicit'
        });
      }
    }
    return {
      ir_version:M1_VERSION, text, hash:m1Hash(text), clauses,
      quantities, ask:ask(qs, text),
      digits:(text.match(new RegExp(NUM,'g'))||[]),
      scene_dropped:sceneDropped, relations:[], derived:[], multi:qs.length>1
    };
  }
  function observe(text, out) {
    const ir = compile(text);
    const rep = (out && out.report) || {};
    const hit = rep.hit_record || {};
    let used = (hit.used_digits || rep.used_digits || []).map(String);
    let unused = (hit.unused_digits || rep.unused_digits || []).map(String);
    if (!used.length && !unused.length) unused = ir.digits.slice();
    return {
      m1_version:M1_VERSION, migration_stage:M1_STAGE,
      ir_hash:m1Hash(canonical(ir)), input_hash:ir.hash, ir,
      quantity_count:ir.quantities.length,
      roles:[...new Set(ir.quantities.map(q=>q.role))].sort(),
      dims:[...new Set(ir.quantities.map(q=>q.dim))].sort(),
      hit_slots:(rep.bindings||[]).map(b=>b.slot).filter(Boolean),
      used_digits:used, unused_digits:unused,
      scene_dropped:ir.scene_dropped,
      decision:'none', note:M1_NOTE, output_unchanged:true,
      fallback:{contract:'0.1', enabled:false, trigger:'rule_miss_only', decision:'none',
                note:'受约束假设式兜底已立契约，M4 前不参与求解；默认关闭'}
    };
  }
  const SJ = (typeof globalThis !== 'undefined' ? globalThis : this).SJ;
  if (SJ) SJ.m1 = { version:M1_VERSION, stage:M1_STAGE, compile, observe, canonical, hash:m1Hash };
})();
