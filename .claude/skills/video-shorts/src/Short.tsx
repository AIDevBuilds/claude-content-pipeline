import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Easing,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {useMeasure} from './measure';

export const FPS = 30;

// ── Spec types ────────────────────────────────────────────────────────────────
// A Short is ONE diagram that evolves through keyframed states, so every Short is
// purpose-built (YouTube demonetizes look-alike template output) and the visuals
// can follow the voiceover beat by beat.

type Tone = 'a' | 'b' | 'muted' | 'dark' | 'ok' | 'warn';
type Word = {text: string; start: number; end: number};
type Phrase = {start: number; end: number; words: Word[]};

export type Pill = {text: string; tone?: Tone};
// kind 'tile': a big filled letter or value tile with its sub below it (A/B answers, ×3 layers).
// kind 'hub': the centre of a hub-and-spoke explainer (accent border, glow ring, the badge or icon, mono label).
// controls: a row of buttons inside a dark card (Launch / Navigate / Replay); a state's `active` lights one.
export type NodeDef = {icon: string; label: string; sub?: string; tone?: Tone; mono?: boolean; pill?: Pill; num?: string; kind?: 'tile' | 'hub';
  controls?: string[]};
export type NodeState = {
  x: number; y: number; w: number;            // centre x/y on the 1080x1920 canvas, card width
  opacity?: number; tone?: Tone; label?: string; sub?: string; glow?: boolean;
  row?: boolean; h?: number;                 // row = wide card, icon left (for vertical stacks)
  pill?: Pill;                               // dark and glow cards: a status pill under the label
  active?: number;                           // index of the lit control (controls row)
  // Entrance and timing, for a card new in this state: 'from' grows it out of another card's
  // position (the hook card becoming part of the diagram); 'enter' slides it in from a side;
  // 'delay' holds it (and a move of an existing card) back by that many seconds.
  enter?: 'pop' | 'up' | 'down' | 'left' | 'right'; from?: string; delay?: number;
};
// route 'elbow': a right-angled connector (out horizontally, along a vertical spine, in horizontally),
// for fan-out or fan-in between cards that are not on one row.
// route 'curve': a thin curved connector from side to side (hub-and-spoke explainers).
// dy1/dy2: move where a curve leaves A / lands on B up or down (so two arrows into one side don't meet).
export type EdgeStyle = {tone?: Tone; glow?: boolean; width?: number; route?: 'elbow' | 'curve'; dash?: boolean; dy1?: number; dy2?: number};

// ── Looks: the outer frame of a Short (background, chrome, header, badge, captions) ──
// Presets live in assets/looks.json (overridable from config video.looks); the spec picks
// one with "look" and may override fields. Without a look the original light framed
// style renders unchanged, so older Shorts re-render the same.
export type Chrome = {kind: 'window' | 'browser' | 'terminal' | 'app' | 'card'; x: number; y: number; w: number; h: number;
  dark?: boolean; label?: string; badgeIcon?: boolean; tabs?: string[]; activeTab?: number; tilt?: number; at?: number;
  border?: Tone; borderAt?: number;
  tabAt?: {at: number; tab: number}[]};   // the lit tab moves along as the story advances      // a tone-coloured border from borderAt (e.g. the run whose verdict flipped)
export type Look = {
  bg: string; dark?: boolean;
  problem?: 'danger';                        // problem tone b in the danger red instead of the orange
  chrome?: Chrome[];
  eyebrow?: {x: number; y: number; w: number; align?: 'left' | 'center'; color?: string; tag?: boolean} | 'inline' | null;
  eyebrowColor?: string;
  header: {x: number; y: number; w: number; size: number; align?: 'left' | 'center'; anchor?: 'top' | 'bottom';
    color?: string; accentColor?: string; serif?: boolean; nowrap?: boolean; sourceColor?: string; sourceBadge?: boolean | 'dark' | 'lines';
    marker?: string; lines?: number};                       // highlighter colour for ==marked== words in a title
  badge?: {x: number; y: number; size: number; variant?: 'dark' | 'lines'; ring?: string} | null;
  caption: {y: number; style?: 'plain' | 'bar' | 'bar-light'; size?: number};
  cards?: 'outline' | 'dark' | 'glow' | 'index';
  comet?: boolean;
};
// Timed overlays added with the looks. All positions are canvas pixels.
export type Big = {at: number; until?: number; x: number; y: number; w: number; text?: string; size: number; tone?: Tone;
  align?: 'left' | 'center'; font?: 'mono' | 'serif' | 'sans'; label?: string; labelTone?: Tone; glow?: boolean;
  count?: {from: number; to: number; dur: number; format?: 'int' | 'clock'; suffix?: string};
  steps?: {at: number; text: string; tone?: Tone; label?: string}[]};   // the text jumps to each step with a punch (1× → 3× → 9×)
// cells may carry `at` (they stamp in later); steps may run through a timeline of statuses
// ('run' shows a spinner; turning 'bad' shakes the row).
export type Cell = Pill & {at?: number};
export type Status = 'ok' | 'bad' | 'off' | 'run';
export type Row = {at?: number; text: string; sub?: string; cells?: Cell[]; tone?: Tone; toneAt?: number;
  status?: Status; statusAt?: number; timeline?: {at: number; status: Status}[]};
export type RowList = {at: number; until?: number; x: number; y: number; w: number; style: 'table' | 'steps' | 'poll';
  columns?: string[]; title?: string; bg?: string; size?: number; rows: Row[]};
// A lane types its label in at `at`, then its bar fills over `dur` while `count` runs up to its number.
export type Lane = {label: string; value: number; text: string; tone?: Tone; at?: number; dur?: number; count?: number; suffix?: string;
  fillAt?: number};                          // when the bar starts filling (default: 0.7 s after the label)
// columns: each bar rises in turn (`stagger` apart, `grow` seconds each); bars above `threshold`
// (same units as values) turn hot, and the threshold draws as a dashed line with `thresholdLabel`.
export type Bars = {at: number; until?: number; x: number; y: number; w: number; h: number; kind: 'columns' | 'lanes';
  values?: number[]; hotFrom?: number; label?: string; lanes?: Lane[]; stagger?: number; grow?: number;
  threshold?: number; thresholdLabel?: string;
  max?: number;  // fixed full-scale value, so two bar sets share one scale
  settle?: {at: number; values: number[]};  // columns ease to these values (the payoff: the dead rows cleared)
  limit?: {value: number; label: string; at?: number}};   // lanes: a dashed capacity line at this fraction of the full bar
// stamp: a right-aligned time (00:04); newestFirst: new lines push in at the top (an evidence log);
// cps: typing speed in characters per second (default: each line types in 0.4 s).
export type LogLine = {at: number; text: string; tone?: Tone; stamp?: string};
export type Log = {at: number; until?: number; x: number; y: number; w: number; h?: number; title?: string;
  style?: 'panel' | 'rule' | 'plain' | 'dark'; size?: number; caret?: boolean; newestFirst?: boolean; cps?: number; lines: LogLine[];
  // marks: light these lines (indexes into lines) from at until `until`, e.g. each line as the voice names it
  marks?: {at: number; until?: number; lines: number[]; tone?: Tone}[]};
// A checklist panel: items tick off at doneAt; the item being
// worked on (activeAt) is lit.
export type Checklist = {at: number; until?: number; x: number; y: number; w: number; h?: number; title: string; sub?: string;
  dark?: boolean; items: {text: string; activeAt?: number; doneAt?: number}[]};
// Camera: a slow push-in or pan on the diagram (everything but the captions). Keys ease into each
// other over `dur` (default 0.9 s). Keep scale <= 1.15 so text stays inside the safe zone.
export type CameraKey = {at: number; x: number; y: number; scale: number; dur?: number};
export type Tag = {at: number; until?: number; x: number; y: number; w: number; text: string; hot?: number;
  style?: 'bar' | 'bar-light' | 'rule' | 'pill' | 'stamp'; size?: number; tone?: Tone};
export type CursorKey = {at: number; x: number; y: number; click?: boolean; hide?: boolean};   // hide: fade out from this key
// A dashed boundary around part of the diagram, labelled on its top edge (one transaction, one module).
// keys: the boundary reshapes over time (e.g. a module moving out of the transaction); march: the dashes crawl.
export type Group = {at: number; until?: number; x: number; y: number; w: number; h: number; label?: string; tone?: Tone;
  keys?: {at: number; x: number; y: number; w: number; h: number; label?: string; tone?: Tone}[]; march?: boolean};
export type Edge = [string, string] | [string, string, EdgeStyle];
// stagger: cards new in this state come in one by one, this many seconds apart (in the order listed);
// a new edge draws itself in once both of its cards are in.
export type State = {at: number; nodes: Record<string, NodeState>; edges?: Edge[]; stagger?: number};
// until: optional; the packet (and a blocked packet's stop mark) fades out at this time.
// repeat: send it again every N seconds (a live flow) until `until`.
export type Packet = {path: string[]; start: number; end: number; blocked?: boolean; until?: number; repeat?: number};
// between: centre the chip in the gap between two nodes (it follows them as they move).
// toneAt: the chip turns accentB (the problem colour) at this time.
export type Chip = {node: string; text: string; at: number; until?: number; dx?: number; dy?: number;
  between?: [string, string]; toneAt?: number};
// A dashed vertical boundary line (e.g. between two modules).
export type Divider = {at: number; until?: number; x: number; y1: number; y2: number};
export type Badge = {node: string; icon: string; at: number; until?: number; tone?: Tone};
// x and w (both optional): a compact meter of width w centred on x, with the value drawn as a
// percent beside its label; without them the meter spans the full width (the original style).
export type Meter = {at: number; until?: number; y: number; value: number; threshold?: number;
  label: string; caption: string; x?: number; w?: number; tone?: Tone; percent?: boolean};
// A grid of tiles (e.g. 20 outputs, one of them a failure). Tiles are numbered from 0, row by row.
// Tile selections: a list of indices, or "all", "red" (the red tiles) or "rest" (all but red).
export type TileSel = number[] | 'all' | 'red' | 'rest';
export type Grid = {at: number; until?: number; x: number; y: number; cols: number; count: number;
  size: number; gap: number; red?: number[];
  stamps?: {at: number; until?: number; text: string; tiles?: TileSel; stagger?: number; tone?: Tone}[];
  marks?: {at: number; until?: number; icon: string; tiles: TileSel; stagger?: number; tone?: Tone}[];
  glows?: {at: number; until?: number; tiles: TileSel; tone?: Tone; pulse?: boolean}[]};
export type Note = {at: number; until?: number; y: number; text: string; mono?: boolean; flipAt?: number};
export type Header = {at: number; title: string; accent?: string; accentAt?: number};

type Brand = {
  canvas: string; surface: string; stroke: string; textPrimary: string;
  textMuted: string; accentA: string; accentB: string; brandName: string; url: string;
  ok?: string; warn?: string; danger?: string;
};
export type ShortProps = {
  measure?: boolean;              // scripts/check_short.py: log texts that leave their box
  brand: Brand;
  brandDark?: Partial<Brand>;     // palette for dark looks (config brand.diagram)
  badges_img?: {dark?: string; lines?: string};  // brand mark files in the public dir
  look?: Look;
  source?: string;                // "Per **the docs** on X": shown under the header, **bold** allowed
  bigs?: Big[]; rows?: RowList[]; bars?: Bars[]; logs?: Log[]; tags?: Tag[]; cursor?: CursorKey[]; groups?: Group[];
  checklists?: Checklist[]; camera?: CameraKey[];
  eyebrow: string;
  audio: string | null;
  durationSec: number;
  phrases: Phrase[];
  emphasis: string[];
  headers: Header[];
  nodes: Record<string, NodeDef>;
  states: State[];
  packets: Packet[];
  chips: Chip[];
  badges: Badge[];
  meters: Meter[];
  notes: Note[];
  dividers?: Divider[];
  grids?: Grid[];
  icons: Record<string, string>;
};

// YouTube covers the right ~140px (buttons) and bottom ~480px (title, channel).
// The top ~260px is also covered: checked 6 Nov 2026 on a Samsung S25 (back and
// search icons over the band) and an iPhone 18 Pro (status bar over the band, back
// and search icons down to about y 255). Readable content stays in x 72..920,
// y 262..1440; card edges past x 920 come close to the like button.
const SAFE = {left: 72, right: 160};
const W = 1080 - SAFE.left - SAFE.right;
const FONT = 'Inter, "Helvetica Neue", Helvetica, Arial, sans-serif';
const MONO = '"SF Mono", Menlo, Consolas, monospace';
// Smallest text on screen: below about 28px (of 1080) a line stops being readable on a phone.
// render_short.py's lint refuses spec sizes under it.
const MIN_TEXT = 28;
const SERIF = 'Georgia, "Times New Roman", serif';
const MOVE = 0.5; // seconds for a state-to-state move

const fontFace = `@font-face { font-family: 'Inter';
  src: url('${staticFile('fonts/Inter-latin.woff2')}') format('woff2'); font-weight: 100 900; }`;

const Icon: React.FC<{svg?: string; size: number; color: string; stroke?: number}> = ({svg, size, color, stroke = 2}) =>
  svg ? (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth={stroke}
      strokeLinecap="round" strokeLinejoin="round" dangerouslySetInnerHTML={{__html: svg}} />
  ) : null;

const lerp = (a: number, b: number, k: number) => a + (b - a) * k;
const within = (t: number, at: number, until?: number) => t >= at && (until === undefined || t < until);
const fadeWin = (t: number, at: number, until?: number) => {
  const inn = at <= 0 ? 1 : interpolate(t, [at, at + 0.25], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const out = until === undefined ? 1 : interpolate(t, [until - 0.2, until], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return Math.min(inn, out);
};

export const Short: React.FC<ShortProps> = (p) => {
  const {eyebrow, audio, durationSec, phrases, emphasis, headers, nodes, states,
    packets, chips, badges, meters, notes, icons} = p;
  const look = p.look;
  const brand0: Brand = look?.dark && p.brandDark ? {...p.brand, ...p.brandDark} : p.brand;
  const brand: Brand = look?.problem === 'danger' && brand0.danger ? {...brand0, accentB: brand0.danger} : brand0;
  const dividers = p.dividers ?? [];
  const grids = p.grids ?? [];
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const t = frame / fps;
  useMeasure(p.measure, frame);
  const toneColor = (x?: Tone) =>
    x === 'b' ? brand.accentB : x === 'muted' ? brand.textMuted : x === 'dark' ? brand.textPrimary
      : x === 'ok' ? (brand.ok ?? brand.accentA) : x === 'warn' ? (brand.warn ?? brand.accentB) : brand.accentA;
  // Anything timed at 0 is fully drawn on frame 0: the hook frame never animates in
  // (it is also the frame YouTube offers as the thumbnail).
  const pop = (start: number) => start <= 0 ? 1 : spring({frame: frame - start * fps, fps, config: {damping: 14, stiffness: 170, mass: 0.6}});
  const isKey = (w: string) => emphasis.includes(w.replace(/[^\w']/g, '').toLowerCase());

  // ── Resolve every node's position for this frame ──────────────────────────
  const si = Math.max(0, states.reduce((acc, s, i) => (t >= s.at ? i : acc), 0));
  const cur = states[si];
  const prev = si > 0 ? states[si - 1] : null;
  const k = prev ? spring({frame: frame - cur.at * fps, fps, config: {damping: 200}, durationInFrames: Math.round(MOVE * fps)}) : 1;

  type Resolved = Required<Pick<NodeState, 'x' | 'y' | 'w' | 'opacity'>> & NodeState & {appear: number; t0: number; under?: boolean; punch?: number};
  const resolved: Record<string, Resolved> = {};
  // Cards announced in this state but not in yet: an arrow (and a packet) may travel to where the
  // card will land, and the card pops in as it arrives.
  const pending: Record<string, Resolved> = {};
  const hOf = (n: NodeState) => n.h ?? n.w * 1.18;
  const ease = (start: number, dur = MOVE) => start <= 0 && si === 0 ? 1
    : spring({frame: frame - start * fps, fps, config: {damping: 200}, durationInFrames: Math.round(dur * fps)});
  // Cards new in this state, in the order listed, for the stagger.
  const newIds = Object.keys(cur.nodes).filter((id) => !prev?.nodes[id]);
  for (const id of Object.keys(nodes)) {
    const a = prev?.nodes[id];
    const b = cur.nodes[id];
    if (!a && !b) continue;
    if (b && !a) {
      const t0 = cur.at + (si === 0 && cur.at <= 0 && !b.delay && !cur.stagger ? 0 : 0.05)
        + (b.delay ?? 0) + Math.max(0, newIds.indexOf(id)) * (cur.stagger ?? 0);
      if (t < t0 && t0 > 0) {
        pending[id] = {...b, opacity: 1, appear: 0, t0};
        continue;
      }
      const ap = t0 <= 0 ? 1 : pop(t0);
      const src = b.from ? (prev?.nodes[b.from] ?? cur.nodes[b.from]) : undefined;
      if (src) {
        // Grow out of another card: start at its box, ease to this one.
        const m = ease(t0, 0.7);
        resolved[id] = {...b, x: lerp(src.x, b.x, m), y: lerp(src.y, b.y, m), w: lerp(src.w, b.w, m),
          h: lerp(hOf(src), hOf(b), m), opacity: (b.opacity ?? 1) * Math.min(1, m * 2), appear: 1, t0, under: m < 0.98};
      } else {
        const m = ease(t0, 0.55);
        const off = 90 * (1 - m);
        const dx = b.enter === 'left' ? -off : b.enter === 'right' ? off : 0;
        const dy = b.enter === 'up' ? off : b.enter === 'down' ? -off : 0;
        resolved[id] = {...b, x: b.x + dx, y: b.y + dy, opacity: (b.opacity ?? 1) * Math.min(1, (b.enter && b.enter !== 'pop' ? m : ap) * 1.4),
          appear: b.enter && b.enter !== 'pop' ? Math.min(1, 0.85 + 0.15 * m) : ap, t0};
      }
    } else if (a && !b) {
      resolved[id] = {...a, opacity: (a.opacity ?? 1) * (1 - k), appear: 1, t0: -1};
    } else if (a && b) {
      const kk = b.delay ? ease(cur.at + b.delay) : k;
      // A status pill that changes text pops (a quick scale punch) when the state lands.
      const pa = a.pill?.text ?? nodes[id].pill?.text, pb = b.pill?.text ?? nodes[id].pill?.text;
      const pt = cur.at + (b.delay ?? 0);
      const punch = pa !== pb && t >= pt ? Math.max(0, 1 - (t - pt) / 0.4) : 0;
      resolved[id] = {
        ...b, x: lerp(a.x, b.x, kk), y: lerp(a.y, b.y, kk), w: lerp(a.w, b.w, kk),
        h: lerp(hOf(a), hOf(b), kk),
        opacity: lerp(a.opacity ?? 1, b.opacity ?? 1, kk), appear: 1, t0: -1, punch,
      };
    }
  }
  // Edges that are new in this state draw themselves in after both of their cards are in.
  const edgeKey = (e: Edge) => `${e[0]}>${e[1]}`;
  const oldEdges = new Set((prev?.edges ?? []).map(edgeKey));
  const nodeAt = (id: string) => resolved[id] ?? pending[id];
  const edgeDraw = (e: Edge) => {
    const A = nodeAt(e[0]), B = nodeAt(e[1]);
    if (!A || !B || (!resolved[e[0]] && !resolved[e[1]])) return 0;
    if (oldEdges.has(edgeKey(e)) && A.t0 <= 0 && B.t0 <= 0) return 1;
    if (A.t0 <= 0 && B.t0 <= 0) return si === 0 && cur.at <= 0 ? 1 : interpolate(t, [cur.at + 0.15, cur.at + 0.6], [0, 1],
      {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic)});
    // The later card decides: an arrow leads a card in (it lands as the card pops), and an arrow
    // out of a new card starts once that card is in.
    const range: [number, number] = B.t0 > A.t0 ? (B.from ? [B.t0 + 0.1, B.t0 + 0.6] : [B.t0 - 0.45, B.t0]) : [A.t0 + 0.1, A.t0 + 0.55];
    return interpolate(t, range, [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic)});
  };
  const edgeStyleOf = (a: string, b: string) => {
    const e = (cur.edges ?? []).find((x) => x[0] === a && x[1] === b) ?? (cur.edges ?? []).find((x) => x[0] === b && x[1] === a);
    return e ? ((e[2] ?? {}) as EdgeStyle) : undefined;
  };

  // Packet position along its path, following nodes as they move.
  const packetAt = (pk0: Packet) => {
    let pk = pk0;
    if (pk0.repeat && t > pk0.start) {
      const n = Math.floor((t - pk0.start) / pk0.repeat);
      pk = {...pk0, start: pk0.start + n * pk0.repeat, end: pk0.end + n * pk0.repeat};
    }
    const pts = pk.path.map((id) => nodeAt(id)).filter(Boolean);
    if (pts.length < 2 || t < pk.start) return null;
    const lin = Math.min(1, (t - pk.start) / (pk.end - pk.start));
    const prog = look ? Easing.inOut(Easing.quad)(lin) : lin;
    const seg = Math.min(pts.length - 2, Math.floor(prog * (pts.length - 1)));
    const local = prog * (pts.length - 1) - seg;
    const A = pts[seg], B = pts[seg + 1];
    // Stop at the edge of the last card rather than its centre.
    const vertical = Math.abs(B.y - A.y) > Math.abs(B.x - A.x);
    const gap = (vertical ? hOf(B) / 2 : B.w / 2) + (pk.blocked ? 44 : 18);
    const stopShort = seg === pts.length - 2 ? gap / Math.max(1, vertical ? Math.abs(B.y - A.y) : Math.abs(B.x - A.x)) : 0;
    const startGap = seg === 0 ? ((vertical ? hOf(A) / 2 : A.w / 2) + 12) / Math.max(1, vertical ? Math.abs(B.y - A.y) : Math.abs(B.x - A.x)) : 0;
    const l = Math.max(startGap, Math.min(local, 1 - stopShort));
    if (edgeStyleOf(pk.path[seg], pk.path[seg + 1])?.route === 'curve') {
      // Follow the curved connector (same control points as the drawn curve).
      const sx = B.x >= A.x ? 1 : -1;
      const x0 = A.x + sx * A.w / 2, x3 = B.x - sx * (B.w / 2 + 6), mid = (x0 + x3) / 2;
      const u = Math.min(1, Math.max(0, local)), v = 1 - u;
      const es = edgeStyleOf(pk.path[seg], pk.path[seg + 1])!;
      const ay = A.y + (es.dy1 ?? 0), byy = B.y + (es.dy2 ?? 0);
      const bx = v * v * v * x0 + 3 * v * v * u * mid + 3 * v * u * u * mid + u * u * u * x3;
      const by = v * v * v * ay + 3 * v * v * u * ay + 3 * v * u * u * byy + u * u * u * byy;
      return {x: bx, y: by, done: prog >= 1, blocked: pk.blocked, vertical: false, end: pk.end, to: pts[pts.length - 1]};
    }
    return {x: lerp(A.x, B.x, l), y: lerp(A.y, B.y, l), done: prog >= 1, blocked: pk.blocked, vertical, end: pk.end, to: pts[pts.length - 1]};
  };

  const header = [...headers].reverse().find((h) => t >= h.at) ?? headers[0];
  const headerIn = header ? pop(header.at) : 0;
  // With a look, frame 0 carries no caption fragment: word-by-word captions start with the voice.
  const firstWord = phrases[0]?.words[0]?.start ?? 0;
  const phrase = look && t < firstWord ? null
    : phrases.find((ph, i) => t >= ph.start - 0.12 && t < (phrases[i + 1]?.start ?? Infinity) - 0.12) ?? null;
  const progress = Math.min(1, t / durationSec);
  const cardStyle = look?.cards ?? 'outline';
  const pillBg = (tone?: Tone) => look?.dark || cardStyle !== 'outline' ? `${toneColor(tone)}22` : `${toneColor(tone)}18`;
  const PillEl: React.FC<{p: Pill; size?: number}> = ({p: pl, size = 24}) => (
    <span style={{display: 'inline-block', whiteSpace: 'nowrap', borderRadius: 999, fontWeight: 800, fontSize: size,
      padding: `${size * 0.22}px ${size * 0.7}px`, border: `3px solid ${toneColor(pl.tone)}`, color: toneColor(pl.tone),
      backgroundColor: pillBg(pl.tone), lineHeight: 1.1}}>{pl.text}</span>
  );
  // "**bold**" segments in short static text (source lines)
  const rich = (s: string, boldColor: string) => s.split(/\*\*(.+?)\*\*/).map((part, i) =>
    i % 2 ? <b key={i} style={{color: boldColor}}>{part}</b> : <React.Fragment key={i}>{part}</React.Fragment>);
  const badgeUrl = (v?: 'dark' | 'lines') => {
    const f = v === 'lines' ? p.badges_img?.lines ?? p.badges_img?.dark : p.badges_img?.dark ?? p.badges_img?.lines;
    return f ? staticFile(f) : null;
  };
  const BadgeImg: React.FC<{size: number; v?: 'dark' | 'lines'; ring?: string; style?: React.CSSProperties}> = ({size, v, ring, style}) => {
    const u = badgeUrl(v);
    return u ? <div style={{width: size, height: size, flex: 'none', borderRadius: '50%', background: `url("${u}") center/cover`,
      boxShadow: ring ? `0 0 0 3px ${ring}` : undefined, ...style}} /> : null;
  };

  // Camera: ease from key to key; scale about the focus point (keys carry x, y, scale).
  let cam = {x: 540, y: 960, scale: 1};
  for (const ck of p.camera ?? []) {
    if (t < ck.at && ck.at > 0) break;
    const m = ck.at <= 0 ? 1 : interpolate(t, [ck.at, ck.at + (ck.dur ?? 0.9)], [0, 1],
      {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic)});
    cam = {x: lerp(cam.x, ck.x, m), y: lerp(cam.y, ck.y, m), scale: lerp(cam.scale, ck.scale, m)};
  }
  const camStyle: React.CSSProperties = cam.scale === 1 ? {} : {transform: `scale(${cam.scale})`, transformOrigin: `${cam.x}px ${cam.y}px`};

  return (
    <AbsoluteFill style={{backgroundColor: brand.canvas, fontFamily: FONT}}>
      <style>{fontFace}</style>
      {audio ? <Audio src={staticFile(audio)} /> : null}
      <AbsoluteFill style={camStyle}>
      {look ? (
        <>
          <AbsoluteFill style={{background: look.bg}} />
          {(look.chrome ?? []).map((c, i) => {
            const a = c.at === undefined || c.at <= 0 ? 1 : pop(c.at);
            const dots = (
              <>
                {['#F87171', '#FBBF24', '#4ADE80'].map((col) => <i key={col} style={{width: 16, height: 16, borderRadius: 8, backgroundColor: col, flex: 'none'}} />)}
              </>
            );
            const bOn = c.border && t >= (c.borderAt ?? 0);
            const box: React.CSSProperties = {position: 'absolute', left: c.x, top: c.y, width: c.w, height: c.h, overflow: 'hidden',
              opacity: Math.min(1, a * 1.4), transform: `rotate(${c.tilt ?? 0}deg) scale(${0.96 + 0.04 * a})`,
              ...(bOn ? {outline: `4px solid ${toneColor(c.border)}`, outlineOffset: -4} : {})};
            if (c.kind === 'terminal') {
              return (
                <div key={i} style={{...box, borderRadius: 18, border: '2px solid #2A2D36',
                  background: 'repeating-linear-gradient(180deg,rgba(255,255,255,.03) 0 2px,transparent 2px 4px),#121318'}}>
                  {c.label ? <div style={{fontFamily: MONO, fontSize: MIN_TEXT, color: '#4ADE80', padding: '24px 34px 0'}}>{c.label}</div> : null}
                </div>
              );
            }
            if (c.kind === 'card') {
              return <div key={i} style={{...box, overflow: 'visible', background: '#FFFDF8', borderRadius: 6,
                boxShadow: '0 14px 26px rgba(70,50,20,.25)'}} />;
            }
            const dark = c.dark ?? false;
            const barBg = c.kind === 'app' ? '#16181D' : dark ? '#1B2740' : '#F1ECE2';
            return (
              <div key={i} style={{...box, borderRadius: 30, backgroundColor: dark ? '#111A2E' : c.kind === 'app' ? '#FAFAF7' : '#FFFFFF',
                boxShadow: dark ? '0 30px 60px rgba(17,26,46,.25)' : '0 24px 50px rgba(60,50,30,.16)'}}>
                <div style={{height: 68, backgroundColor: barBg, display: 'flex', alignItems: 'center', gap: 12, padding: '0 26px'}}>
                  {c.kind === 'app' ? null : dots}
                  {c.kind === 'browser' ? (
                    <span style={{marginLeft: 14, background: '#fff', borderRadius: 10, padding: '5px 16px', display: 'flex', alignItems: 'center',
                      gap: 12, width: c.w * 0.6}}>
                      {c.badgeIcon ? <BadgeImg size={34} v="lines" /> : null}
                      <span style={{fontFamily: MONO, fontSize: MIN_TEXT, color: '#5B6785'}}>{c.label}</span></span>
                  ) : (
                    <>
                      {c.badgeIcon ? <BadgeImg size={44} v="dark" style={{marginLeft: c.kind === 'app' ? 0 : 12}} /> : null}
                      {c.label ? <span style={{fontFamily: c.kind === 'app' ? FONT : MONO, fontWeight: c.kind === 'app' ? 800 : 400, fontSize: MIN_TEXT,
                        color: '#E7ECF7', ...(c.kind === 'app' ? {} : {background: dark ? '#2A3654' : '#5B6785', padding: '6px 14px', borderRadius: 8})}}>{c.label}</span> : null}
                      {(c.tabs ?? []).map((tb, ti) => (
                        <span key={ti} style={{fontSize: MIN_TEXT, marginLeft: 10, ...(ti === ((c.tabAt ?? []).filter((x) => t >= x.at).pop()?.tab ?? c.activeTab)
                          ? {color: '#16181D', background: '#E7ECF7', padding: '4px 14px', borderRadius: 8} : {color: '#8D9BBE'})}}>{tb}</span>
                      ))}
                    </>
                  )}
                </div>
              </div>
            );
          })}
          {look.badge ? <BadgeImg size={look.badge.size} v={look.badge.variant} ring={look.badge.ring}
            style={{position: 'absolute', left: look.badge.x, top: look.badge.y}} /> : null}
          {look.eyebrow && look.eyebrow !== 'inline' ? (() => {
            const e = look.eyebrow;
            const col = e.color ?? look.eyebrowColor ?? brand.textMuted;
            return (
              <div style={{position: 'absolute', left: e.x, top: e.y, width: e.w, textAlign: e.align ?? 'left', lineHeight: 1}}>
                <span style={{fontFamily: MONO, fontSize: e.tag ? MIN_TEXT : MIN_TEXT, letterSpacing: e.tag ? 0 : 3, color: col,
                  ...(e.tag ? {border: `2px solid ${brand.stroke}`, padding: '8px 16px', borderRadius: 10} : {})}}>
                  {e.tag ? '● ' : ''}{e.tag ? eyebrow : eyebrow.toUpperCase()}</span>
              </div>
            );
          })() : null}
        </>
      ) : (
        <>
      <AbsoluteFill style={{backgroundImage: `radial-gradient(${brand.stroke} 2.4px, transparent 2.4px)`,
        backgroundSize: '44px 44px'}} />

      {/* Top band and progress: decorative only, no text (YouTube's controls sit over it) */}
      <div style={{position: 'absolute', top: 0, left: 0, right: 0, height: 120, backgroundColor: brand.textPrimary}} />

      {/* Series label, below YouTube's top controls and above the header. The brand
          name is left out: YouTube shows the channel name under the video anyway. */}
      <div style={{position: 'absolute', top: 262, left: SAFE.left, width: W, fontSize: MIN_TEXT, fontWeight: 700,
        letterSpacing: 4, color: brand.textMuted, lineHeight: 1}}>{eyebrow.toUpperCase()}</div>
      <div style={{position: 'absolute', top: 120, left: 0, height: 10, width: `${progress * 100}%`, backgroundColor: brand.accentA}} />
        </>
      )}

      {/* Look header: serif title block (eyebrow inline, title, accent, source line) */}
      {look && header ? (() => {
        const hd = look.header;
        const col = hd.color ?? brand.textPrimary;
        const acc = hd.accentColor ?? brand.accentA;
        const font = hd.serif === false ? FONT : SERIF;
        const ts: React.CSSProperties = {fontFamily: font, fontWeight: 700, fontSize: hd.size, lineHeight: 1.05, letterSpacing: -1,
          whiteSpace: hd.nowrap ? 'nowrap' : 'normal'};
        const accIn = header.accent && t >= (header.accentAt ?? header.at) ? pop(header.accentAt ?? header.at) : 0;
        const pos: React.CSSProperties = hd.anchor === 'bottom' ? {bottom: 1920 - hd.y} : {top: hd.y};
        return (
          <div key={header.at} style={{position: 'absolute', left: hd.x, width: hd.w, ...pos, textAlign: hd.align ?? 'left',
            opacity: Math.min(1, headerIn * 1.4), transform: `translateY(${(1 - headerIn) * 24}px)`}}>
            {look.eyebrow === 'inline' ? (
              <div style={{fontFamily: MONO, fontSize: MIN_TEXT, letterSpacing: 3, color: look.eyebrowColor ?? brand.textMuted, marginBottom: 12}}>
                {eyebrow.toUpperCase()}</div>
            ) : null}
            <div style={{...ts, color: col}}>{header.title.split(/==(.+?)==/).map((part, i) => i % 2
              ? <span key={i} style={{whiteSpace: 'nowrap', background: `linear-gradient(transparent 55%, ${hd.marker ?? brand.warn ?? brand.accentB} 55%)`}}>{part}</span>
              : <React.Fragment key={i}>{part}</React.Fragment>)}</div>
            {header.accent ? (
              <div style={{...ts, color: acc, opacity: Math.min(1, accIn * 1.4),
                transform: `scale(${0.92 + 0.08 * accIn})`, transformOrigin: hd.align === 'center' ? 'center' : 'left center'}}>{header.accent}</div>
            ) : null}
            {p.source ? (
              <div style={{marginTop: 16, fontSize: MIN_TEXT, color: hd.sourceColor ?? brand.textMuted, display: 'flex', alignItems: 'center', gap: 14,
                justifyContent: hd.align === 'center' ? 'center' : 'flex-start'}}>
                {hd.sourceBadge ? <BadgeImg size={hd.sourceBadge === 'dark' ? 96 : 64} v={hd.sourceBadge === 'dark' ? 'dark' : 'lines'}
                  ring={hd.sourceBadge === 'dark' ? undefined : brand.stroke} /> : null}
                <span>{rich(p.source, hd.color ?? brand.textPrimary)}</span>
              </div>
            ) : null}
          </div>
        );
      })() : null}

      {/* Header: changes with the story, max two lines */}
      {!look && header ? (
        <div key={header.at} style={{position: 'absolute', top: 312, left: SAFE.left, width: W,
          opacity: Math.min(1, headerIn * 1.4), transform: `translateY(${(1 - headerIn) * 24}px)`}}>
          <div style={{fontSize: 62, fontWeight: 900, lineHeight: 1.06, color: brand.textPrimary, letterSpacing: -1}}>{header.title}</div>
          {header.accent && t >= (header.accentAt ?? header.at) ? (
            <div style={{fontSize: 62, fontWeight: 900, lineHeight: 1.06, color: brand.accentA, letterSpacing: -1,
              opacity: Math.min(1, pop(header.accentAt ?? header.at) * 1.4),
              transform: `scale(${0.9 + 0.1 * pop(header.accentAt ?? header.at)})`, transformOrigin: 'left center'}}>{header.accent}</div>
          ) : null}
        </div>
      ) : null}

      {(p.groups ?? []).filter((g) => within(t, g.at, g.until)).map((g, i) => {
        // Reshape through keys; dashes drawn in SVG so they can crawl (march).
        let box = {x: g.x, y: g.y, w: g.w, h: g.h};
        let label = g.label, tone = g.tone;
        let prevBox = box;
        for (const kk of g.keys ?? []) {
          if (t < kk.at) break;
          const m = ease(kk.at, 0.7);
          const nb = {x: kk.x, y: kk.y, w: kk.w, h: kk.h};
          box = {x: lerp(prevBox.x, nb.x, m), y: lerp(prevBox.y, nb.y, m), w: lerp(prevBox.w, nb.w, m), h: lerp(prevBox.h, nb.h, m)};
          prevBox = nb;
          label = kk.label ?? label; tone = kk.tone ?? tone;
        }
        const col = toneColor(tone ?? 'b');
        const a = g.at <= 0 ? 1 : Math.min(1, (t - g.at) / 0.6);
        return (
          <svg key={`grp${i}`} width={1080} height={1920} style={{position: 'absolute', inset: 0, opacity: fadeWin(t, g.at, g.until)}}>
            <rect x={box.x} y={box.y} width={box.w} height={box.h} rx={24} fill="none" stroke={col} strokeWidth={3}
              strokeDasharray="14 10" strokeDashoffset={g.march ? -t * 30 : 0} pathLength={a < 1 ? undefined : undefined}
              style={{clipPath: a < 1 ? `inset(0 ${100 - a * 100}% 0 0)` : undefined}} />
            {label ? <foreignObject x={box.x} y={box.y - 20} width={box.w} height={40}>
              <div style={{display: 'flex', justifyContent: 'center'}}>
                <span style={{fontFamily: MONO, fontSize: MIN_TEXT, color: col, padding: '0 12px', whiteSpace: 'nowrap', opacity: a,
                  background: look?.dark ? brand.canvas : '#F5EFE4'}}>{label}</span></div></foreignObject> : null}
          </svg>
        );
      })}

      {/* Edges (packets travel under the cards, so they show only on connectors) */}
      <svg width={1080} height={1920} style={{position: 'absolute', inset: 0}}>
        <defs>
          <marker id="arrow" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="5.5" markerHeight="5.5" orient="auto-start-reverse">
            <path d="M0,0 L10,5 L0,10 z" fill={brand.textPrimary} />
          </marker>
          <marker id="arrow-a" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="4.5" markerHeight="4.5" orient="auto-start-reverse">
            <path d="M0,0 L10,5 L0,10 z" fill={brand.accentA} />
          </marker>
          <marker id="arrow-b" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="4.5" markerHeight="4.5" orient="auto-start-reverse">
            <path d="M0,0 L10,5 L0,10 z" fill={brand.accentB} />
          </marker>
        </defs>
        {dividers.filter((d) => within(t, d.at, d.until)).map((d, i) => {
          const draw = d.at <= 0 ? 1 : interpolate(t, [d.at, d.at + 0.6], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
          return (
            <line key={`div${i}`} x1={d.x} y1={d.y1} x2={d.x} y2={lerp(d.y1, d.y2, draw)} stroke={brand.textMuted}
              strokeWidth={5} strokeDasharray="18 14" strokeLinecap="round" opacity={fadeWin(t, d.at, d.until)} />
          );
        })}
        {(cur.edges ?? []).map(([a, b, st], i) => {
          const A = look ? nodeAt(a) : resolved[a], B = look ? nodeAt(b) : resolved[b];
          const style = (st ?? {}) as EdgeStyle;
          const ec = style.tone ? toneColor(style.tone) : brand.textPrimary;
          const ep = style.glow ? 0.5 + 0.5 * Math.sin(t * 9) : 0;
          if (!A || !B) return null;
          const draw = look ? edgeDraw([a, b, st ?? {}]) : Math.min(A.appear, B.appear);
          if (draw <= 0) return null;
          const vertical = Math.abs(B.y - A.y) > Math.abs(B.x - A.x);
          // Edges may run in any direction (left and up too, e.g. a chain around a centre node).
          const sx = B.x >= A.x ? 1 : -1, sy = B.y >= A.y ? 1 : -1;
          const x1 = vertical ? A.x : A.x + sx * A.w / 2, y1 = vertical ? A.y + sy * hOf(A) / 2 : A.y;
          const x2 = vertical ? B.x : B.x - sx * (B.w / 2 + 6), y2 = vertical ? B.y - sy * (hOf(B) / 2 + 6) : B.y;
          const glowLook = cardStyle === 'glow';
          const sw = style.width ?? (cardStyle !== 'outline' ? 4 : vertical ? 9 : 7);
          const dash = style.dash ?? glowLook ? '12 10' : undefined;
          const lineCol = style.tone ? ec : cardStyle === 'dark' ? brand.textMuted : glowLook ? '#2E4A74' : ec;
          const mk = style.tone === 'b' ? 'url(#arrow-b)' : style.tone === 'a' || glowLook ? 'url(#arrow-a)' : 'url(#arrow)';
          if (style.route === 'curve') {
            // Side to side with horizontal tangents: a thin hub-and-spoke connector.
            const ex1 = A.x + sx * A.w / 2, ex2 = B.x - sx * (B.w / 2 + 6), mid = (ex1 + ex2) / 2;
            const ay = A.y + (style.dy1 ?? 0), by = B.y + (style.dy2 ?? 0);
            const d = `M ${ex1} ${ay} C ${mid} ${ay}, ${mid} ${by}, ${ex2} ${by}`;
            // Drawn in along its length through a mask, so a dashed curve keeps its dashes while it grows.
            return (
              <React.Fragment key={i}>
                {draw < 1 ? <mask id={`em${i}`} maskUnits="userSpaceOnUse" x={0} y={0} width={1080} height={1920}>
                  <path d={d} fill="none" stroke="#fff" strokeWidth={sw + 30} pathLength={1} strokeDasharray={`${draw} 1`} /></mask> : null}
                <path d={d} fill="none" stroke={lineCol} strokeWidth={sw} strokeDasharray={dash} strokeLinecap="round"
                  markerEnd={draw > 0.97 ? mk : undefined} mask={draw < 1 ? `url(#em${i})` : undefined}
                  opacity={Math.min(A.opacity, B.opacity)} />
              </React.Fragment>
            );
          }
          if (cardStyle !== 'outline') {
            return (
              <line key={i} x1={x1} y1={y1} x2={lerp(x1, x2, draw)} y2={lerp(y1, y2, draw)} stroke={lineCol} strokeWidth={sw}
                strokeDasharray={dash} strokeLinecap="round" markerEnd={draw > 0.97 ? mk : undefined} opacity={Math.min(A.opacity, B.opacity)} />
            );
          }
          if (style.route === 'elbow') {
            // Out of A's side, along a vertical spine halfway across the gap, into B's side.
            const ex1 = A.x + sx * A.w / 2, ex2 = B.x - sx * (B.w / 2 + 6), mid = (ex1 + ex2) / 2;
            const d = `M ${ex1} ${A.y} H ${mid} V ${B.y} H ${ex2}`;
            const op = Math.min(A.opacity, B.opacity) * Math.min(1, draw);
            return (
              <React.Fragment key={i}>
                {style.glow ? (
                  <path d={d} fill="none" stroke={style.tone ? ec : brand.accentA} strokeWidth={sw + 14 + 10 * ep}
                    strokeLinejoin="round" opacity={0.25 * op} />
                ) : null}
                <path d={d} fill="none" stroke={ec} strokeWidth={sw} strokeLinejoin="round" strokeLinecap="round"
                  markerEnd={style.tone === 'b' ? 'url(#arrow-b)' : style.tone === 'a' ? 'url(#arrow-a)' : 'url(#arrow)'}
                  opacity={op} />
              </React.Fragment>
            );
          }
          return (
            <React.Fragment key={i}>
              {style.glow ? (
                <line x1={x1} y1={y1} x2={lerp(x1, x2, draw)} y2={lerp(y1, y2, draw)} stroke={style.tone ? ec : brand.accentA}
                  strokeWidth={sw + 14 + 10 * ep} strokeLinecap="round" opacity={0.25 * Math.min(A.opacity, B.opacity)} />
              ) : null}
              <line x1={x1} y1={y1} x2={lerp(x1, x2, draw)} y2={lerp(y1, y2, draw)}
                stroke={ec} strokeWidth={sw} strokeLinecap="round" strokeDasharray={style.dash ? '16 12' : undefined}
                markerEnd={style.tone === 'b' ? 'url(#arrow-b)' : style.tone === 'a' ? 'url(#arrow-a)' : 'url(#arrow)'}
                opacity={Math.min(A.opacity, B.opacity)} />
            </React.Fragment>
          );
        })}
      </svg>

      {/* Packets */}
      {packets.map((pk, i) => {
        const pos = packetAt(pk);
        if (!pos) return null;
        const hit = pos.done && pk.blocked;
        const shake = hit ? Math.sin(t * 60) * Math.max(0, 1 - (t - pos.end) * 3) * 10 : 0;
        const fade = pos.done && !pk.blocked ? Math.max(0, 1 - (t - pos.end) * 2) : 1;
        // Arrival: a ring pulses out from the card the packet lands on (looks only).
        const ring = look && pos.done && !pk.blocked && t - pos.end < 0.5 ? (t - pos.end) / 0.5 : -1;
        const color = hit ? brand.accentB : brand.accentA;
        if (pk.until !== undefined && t >= pk.until) return null;
        const gone = pk.until === undefined ? 1 : fadeWin(t, pk.start, pk.until);
        return (
          <React.Fragment key={i}>
          {ring >= 0 ? <div style={{position: 'absolute', left: pos.to.x - pos.to.w / 2 - 24 * ring, top: pos.to.y - hOf(pos.to) / 2 - 24 * ring,
            width: pos.to.w + 48 * ring, height: hOf(pos.to) + 48 * ring, borderRadius: 26, border: `3px solid ${brand.accentA}`,
            opacity: (1 - ring) * 0.8, pointerEvents: 'none'}} /> : null}
          {hit ? (
            // The stop mark sits across the edge: a bar under a vertical edge, an upright bar in front of a horizontal one.
            <div style={{position: 'absolute', borderRadius: 4,
              ...(pos.vertical ? {left: pos.x - 60, top: pos.y + 10, width: 120, height: 8} : {left: pos.x + 18, top: pos.y - 50, width: 8, height: 100}),
              backgroundColor: brand.accentB, transform: `${pos.vertical ? 'scaleX' : 'scaleY'}(${pop(pos.end)})`, opacity: gone}} />
          ) : null}
          {look?.comet ? (() => {
            // A glowing dot with a fading tail pointing back along its path.
            const back = packetAt({...pk, start: pk.start + 0.12});
            const dx = back ? pos.x - back.x : 0, dy = back ? pos.y - back.y : 0;
            const len = Math.hypot(dx, dy) || 1;
            const tl = pos.done ? 0 : 56;
            return (
              <svg width={1080} height={1920} style={{position: 'absolute', inset: 0, opacity: Math.min(fade, gone)}}>
                <defs><linearGradient id={`tail${i}`} gradientUnits="userSpaceOnUse" x1={pos.x - (dx / len) * tl} y1={pos.y - (dy / len) * tl} x2={pos.x} y2={pos.y}>
                  <stop offset="0" stopColor={color} stopOpacity={0} /><stop offset="1" stopColor={color} /></linearGradient></defs>
                <line x1={pos.x - (dx / len) * tl} y1={pos.y - (dy / len) * tl} x2={pos.x} y2={pos.y} stroke={`url(#tail${i})`} strokeWidth={8} strokeLinecap="round" />
                <circle cx={pos.x + shake} cy={pos.y} r={11} fill="#E6F8FF" style={{filter: `drop-shadow(0 0 8px ${color}) drop-shadow(0 0 18px ${color})`}} />
              </svg>
            );
          })() : (
          <div style={{position: 'absolute', left: pos.x - 14 + shake, top: pos.y - 14, width: 28, height: 28,
            borderRadius: 14, backgroundColor: color, boxShadow: `0 0 0 10px ${color}40`, opacity: Math.min(fade, gone)}} />
          )}
          </React.Fragment>
        );
      })}

      {/* Nodes */}
      {Object.entries(resolved).sort(([, x], [, y]) => Number(!!y.under) - Number(!!x.under)).map(([id, n]) => {
        const def = nodes[id];
        const tone = n.tone ?? def.tone;
        const color = toneColor(tone);
        const h = hOf(n);
        // Looks breathe slowly; the original style keeps its quick pulse.
        const glow = n.glow ? 0.5 + 0.5 * Math.sin(t * (look ? 4 : 9)) : 0;
        const sub = n.sub ?? def.sub;
        const frame0 = {position: 'absolute' as const, left: n.x - n.w / 2, top: n.y - h / 2, width: n.w, height: h,
          opacity: n.opacity, transform: `scale(${0.85 + 0.15 * Math.min(1, n.appear)})`,
          backgroundColor: brand.canvas, boxSizing: 'border-box' as const,
          boxShadow: `0 16px 36px rgba(17,26,46,0.12)${glow ? `, 0 0 0 ${8 + 10 * glow}px ${tone === 'b' ? brand.accentB : brand.accentA}40` : ''}`};
        const pill = n.pill ?? def.pill;
        if (def.kind === 'tile') {
          // A big filled tile (an answer letter, a ×3 layer), its sub written below it.
          return (
            <div key={id} data-box={`card ${id}`} style={{...frame0, backgroundColor: 'transparent', boxShadow: 'none', display: 'flex', flexDirection: 'column', alignItems: 'center'}}>
              <div style={{width: '100%', height: '100%', flex: 'none', borderRadius: 16, display: 'flex', alignItems: 'center', justifyContent: 'center',
                backgroundColor: tone === 'b' ? `${color}24` : tone === 'dark' || tone === 'muted' ? brand.surface : `${color}26`,
                border: `3px solid ${tone ? color : 'transparent'}`, fontSize: Math.min(n.w * 0.42, h * 0.5, (n.w * 0.86) / (String(n.label ?? def.label).length * 0.62)), fontWeight: 900, color: brand.textPrimary,
                boxShadow: glow ? `0 0 0 ${6 + 8 * glow}px ${color}40` : undefined}}>{n.label ?? def.label}</div>
              {sub ? <div data-out style={{position: 'absolute', top: '100%', fontFamily: MONO, fontSize: MIN_TEXT, color: brand.textMuted, marginTop: 8, whiteSpace: 'nowrap'}}>{sub}</div> : null}
            </div>
          );
        }
        if (cardStyle === 'index') {
          // Paper index card, slightly tilted, pinned; the hot card (tone b) gets the accent border.
          const order = Object.keys(resolved).indexOf(id);
          const hot = tone === 'b';
          return (
            <div key={id} data-box={`card ${id}`} style={{...frame0, backgroundColor: hot ? '#FFF4EC' : '#FFFDF8', border: hot ? `5px solid ${color}` : '2px solid #CDBB9C',
              borderRadius: 8, boxShadow: `0 14px 26px rgba(70,50,20,.28)${glow ? `, 0 0 0 ${6 + 8 * glow}px ${color}40` : ''}`,
              transform: `${frame0.transform} rotate(${[-1.2, 0.6, -0.4, 0.8][order % 4]}deg)`, display: 'flex', alignItems: 'center', padding: '0 34px'}}>
              <i style={{position: 'absolute', left: 'calc(50% - 13px)', top: -13, width: 26, height: 26, borderRadius: 13,
                backgroundColor: hot ? color : brand.textMuted, boxShadow: '0 3px 6px rgba(0,0,0,.3)'}} />
              <div style={{flex: 1}}>
                <div style={{fontSize: 44, fontWeight: 800, color: brand.textPrimary}}>{n.label ?? def.label}</div>
                {sub ? <div style={{fontFamily: MONO, fontSize: def.mono === false ? 30 : MIN_TEXT, color: brand.textMuted, marginTop: 6}}>{rich(sub, brand.accentB)}</div> : null}
              </div>
              {pill ? <span style={{display: 'inline-block', transform: `scale(${1 + 0.25 * Math.sin(Math.PI * (n.punch ?? 0))})`}}><PillEl p={pill} size={28} /></span> : null}
            </div>
          );
        }
        if (def.kind === 'hub') {
          const u = badgeUrl('dark');
          return (
            <div key={id} data-box={`card ${id}`} style={{...frame0, backgroundColor: '#16181D', borderRadius: 26, border: `3px solid ${color}`,
              boxShadow: `0 0 0 ${8 + 6 * glow}px ${color}26, 0 16px 30px rgba(0,0,0,.25)`, display: 'flex', flexDirection: 'column',
              alignItems: 'center', justifyContent: 'center', gap: 8}}>
              {u ? <BadgeImg size={Math.min(78, h * 0.45)} v="dark" /> : <Icon svg={icons[def.icon]} size={Math.min(56, h * 0.36)} color={color} />}
              <div style={{fontFamily: MONO, fontSize: MIN_TEXT, fontWeight: 800, color: '#FFFFFF', whiteSpace: 'nowrap'}}>{n.label ?? def.label}</div>
            </div>
          );
        }
        if (cardStyle === 'dark') {
          // Dark node card on a light app (explainer): small mono label, big title, status pill.
          // It grows (about its centre) to fit a controls row plus a pill.
          const need = 36 + (sub ? 22 : 0) + 42 + (def.controls ? 42 : 0) + (pill ? 40 : 0);
          const hh = Math.max(h, need);
          return (
            <div key={id} data-box={`card ${id}`} style={{...frame0, height: hh, top: n.y - hh / 2, backgroundColor: '#16181D', borderRadius: 20, padding: '18px 22px',
              boxShadow: `0 12px 26px rgba(0,0,0,.18)${glow ? `, 0 0 0 ${6 + 8 * glow}px ${color}40` : ''}`}}>
              {sub ? <div style={{fontFamily: MONO, fontSize: MIN_TEXT, color: '#8D9BBE', letterSpacing: 2}}>{sub}</div> : null}
              <div style={{fontSize: 34, fontWeight: 800, color: '#FFFFFF', marginTop: 4}}>{n.label ?? def.label}</div>
              {def.controls ? (
                <div style={{display: 'flex', gap: 8, marginTop: 10}}>
                  {def.controls.map((c, ci) => <span key={ci} style={{fontSize: MIN_TEXT, fontWeight: 700, padding: '4px 12px', borderRadius: 8,
                    color: ci === n.active ? '#16181D' : '#C9D1E3', backgroundColor: ci === n.active ? '#E7ECF7' : '#2A2D36'}}>{c}</span>)}
                </div>
              ) : null}
              {pill ? <div style={{marginTop: 10, transform: `scale(${1 + 0.25 * Math.sin(Math.PI * (n.punch ?? 0))})`, transformOrigin: 'left center'}}><PillEl p={pill} size={20} /></div> : null}
            </div>
          );
        }
        if (cardStyle === 'glow') {
          // Glow card on a dark grid: tinted icon tile, title, mono sub, step number, status pill.
          return (
            <div key={id} data-box={`card ${id}`} style={{...frame0, backgroundColor: 'rgba(13,20,36,.92)', border: `2px solid ${color}`, borderRadius: 22,
              padding: '20px 22px', boxShadow: `0 0 ${34 + 20 * glow}px ${color}${glow ? '88' : '44'}`}}>
              <div style={{display: 'flex', alignItems: 'center', gap: 14}}>
                <div style={{width: 52, height: 52, flex: 'none', borderRadius: 14, backgroundColor: `${color}22`, border: `2px solid ${color}`,
                  display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
                  <Icon svg={icons[def.icon]} size={30} color={color} />
                </div>
                <div><div style={{fontSize: 34, fontWeight: 800, color: '#FFFFFF', lineHeight: 1}}>{n.label ?? def.label}</div>
                  {sub ? <div style={{fontFamily: MONO, fontSize: MIN_TEXT, color: '#8D9BBE', marginTop: 6}}>{sub}</div> : null}</div>
                {def.num ? <span style={{marginLeft: 'auto', alignSelf: 'flex-start', fontFamily: MONO, fontSize: MIN_TEXT, color}}>{def.num}</span> : null}
              </div>
              {pill ? <div style={{marginTop: 20, transform: `scale(${1 + 0.25 * Math.sin(Math.PI * (n.punch ?? 0))})`, transformOrigin: 'left center'}}><PillEl p={pill} size={22} /></div> : null}
            </div>
          );
        }
        if (n.row) {
          const icon = Math.min(64, h * 0.46);
          return (
            <div key={id} data-box={`card ${id}`} style={{...frame0, border: `5px solid ${color}`, borderRadius: 26, display: 'flex',
              alignItems: 'center', gap: 28, padding: '0 34px'}}>
              <div style={{width: icon * 1.5, height: icon * 1.5, flex: 'none', borderRadius: '50%', backgroundColor: brand.surface,
                display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
                <Icon svg={icons[def.icon]} size={icon} color={color} />
              </div>
              <div style={{fontSize: 46, fontWeight: 900, color: brand.textPrimary}}>{n.label ?? def.label}</div>
              {sub ? <div style={{marginLeft: 'auto', fontSize: Math.min(32, (n.w * 0.42) / (String(sub).length * 0.58)), fontWeight: 800, color, textAlign: 'right',
                whiteSpace: 'nowrap', fontFamily: def.mono ? MONO : FONT}}>{sub}</div> : null}
            </div>
          );
        }
        const iconSize = n.w * 0.34;
        return (
          <div key={id} data-box={`card ${id}`} style={{...frame0, border: `${Math.max(4, n.w / 55)}px solid ${color}`, borderRadius: n.w * 0.12,
            display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: n.w * 0.05,
            padding: n.w * 0.06}}>
            <div style={{width: iconSize * 1.45, height: iconSize * 1.45, borderRadius: '50%', backgroundColor: brand.surface,
              display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
              <Icon svg={icons[def.icon]} size={iconSize} color={color} />
            </div>
            {/* long single-word labels (file names) shrink to fit the card instead of spilling past it */}
            <div style={{fontSize: Math.min(n.w * 0.175, (n.w * 0.86) / (Math.max(...String(n.label ?? def.label).split(' ').map((w) => w.length)) * 0.7)),
              fontWeight: 900, color: brand.textPrimary, lineHeight: 1.05, textAlign: 'center',
              fontFamily: def.mono ? MONO : FONT}}>
              {n.label ?? def.label}
            </div>
            {sub ? (
              <div style={{fontSize: Math.max(28, n.w * 0.11), fontWeight: 700, color, lineHeight: 1.15, textAlign: 'center',
                fontFamily: def.mono ? MONO : FONT}}>{sub}</div>
            ) : null}
          </div>
        );
      })}

      {/* Chips (e.g. a score above a node) */}
      {chips.filter((c) => within(t, c.at, c.until)).map((c, i) => {
        const n = resolved[c.node];
        if (!n) return null;
        const a = pop(c.at);
        const B = c.between ? resolved[c.between[1]] : null;
        const A0 = c.between ? resolved[c.between[0]] : null;
        const cx = A0 && B ? (A0.x + A0.w / 2 + B.x - B.w / 2) / 2 : n.x;
        const bad = c.toneAt !== undefined && t >= c.toneAt;
        return (
          <div key={i} style={{position: 'absolute', left: cx + (c.dx ?? 0), top: n.y - hOf(n) / 2 + (c.dy ?? -86),
            whiteSpace: 'nowrap', opacity: Math.min(fadeWin(t, c.at, c.until), a * 1.4),
            transform: `translateX(-50%) scale(${0.7 + 0.3 * a})`}}>
            {/* nowrap and centred on its anchor: a fixed-width box wrapped two-word chips and clipped them */}
            <span style={{display: 'inline-block', fontSize: 40, fontWeight: 900, lineHeight: 1.2, color: '#FFFFFF',
              backgroundColor: bad ? brand.accentB : brand.accentA, padding: '8px 22px', borderRadius: 40}}>{c.text}</span>
          </div>
        );
      })}

      {/* Badges on a node's corner */}
      {badges.filter((b) => within(t, b.at, b.until)).map((b, i) => {
        const n = resolved[b.node];
        if (!n) return null;
        const a = pop(b.at);
        const size = 76;
        return (
          <div key={i} style={{position: 'absolute', left: n.x + n.w / 2 - size * 0.95, top: n.y - hOf(n) / 2 - size * 0.4,
            width: size, height: size, borderRadius: size / 2, backgroundColor: brand.canvas,
            border: `5px solid ${toneColor(b.tone ?? 'b')}`, display: 'flex', alignItems: 'center', justifyContent: 'center',
            opacity: fadeWin(t, b.at, b.until), transform: `scale(${a})`}}>
            <Icon svg={icons[b.icon]} size={size * 0.6} color={toneColor(b.tone ?? 'b')} stroke={2.6} />
          </div>
        );
      })}

      {/* Meter with an optional threshold tick */}
      {meters.filter((m) => within(t, m.at, m.until)).map((m, i) => {
        const fill = m.at <= 0 ? m.value : interpolate(t, [m.at + 0.15, m.at + 1.2], [0, m.value], {
          extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic)});
        if (m.w !== undefined) {
          const col = toneColor(m.tone);
          const left = (m.x ?? SAFE.left + W / 2) - m.w / 2;
          const shown = m.percent === false ? fill.toFixed(2) : `${Math.round(fill * 100)}%`;
          return (
            <div key={i} style={{position: 'absolute', top: m.y, left, width: m.w, opacity: fadeWin(t, m.at, m.until),
              transform: `translateY(${(1 - pop(m.at)) * 16}px)`}}>
              <div style={{fontSize: 76, fontWeight: 900, color: col, lineHeight: 1}}>{shown}</div>
              <div style={{marginTop: 6, fontSize: 32, fontWeight: 800, color: brand.textPrimary, whiteSpace: 'nowrap'}}>{m.label}</div>
              <div style={{marginTop: 10, height: 36, borderRadius: 18, backgroundColor: brand.surface, border: `3px solid ${brand.stroke}`}}>
                <div style={{width: `${fill * 100}%`, height: '100%', backgroundColor: col, borderRadius: 18}} />
              </div>
              <div style={{marginTop: 8, fontSize: 28, fontWeight: 700, color: brand.textMuted, whiteSpace: 'nowrap'}}>{m.caption}</div>
            </div>
          );
        }
        const trackW = W - 20;
        return (
          <div key={i} style={{position: 'absolute', top: m.y, left: SAFE.left + 10, width: trackW, opacity: fadeWin(t, m.at, m.until)}}>
            <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', marginBottom: 14}}>
              <span style={{fontSize: 40, fontWeight: 800, color: brand.textPrimary}}>{m.label}</span>
              <span />
            </div>
            <div style={{position: 'relative', height: 56, borderRadius: 28, backgroundColor: brand.surface, border: `3px solid ${brand.stroke}`}}>
              <div style={{width: `${fill * 100}%`, height: '100%', backgroundColor: brand.accentA, borderRadius: 28}} />
              <span style={{position: 'absolute', top: -118, left: `${fill * 100}%`, transform: 'translateX(-50%)', fontSize: 96, fontWeight: 900, color: brand.accentA, lineHeight: 1}}>{fill.toFixed(2)}</span>
              {m.threshold !== undefined ? (
                <div style={{position: 'absolute', left: `${m.threshold * 100}%`, top: -18, height: 92, borderLeft: `5px dashed ${brand.textPrimary}`}}>
                  <span style={{position: 'absolute', top: 96, left: -70, width: 140, textAlign: 'center', fontSize: MIN_TEXT,
                    fontWeight: 700, color: brand.textPrimary}}>{m.threshold.toFixed(2)} limit</span>
                </div>
              ) : null}
            </div>
            <div style={{marginTop: 64, fontSize: 40, fontWeight: 700, color: brand.textMuted, textAlign: 'center'}}>{m.caption}</div>
          </div>
        );
      })}

      {/* Tile grids: tiles, stamps swept across them, corner marks, glows */}
      {grids.filter((g) => within(t, g.at, g.until)).map((g, gi) => {
        const red = new Set(g.red ?? []);
        const pick = (sel: TileSel | undefined, i: number) =>
          sel === undefined || sel === 'all' ? true : sel === 'red' ? red.has(i) : sel === 'rest' ? !red.has(i) : sel.includes(i);
        const order = (sel: TileSel | undefined, i: number) => {
          let n = 0;
          for (let j = 0; j < i; j++) if (pick(sel, j)) n++;
          return n;
        };
        const gw = g.cols * g.size + (g.cols - 1) * g.gap;
        const left0 = g.x - gw / 2;
        return (
          <div key={gi} style={{position: 'absolute', left: 0, top: 0, opacity: fadeWin(t, g.at, g.until)}}>
            {Array.from({length: g.count}, (_, i) => {
              const cx = left0 + (i % g.cols) * (g.size + g.gap);
              const cy = g.y + Math.floor(i / g.cols) * (g.size + g.gap);
              const isRed = red.has(i);
              const glow = (g.glows ?? []).find((x) => within(t, x.at, x.until) && pick(x.tiles, i));
              const gk = glow ? Math.min(fadeWin(t, glow.at, glow.until), glow.pulse ? 0.55 + 0.45 * Math.sin((t - glow.at) * 7) : 1) : 0;
              const gcol = glow ? toneColor(glow.tone ?? (isRed ? 'b' : 'a')) : brand.accentA;
              const border = isRed ? brand.accentB : brand.stroke;
              const stamp = (g.stamps ?? []).filter((x) => pick(x.tiles, i)).find((x) => {
                const st = x.at + order(x.tiles, i) * (x.stagger ?? 0);
                return within(t, st, x.until);
              });
              const marks = (g.marks ?? []).filter((x) => pick(x.tiles, i) && within(t, x.at + order(x.tiles, i) * (x.stagger ?? 0), x.until));
              return (
                <div key={i} style={{position: 'absolute', left: cx, top: cy, width: g.size, height: g.size, borderRadius: 18,
                  backgroundColor: isRed ? `${brand.accentB}1F` : brand.surface, border: `${isRed ? 5 : 3}px solid ${border}`,
                  boxShadow: gk > 0 ? `0 0 ${Math.round(28 * gk)}px ${Math.round(6 * gk)}px ${gcol}` : 'none',
                  transform: `scale(${1 + 0.05 * gk})`, display: 'flex', alignItems: 'center', justifyContent: 'center'}}>
                  {stamp ? (() => {
                    const st = stamp.at + order(stamp.tiles, i) * (stamp.stagger ?? 0);
                    const a = st <= 0 ? 1 : spring({frame: frame - st * fps, fps, config: {damping: 12, stiffness: 220, mass: 0.5}});
                    const col = toneColor(stamp.tone);
                    return (
                      <span style={{fontSize: g.size * 0.22, fontWeight: 900, letterSpacing: 1, color: col, border: `3px solid ${col}`,
                        borderRadius: 8, padding: '2px 6px', opacity: Math.min(1, a * 1.3) * fadeWin(t, st, stamp.until),
                        transform: `rotate(-8deg) scale(${lerp(1.8, 1, Math.min(1, a))})`}}>{stamp.text}</span>
                    );
                  })() : null}
                  {marks.map((mk, mi) => {
                    const st = mk.at + order(mk.tiles, i) * (mk.stagger ?? 0);
                    const a = pop(st);
                    const ms = g.size * 0.42;
                    const col = toneColor(mk.tone);
                    return (
                      <div key={mi} style={{position: 'absolute', right: -ms * 0.3, top: -ms * 0.3, width: ms, height: ms, borderRadius: ms / 2,
                        backgroundColor: col, display: 'flex', alignItems: 'center', justifyContent: 'center', transform: `scale(${a})`}}>
                        <Icon svg={icons[mk.icon]} size={ms * 0.7} color="#FFFFFF" stroke={3.2} />
                      </div>
                    );
                  })}
                </div>
              );
            })}
          </div>
        );
      })}

      {/* Notes (e.g. a policy rule in mono) */}
      {notes.filter((n) => within(t, n.at, n.until)).map((n, i) => {
        const a = pop(n.at);
        return (
          <div key={i} style={{position: 'absolute', top: n.y, left: SAFE.left, width: W, display: 'flex', justifyContent: 'center',
            opacity: Math.min(fadeWin(t, n.at, n.until), a * 1.4), transform: `translateY(${(1 - a) * 20}px)`}}>
            <span style={{fontFamily: n.mono ? MONO : FONT, fontSize: 38, fontWeight: 700, color: brand.textPrimary,
              backgroundColor: brand.surface, border: `3px solid ${n.flipAt === undefined || t >= n.flipAt ? brand.accentB : brand.textMuted}`, borderRadius: 16, padding: '14px 26px'}}>{n.text}</span>
          </div>
        );
      })}

      {/* Big numbers and timers: a count runs from `from` to `to` over `dur`; steps jump with a punch */}
      {(p.bigs ?? []).filter((b) => within(t, b.at, b.until)).map((b, i) => {
        const a = pop(b.at);
        let text = b.text ?? '';
        let tone = b.tone;
        let punch = 0;
        if (b.count) {
          const k = b.at <= 0 && b.count.dur <= 0 ? 1 : interpolate(t, [b.at, b.at + b.count.dur], [0, 1],
            {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: b.count.format === 'clock' ? Easing.linear : Easing.out(Easing.cubic)});
          const v = lerp(b.count.from, b.count.to, k);
          if (b.count.format === 'clock') {
            const s = Math.floor(v);
            text = [Math.floor(s / 3600), Math.floor(s / 60) % 60, s % 60].map((x) => String(x).padStart(2, '0')).join(':');
          } else text = `${Math.round(v)}${b.count.suffix ?? ''}`;
        }
        const step = (b.steps ?? []).filter((x) => t >= x.at).pop();
        let label = b.label;
        if (step) {
          text = step.text;
          label = step.label ?? label;
          tone = step.tone ?? tone;
          punch = step.at <= 0 ? 0 : Math.max(0, 1 - (t - step.at) / 0.35);
        }
        const col = tone ? toneColor(tone) : brand.textPrimary;
        const fam = b.font === 'mono' ? MONO : b.font === 'serif' ? SERIF : FONT;
        return (
          <div key={i} style={{position: 'absolute', left: b.x, top: b.y, width: b.w, textAlign: b.align ?? 'left',
            opacity: Math.min(fadeWin(t, b.at, b.until), a * 1.4), transform: `scale(${(0.9 + 0.1 * a) * (1 + 0.12 * Math.sin(Math.PI * punch))})`,
            transformOrigin: b.align === 'center' ? 'center top' : 'left top'}}>
            {label ? <div style={{fontFamily: MONO, fontSize: MIN_TEXT, letterSpacing: 4, color: toneColor(b.labelTone ?? 'b'), marginBottom: 6}}>● {label}</div> : null}
            <div style={{fontFamily: fam, fontSize: b.size, fontWeight: b.font === 'mono' ? 700 : 800, lineHeight: 1, color: col,
              letterSpacing: b.font === 'serif' ? -b.size * 0.036 : -b.size * 0.02, whiteSpace: 'nowrap',
              textShadow: b.glow ? `0 0 40px ${brand.accentA}59` : undefined}}>{text}</div>
          </div>
        );
      })}

      {/* Row lists: a table with pills, CI steps with statuses, or a poll. Rows not yet in keep their
          space, so the table never jumps; cells stamp in at their own times. */}
      {(p.rows ?? []).filter((r) => within(t, r.at, r.until)).map((rl, i) => {
        const size = rl.size ?? (rl.style === 'table' ? 30 : 36);
        const statusCol: Record<Status, string> = {ok: toneColor('ok'), bad: toneColor('b'), off: brand.textMuted, run: toneColor('a')};
        const statusOf = (r: Row, at: number): {st?: Status; since: number} => {
          const tl = r.timeline ?? (r.status ? [{at: r.statusAt ?? at, status: r.status}] : []);
          const cur = tl.filter((x) => t >= x.at || x.at <= 0).pop();
          return cur ? {st: cur.status, since: cur.at} : {st: r.status || r.timeline ? 'off' : undefined, since: -1};
        };
        return (
          <div key={i} style={{position: 'absolute', left: rl.x, top: rl.y, width: rl.w, opacity: fadeWin(t, rl.at, rl.until),
            ...(rl.bg ? {backgroundColor: rl.bg, padding: '18px 24px', borderRadius: 22} : {}),
            ...(rl.style === 'poll' ? {backgroundColor: '#FFFFFF', padding: '28px 34px 32px', borderRadius: 28,
              boxShadow: '0 20px 44px rgba(80,60,30,.16)'} : {})}}>
            {rl.title ? <div style={{fontSize: 28, fontWeight: 700, color: '#8A7B66', marginBottom: 4}}>{rl.title}</div> : null}
            {rl.columns ? (
              <div style={{display: 'flex', fontFamily: MONO, fontSize: MIN_TEXT, letterSpacing: 2, color: '#8A7B66', height: 40, alignItems: 'center', padding: '0 14px'}}>
                {rl.columns.map((c, ci) => <span key={ci} style={ci === 0 ? {width: 56} : ci === 1 ? {flex: 1} : {width: 140, textAlign: 'center'}}>{c}</span>)}
              </div>
            ) : null}
            {rl.rows.map((r, ri) => {
              const at = r.at ?? rl.at;
              const hidden = t < at && at > 0;
              const a = hidden ? 0 : pop(at);
              const hot = r.tone !== undefined && t >= (r.toneAt ?? at);
              const hc = hot ? toneColor(r.tone) : null;
              const {st, since} = statusOf(r, at);
              const shake = st === 'bad' && since > 0 ? Math.sin(t * 55) * Math.max(0, 1 - (t - since) / 0.4) * 10 : 0;
              const enter: React.CSSProperties = {opacity: Math.min(1, a * 1.4), transform: `translate(${shake}px, ${(1 - a) * 18}px)`,
                visibility: hidden ? 'hidden' : 'visible'};
              if (rl.style === 'table') {
                return (
                  <div key={ri} style={{...enter, display: 'flex', alignItems: 'center', height: 70, padding: '0 14px',
                    transition: 'none', ...(hc ? {backgroundColor: `${hc}18`, border: `4px solid ${hc}`, borderRadius: 12} : {borderBottom: '1px solid #E4D9C6'})}}>
                    <span style={{fontFamily: MONO, width: 56, color: '#8A7B66', fontSize: MIN_TEXT}}>{String(ri + 1).padStart(2, '0')}</span>
                    <span style={{flex: 1, fontSize: hc ? size + 4 : size, fontWeight: hc ? 800 : 500, color: '#111A2E'}}>{r.text}</span>
                    {(r.cells ?? []).map((c, ci) => {
                      const cat = c.at ?? at;
                      const ca = t < cat && cat > 0 ? 0 : pop(cat);
                      return (
                        <span key={ci} style={{width: 140, textAlign: 'center', display: 'inline-block'}}>
                          {ca > 0 ? <span style={{display: 'inline-block', opacity: Math.min(1, ca * 1.5), transform: `scale(${lerp(1.7, 1, Math.min(1, ca))})`}}>
                            <PillEl p={c} size={24} /></span>
                            : <span style={{display: 'inline-block', width: 84, height: 30, borderRadius: 15, border: '2px dashed #D6CBB8'}} />}
                        </span>
                      );
                    })}
                  </div>
                );
              }
              if (rl.style === 'steps') {
                const col = st ? statusCol[st] : brand.textMuted;
                const spin = st === 'run';
                return (
                  <React.Fragment key={ri}>
                    {ri > 0 ? <div style={{width: 4, height: 20, backgroundColor: '#C9BFAE', marginLeft: 48,
                      visibility: hidden || (t < (rl.rows[ri - 1].at ?? rl.at) && (rl.rows[ri - 1].at ?? rl.at) > 0) ? 'hidden' : 'visible'}} /> : null}
                    <div style={{...enter, display: 'flex', alignItems: 'center', minHeight: r.sub && st === 'bad' ? 120 : 84, padding: '10px 26px',
                      border: `3px solid ${col}`, borderRadius: 16, backgroundColor: st === 'bad' ? `${col}18` : spin ? `${col}0F` : '#FFFFFF',
                      opacity: (st === 'off' ? 0.5 : 1) * Number(enter.opacity)}}>
                      <span style={{width: 46, height: 46, flex: 'none', borderRadius: 23, backgroundColor: spin ? 'transparent' : col, color: '#fff', display: 'flex',
                        alignItems: 'center', justifyContent: 'center', fontWeight: 800, fontSize: 28,
                        ...(spin ? {border: `5px solid ${col}33`, borderTopColor: col, transform: `rotate(${t * 540}deg)`, boxSizing: 'border-box'} : {})}}>
                        {st === 'ok' ? '✓' : st === 'bad' ? '✕' : spin ? '' : '·'}</span>
                      <div style={{marginLeft: 20}}>
                        <div style={{fontSize: size, fontWeight: 700, color: '#111A2E'}}>{r.text}</div>
                        {r.sub && st === 'bad' ? <div style={{fontFamily: MONO, fontSize: 28, color: col, marginTop: 4}}>
                          {r.sub.slice(0, Math.ceil(r.sub.length * Math.min(1, since <= 0 ? 1 : (t - since) / 0.5)))}</div> : null}
                      </div>
                      {spin ? <span style={{marginLeft: 'auto', fontFamily: MONO, fontSize: MIN_TEXT, color: col}}>running…</span> : null}
                    </div>
                  </React.Fragment>
                );
              }
              // poll: neutral options; a tone marks the picked one only from toneAt
              const pc = hc ?? '#D6CBB8';
              return (
                <div key={ri} style={{...enter, marginTop: 18, border: `3px solid ${pc}`, borderRadius: 18, padding: 22, fontSize: size,
                  fontWeight: 700, display: 'flex', gap: 18, alignItems: 'center', color: '#111A2E', backgroundColor: hc ? `${hc}12` : '#FFFFFF'}}>
                  <span style={{width: 34, height: 34, flex: 'none', borderRadius: 17, border: `4px solid ${hc ?? '#B8AC98'}`,
                    backgroundColor: hc ? hc : 'transparent', boxShadow: hc ? 'inset 0 0 0 5px #fff' : undefined}} />{r.text}
                </div>
              );
            })}
          </div>
        );
      })}

      {/* Bars: columns rising one after another in a panel, or lanes (a typed label, a filling bar, a counter) */}
      {(p.bars ?? []).filter((b) => within(t, b.at, b.until)).map((b, i) => {
        if (b.kind === 'lanes') {
          const lim = b.limit && t >= (b.limit.at ?? b.at) ? b.limit : null;
          return (
            <div key={i} style={{position: 'absolute', left: b.x, top: b.y, width: b.w, fontFamily: MONO, opacity: fadeWin(t, b.at, b.until)}}>

              {(b.lanes ?? []).map((ln, j) => {
                const col = toneColor(ln.tone);
                const la = ln.at ?? b.at;
                const typed = la <= 0 ? 1 : Math.min(1, Math.max(0, (t - la) / 0.6));
                const fs = ln.fillAt ?? la + 0.7;
                const g = la <= 0 && !ln.dur ? 1 : interpolate(t, [fs, fs + (ln.dur ?? 0.8)], [0, 1],
                  {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.quad)});
                const label = `$ ${ln.label}`;
                const num = ln.count !== undefined ? `${Math.round(ln.count * g)}${ln.suffix ?? ''}` : ln.text;
                return (
                  <div key={j} style={{marginBottom: 30, visibility: t < la && la > 0 ? 'hidden' : 'visible'}}>
                    <div style={{fontSize: 38, color: brand.textPrimary, whiteSpace: 'pre'}}>{label.slice(0, Math.ceil(label.length * typed))}{typed < 1 ? '▌' : ''}</div>
                    <div style={{display: 'flex', alignItems: 'center', gap: 22, marginTop: 8, height: 80, position: 'relative'}}>
                      {lim ? <div style={{position: 'absolute', left: lim.value * (b.w - 240), top: -6, height: 92, zIndex: 2,
                        borderLeft: `4px dashed ${toneColor('b')}`, opacity: Math.min(1, pop(lim.at ?? b.at) * 1.4)}}>
                        {j === (b.lanes ?? []).length - 1 ? <span style={{position: 'absolute', left: 10, top: 96, fontSize: MIN_TEXT, color: toneColor('b'), whiteSpace: 'nowrap'}}>{lim.label}</span> : null}
                      </div> : null}
                      <div style={{height: 80, width: ln.value * (b.w - 240) * g, backgroundColor: col, borderRadius: 4,
                        boxShadow: g > 0 && g < 1 ? `0 0 24px ${col}88` : 'none'}} />
                      <span style={{fontSize: 40, fontWeight: 700, color: col, opacity: g > 0 ? 1 : 0,
                        marginLeft: lim ? Math.max(0, lim.value * (b.w - 240) + 14 - ln.value * (b.w - 240) * g) : 0}}>{num}</span>
                    </div>
                  </div>
                );
              })}
            </div>
          );
        }
        const vals = b.values ?? [];
        const max = b.max ?? Math.max(...vals, b.threshold ?? 0, 1);
        const st = b.stagger ?? 0.08;
        const gr = b.grow ?? 0.6;
        const grow = (j: number) => b.at <= 0 && !b.stagger ? 1 : interpolate(t, [b.at + j * st, b.at + j * st + gr], [0, 1],
          {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.out(Easing.cubic)});
        const inner = b.h - 50 - 44;
        const thY = b.threshold !== undefined ? 22 + 50 + inner * (1 - b.threshold / max) : null;
        return (
          <div key={i} style={{position: 'absolute', left: b.x, top: b.y, width: b.w, height: b.h, opacity: fadeWin(t, b.at, b.until),
            boxSizing: 'border-box', border: `2px solid ${look?.dark ? '#22406A' : brand.stroke}`, borderRadius: 24, padding: '22px 24px',
            backgroundColor: look?.dark ? 'rgba(17,26,46,.7)' : 'rgba(255,255,255,.8)'}}>
            {b.label ? <div style={{fontFamily: MONO, fontSize: MIN_TEXT, color: brand.textMuted}}>{b.label}</div> : null}
            {thY !== null ? (
              <div style={{position: 'absolute', left: 24, right: 24, top: thY, borderTop: `3px dashed ${brand.textMuted}`}}>
                {b.thresholdLabel ? <span style={{position: 'absolute', left: 0, top: -30, fontFamily: MONO, fontSize: MIN_TEXT, color: brand.textMuted}}>{b.thresholdLabel}</span> : null}
              </div>
            ) : null}
            <div style={{position: 'absolute', left: 24, right: 24, bottom: 22, display: 'flex', alignItems: 'flex-end', gap: 12, justifyContent: 'flex-end'}}>
              {vals.map((v0, j) => {
                const g = grow(j);
                const sk = b.settle && t >= b.settle.at ? interpolate(t, [b.settle.at + j * 0.05, b.settle.at + j * 0.05 + 0.8], [0, 1],
                  {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic)}) : 0;
                const v = lerp(v0, b.settle?.values[j] ?? v0, sk);
                const hot = b.threshold !== undefined ? v * g > b.threshold : b.hotFrom !== undefined && j >= b.hotFrom;
                return <div key={j} style={{width: 50, height: (v / max) * inner * g, borderRadius: '6px 6px 0 0', opacity: g > 0 ? 1 : 0,
                  backgroundColor: hot ? brand.accentB : `${brand.accentB}44`, boxShadow: hot ? `0 0 18px ${brand.accentB}99` : 'none'}} />;
              })}
            </div>
          </div>
        );
      })}

      {/* Logs: lines type in at their times (evidence log, terminal output, request log); newestFirst pushes
          new lines in at the top with their timestamps, like an evidence log */}
      {(p.logs ?? []).filter((l) => within(t, l.at, l.until)).map((l, i) => {
        const size = l.size ?? MIN_TEXT;
        const st = l.style ?? 'panel';
        const shown = l.lines.filter((ln) => t >= ln.at || ln.at <= 0);
        const fit = l.h ? Math.max(1, Math.floor((l.h - 32 - (l.title ? 42 : 0)) / (size * 1.55))) : Infinity;
        const ordered = (l.newestFirst ? [...shown].reverse() : shown).slice(...(l.newestFirst ? [0, fit] : [-fit]));
        const dark = st === 'dark';
        return (
          <div key={i} data-box="log" style={{position: 'absolute', left: l.x, top: l.y, width: l.w, height: l.h, overflow: l.h ? 'hidden' : undefined,
            opacity: fadeWin(t, l.at, l.until), boxSizing: 'border-box',
            ...(st === 'panel' ? {backgroundColor: look?.dark ? 'rgba(17,26,46,.8)' : '#FFFFFF', border: `2px solid ${look?.dark ? brand.stroke : '#E1E4EA'}`,
              borderRadius: 18, padding: '16px 22px'} : dark ? {backgroundColor: '#16181D', borderRadius: 18, padding: '16px 22px'}
              : st === 'rule' ? {borderLeft: `4px solid ${brand.stroke}`, paddingLeft: 20} : {})}}>
            {l.title ? <div style={{fontSize: MIN_TEXT, fontWeight: 800, color: dark ? '#FFFFFF' : brand.textPrimary, marginBottom: 8}}>{l.title}</div> : null}
            {ordered.map((ln) => {
              const j = l.lines.indexOf(ln);
              const dur = l.cps ? ln.text.length / l.cps : 0.4;
              const k = ln.at <= 0 ? 1 : Math.min(1, (t - ln.at) / dur);
              const enter = ln.at <= 0 ? 1 : Math.min(1, (t - ln.at) / 0.25);
              const txt = ln.text.slice(0, Math.ceil(ln.text.length * k));
              const last = j === shown.length - 1 && l.lines.indexOf(shown[shown.length - 1]) === j;
              const mk = (l.marks ?? []).filter((m) => within(t, m.at, m.until) && m.lines.includes(j)).pop();
              const mc = mk ? toneColor(mk.tone) : null;
              const mIn = mk ? Math.min(1, mk.at <= 0 ? 1 : (t - mk.at) / 0.18) : 0;
              return (
                <div key={j} style={{display: 'flex', gap: 14, fontFamily: MONO, fontSize: size, lineHeight: 1.55, whiteSpace: 'pre',
                  margin: '0 -10px', padding: '0 10px', borderRadius: 8,
                  ...(mc ? {backgroundColor: `${mc}${mIn > 0.5 ? '26' : '14'}`, boxShadow: `inset 5px 0 0 ${mc}`, fontWeight: 700} : {}),
                  color: ln.tone ? toneColor(ln.tone) : dark ? '#C9D1E3' : brand.textMuted,
                  opacity: enter, transform: l.newestFirst ? `translateY(${(1 - enter) * -14}px)` : undefined,
                  ...(l.newestFirst && j === shown.length - 1 && ln.at > 0 && t - ln.at < 1.2 ? {fontWeight: 700} : {})}}>
                  {l.newestFirst ? <span style={{color: toneColor('a')}}>•</span> : null}
                  <span style={{flex: 1, overflow: 'hidden'}}>{txt}{k < 1 ? '▌' : ''}
                    {l.caret && k >= 1 && last ? <span style={{backgroundColor: brand.textPrimary, opacity: Math.floor(t * 2) % 2 ? 0 : 1, marginLeft: 6}}>&nbsp;</span> : null}</span>
                  {ln.stamp ? <span style={{color: brand.textMuted, opacity: k}}>{ln.stamp}</span> : null}
                </div>
              );
            })}
          </div>
        );
      })}

      {/* Checklists: items tick off as the story moves, the current one lit */}
      {(p.checklists ?? []).filter((c) => within(t, c.at, c.until)).map((c, i) => {
        const dark = c.dark ?? true;
        return (
          <div key={i} data-box="checklist" style={{position: 'absolute', left: c.x, top: c.y, width: c.w, height: c.h, boxSizing: 'border-box', borderRadius: 18,
            padding: '16px 22px', backgroundColor: dark ? '#16181D' : '#FFFFFF', border: dark ? undefined : '2px solid #E1E4EA',
            opacity: fadeWin(t, c.at, c.until)}}>
            <div style={{fontSize: MIN_TEXT, fontWeight: 800, color: dark ? '#FFFFFF' : brand.textPrimary}}>{c.title}</div>
            {c.sub ? <div style={{fontSize: MIN_TEXT, color: '#8D9BBE', marginTop: 2}}>{c.sub}</div> : null}
            <div style={{marginTop: 10}}>
              {c.items.map((it, j) => {
                const done = it.doneAt !== undefined && t >= it.doneAt;
                const active = !done && it.activeAt !== undefined && t >= it.activeAt;
                const ca = done ? pop(it.doneAt!) : 0;
                return (
                  <div key={j} style={{display: 'flex', alignItems: 'center', gap: 12, fontSize: MIN_TEXT, lineHeight: 1.7,
                    color: done || active ? (dark ? '#FFFFFF' : brand.textPrimary) : '#6B7690', fontWeight: active ? 800 : 500}}>
                    <span style={{width: 26, height: 26, flex: 'none', borderRadius: 13, display: 'flex', alignItems: 'center', justifyContent: 'center',
                      fontSize: 16, fontWeight: 900, color: '#fff', backgroundColor: done ? toneColor('ok') : active ? toneColor('a') : 'transparent',
                      border: done || active ? undefined : '2px solid #4A5370', transform: `scale(${done ? 0.8 + 0.2 * ca : 1})`,
                      boxShadow: active ? `0 0 0 ${4 + 3 * Math.sin(t * 5)}px ${toneColor('a')}44` : undefined}}>{done ? '✓' : active ? '' : j + 1}</span>
                    {it.text}
                  </div>
                );
              })}
            </div>
          </div>
        );
      })}

      {/* Tags: a complete stake line (never a caption fragment); 'stamp' lands rotated like a rubber stamp */}
      {(p.tags ?? []).filter((g) => within(t, g.at, g.until)).map((g, i) => {
        const a = pop(g.at);
        const size = g.size ?? 48;
        const st = g.style ?? 'bar';
        const words = g.text.split(' ');
        const box: React.CSSProperties = {position: 'absolute', left: g.x, top: g.y, width: g.w, opacity: Math.min(fadeWin(t, g.at, g.until), a * 1.4),
          transform: `translateY(${(1 - a) * 16}px)`};
        if (st === 'stamp') {
          const col = toneColor(g.tone ?? 'b');
          return <div key={i} data-over style={{...box, transform: `rotate(-7deg) scale(${lerp(1.9, 1, Math.min(1, a))})`, display: 'flex', justifyContent: 'center'}}>
            <span style={{fontFamily: MONO, fontWeight: 900, fontSize: size, color: col, border: `5px solid ${col}`, borderRadius: 12, whiteSpace: 'nowrap',
              padding: '6px 22px', letterSpacing: 3, backgroundColor: look?.dark ? 'rgba(0,0,0,.3)' : 'rgba(255,255,255,.75)'}}>{g.text}</span></div>;
        }
        if (st === 'rule') {
          return <div key={i} style={{...box, borderLeft: `10px solid ${brand.accentB}`, padding: '8px 0 8px 28px', fontFamily: SERIF,
            fontWeight: 700, fontSize: size * 1.2, lineHeight: 1.1, color: brand.accentB,
            clipPath: `inset(0 ${100 - 100 * Math.min(1, a)}% 0 0)`}}>{g.text}</div>;
        }
        if (st === 'pill') {
          return <div key={i} style={box}><PillEl p={{text: g.text, tone: g.tone ?? 'b'}} size={size * 0.8} /></div>;
        }
        const dark = st === 'bar';
        return (
          <div key={i} data-box="tag" style={{...box, display: 'flex', justifyContent: 'center', alignItems: 'center', gap: 16, height: size * 2,
            borderRadius: 22, fontWeight: 800, fontSize: size, backgroundColor: dark ? '#111A2E' : '#FFFFFF',
            color: dark ? '#FFFFFF' : '#111A2E', border: dark ? undefined : '2px solid #E4D9C6', padding: '0 32px', whiteSpace: 'nowrap'}}>
            {words.map((w, wi) => <span key={wi} style={wi === g.hot ? {backgroundColor: brand.accentA, color: '#fff', padding: '0 18px', borderRadius: 12} : {}}>{w}</span>)}
          </div>
        );
      })}

      {/* Cursor: glides between keys; a ring pulses on a click */}
      {p.cursor && p.cursor.length ? (() => {
        const ks = p.cursor;
        if (t < ks[0].at && ks[0].at > 0) return null;
        let x = ks[0].x, y = ks[0].y;
        for (let j = 1; j < ks.length; j++) {
          const A = ks[j - 1], B = ks[j];
          if (t >= A.at) {
            const k = interpolate(t, [B.at - 0.5, B.at], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: Easing.inOut(Easing.cubic)});
            x = lerp(A.x, B.x, k); y = lerp(A.y, B.y, k);
          }
        }
        const click = ks.filter((k) => k.click && t >= k.at && t < k.at + 0.45).pop();
        const hk = ks.find((k) => k.hide && t >= k.at - 0.5);
        const vis = hk ? interpolate(t, [hk.at, hk.at + 0.35], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}) : 1;
        if (vis <= 0) return null;
        const r = click ? (t - click.at) / 0.45 : 0;
        return (
          <>
            {click ? <div style={{position: 'absolute', left: x - 10 - 40 * r, top: y - 10 - 40 * r, width: 20 + 80 * r, height: 20 + 80 * r,
              borderRadius: '50%', border: `4px solid ${brand.accentA}`, opacity: 1 - r}} /> : null}
            <svg style={{position: 'absolute', left: x - 4, top: y - 4, opacity: vis, filter: 'drop-shadow(0 3px 5px rgba(0,0,0,.45))'}} width={44} height={56} viewBox="0 0 22 28">
              <path d="M2 2 L2 22 L7.5 17 L11 25 L14.5 23.5 L11 15.8 L18.5 15.8 Z" fill="#fff" stroke="#111" strokeWidth={1.6} strokeLinejoin="round"
                transform={click ? `scale(${1 - 0.12 * Math.sin(Math.PI * Math.min(1, r * 2))})` : undefined} />
            </svg>
          </>
        );
      })() : null}

      </AbsoluteFill>
      {look ? <div style={{position: 'absolute', top: 0, left: 0, height: 8, width: `${progress * 100}%`, backgroundColor: brand.accentA}} /> : null}

      {/* Captions: one line per chunk, upcoming words faint, active word in a pill (outside the camera) */}
      {phrase ? (() => {
        const cs = look?.caption.style ?? 'plain';
        // Shrink a long chunk to fit the caption width instead of running past the safe edge.
        const chars = phrase.words.reduce((n, w) => n + w.text.length + 1, 0);
        const fs = Math.min(look?.caption.size ?? 72, (W - 40) / (chars * 0.62 * (look?.caption.style && look.caption.style !== 'plain' ? 0.8 : 1)));
        const onBar = cs === 'bar';
        const base = onBar ? '#FFFFFF' : cs === 'bar-light' ? '#111A2E' : brand.textPrimary;
        return (
        <div style={{position: 'absolute', top: look?.caption.y ?? 1330, left: SAFE.left, width: W, height: 120,
          display: 'flex', justifyContent: 'center', alignItems: 'center', gap: 18, whiteSpace: 'nowrap',
          ...(cs !== 'plain' ? {backgroundColor: onBar ? '#111A2E' : '#FFFFFF', borderRadius: 24,
            border: onBar ? undefined : '2px solid #E4D9C6'} : {})}}>
          {phrase.words.map((w, i) => {
            const active = t >= w.start - 0.03 && t < w.end + 0.08;
            const shown = t >= w.start - 0.03;
            const key = isKey(w.text);
            return (
              <span key={i} style={{fontSize: look ? fs * (cs === 'plain' ? 1 : 0.8) : 72, fontWeight: 900, letterSpacing: -0.5, padding: '2px 14px', borderRadius: 14,
                color: active ? '#FFFFFF' : key ? brand.accentB : base,
                backgroundColor: active ? (key ? brand.accentB : brand.accentA) : 'transparent',
                opacity: shown ? 1 : 0.35}}>{w.text}</span>
            );
          })}
        </div>
        );
      })() : null}
    </AbsoluteFill>
  );
};
