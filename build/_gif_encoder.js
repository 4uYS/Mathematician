
/* ===========================================================================
 * Motion 0.1 动图输出 · 最小 GIF89a 编码器（纯 JS、离线、无依赖）
 *   GIF.encode(frames, W, H, delayCs) -> Uint8Array
 *   frames: Array<Uint8Array>，每帧为 W*H 的调色板索引（0..15）
 *   LZW 采用「clear + literal」未压缩流：码长恒 9 位，每 250 个 literal 插 clear，
 *   码表不增长，避免实现完整字典，且仍为标准合法的 GIF89a 数据流。
 * =========================================================================== */
(function (root) {
'use strict';

const PALETTE = [
  [255,255,255], // 0 白 背景
  [ 26,115,232], // 1 主蓝
  [ 21, 88,201], // 2 深蓝
  [234,242,254], // 3 浅蓝
  [ 28, 43, 58], // 4 墨
  [100,116,139], // 5 灰字
  [220,230,242], // 6 边线
  [180, 83,  9], // 7 橙（推导/提示）
  [ 11, 87,208], // 8 答句蓝
  [251,253,255], // 9 极浅底
  [ 21,115, 71], // 10 绿
  [192, 57, 43], // 11 红
  [240,217,181], // 12 浅橙
  [111, 66,193], // 13 紫
  [ 15,118,110], // 14 青
  [ 51, 65, 85]  // 15 深灰
];
const HEX = PALETTE.map(c => '#' + c.map(x => x.toString(16).padStart(2,'0')).join(''));

function w16(a, v) { a.push(v & 255, (v >> 8) & 255); }
function u8(a, v) { a.push(v & 255); }
function str(a, s) { for (let i = 0; i < s.length; i++) a.push(s.charCodeAt(i)); }
function bytes(a, b) { for (const x of b) a.push(x); }

/* LSB-first 位流，码长恒 9 */
function bitWriter() {
  const out = [], cur = { v:0, n:0 };
  return {
    put(code, width) {
      cur.v |= code << cur.n; cur.n += width;
      while (cur.n >= 8) { out.push(cur.v & 255); cur.v >>= 8; cur.n -= 8; }
    },
    finish() { if (cur.n > 0) out.push(cur.v & 255); return out; }
  };
}
function lzwUncompressed(indices) {
  // min code size = 8 ⇒ clear=256, EOI=257, 初始码长 9；
  // 每 250 个 literal 插 clear 重置解码器字典，使码长恒为 9（无需实现字典）
  const CLEAR = 256, EOI = 257, WIDTH = 9;
  const bw = bitWriter();
  bw.put(CLEAR, WIDTH);
  let since = 0;
  for (let i = 0; i < indices.length; i++) {
    bw.put(indices[i] & 255, WIDTH);   // literal
    since++;
    if (since >= 250) { bw.put(CLEAR, WIDTH); since = 0; }  // 码表不增长
  }
  bw.put(EOI, WIDTH);
  return bw.finish();
}
function subBlocks(a, data) {
  let p = 0;
  while (p < data.length) {
    const n = Math.min(255, data.length - p);
    u8(a, n); for (let i = 0; i < n; i++) u8(a, data[p + i]); p += n;
  }
  u8(a, 0);
}

function encode(frames, W, H, delayCs) {
  if (!frames || !frames.length) throw new Error('没有可编码的帧');
  delayCs = delayCs || 90; // 1/100 秒
  const a = [];
  str(a, 'GIF89a');
  w16(a, W); w16(a, H);
  u8(a, 0xF3);           // 全局色表 16 色，color resolution 7
  u8(a, 0);              // 背景色索引
  u8(a, 0);              // 像素宽高比
  for (const c of PALETTE) bytes(a, c);
  // Netscape 无限循环
  bytes(a, [0x21,0xFF,0x0B]); str(a, 'NETSCAPE2.0');
  bytes(a, [0x03,0x01,0x00,0x00,0x00]);
  for (const f of frames) {
    if (f.length !== W * H) throw new Error('帧尺寸不符：' + f.length + ' != ' + W * H);
    // Graphic Control Extension
    bytes(a, [0x21,0xF9,0x04,0x00]); w16(a, delayCs); bytes(a, [0x00,0x00]);
    // Image Descriptor
    u8(a, 0x2C); w16(a,0); w16(a,0); w16(a,W); w16(a,H); u8(a,0x00);
    // LZW
    u8(a, 8);
    subBlocks(a, lzwUncompressed(f));
  }
  u8(a, 0x3B);
  return new Uint8Array(a);
}

function parseGIF(buf) {
  const b = new Uint8Array(buf);
  let p = 0, frames = 0, loops = false;
  const s = (n) => { let x=''; for(let i=0;i<n;i++) x += String.fromCharCode(b[p+i]); p += n; return x; };
  if (s(6) !== 'GIF89a') return { ok:false, error:'头不是 GIF89a' };
  const W = b[p] | b[p+1]<<8, H = b[p+2] | b[p+3]<<8; p += 4;
  const packed = b[p++]; p += 2;
  const gct = packed & 0x80 ? 3 * (2 << (packed & 7)) : 0;
  p += gct;
  while (p < b.length) {
    const c = b[p++];
    if (c === 0x3B) break;
    if (c === 0x21) {
      const label = b[p++];
      if (label === 0xF9) { const n = b[p++]; p += n; p++; continue; }  // GCE: size(4)+data+terminator
      if (label === 0xFF) { const n = b[p++]; const tag = s(n); if (tag.indexOf('NETSCAPE') === 0) loops = true;
                            let z = b[p++]; while (z) { p += z; z = b[p++]; } continue; }
      let z = b[p++]; while (z) { p += z; z = b[p++]; } continue;
    }
    if (c === 0x2C) { p += 8; const lp = b[p++]; if (lp & 0x80) p += 3 * (2 << (lp & 7));
                      p++; let z = b[p++]; while (z) { p += z; z = b[p++]; }
                      frames++; continue; }
    break;
  }
  return { ok:true, magic:'GIF89a', W, H, frames, loops, bytes:b.length };
}

/* ---------- 帧绘制：Canvas 2D → 调色板索引 ---------- */
function nearest(r, g, b) {
  let best = 0, bd = 1e9;
  for (let i = 0; i < PALETTE.length; i++) {
    const c = PALETTE[i], d = (c[0]-r)**2 + (c[1]-g)**2 + (c[2]-b)**2;
    if (d < bd) { bd = d; best = i; }
  }
  return best;
}
function toIndices(ctx, W, H) {
  const d = ctx.getImageData(0, 0, W, H).data;
  const out = new Uint8Array(W * H);
  for (let i = 0; i < W * H; i++)
    out[i] = nearest(d[i*4], d[i*4+1], d[i*4+2]);
  return out;
}
function drawShape(ctx, s, x, y, unit) {
  const P = s.props || {}, u = unit || '';
  const sc = v => Math.min(80, (v || 4) * 15);
  ctx.strokeStyle = HEX[1]; ctx.lineWidth = 2; ctx.fillStyle = HEX[3];
  const label = v => txtN(v) + u;
  switch (s.type) {
    case 'square': { const a = sc(P.side); ctx.strokeRect(x-a/2, y-a/2, a, a);
      ctx.fillStyle = HEX[2]; ctx.font = '11px sans-serif'; ctx.textAlign='center';
      ctx.fillText('边长' + label(P.side), x, y-a/2-7); break; }
    case 'rect': { const w=sc(P.w), h=sc(P.h); ctx.strokeRect(x-w/2,y-h/2,w,h); break; }
    case 'circle': { const r = sc(P.r || P.d/2)/1.6; ctx.beginPath(); ctx.arc(x,y,r,0,Math.PI*2); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(x,y); ctx.lineTo(x+r,y); ctx.stroke();
      ctx.fillStyle=HEX[2]; ctx.font='11px sans-serif'; ctx.textAlign='center';
      ctx.fillText('r=' + txtN(P.r || P.d/2), x+r/2, y-6); break; }
    case 'ring': { const R=sc(P['r-outer'])/1.6, r=sc(P['r-inner'])/1.6;
      ctx.beginPath(); ctx.arc(x,y,R,0,Math.PI*2); ctx.stroke();
      ctx.beginPath(); ctx.arc(x,y,r,0,Math.PI*2); ctx.stroke(); break; }
    case 'semicircle': { const r=sc(P.r)/1.6; ctx.beginPath(); ctx.arc(x,y,r,Math.PI,0); ctx.closePath(); ctx.stroke(); break; }
    case 'sector': { const r=sc(P.r)/1.6, a=(P.angle||90)*Math.PI/180;
      ctx.beginPath(); ctx.moveTo(x,y); ctx.lineTo(x+r,y); ctx.arc(x,y,r,0,-a,true); ctx.closePath(); ctx.stroke(); break; }
    case 'trapezoid': { const a=sc(P.a),b=sc(P.b),h=sc(P.height)/1.3;
      ctx.beginPath(); ctx.moveTo(x-a/2,y-h/2); ctx.lineTo(x+a/2,y-h/2);
      ctx.lineTo(x+b/2,y+h/2); ctx.lineTo(x-b/2,y+h/2); ctx.closePath(); ctx.stroke(); break; }
    case 'cylinder': case 'cone': { const r=sc(P.r)/2, h=sc(P.h||4)/1.4;
      ctx.beginPath(); ctx.ellipse(x,y-h/2,r,r/3,0,0,Math.PI*2); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(x-r,y-h/2); ctx.lineTo(x-r,y+h/2);
      ctx.moveTo(x+r,y-h/2); ctx.lineTo(x+r,y+h/2); ctx.stroke();
      ctx.beginPath(); ctx.ellipse(x,y+h/2,r,r/3,0,0,Math.PI*2); ctx.stroke(); break; }
    case 'cube': case 'cuboid': { const a=sc(P.side||P.w||4);
      ctx.strokeRect(x-a/2,y-a/2,a,a); ctx.strokeRect(x-a/2+10,y-a/2-10,a,a);
      ctx.beginPath(); ctx.moveTo(x-a/2,y-a/2); ctx.lineTo(x-a/2+10,y-a/2-10);
      ctx.moveTo(x+a/2,y-a/2); ctx.lineTo(x+a/2+10,y-a/2-10);
      ctx.moveTo(x+a/2,y+a/2); ctx.lineTo(x+a/2+10,y+a/2-10);
      ctx.moveTo(x-a/2,y+a/2); ctx.lineTo(x-a/2+10,y+a/2-10); ctx.stroke(); break; }
    default: ctx.fillStyle=HEX[5]; ctx.font='12px sans-serif'; ctx.textAlign='center';
      ctx.fillText(s.type||'图形', x, y);
  }
  ctx.fillStyle=HEX[5]; ctx.font='10px sans-serif'; ctx.textAlign='center';
  ctx.fillText(s.id||'', x, y+80);
}
function txtN(v) { if (v == null) return ''; return Number.isInteger(v) ? String(v) : String(+v.toFixed(4)); }

/** 绘制一帧：已显现的图形 + 当前条件标签；返回索引数组 */
function drawFrame(ctx, spec, W, H) {
  const { ir, frame, paletteUnit } = spec;
  ctx.fillStyle = HEX[0]; ctx.fillRect(0,0,W,H);
  // 页眉
  ctx.fillStyle = HEX[2]; ctx.fillRect(0,0,W,34);
  ctx.fillStyle = HEX[0]; ctx.font = 'bold 13px sans-serif'; ctx.textAlign = 'left';
  ctx.fillText('Next v1 · 无隐含条件动图', 12, 22);
  ctx.fillStyle = HEX[5]; ctx.font = '10px sans-serif'; ctx.textAlign = 'right';
  ctx.fillText('Motion 0.1 · ' + frame.shown + ' / ' + (spec.total||frame.shown), W-12, 22);
  // 图形区
  const shapes = ir.shapes || [], n = Math.max(1, shapes.length);
  ctx.save(); ctx.beginPath(); ctx.rect(0,34,W,H-72); ctx.clip();
  shapes.forEach((s,i) => {
    if (!(frame.ids||[]).length && frame.kind !== 'all' && frame.kind !== 'note') return;
    const visible = frame.kind === 'all' || frame.kind === 'note' ||
                    (frame.ids||[]).includes(s.id) || (spec.shownIds||[]).includes(s.id);
    if (!visible) return;
    const x = n === 1 ? W/2 : 60 + (W-120) * (i/(n-1||1));
    drawShape(ctx, s, x, 34 + (H-72)/2, paletteUnit);
  });
  ctx.restore();
  // 底部条件条
  ctx.fillStyle = HEX[3]; ctx.fillRect(0,H-38,W,38);
  ctx.fillStyle = (frame.kind==='derived'||frame.kind==='ask'||frame.kind==='note') ? HEX[7] : HEX[2];
  ctx.font = '12px sans-serif'; ctx.textAlign = 'left';
  const t = String(frame.text||'');
  ctx.fillText(t.length > 46 ? t.slice(0,46)+'…' : t, 12, H-15);
  return toIndices(ctx, W, H);
}

root.GIF = { encode, parseGIF, drawFrame, PALETTE, HEX, nearest, toIndices };
})(typeof globalThis !== 'undefined' ? globalThis : this);

