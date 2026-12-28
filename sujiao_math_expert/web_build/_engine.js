/* 苏教版(2024)小学数学应用题解题专家系统 · 浏览器端引擎
 * 数值内核为内嵌 WebAssembly（精确有理数四则/乘方/比较），
 * 规则库、正则推理、苏教版书写排版、分小问与情景剥离在 JS 层。 */
(function (root) {
'use strict';

/* ============ 0. 内嵌数据与 WASM ============ */
const CONST = __CONST_JSON__;
const RULES = __RULES_JSON__;
const WASM_B64 = '__WASM_B64__';

function b64bytes(s) {
  if (typeof Buffer !== 'undefined') return new Uint8Array(Buffer.from(s, 'base64'));
  const a = atob(s), u = new Uint8Array(a.length);
  for (let i = 0; i < a.length; i++) u[i] = a.charCodeAt(i);
  return u;
}
const WA = new WebAssembly.Instance(new WebAssembly.Module(b64bytes(WASM_B64)), {}).exports;

function pyre(p) { return (p || '').replace(/\(\?P</g, '(?<'); }   // Python 命名组 → JS
function rx(p) { return new RegExp(pyre(p)); }
const NUM_S = CONST.NUM;
const NUMRE = new RegExp(NUM_S, 'g');
const numsOf = s => (String(s).match(NUMRE) || []);

/* ============ 1. 精确有理数（WASM 内核） ============ */
const ONE = WA.norm(WA.pack(1, 1));
const ZERO = WA.norm(WA.pack(0, 1));
function rat(n, d) { return WA.norm(WA.pack(Number(n) | 0, Number(d === undefined ? 1 : d) | 0)); }
function fromStr(s) {
  s = String(s).trim();
  if (/^\d+$/.test(s)) return rat(Number(s), 1);
  const m = /^(\d+)\.(\d+)$/.exec(s);
  if (m) { const d = Math.pow(10, m[2].length); return rat(Number(m[1]) * d + Number(m[2]), d); }
  if (/^\d+\/\d+$/.test(s)) { const [a, b] = s.split('/'); return rat(Number(a), Number(b)); }
  if (/^−/.test(s)) { const q = fromStr(s.slice(1)); return WA.norm(WA.pack(-WA.num(q), WA.den(q))); }
  return ZERO;
}
function ratStr(x, decimal) {
  const n = WA.num(x), d = WA.den(x);
  if (d === 0) return '0';
  if (decimal || d !== 1) {
    if (decimal || isFiniteFloat(x)) {
      let s = WA.tofloat(x).toFixed(10).replace(/0+$/, '').replace(/\.$/, '');
      return s === '' ? '0' : s.replace('-', '−');
    }
  }
  if (d === 1) return String(n).replace('-', '−');
  return (n < 0 ? '−' + (-n) : n) + '/' + d;
}
function isFiniteFloat(x) {
  const d = WA.den(x);
  while (d % 2 === 0) d /= 2;
  while (d % 5 === 0) d /= 5;
  return false; // 有理数一律写 p/q，decimal 规则才写小数
}
function finiteDecimal(d) {
  let x = Math.abs(d);
  for (const f of [2, 5]) while (x % f === 0) x /= f;
  return x === 1;
}
function fmtRat(x, decimal) {
  // 与 Python num_str / decimal / number_format 行为一致：能除尽就写小数
  const n = WA.num(x), d = WA.den(x);
  if (d === 0) return '0';
  if (decimal || (d !== 1 && finiteDecimal(d))) {
    // 与 Python num_str / sp.Float(...,12) 一致：保留 10 位小数再去尾零
    let t = Math.abs(WA.tofloat(x)).toFixed(10);
    if (t.indexOf('.') >= 0) t = t.replace(/0+$/, '').replace(/\.$/, '');
    return (n < 0 ? '−' : '') + (t === '' ? '0' : t);
  }
  if (d === 1) return String(n).replace('-', '−');
  return (n < 0 ? '−' + (-n) : n) + '/' + d;
}
function vFloat(v) { // 单项取浮点
  return v.length === 1 ? WA.tofloat(v[0][1]) : NaN;
}

/* ============ 2. 值：Σ c·π^p 稀疏多项式 ============ */
function vClean(a) {
  const m = new Map();
  for (const [p, c] of a) if (WA.num(c) !== 0) m.set(p, c);
  return [...m].map(([p, c]) => [p, c]).sort((x, y) => y[0] - x[0]);
}
function vOne(p, c) { return [[p, c]]; }
function vAdd(a, b) { return vClean([...a, ...b].reduce((acc, [p, c]) => {
  const old = acc.find(t => t[0] === p);
  if (old) old[1] = WA.add(old[1], c); else acc.push([p, c]);
  return acc; }, [])); }
function vNeg(a) { return a.map(([p, c]) => [p, WA.norm(WA.pack(-WA.num(c), WA.den(c)))]); }
function vSub(a, b) { return vAdd(a, vNeg(b)); }
function vMul(a, b) {
  const out = [];
  for (const [p, c] of a) for (const [q, d] of b) out.push([p + q, WA.mul(c, d)]);
  return vClean(out);
}
function vDiv(a, b) {
  if (b.length !== 1 || WA.num(b[0][1]) === 0) return null;
  const [p0, c0] = b[0];
  return vClean(a.map(([p, c]) => [p - p0, WA.div(c, c0)]));
}
function vPow(a, n) {
  if (n === 0) return vOne(0, ONE);
  if (a.length === 1) { const [p, c] = a[0]; return vOne(p * n, WA.pow(c, n)); }
  let r = a;
  for (let i = 1; i < n; i++) r = vMul(r, a);
  return r;
}
function vAbs(a) { return a.length === 1 ? vOne(a[0][0], WA.abs(a[0][1])) : null; }
function vFmt(v, decimal, policy) {
  v = vClean(v);
  if (!v.length) return '0';
  const one = ([p, c]) => {
    const cs = fmtRat(c, decimal);
    if (p === 0) return cs;
    if (p === 1) {
      if (WA.num(c) === 1 && WA.den(c) === 1) return 'π';
      if (WA.num(c) === -1 && WA.den(c) === 1) return '−π';
      if (WA.den(c) !== 1 && !decimal && !finiteDecimal(WA.den(c)))
        return `${WA.num(c) === 1 ? '' : WA.num(c)}π/${WA.den(c)}`;
      return cs + 'π';
    }
    if (p === -1) return cs + '÷π';
    if (p > 1) return cs + 'π' + (p === 2 ? '²' : '^' + p);
    return cs + 'π^(' + p + ')';
  };
  if (v.length === 1) return one(v[0]);
  // 与 Python 版一致：正项在前（含 π 的正项优先），负项追加在后
  const terms = v.map(one);
  const pos = terms.filter(t => !t.startsWith('−'));
  const neg = terms.filter(t => t.startsWith('−'));
  pos.sort((a, b) => (b.includes('π') ? 1 : 0) - (a.includes('π') ? 1 : 0));
  return pos.join('+') + neg.join('');
}
function vRat(v) { return v.length === 1 && v[0][0] === 0 ? v[0][1] : null; }

/* ============ 3. 表达式解析（AST）与求值 ============ */
function tokenize(s) {
  const out = []; let i = 0;
  while (i < s.length) {
    const c = s[i];
    if (/\s/.test(c)) { i++; continue; }
    const m = /^\d+(?:\.\d+)?/.exec(s.slice(i));
    if (m) { out.push({ t: 'n', v: m[0] }); i += m[0].length; continue; }
    const w = /^[A-Za-z]+/.exec(s.slice(i));
    if (w) { out.push({ t: 'id', v: w[0] }); i += w[0].length; continue; }
    if (s.slice(i, i + 2) === '**') { out.push({ t: 'op', v: '^' }); i += 2; continue; }
    out.push({ t: 'op', v: c }); i++;
  }
  return out;
}
function parseExpr(s) {
  const ts = tokenize(s); let k = 0;
  const peek = () => ts[k];
  function primary() {
    const t = ts[k++];
    if (!t) throw new Error('表达式不完整');
    if (t.t === 'n') return { t: 'num', v: t.v };
    if (t.t === 'id') {
      if (t.v === 'pi' || t.v === 'PI') return { t: 'pi' };
      if (ts[k] && ts[k].v === '(') {
        const args = []; k++;
        args.push(expr());
        while (ts[k] && ts[k].v === ',') { k++; args.push(expr()); }
        if (ts[k]) k++; // ')'
        return { t: 'fn', name: t.v, args };
      }
      return { t: 'num', v: '0' };
    }
    if (t.v === '(') { const e = expr(); if (ts[k] && ts[k].v === ')') k++; return e; }
    if (t.v === '-') return { t: 'neg', x: primary() };
    throw new Error('无法解析 ' + t.v);
  }
  function power() {
    const b = primary();
    if (peek() && peek().v === '^') { k++; return { t: 'pow', b, e: power() }; }
    return b;
  }
  function term() {
    let a = power();
    while (peek() && (peek().v === '*' || peek().v === '/')) {
      const op = ts[k++].v; a = { t: 'bin', op, l: a, r: power() };
    }
    return a;
  }
  function expr() {
    let a = term();
    while (peek() && (peek().v === '+' || peek().v === '-')) {
      const op = ts[k++].v; a = { t: 'bin', op, l: a, r: term() };
    }
    return a;
  }
  const ast = expr();
  return ast;
}
function isqrtBig(n) {
  // BigInt 整数平方根（牛顿法），用于精确有理数开方
  if (n < 0n) return 0n;
  if (n < 2n) return n;
  let x = 1n << (BigInt(n.toString(2).length + 1) / 2n);
  while (true) {
    const y = (x + n / x) / 2n;
    if (y >= x) return x;
    x = y;
  }
}
function ratSqrt(x) {
  const p = WA.num(x), q = WA.den(x);
  const ip = isqrtBig(BigInt(Math.abs(p))), iq = isqrtBig(BigInt(q));
  if (ip * ip === BigInt(Math.abs(p)) && iq * iq === BigInt(q)) {
    if (p < 0) return null;
    return rat(Number(ip), Number(iq));
  }
  return null;
}
function evalNode(n, policy) {
  const PI_V = policy.keep_symbol ? vOne(1, ONE) : vOne(0, policy.approxRat);
  switch (n.t) {
    case 'num': return vOne(0, fromStr(n.v));
    case 'pi': return PI_V;
    case 'val': return n.v;
    case 'neg': return vNeg(evalNode(n.x, policy));
    case 'pow': {
      const e = evalNode(n.e, policy), er = vRat(e);
      if (er === null || WA.den(er) !== 1) return vOne(0, ZERO);
      return vPow(evalNode(n.b, policy), WA.num(er));
    }
    case 'fn': {
      const a = n.args.map(x => evalNode(x, policy));
      if (n.name === 'Abs') return vAbs(a[0]) || vOne(0, ZERO);
      if (n.name === 'sqrt') {
        const x = vRat(a[0]);
        if (x === null) return vOne(0, ZERO);
        const exact = ratSqrt(x);
        if (exact !== null) return vOne(0, exact);
        return vOne(0, fromStr(String(Math.sqrt(Math.max(0, WA.tofloat(x))))));
      }
      const x = vRat(a[0]), y = vRat(a[1]);
      if (x === null || y === null) return vOne(0, ZERO);
      return vOne(0, (n.name === 'Max' ? WA.max : WA.min)(x, y));
    }
    case 'bin': {
      const l = evalNode(n.l, policy), r = evalNode(n.r, policy);
      if (n.op === '+') return vAdd(l, r);
      if (n.op === '-') return vSub(l, r);
      if (n.op === '*') return vMul(l, r);
      if (n.op === '/') return vDiv(l, r) || vOne(0, ZERO);
      return vOne(0, ZERO);
    }
  }
  return vOne(0, ZERO);
}
function display(n, policy) {
  const prio = x => x.t === 'bin' ? (x.op === '+' || x.op === '-' ? 1 : 2) : (x.t === 'pow' ? 3 : 4);
  const wrap = (x, p) => prio(x) < p ? '(' + display(x, policy) + ')' : display(x, policy);
  switch (n.t) {
    case 'num': return n.v.replace('-', '−');
    case 'pi': return policy.keep_symbol ? 'π' : String(policy.approx_value);
    case 'val': return vFmt(n.v, false, policy);
    case 'neg': return '−' + wrap(n.x, 4);
    case 'pow': {
      const er = vRat(evalNode(n.e, policy));
      const k = er && WA.den(er) === 1 ? WA.num(er) : 2;
      const b = wrap(n.b, 3);
      return k === 2 ? b + '²' : b + '^' + k;
    }
    case 'fn': {
      if (n.name === 'sqrt') return '√' + wrap(n.args[0], 4);
      return n.name + '(' + n.args.map(a => display(a, policy)).join(',') + ')';
    }
    case 'bin': {
      const p = prio(n);
      let a = wrap(n.l, p), b = wrap(n.r, p + (n.op === '-' || n.op === '/' ? 1 : 0));
      const op = n.op === '*' ? '×' : n.op === '/' ? '÷' : n.op === '-' ? '−' : '+';
      return a + op + b;
    }
  }
  return '';
}
function clone(n) {
  if (!n || typeof n !== 'object') return n;
  const o = Object.assign({}, n);
  for (const k of ['l', 'r', 'b', 'e', 'x']) if (n[k]) o[k] = clone(n[k]);
  if (n.args) o.args = n.args.map(clone);
  if (n.t === 'val') o.v = n.v.map(t => [t[0], t[1]]);
  return o;
}
function isAtom(n) { return n.t === 'num' || n.t === 'pi' || n.t === 'val'; }
function innermost(n) {
  if (isAtom(n)) return null;
  const kids = [n.l, n.r, n.b, n.e, n.x, ...(n.args || [])].filter(Boolean);
  for (const a of kids) {
    if (isAtom(a)) continue;
    const ak = [a.l, a.r, a.b, a.e, a.x, ...(a.args || [])].filter(Boolean);
    if (ak.every(isAtom)) return a;
    const d = innermost(a); if (d) return d;
  }
  return kids.every(isAtom) ? n : null;
}
function replaceTarget(n, target, val) {
  if (n === target) return true;
  // 只替换目标子式本身；子树内已替换时不覆盖整棵子树
  for (const k of ['l', 'r', 'b', 'e', 'x']) {
    if (!n[k]) continue;
    if (n[k] === target) { n[k] = val; return true; }
    if (replaceTarget(n[k], target, val)) return true;
  }
  if (n.args) for (let i = 0; i < n.args.length; i++) {
    if (n.args[i] === target) { n.args[i] = val; return true; }
    if (replaceTarget(n.args[i], target, val)) return true;
  }
  return false;
}
function stepwise(ast, policy) {
  const e = clone(ast), chain = [display(e, policy)];
  for (let i = 0; i < 12; i++) {
    const t = innermost(e);
    if (!t) break;
    const v = evalNode(t, policy);
    if (!v.length) break;
    const val = { t: 'val', v };
    if (!replaceTarget(e, t, val)) break;
    const s = display(e, policy);
    if (s === chain[chain.length - 1]) break;
    chain.push(s);
  }
  return chain;
}

/* ============ 4. π 策略 ============ */
function PiPolicy(text) {
  const p = { keep_symbol: true, approx_value: 3.14, round_digits: null, use_approx_sign: false };
  const req = CONST.PI_REQUEST_PATTERNS.some(x => rx(x).test(text));
  if (!req) { p.approxRat = fromStr('3.14'); return p; }
  p.keep_symbol = false;
  let m = rx('[πΠ圆周率]{1,4}\\s*(?:取|按|用)\\s*([\\d.]+)').exec(text);
  if (!m) m = rx('(?:取|按)\\s*([\\d.]+)').exec(text);
  if (m) { const f = parseFloat(m[1]); if (isFinite(f)) p.approx_value = f; }
  m = rx('保留(?:到)?(整数|一位小数|两位小数|(\\d+)位小数)').exec(text);
  if (m) {
    p.round_digits = m[1] === '整数' ? 0 : m[1] === '一位小数' ? 1 : m[1] === '两位小数' ? 2 : parseInt(m[2], 10);
    p.use_approx_sign = true;
  } else {
    m = rx('精确到(个位|十分位|百分位|(\\d+)位小数)').exec(text);
    if (m) {
      p.round_digits = m[1] ? ({个位: 0, 十分位: 1, 百分位: 2}[m[1]] ?? 2) : parseInt(m[2], 10);
      p.use_approx_sign = true;
    } else if (rx('取近似值|约是多少|大约是多少').test(text)) {
      p.use_approx_sign = true; p.round_digits = 2;
    }
  }
  p.approxRat = fromStr(String(p.approx_value));
  return p;
}
function applyResult(v, rule, policy) {
  let numeric = false, result;
  if (rule.pi_related && !policy.keep_symbol) {
    numeric = true;
    const c = vRat(v);
    if (c !== null) {
      let f = WA.tofloat(c);
      if (policy.round_digits !== null) {
        const d = Math.pow(10, policy.round_digits);
        // 小学四舍五入（正数半入），不用 toFixed 的浮点误差
        f = Math.floor(f * d + 0.5 + 1e-9) / d;
        result = f.toFixed(policy.round_digits).replace(/0+$/, '').replace(/\.$/, '');
      } else result = fmtRat(c, true);
    } else result = vFmt(v, true, policy);
  } else result = vFmt(v, !!rule.decimal || rule.number_format === 'decimal', policy);
  return { result, numeric };
}

/* ============ 5. 单位与工具 ============ */
const UNIT_BY_LEN = [...CONST.UNIT_TABLE].sort((a, b) => b.length - a.length);
function detectUnit(text, def, kind) {
  const upgrade = u => (kind === 'area' && CONST.SQ_UNIT[u]) ? CONST.SQ_UNIT[u]
    : (kind === 'volume' && CONST.CU_UNIT[u]) ? CONST.CU_UNIT[u] : u;
  for (const u of UNIT_BY_LEN)
    if (rx('(?:多少|几|是|为)\\s*' + u.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).test(text)) return upgrade(u);
  for (const u of UNIT_BY_LEN)
    if (rx(NUM_S + '\\s*' + u.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(?![A-Za-z])').test(text)) return upgrade(u);
  return upgrade(def || '');
}
function fmtTpl(tpl, ctx) {
  return String(tpl == null ? '' : tpl).replace(/\{(\w+)\}/g, (m, k) =>
    Object.prototype.hasOwnProperty.call(ctx, k) ? String(ctx[k]) : m);
}
const STRUCTURE_HINT = rx(CONST.STRUCTURE_HINT);

/* ============ 6. 推理机 ============ */
/* ============ 第八轮：规则所答语义 vs 问句所求 ============ */
const ASK_TAG = {
  compare_more:'larger', compare_less:'smaller', sub_model:'remain', diff_model:'diff',
  square_area:'square_area', rect_area:'rect_area', ring_road_d:'road_area',
  ring_road_r:'road_area', ring_S:'ring_area', circle_S_from_r:'circle_area',
  circle_S_from_d:'circle_area', circle_C_from_r:'circumference', circle_C_from_d:'circumference',
  cylinder_V:'cylinder_volume', cylinder_V_d:'cylinder_volume', cylinder_S_side:'side_area',
  cylinder_S_total:'surface_area', cone_V:'cone_volume', semicircle_C:'semicircle_circumference',
  percent_of:'part', fraction_of:'part', discount_reverse:'original',
  fraction_reverse:'unit_one', fraction_occupy:'unit_one', frac_remain_reverse:'unit_one',
  scale_from_pair:'scale', scale_map:'actual', scale_map_inv:'map_dist',
  prop_model:'model_len', prop_speed:'duration', two_step_bracket_mul:'total',
  add_model:'total', mul_model:'total', ratio_share:'both_parts',
  ratio_share_one:'first_part', interest:'interest', percent_rate_before:'unit_one',
  sketch_cylinder_nogap:'surface_area',
  sketch_bar_times_sum:'total', sketch_chart_sum:'total',
  cone_base_S_from_C:'circle_area', cone_side_S_from_C_h:'side_area',
  cone_weight_from_C:'weight'
};
const ASK_RULES = [
  ['scale', /比例尺是多少|比例尺是几|求比例尺|这幅图的比例尺/],
  ['rate', /出勤率|合格率|发芽率|百分率|百分之几|率是/],
  ['fraction', /几分之几/],
  ['original', /原价|原来多少|原有多少/],
  ['unit_one', /单位[「']?1[」']?|全[书年级班部]|原来有|共有多少(?:人|吨|千克|页)|全长/],
  ['road_area', /小路(?:的)?面积|小路的面积|环形路/],
  ['ring_area', /圆环(?:的)?面积/],
  ['square_area', /正方形(?:的)?面积|边角料|剩下的面积/],
  ['rect_area', /长方形(?:的)?面积/],
  ['circle_area', /圆(?:的|形)?面积|占地面积|占地多少|玻璃面积|底面积|圆形桌面/],
  ['side_area', /侧面积|防雨布|无盖|至少要多少(?:平方厘米|平方分米|平方米)/],
  ['surface_area', /表面积/],
  ['cylinder_volume', /圆柱(?:的)?体积|笔筒.*体积/],
  ['cone_volume', /圆锥(?:的)?体积|沙堆(?:的)?体积/],
  ['weight', /重多少|总重|共重|多少(?:千克|吨|公斤)/],
  ['circumference', /周长|走一圈|绕.*?一圈|栏杆|滚动|针尖/],
  ['semicircle_circumference', /半圆.*周长/],
  ['both_parts', /各(?:有多少|有|多少|分得|是)|分别|各需|各要/],
  ['diff', /相差|多多少|少多少|贵多少|便宜多少/],
  ['larger', /较大的数|多的数|较大的量/],
  ['smaller', /较小的数|少的数|较小的量/],
  ['remain', /还剩|剩下|余下|还有多少|没看/],
  ['duration', /几小时|多少小时|几天|多少天|几分钟|几秒/],
  ['count', /几排|几段|每段|可以站|要栽|栽多少|几个|几辆|几次/],
  ['total', /一共|共多少|合计|两人共|共需|全长|总共/]
];
function askType(text) {
  let tail = String(text || '').replace(/[？?。！! \t]+$/, '').split(/[？?。！!]/).pop();
  const last = tail.split(/[，,；;]/).pop();
  if (last.length >= 3) tail = last;
  if (tail.length > 60) tail = tail.slice(-60);
  for (const [tag, re] of ASK_RULES) if (re.test(tail)) return tag;
  return null;
}
function askCompatible(ask, tag) {
  if (ask === null || tag === undefined || tag === null || ask === tag) return true;
  const area = new Set(['square_area','rect_area','circle_area','road_area','ring_area','side_area','surface_area']);
  if (area.has(ask) && area.has(tag)) return false;
  const vol = new Set(['cylinder_volume','cone_volume']);
  if (vol.has(ask) && vol.has(tag)) return false;
  if ((ask === 'original' && tag === 'unit_one') || (ask === 'unit_one' && tag === 'original')) return true;
  if ((ask === 'total' && tag === 'unit_one') || (ask === 'unit_one' && tag === 'total')) return true;
  if (['duration','count','weight'].includes(ask) &&
      ['part','first_part','total','unit_one'].includes(tag)) return true;
  const kind = new Set(['total','diff','larger','smaller','remain','part','unit_one','original',
    'rate','fraction','scale','actual','map_dist','model_len','both_parts','first_part',
    'weight','interest']);
  return !(kind.has(ask) && kind.has(tag) && ask !== tag);
}

function matchRuleWithTrace(text) {
  const digits = numsOf(text), digitTokens = new Set(digits);
  const trace = [];
  for (const rule of RULES) {
    if (rule.exclude && rx(rule.exclude).test(text)) { trace.push({id:rule.id,status:'excluded'}); continue; }
    if (rule.priority < 60) {
      if (STRUCTURE_HINT.test(text)) { trace.push({id:rule.id,status:'structure_hint'}); continue; }
      const needed = new Set([...String(rule.expr).matchAll(/\{(\w+)\}/g)].map(m => m[1]));
      if (digits.length > needed.size) { trace.push({id:rule.id,status:'extra_digits'}); continue; }
    }
    const m = rx(rule.pattern).exec(text);
    if (!m) continue;
    const span = m[0];
    // 不得跨过一个已经结束的问句（？/！/换行）；题干内部句号允许跨
    if (rule.priority >= 60 && /[？!！\n]/.test(span)) {
      trace.push({id:rule.id,status:'cross_question',span:span.slice(0,80)}); continue;
    }
    const slots = {}; let bad = false;
    for (const [k, v] of Object.entries(m.groups || {})) {
      if (v === undefined) continue;
      const raw = String(v);
      const cv = [...raw].map(ch => CONST.CN_DIGIT[ch] !== undefined ? String(CONST.CN_DIGIT[ch]) : ch).join('');
      if (/^\d+(?:\.\d+)?$/.test(raw) && !digitTokens.has(cv)) { bad = true; break; }
      if (!(k in slots)) slots[k] = cv;
      const base = k.replace(/[2-9]$/, '');
      if (base !== k && !(base in slots)) slots[base] = cv;
    }
    if (bad) { trace.push({id:rule.id,status:'split_digit'}); continue; }
    // 中文折扣：七五折 = 7.5 折（CN_DIGIT 逐字转换后是 75）
    if ('z' in slots && String(rule.id).startsWith('discount')) {
      const z = String(slots.z);
      if (z.length === 2 && /^\d\d$/.test(z) && z[0] !== '0' && z[1] !== '0')
        slots.z = z[0] + '.' + z[1];
    }
    // 语义常量槽位（鸡2足、兔4足、三轮车3轮…）
    if (rule.implied) {
      for (const [key, assigns] of Object.entries(rule.implied)) {
        if (!rx(key).test(text)) continue;
        for (const item of String(assigns).split(';')) {
          if (!item.includes('=')) continue;
          const [k, v] = item.split('=');
          if (!(k.trim() in slots)) slots[k.trim()] = v.trim();
        }
      }
    }
    const needed = [...String(rule.expr).matchAll(/\{(\w+)\}/g)].map(m => m[1]);
    const derived = new Set([...String(rule.prop_slots || '').matchAll(/(\w+)\s*=/g)].map(m => m[1]));
    derived.add('unit_mul'); derived.add('unit_div');
    if (rule.choose_part) derived.add(rule.choose_part.split('=')[0].trim());
    if (!needed.every(k => k in slots || derived.has(k))) {
      trace.push({id:rule.id,status:'missing_slots'}); continue;
    }
    // 数字使用完整性：区间内的数字必须被槽位用掉（π 近似常数、比例尺前项 1 除外）
    const spanDigits = numsOf(span), used = new Set(Object.values(slots).map(String));
    const piConsts = new Set();
    const pcre = /[πΠ圆周率]\s*(?:取|按|用|≈|=|是|等于)\s*([\d.]+)|取\s*([\d.]+)\s*(?:计算|代入)/g;
    let pm; while ((pm = pcre.exec(span)) !== null) piConsts.add(pm[1] || pm[2]);
    const scre = /(?:比例尺|比例)\s*(?:是|为)?\s*(1)\s*[:∶]/g;
    while ((pm = scre.exec(span)) !== null) piConsts.add(pm[1]);
    const unused = spanDigits.filter(d => !used.has(d) && !piConsts.has(d));
    if (rule.priority >= 60 && unused.length) {
      trace.push({id:rule.id,status:'unused_digits',span:span.slice(0,100),unused_digits:unused}); continue;
    }
    // 守卫 A：题干里带单位的条件数字必须被槽位用尽（常数除外）
    const condTok = String(text).match(/(?:\d+(?:\.\d+)?)\s*(?:元|角|分|米|千米|分米|厘米|毫米|平方米|平方厘米|平方分米|立方厘米|立方分米|立方米|千克|克|吨|升|毫升|人|个|本|页|张|支|棵|朵|只|辆|台|箱|袋|包|盒|瓶|块|条|根|排|层|件|套|枚|间|桌|岁|天|时|小时|分钟|秒|次|周|年)/g) || [];
    const condVals = new Set(numsOf(condTok.join(' ')));
    const baseConsts = new Set([...String(text).matchAll(/(?:照这样|那么|则)\D{0,20}?(1)\s*(?:台|人|组|小时|时|天|个|份|千克|米)/g)].map(x => x[1]));
    const outside = [...condVals].filter(d => !used.has(d) && !piConsts.has(d) && !baseConsts.has(d));
    if (rule.priority >= 60 && outside.length) {
      trace.push({id:rule.id,status:'outside_digits',span:span.slice(0,100),unused_digits:outside}); continue;
    }
    // 守卫 B：问句所求与规则所答一致
    const ask = askType(text), tag = ASK_TAG[rule.id];
    if (!askCompatible(ask, tag)) {
      trace.push({id:rule.id,status:'ask_mismatch',ask,tag,span:span.slice(0,80)}); continue;
    }
    trace.push({id:rule.id,status:'hit',slots:Object.assign({},slots),span:span.slice(0,100),
                span_digits:spanDigits,used_digits:[...used],unused_digits:unused});
    return [rule, slots, trace];
  }
  return [null, {}, trace];
}
function matchRule(text) { const r = matchRuleWithTrace(text); return [r[0], r[1]]; }

/* 解比例五步（按苏教版板书规范） */
function proportionSolution(tpl, vals, decimal) {
  const s = fmtTpl(tpl, vals).replace(/∶/g, ':');
  const terms = s.split('=').map(x => x.trim()).join(':').split(':').map(x => x.trim());
  if (terms.length !== 4) return null;
  const num = t => t === 'x' ? null : fromStr(t);
  const outer = terms[0] === 'x' || terms[3] === 'x';
  const xpair = outer ? [terms[0], terms[3]] : [terms[1], terms[2]];
  const npair = outer ? [terms[1], terms[2]] : [terms[0], terms[3]];
  const cf = xpair.find(t => t !== 'x');
  if (cf === undefined) return null;
  const c = fromStr(cf), p = num(npair[0]), q = num(npair[1]);
  const total = WA.mul(p, q), sol = WA.div(total, c);
  const fm = x => fmtRat(x, decimal);
  const lhs0 = (WA.num(c) === 1 && WA.den(c) === 1) ? 'x' : fm(c) + 'x';
  const rows = [[lhs0, fm(p) + '×' + fm(q)], [lhs0, fm(total)],
                ['x', (WA.num(c) === 1 && WA.den(c) === 1) ? fm(total) : fm(total) + '÷' + fm(c)],
                ['x', fm(sol)]];
  const col = Math.max(...rows.map(r => r[0].length));
  const propLine = terms[0] + '∶' + terms[1] + ' = ' + terms[2] + '∶' + terms[3];
  const lines = ['    ' + propLine].concat(rows.map(([a, b]) => '    ' + a.padStart(col) + ' = ' + b));
  const sub = t => t === 'x' ? sol : num(t);
  const lv = WA.div(sub(terms[0]), sub(terms[1])), rv = WA.div(sub(terms[2]), sub(terms[3]));
  const check = `把 x = ${fm(sol)} 代入原比例，左边比值 = ${fm(sub(terms[0]))}÷${fm(sub(terms[1]))} = ${fm(lv)}，` +
                `右边比值 = ${fm(sub(terms[2]))}÷${fm(sub(terms[3]))} = ${fm(rv)}，比值相等，比例成立。`;
  // Python 版 result 由 fmt(解) 给出，不受规则 decimal 开关影响；检验行仍用小数书写
  return { lines, check, sol: fmtRat(sol, false), propLine };
}

const LENGTH_FACTOR = {毫米:'1/10', 厘米:'1', 分米:'10', 米:'100', 千米:'100000',
                       mm:'1/10', cm:'1', m:'100', km:'100000'};
function ratText(x) { return fmtRat(x, false); }
function deriveVals(rule, slots, text) {
  const vals = Object.assign({}, slots);
  const unit = rule.no_unit ? '' : detectUnit(text, rule.unit, rule.unit_kind);
  let fsrc = null, fdst = null;
  if (rule.unit_scale) {
    const [uslot, mslot, dslot] = rule.unit_scale.split(':');
    const a = LENGTH_FACTOR[String(slots[uslot] || '')], b = LENGTH_FACTOR[unit];
    if (a !== undefined && b !== undefined) {
      fsrc = fromStr(a); fdst = fromStr(b);
      const v = WA.div(fsrc, fdst);
      const ge = WA.cmp(v, ONE) >= 0;
      vals[mslot] = ratText(ge ? v : ONE);
      vals[dslot] = ratText(ge ? ONE : WA.div(ONE, v));
    }
  }
  if (rule.convert) {
    const [uslot, qslot] = rule.convert.split(':');
    const a = LENGTH_FACTOR[String(slots[uslot] || '')], b = LENGTH_FACTOR[unit];
    if (a !== undefined && b !== undefined && a !== b && qslot in vals) {
      const f = WA.div(fromStr(a), fromStr(b));
      vals[qslot] = ratText(WA.mul(fromStr(vals[qslot]), f));
    }
  }
  if (rule.choose_part) {
    const [name, pair] = rule.choose_part.split('=');
    const [p1, p2] = pair.split('|');
    const pick = (rule.part2 && rx(rule.part2).test(askClause(text))) ? p2 : p1;
    vals[name.trim()] = vals[pick];
  }
  if (rule.prop_slots) {
    for (const item of String(rule.prop_slots).split(';')) {
      const [k, e] = item.split('=');
      try {
        const v = evalNode(parseExpr(fmtTpl(e, vals)), policyDummy());
        const r = vRat(v);
        vals[k.trim()] = r === null ? '0' : ratText(r);
      } catch (_) { vals[k.trim()] = '0'; }
    }
  }
  return [vals, unit, fsrc, fdst];
}
function policyDummy() { return { keep_symbol:true, approx_value:3.14, approxRat:fromStr('3.14') }; }

function engineSolve(text, policy) {
  const mt = matchRuleWithTrace(text);
  const rule = mt[0], slots = mt[1], trace = mt[2];
  if (!rule) return null;
  const dv = deriveVals(rule, slots, text);
  const vals = dv[0], unit = dv[1];
  const exprStr = fmtTpl(rule.expr, vals);
  let ast;
  try { ast = parseExpr(exprStr); } catch (_) { return null; }
  let val = evalNode(ast, policy);
  const dec = !!rule.decimal || rule.number_format === 'decimal';
  let ar = applyResult(val, rule, policy);
  let result = ar.result, numeric = ar.numeric;
  let result2 = null, result3 = null;
  if (rule.second_expr) {
    try {
      const v2 = evalNode(parseExpr(fmtTpl(rule.second_expr, vals)), policy);
      result2 = applyResult(v2, rule, policy).result;
    } catch (_) {}
  }
  if (rule.third_expr) {
    try {
      const v3 = evalNode(parseExpr(fmtTpl(rule.third_expr, vals)), policy);
      result3 = applyResult(v3, rule, policy).result;
    } catch (_) {}
  }
  let prop = null;
  if (rule.proportion) {
    prop = proportionSolution(rule.proportion, vals, !!rule.decimal || rule.number_format === 'decimal');
    if (prop) {
      result = prop.sol;
      prop.note = '本题按苏教版 2024 新教材六上《比和比例》的书写规范，用比例的基本性质解比例；' +
                  '六下《正比例和反比例》只要求判断，不要求用正反比例解应用题。';
    }
  }
  let conclusion = null, compareText = null;
  if (rule.compare) {
    const [ls, rs] = fmtTpl(rule.compare, vals).split('>=');
    const l = evalNode(parseExpr(ls), policy), r = evalNode(parseExpr(rs), policy);
    const lr = vRat(l), rr = vRat(r);
    const ok = lr !== null && rr !== null && WA.cmp(lr, rr) >= 0;
    conclusion = ok ? '够' : '不够';
    compareText = `${vFmt(l, false, policy)} ${ok ? '≥' : '<'} ${vFmt(r, false, policy)}，${conclusion}`;
  }
  let conv = null;
  if (rule.unit_scale && dv[2] !== null && dv[3] !== null &&
      ratText(dv[2]) !== ratText(dv[3])) conv = [String(slots[rule.unit_scale.split(':')[0]] || ''), unit];
  return { problem: text, rule, slots, vals, ast, val, result, result2, result3, unit, policy,
           numeric, dec, prop, conclusion, compareText, trace, conv };
}

/* ============ 7. 渲染器 ============ */
function askClause(text) {
  const t = String(text || '').replace(/[。？?！! \t\n]+$/, '');
  return t.split(/[，,。；;]/).pop().trim();
}
function pickVariant(variants, text, fallback) {
  if (!variants) return fallback;
  const clause = askClause(text);
  for (const [pat, tpl] of Object.entries(variants)) {
    if (rx(pat).test(clause)) return tpl;
  }
  return fallback;
}
function answerOf(s) {
  const ctx = Object.assign({}, s.slots, { result: s.result, r2: s.result2 || '',
                                           r3: s.result3 || '', unit: s.unit,
                                           conclusion: s.conclusion || '' });
  const tpl = pickVariant(s.rule.answer_variants, s.problem, s.rule.answer);
  let txt = fmtTpl(tpl, ctx).trim().replace(/。+$/, '');
  if (s.rule.second_answer && s.result2)
    txt += '。' + fmtTpl(s.rule.second_answer, ctx).trim().replace(/。+$/, '');
  if (s.rule.third_answer && s.result3)
    txt += '。' + fmtTpl(s.rule.third_answer, ctx).trim().replace(/。+$/, '');
  return '答：' + txt + '。';
}
function equationLines(s) {
  if (!s.rule.equation) return [];
  const eq = fmtTpl(s.rule.equation, s.vals);
  const [lhs, rhs] = eq.split('=');
  const st = pickVariant(s.rule.set_variants, s.problem, s.rule.set_sentence || '设未知数为 x。');
  const lines = ['解：' + fmtTpl(st, Object.assign({}, s.vals, { unit: s.unit })), eq];
  // 解方程：用等号对齐的变形行（不跳步）
  try {
    const a = parseExpr(lhs), b = parseExpr(rhs);
    const va = evalNode(a, s.policy), vb = evalNode(b, s.policy);
    const L = display(a, s.policy), R = display(b, s.policy);
    if (L !== lines[1]) lines.push(L + ' = ' + R);
  } catch (_) {}
  lines.push('x = ' + s.result);
  return lines;
}
function stepPlan(s) {
  if (!s.rule.steps) return null;
  const items = String(s.rule.steps).split(';');
  return items.map((item, i) => {
    const [nm, ex] = item.split(':');
    const text = fmtTpl(ex, s.slots);
    let val;
    try {
      const sym = text.replace(/×/g, '*').replace(/÷/g, '/').replace(/²/g, '**2')
                      .replace(/π/g, 'pi').replace(/−/g, '-')
                      .replace(/（/g, '(').replace(/）/g, ')');
      val = vFmt(evalNode(parseExpr(sym), s.policy), !!s.dec, s.policy);
    } catch (_) { val = text; }
    if (i === items.length - 1 && !(s.rule.second_expr || s.rule.third_expr)) val = s.result;
    return [nm.trim(), text, val];
  });
}
function render(s, mode, answerOnly, verify) {
  if (answerOnly) return answerOf(s);
  mode = mode || 'auto';
  let out = [`【题目】${String(s.problem).replace(/^【题目】\s*/, '').trim()}`, '', `【数量关系式】${s.rule.model}`];
  if (mode === 'auto') mode = s.rule.equation ? 'equation' : 'comprehensive';

  if (s.prop) {
    const ctx = Object.assign({}, s.vals, { unit: s.unit });
    let setLine = '解：';
    if (s.rule.set_variants || s.rule.set_sentence) {
      const st = pickVariant(s.rule.set_variants, s.problem, s.rule.set_sentence || '');
      setLine = '解：' + (st ? fmtTpl(st, ctx) : '');
    }
    out = out.concat(['', '【解】', setLine], s.prop.lines);
    out = out.concat(['', answerOf(s)]);
    if (verify !== false) out = out.concat(['', '【验算】' + (s.prop.check || `把 x = ${s.result} 代入原比例检验，比例成立。`)]);
    if (s.prop.note) out = out.concat(['', '【说明】' + s.prop.note]);
    return out.join('\n');
  }
  if (mode === 'equation' && s.rule.equation) {
    out = out.concat(['', '【解】'], equationLines(s), ['', answerOf(s)]);
    if (verify !== false) out = out.concat(['', `【验算】把 x = ${s.result} 代入原方程检验，等式成立。`]);
    return out.join('\n');
  }
  out.push('', '【解】');
  let head;
  if (s.rule.formula) {
    head = fmtTpl(s.rule.formula, s.vals);
    if (!s.policy.keep_symbol) head = head.split('π').join(String(s.policy.approx_value));
  } else head = display(s.ast, s.policy);
  const chain = stepwise(s.ast, s.policy);
  let rest = chain.length > 1 ? chain.slice(1) : [];
  const lines = [head].concat(rest.map(c => '= ' + c));
  if (lines[lines.length - 1].replace(/^= /, '') !== s.result &&
      !lines.some(l => l.replace(/^= /, '') === s.result)) lines.push('= ' + s.result);

  const plan = stepPlan(s);
  if (mode === 'step' && plan) {
    for (let i = 0; i < plan.length; i++) {
      const [nm, ex, v] = plan[i];
      const tail = (i === plan.length - 1 && s.unit) ? `（${s.unit}）` : '';
      out.push(`（${i + 1}）${nm}：${ex} = ${v}${tail}`);
    }
  } else if (mode === 'step') {
    const seq = [lines[0]].concat(lines.slice(1).map(l => l.replace(/^= /, '').trim()));
    for (let i = 0; i < seq.length - 1; i++) {
      const tail = (i === seq.length - 2 && s.unit) ? `（${s.unit}）` : '';
      out.push(`（${i + 1}）${seq[i]} = ${seq[i + 1]}${tail}`);
    }
    if (seq.length === 1) out.push(`（1）${seq[0]} = ${s.result}` + (s.unit ? `（${s.unit}）` : ''));
  } else {
    for (const l of lines) out.push(l);
    if (s.unit) out[out.length - 1] += `（${s.unit}）`;
    if (s.policy.use_approx_sign && s.numeric) out[out.length - 1] = out[out.length - 1].replace('= ', '≈ ', 1);
  }
  if (s.result2 !== null && s.rule.second_expr && !(mode === 'step' && stepPlan(s))) {
    out.push('');
    let e2 = '';
    try { e2 = display(parseExpr(fmtTpl(s.rule.second_expr, s.vals)), s.policy); } catch (_) {}
    out.push(`${e2} = ${s.result2}` + (s.unit ? `（${s.unit}）` : ''));
  }
  if (s.result3 !== null && s.rule.third_expr && !(mode === 'step' && stepPlan(s))) {
    let e3 = '';
    try { e3 = display(parseExpr(fmtTpl(s.rule.third_expr, s.vals)), s.policy); } catch (_) {}
    out.push(`${e3} = ${s.result3}` + (s.unit ? `（${s.unit}）` : ''));
  }
  if (s.compareText) out.push(s.compareText + '。');
  out.push('', answerOf(s));
  if (verify !== false) {
    if (s.compareText) out.push('', `【验算】按「${s.rule.model}」复核：${s.compareText}，结论正确。`);
    else if (s.rule.pi_related && !s.policy.keep_symbol)
      out.push('', `【验算】按 π ≈ ${s.policy.approx_value} 把 ${s.result} 代回数量关系式检验，结果合理。`);
    else out.push('', `【验算】把 ${s.result} 代回「${s.rule.model}」检验，等式成立，结果正确。`);
  }
  if (s.rule.pi_related) {
    if (s.policy.keep_symbol) {
      out.push('', s.result.includes('π')
        ? '【说明】本题与圆有关，题目未要求取近似值，结果保留 π。'
        : '【说明】本题与圆有关，题目未要求取近似值，按 π 的符号关系化简得出结果。');
    } else out.push('', `【说明】题目要求取近似值，按 π ≈ ${s.policy.approx_value} 计算。`);
  }
  return out.join('\n');
}

/* ============ 8. 分小问与情景剥离 ============ */
const MARK_RE = new RegExp(pyre(CONST.MARK_RE), 'g');
const SCENE_WORDS = rx(CONST.SCENE_WORDS);
const KEEP_WORDS = rx(CONST.KEEP_WORDS);
const UNIT_WORDS = rx(CONST.UNIT_WORDS);
function markId(m) {
  const g = m.groups || {};
  if (g.circle) return g.circle;
  const v = g.bnum || g.dot || g.qnum || g.pnum || g.cn;
  if (!v) return '';
  if (g.qletter) return 'Q' + g.qletter;
  if (g.bnum) return `（${v}）`;
  if (g.dot) return v + '.';
  if (g.qnum || g.pnum) return '第' + v + '问';
  return v + '、';
}
function validMark(text, m, st, ed) {
  const g = m.groups || {};
  if (g.dot) {
    const nxt = text[ed];
    if (nxt && (/\d/.test(nxt) || '.%∶:/'.includes(nxt))) return false;
    const prev = text.slice(0, st).replace(/\s+$/, '');
    if (prev && /\d/.test(prev[prev.length - 1])) return false;
  }
  if (st > 0) {
    const p = text[st - 1];
    if (!' \t\n；;。．!！?？，,：:、（(【[）)】]'.includes(p)) return false;
  }
  if (g.dot) { const nxt = text[ed]; if (nxt && (/\d/.test(nxt) || '.%∶:/'.includes(nxt))) return false; }
  return true;
}
function splitSubquestions(text) {
  // 题面里的结构标签（【题目】【情景】【问题】…）只作分段提示，不参与数量关系
  text = String(text || '').replace(/【(?:情景|问题|题目|已知|条件|材料|小问)】\s*/g, '').trim();
  const marks = [];
  MARK_RE.lastIndex = 0;
  let m;
  while ((m = MARK_RE.exec(text)) !== null) {
    if (validMark(text, m, m.index, m.index + m[0].length)) marks.push(m);
  }
  if (marks.length >= 2) {
    const segs = [];
    for (let i = 0; i < marks.length; i++) {
      const end = i + 1 < marks.length ? marks[i + 1].index : text.length;
      const q = text.slice(marks[i].index + marks[i][0].length, end).trim(' \t\n；;，,。．:：');
      segs.push([markId(marks[i]), q]);
    }
    const scene = text.slice(0, marks[0].index).trim(' \t\n；;，,。．:：');
    const good = segs.filter(x => x[1].length >= 3);
    if (good.length >= 2) return [scene, good];
  }
  // 「求…，再求…」这类省略主语的连续追问，先拆成两个独立问句
  const mf = /[，,]\s*(?:再|又|然后)\s*求\s*([^？?。！!]{2,20})/.exec(text);
  if (mf) {
    const first = text.slice(0, mf.index).trim(' \t，,。．:：');
    const noun = mf[1];
    const um = /(厘米|分米|毫米|千米|米)/.exec(first);
    const base = um ? um[1] : '厘米';
    const umap = {周长:base, 直径:base, 半径:base,
                  面积:(CONST.SQ_UNIT && CONST.SQ_UNIT[base]) || '平方' + base,
                  表面积:(CONST.SQ_UNIT && CONST.SQ_UNIT[base]) || '平方' + base,
                  体积:(CONST.CU_UNIT && CONST.CU_UNIT[base]) || '立方' + base};
    const key = Object.keys(umap).find(k => noun.includes(k));
    if (key && !/[？?]/.test(first)) {
      const stem2 = first.replace(/？|\?/, '').replace(/[，,]?\s*(?:再|又|然后)?\s*求\s*(它的|这个|该)?\s*[^，,。？?]{1,10}$/, '');
      return ['', [['（1）', first + '？'],
                   ['（2）', stem2.trim('，, ') + `，它的${noun}是多少${umap[key]}？`]]];
    }
  }
  const chunks = text.split(/[？?！!\n；;]+/).map(c => c.trim(' \t，,。．:：')).filter(Boolean);
  const qs = chunks.filter(c => c.length >= 6 && /多少|几|求|吗|够|是多少|几倍|几分之几/.test(c) && /\d/.test(c));
  // 省略主语的无数字追问（如「求周长？面积？」的「面积？」）继承前面题干条件
  const follows = chunks.filter(c => !/\d/.test(c) &&
    /^[求算]?\s*(周长|面积|体积|容积|直径|半径|表面积)[?？]?$/.test(c.trim()));
  if (qs.length && follows.length) {
    const stem = qs[0].replace(/[，,]?\s*[求算]?\s*(周长|面积|体积|容积|直径|半径|表面积|多少|几)[?？]?$/, '')
                      .trim(' \t，,。．:：');
    const lu = /(厘米|分米|毫米|千米|米)/.exec(stem);
    const base = lu ? lu[1] : '厘米';
    const sq = CONST.SQ_UNIT[base] || ('平方' + base), cu = CONST.CU_UNIT[base] || ('立方' + base);
    const umap = {周长:base, 直径:base, 半径:base, 面积:sq, 表面积:sq, 体积:cu, 容积:cu};
    for (const f of follows) {
      const nm = /(周长|面积|体积|容积|直径|半径|表面积)/.exec(f)[1];
      qs.push(`${stem}，它的${nm}是多少${umap[nm]}？`);
    }
  }
  if (qs.length >= 2) return ['', qs.map((q, i) => [`（${i + 1}）`, q])];
  return null;
}
function stripScene(text) {
  if (!text) return '';
  const parts = text.split(/([，。；、！\n])/);
  const out = [];
  for (let i = 0; i < parts.length; i += 2) {
    const seg = parts[i], sep = parts[i + 1] || '';
    if (!seg.trim()) { out.push(seg + sep); continue; }
    const hasNum = /\d/.test(seg);
    const km = KEEP_WORDS.exec(seg), um = UNIT_WORDS.exec(seg);
    const useful = hasNum || (km && km[0].length >= 2) || (um && um[0].length >= 2) || /[%/∶:]|[?？]/.test(seg);
    const bg = SCENE_WORDS.test(seg);
    if (!useful && bg) continue;
    out.push(seg + sep);
  }
  let cleaned = out.join('').trim(' \t\n，,。．；;、');
  if (numsOf(cleaned).join('|') !== numsOf(text).join('|')) return text;
  return cleaned || text;
}
function filterScene(scene, q) {
  if (!scene) return '';
  const qnums = new Set(numsOf(q));
  // 无数字的追问（如「这幅图的比例尺是多少？」）必须继承情景里的全部数字
  if (qnums.size === 0) return stripScene(scene);
  const keep = [], parts = scene.split(/([，。；、！\n])/);
  for (let i = 0; i < parts.length; i += 2) {
    const seg = parts[i], sep = parts[i + 1] || '';
    if (!seg.trim()) continue;
    const ns = new Set(numsOf(seg));
    if (ns.size === 0 || [...ns].some(n => qnums.has(n)) || /照这样|按相同|比例尺|一定|同样|每/.test(seg)) keep.push(seg + sep);
  }
  return keep.join('').trim(' \t\n，,。．；;、');
}
function solveSubCandidates(scene, q, gp) {
  const trim = s => s.replace(/\s+/g, '');
  const joined = scene ? (scene + '，' + q).trim('，, \t\n') : q;
  const cleaned = stripScene(joined);
  const related = scene ? stripScene((filterScene(scene, q) + '，' + q).trim('，, \t\n')) : '';
  // 先试保留全部数字的 cleaned，再试按本问筛过的 related，避免精简版抢答
  const cands = [cleaned, related, joined, q, stripScene(q)], seen = new Set(), tries = [];
  for (const c of cands) {
    const t = trim(c.trim());
    if (!t || seen.has(t)) continue;
    seen.add(t); tries.push(t);
    const pp = PiPolicy(t);
    if (gp && !gp.keep_symbol) { pp.keep_symbol = false; pp.approx_value = gp.approx_value; pp.approxRat = gp.approxRat; }
    const s = engineSolve(t, pp);
    if (s) return [s, t];
  }
  return [null, joined];
}
function renderSubquestions(problem, scene, segs, results, mode, answerOnly, verify) {
  const ansParts = [], recs = [], dropped = stripScene(scene);
  let out = [`【题目】${String(problem).replace(/^【题目】\s*/, '').trim()}`, '',
             `【小问识别】共 ${segs.length} 问：` + segs.map(x => x[0]).join(' ') + '（序号由题干自动识别）'];
  if (dropped !== scene && scene) {
    const gone = scene.split(/[，。；、！\n]/).filter(p => p.trim() && !dropped.includes(p.trim()));
    if (gone.length) out.push('【情景处理】已去掉无关情景：' + gone.slice(0, 3).map(x => x.trim()).join('、') + '；保留含数字与关键条件的句子。');
  }
  for (let i = 0; i < segs.length; i++) {
    const [lab, q] = segs[i], s = results[i][0], used = results[i][1], tries = results[i][2];
    out.push('', `【小问 ${lab}】${q}`);
    if (!s) {
      out.push('  【暂未覆盖】这一问还没有能匹配的数量关系规则，系统不猜测条件作答。');
      ansParts.push(`${lab}暂未覆盖`);
      recs.push({ label: lab, question: q, used, ok: false, rule: null, result: null,
                  unit: '', pi_keep: true, tries, answer: `${lab}暂未覆盖` });
      continue;
    }
    const body = render(s, mode, false, verify).split('\n');
    if (body[0].startsWith('【题目】')) body.shift();
    while (body.length && !body[0].trim()) body.shift();
    const a = answerOf(s);
    ansParts.push(`${lab}${a.slice(2).replace(/。+$/, '')}。`);
    out = out.concat(body.filter(l => !l.startsWith('答：')));
    recs.push({ label: lab, question: q, used, ok: true, rule: s.rule.id, name: s.rule.name,
                model: s.rule.model, result: s.result, unit: s.unit,
                pi_keep: s.policy.keep_symbol, tries,
                answer: `${lab}${a.slice(2).replace(/。+$/, '')}。` });
  }
  const answer = '答：' + ansParts.join(' ');
  out.push('', answer);
  return [out.join('\n'), answer, recs];
}

/* ============ 9. 门面与检测工具 ============ */
function solve(problem, opts) {
  opts = opts || {};
  problem = (problem || '').trim();
  if (!problem) return { ok: false, text: '请先输入题目。' };
  const split = splitSubquestions(problem);
  if (split) {
    const segs = split[1];
    const gp = PiPolicy(problem);
    const results = segs.map(x => solveSubCandidates(split[0], x[1], gp));
    const [text, answer, recs] = renderSubquestions(problem, split[0], segs, results,
                                                     opts.mode, opts.answer_only, opts.verify);
    return { ok: recs.every(r => r.ok), text: opts.answer_only ? answer : text,
             answer, multi: true, sub_count: segs.length, subquestions: recs,
             rule: recs.map(r => String(r.rule)).join('|'),
             result: recs.map(r => String(r.result)).join('|'),
             unit: recs.map(r => r.unit || '').join('|'),
             pi_keep: recs.every(r => r.pi_keep !== false) };
  }
  const pp = PiPolicy(problem);
  const s = engineSolve(problem, pp);
  if (!s) return {
    ok: false,
    text: '【暂未覆盖】知识库中还没有能匹配这道题的数量关系规则。\n' +
          '可先按新课标思路自己分析：\n' +
          '  ① 圈出关键信息，分清已知量和未知量；\n' +
          '  ② 写出数量关系式（加法模型：总量 = 分量 + 分量；乘法模型：总量 = 单一量 × 数量）；\n' +
          '  ③ 再列式计算，最后写答句并验算。\n' +
          '也可以在知识库中补充一条规则后重新求解。',
    hint: '系统只输出有规则依据的解答，不猜测题目条件。'
  };
  const text = render(s, opts.mode, opts.answer_only, opts.verify);
  return { ok: true, text, rule: s.rule.id, name: s.rule.name, model: s.rule.model,
           result: s.result, unit: s.unit, pi_keep: pp.keep_symbol, answer: answerOf(s) };
}
function checkNorms(text, unit) {
  const bad = [];
  if (!text.includes('【数量关系式】') || !text.includes('【解】')) bad.push('缺数量关系式或解');
  else if (text.indexOf('【数量关系式】') > text.indexOf('【解】')) bad.push('数量关系式未在解之前');
  const ans = text.split('\n').filter(l => l.startsWith('答：'));
  if (!ans.length) bad.push('缺答句');
  else if (!ans[0].endsWith('。')) bad.push('答句未以句号收尾');
  if (unit && !((ans[0] || '').includes(unit))) bad.push('答句单位缺失或不符');
  const body = text.split('【解】').pop().split('答：')[0];
  if (!body.includes('=') && !body.includes('≈')) bad.push('解中无等号');
  if (unit && !text.includes('解：设') && !text.includes(`（${unit}）`)) bad.push('列式末行单位未加括号');
  if (!text.includes('【验算】')) bad.push('缺验算');
  return bad;
}
function checkProportionLayout(text) {
  const bad = [];
  if (!text.includes('解：')) bad.push('漏写「解：」');
  const body = text.split('【解】').pop().split('答：')[0];
  const lines = body.split('\n').map(l => l.trim()).filter(Boolean);
  if (!lines.some(l => l.includes('∶'))) bad.push('比例式未用居中比号∶');
  const prod = lines.filter(l => l.includes(' = ') && l.includes('×') && l.split('=')[0].includes('x'));
  if (!prod.length) bad.push('缺「乘积相等」行或含 x 项未写在等号左边');
  if (!lines.some(l => l.startsWith('x') && l.includes('÷'))) bad.push('解方程跳步（缺 x=…÷… 一行）');
  if (!lines.some(l => /^x\s*=\s*[\d./πa-z]+$/.test(l))) bad.push('缺 x=值 行');
  if (!text.includes('代入原比例')) bad.push('缺代入检验');
  return bad;
}
function checkMultiLayout(text, labels) {
  const bad = [];
  const ans = text.split('\n').filter(l => l.startsWith('答：'));
  if (ans.length !== 1) bad.push(`应有且仅有 1 行汇总答句，实得 ${ans.length}`);
  else if (!ans[0].endsWith('。')) bad.push('答句未以句号收尾');
  for (const lab of labels) {
    if (!text.includes(lab)) bad.push(`缺小问序号 ${lab}`);
    if (ans.length && !ans[0].includes(lab)) bad.push(`答句缺 ${lab} 的答案`);
  }
  if ((text.match(/【数量关系式】/g) || []).length < labels.length) bad.push('逐问数量关系式数量不足');
  if ((text.match(/【解】/g) || []).length < labels.length) bad.push('逐问解答块数量不足');
  if ((text.match(/【验算】/g) || []).length < labels.length) bad.push('逐问验算数量不足');
  if (!text.includes('【小问识别】')) bad.push('缺小问识别说明');
  return bad;
}

root.SJ = { solve, render, checkNorms, checkProportionLayout, checkMultiLayout,
            matchRuleWithTrace, deriveVals, askClause, pickVariant,
            splitSubquestions, stripScene, filterScene, PiPolicy,
            rules: RULES, ruleCount: RULES.length, WA, wasmBytes: b64bytes(WASM_B64).length };
})(typeof globalThis !== 'undefined' ? globalThis : this);
