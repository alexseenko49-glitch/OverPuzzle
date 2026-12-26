// Тонкая прослойка: браузер не даёт C# рисовать и играть звук напрямую. Вся логика игры написана на C#.
const cv = document.getElementById('view'), g = cv.getContext('2d');
let names = [], img = [], mip = [], tint = {}, api, dpr = 1;
const css = (c, a) => `rgba(${c >> 16 & 255},${c >> 8 & 255},${c & 255},${a})`;
function tex(n, s) {
  const i = img[n]; if (!mip[n]) return null; s = Math.max(8, Math.ceil(s)); if (s >= i.width) return i;
  if (!mip[n][s]) { const k = Object.keys(mip[n]); if (k.length > 6) delete mip[n][k[0]]; const c = document.createElement('canvas'); c.width = s; c.height = Math.round(s * i.height / i.width); const x = c.getContext('2d'); x.imageSmoothingQuality = 'high'; x.drawImage(i, 0, 0, c.width, c.height); mip[n][s] = c; }
  return mip[n][s];
}
function tinted(n, c) { const k = n + ':' + c; if (!tint[k] && mip[n]) { const o = document.createElement('canvas'); o.width = o.height = 64; const x = o.getContext('2d'); x.drawImage(img[n], 0, 0, 64, 64); x.globalCompositeOperation = 'source-in'; x.fillStyle = css(c, 1); x.fillRect(0, 0, 64, 64); tint[k] = o; } return tint[k]; }
export function load(list) { names = list.split(','); names.forEach((n, i) => { const m = new Image(); m.onload = () => { mip[i] = {}; }; m.src = 'assets/tex/' + n + '.png'; img[i] = m; }); }
/** Список команд из C#: код и числа подряд */
export function draw(view) {
  const b = view.slice(); g.globalAlpha = 1;
  for (let i = 0; i < b.length;) switch (b[i]) {
    case 0: { const t = tex(b[i + 1], b[i + 4]); if (t) { g.globalAlpha = b[i + 6]; g.drawImage(t, b[i + 2], b[i + 3], b[i + 4], b[i + 5] || b[i + 4] * t.height / t.width); g.globalAlpha = 1; } i += 7; break; }
    case 1: g.fillStyle = css(b[i + 1], b[i + 2]); g.fillRect(b[i + 3], b[i + 4], b[i + 5], b[i + 6]); i += 7; break;
    case 2: g.strokeStyle = css(b[i + 1], b[i + 2]); g.lineWidth = b[i + 7]; g.strokeRect(b[i + 3], b[i + 4], b[i + 5], b[i + 6]); i += 8; break;
    case 3: g.fillStyle = css(b[i + 1], b[i + 2]); g.beginPath(); g.arc(b[i + 3], b[i + 4], b[i + 5], 0, 7); g.fill(); i += 6; break;
    case 4: g.strokeStyle = css(b[i + 1], b[i + 2]); g.lineWidth = b[i + 6]; g.beginPath(); g.arc(b[i + 3], b[i + 4], b[i + 5], 0, 7); g.stroke(); i += 7; break;
    case 5: { const [, c, a, x, y, r] = b.slice(i, i + 6), q = g.createRadialGradient(x, y, 0, x, y, r); q.addColorStop(0, css(c, a)); q.addColorStop(1, css(c, 0)); g.fillStyle = q; g.fillRect(x - r, y - r, 2 * r, 2 * r); i += 6; break; }
    case 6: { const c = b[i + 7], t = c < 0 ? tex(b[i + 1], b[i + 4]) : tinted(b[i + 1], c); if (t) { const s = b[i + 4]; g.save(); g.globalAlpha = b[i + 6]; g.translate(b[i + 2], b[i + 3]); g.rotate(b[i + 5]); g.drawImage(t, -s / 2, -s / 2, s, s); g.restore(); } i += 8; break; }
    case 7: g.globalAlpha = b[i + 4]; g.font = `700 ${b[i + 3]}px system-ui`; g.fillStyle = '#fff'; g.fillText('z', b[i + 1], b[i + 2]); g.globalAlpha = 1; i += 5; break;
    case 8: { const w = cv.width, h = cv.height, q = g.createRadialGradient(w / 2, h * .52, Math.min(w, h) * .45, w / 2, h * .52, Math.max(w, h) * .72); q.addColorStop(0, 'rgba(6,7,20,0)'); q.addColorStop(1, 'rgba(6,7,20,.62)'); g.fillStyle = q; g.fillRect(0, 0, w, h); i += 1; break; }
    default: return;
  }
}
const size = () => { dpr = Math.min(2, devicePixelRatio || 1); cv.width = innerWidth * dpr; cv.height = innerHeight * dpr; api.Resize(cv.width, cv.height, dpr); };
export async function start() {
  const { getAssemblyExports } = await globalThis.getDotnetRuntime(0); api = (await getAssemblyExports('OverPuzzle.Web.dll')).OverPuzzle.Web.Engine.Bridge;
  size(); addEventListener('resize', size);
  let pinch = 0, down = null;
  cv.addEventListener('pointerdown', e => { unlock(); down = [e.clientX, e.clientY]; });
  cv.addEventListener('pointerup', e => { if (down && !pinch && Math.hypot(e.clientX - down[0], e.clientY - down[1]) < 24) api.Tap(e.clientX * dpr, e.clientY * dpr); down = null; });
  cv.addEventListener('wheel', e => { api.Zoom(e.deltaY > 0 ? .92 : 1.08); e.preventDefault(); }, { passive: false });
  cv.addEventListener('touchmove', e => { if (e.touches.length === 2) { const [p, q] = e.touches, d = Math.hypot(p.clientX - q.clientX, p.clientY - q.clientY); if (pinch) api.Zoom(d / pinch); pinch = d; } e.preventDefault(); }, { passive: false });
  cv.addEventListener('touchend', e => { if (!e.touches.length) setTimeout(() => (pinch = 0), 80); });
  addEventListener('pointerdown', unlock, { capture: true });
  addEventListener('keydown', e => { unlock(); if (e.ctrlKey || e.metaKey || e.altKey) return; if (api.Key(e.code, e.repeat)) e.preventDefault(); });
  document.addEventListener('visibilitychange', () => { if (document.hidden) api.Hidden(); });
  const loop = t => { api.Frame(t); requestAnimationFrame(loop); }; requestAnimationFrame(loop);
  if (location.hash === '#dev') window.OP = { state: () => JSON.parse(api.DevState()), go: (x, y) => api.DevGo(x, y), bag: s => api.DevBag(s), chest: i => api.DevChest(i), calm: () => api.DevCalm(), queens: s => api.DevQueens(s).split(',') };
}
export const get = k => { try { return localStorage.getItem(k); } catch { return null; } };
export const set = (k, v) => { try { localStorage.setItem(k, v); } catch { } };
export const fade = v => { document.getElementById('fade').style.opacity = v; };
export const canFull = () => !!document.documentElement.requestFullscreen;
export const full = () => { document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.().catch(() => { }); };
// ---- звук: волны считает C#, здесь их только проигрывают
let ac, out, vol = 1; const snd = {};
function unlock() { if (!ac) { const A = window.AudioContext || window.webkitAudioContext; if (!A) return; ac = new A(); out = ac.createGain(); out.gain.value = vol; out.connect(ac.destination); } if (ac.state === 'suspended') ac.resume(); }
export const volume = v => { vol = v; if (out) out.gain.value = v; };
export const sound = (n, rate, view) => { snd[n] = [rate, view.slice()]; };
export function play(n, loop) {
  if (!ac || !snd[n]) return false; const s = snd[n]; if (!s[2]) { s[2] = ac.createBuffer(1, s[1].length, s[0]); const d = s[2].getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = s[1][i]; }
  const b = ac.createBufferSource(); b.buffer = s[2]; b.loop = loop; b.connect(out); b.start(); return true;
}
