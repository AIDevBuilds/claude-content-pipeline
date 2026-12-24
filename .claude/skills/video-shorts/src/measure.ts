import {useLayoutEffect} from 'react';
import {continueRender, delayRender} from 'remotion';

// Used by scripts/check_short.py only: with the `measure` prop, every frame logs which texts leave their
// box or the safe area, and which cover each other. Without it nothing here runs, so renders don't change.
// data-box: a card or panel whose content must stay inside. data-over: may lie on other things (stamps).
// data-out: is meant to sit outside its box (the line under a tile).
type R = {l: number; t: number; r: number; b: number};
// Left, YouTube covers nothing: 48 leaves room for a light camera push. The other sides are covered.
const SAFE: R = {l: 48, t: 262, r: 920, b: 1450};
const rect = (x: DOMRect): R => ({l: x.left, t: x.top, r: x.right, b: x.bottom});

const visible = (el: Element | null): boolean => {
  let o = 1;
  for (let e = el; e; e = e.parentElement) {
    const s = getComputedStyle(e);
    if (s.visibility === 'hidden') return false;
    o *= Number(s.opacity);
  }
  return o > 0.6;
};
const by = (a: R, box: R, tol: number) => Math.round(Math.max(box.l - a.l, a.r - box.r, box.t - a.t, a.b - box.b) - tol);

const measure = () => {
  const out: string[][] = [];
  const texts: {text: string; r: R; box: Element | null; line: Element}[] = [];
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) {
    const n = walk.currentNode, el = n.parentElement!;
    const text = (n.textContent ?? '').trim();
    if (!text || el.closest('style,script') || !visible(el)) continue;
    const range = document.createRange();
    range.selectNodeContents(n);
    const r = rect(range.getBoundingClientRect());
    if (r.r - r.l < 2) continue;
    texts.push({text, r, box: el.closest('[data-box]'), line: el});
    const off = by(r, SAFE, 4);
    if (off > 0) out.push(['safe', text, `${off}`]);
  }
  for (const box of Array.from(document.querySelectorAll('[data-box]'))) {
    if (!visible(box)) continue;
    const b = rect(box.getBoundingClientRect());
    const card = box.getAttribute('data-box')!.startsWith('card');
    const inside = Array.from(box.querySelectorAll('*')).filter((e) => card && (e.textContent ?? '').trim() && !e.closest('[data-out]') && visible(e));
    // Element boxes first (a pill's border counts), then the bare text, which may be wider than its element.
    // A card has a border, so its text also stays 2 px away from the sides. Log lines have wide hit boxes: text only.
    const worst = [...inside.map((e) => ({text: e.textContent!.trim(), d: by(rect(e.getBoundingClientRect()), b, 4), n: e.childElementCount})),
      ...texts.filter((x) => x.box === box && !x.line.closest('[data-out]')).map((x) => ({text: x.text, d: Math.max(by(x.r, b, 4), card ? Math.round(Math.max(b.l - x.r.l, x.r.r - b.r) + 2) : 0), n: 0}))]
      .filter((x) => x.d > 0).sort((x, y) => x.n - y.n || y.d - x.d)[0];
    if (worst) out.push(['box', worst.text, `${worst.d}`, box.getAttribute('data-box')!]);
  }
  // A text's rectangle is taller than its letters, so compare only the middle of each line.
  for (const x of texts) { const p = (x.r.b - x.r.t) * 0.22; x.r = {...x.r, t: x.r.t + p, b: x.r.b - p}; }
  for (let i = 0; i < texts.length; i++) for (let j = i + 1; j < texts.length; j++) {
    const a = texts[i], b = texts[j];
    if (a.line.closest('[data-over]') || b.line.closest('[data-over]')) continue;
    const w = Math.min(a.r.r, b.r.r) - Math.max(a.r.l, b.r.l), h = Math.min(a.r.b, b.r.b) - Math.max(a.r.t, b.r.t);
    const small = Math.min((a.r.r - a.r.l) * (a.r.b - a.r.t), (b.r.r - b.r.l) * (b.r.b - b.r.t));
    if (w > 0 && h > 0 && (w * h) / small > 0.25) out.push(['cover', a.text, b.text]);
  }
  return out;
};

export const useMeasure = (on: boolean | undefined, frame: number) => {
  useLayoutEffect(() => {
    if (!on) return;
    const h = delayRender('measure');
    document.fonts.ready.then(() => {
      console.log('MEASURE ' + JSON.stringify({frame, found: measure()}));
      continueRender(h);
    });
  }, [on, frame]);
};
