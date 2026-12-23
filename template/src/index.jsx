import React from 'react';
import {registerRoot, Composition, AbsoluteFill, Sequence, OffthreadVideo, Img, Audio, staticFile, useCurrentFrame, useVideoConfig, spring, interpolate} from 'remotion';

// One data-driven composition. Every field is described in references/project-format.md.
const FONT = '"Segoe UI Black","Arial Black","Helvetica Neue",sans-serif';
const DEFAULTS = {fps: 30, width: 1080, height: 1920, scenes: [{type: 'color', color: '#111', frames: 30}], captions: [], audio: [], style: {}};
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'};
const pop = (frame, fps) => spring({frame, fps, config: {damping: 11, stiffness: 210, mass: 0.6}});
const visible = (o, f) => f >= (o.at ?? 0) && f < (o.until ?? Infinity);
const cover = {position: 'absolute', width: '100%', height: '100%', objectFit: 'cover'};

const Text = ({o, f}) => {
  const {fps, width, height} = useVideoConfig();
  const t = f - (o.at ?? 0), p = pop(t, fps), anim = o.anim ?? 'pop';
  const s = anim === 'pop' ? p : anim === 'slam' ? 2.4 - 1.4 * p : 1;
  return <div style={{position: 'absolute', left: (o.x ?? 0.5) * width, top: (o.y ?? 0.4) * height, whiteSpace: 'pre', textAlign: 'center',
    transform: `translate(-50%,-50%) rotate(${o.rotate ?? 0}deg) scale(${s})`, opacity: anim === 'fade' ? interpolate(t, [0, 8], [0, 1], clamp) : 1,
    fontFamily: o.font ?? FONT, fontWeight: 900, fontSize: o.size ?? width * 0.13, lineHeight: 1, letterSpacing: '-0.03em', color: o.color ?? '#fff',
    background: o.bg, padding: o.bg ? '0.08em 0.3em 0.16em' : 0, borderRadius: o.bg ? '0.15em' : 0, textShadow: o.bg ? 'none' : '0 .06em .3em rgba(0,0,0,.55)'}}>{o.text}</div>;
};

const Overlay = ({o, f}) => {
  const {fps, width, height} = useVideoConfig();
  const p = o.anim === 'none' ? 1 : pop(f - (o.at ?? 0), fps);
  return <div style={{position: 'absolute', left: (o.x ?? 0.5) * width, top: (o.y ?? 0.5) * height, width: (o.w ?? 0.25) * width, transform: `translate(-50%,-50%) rotate(${o.rotate ?? 0}deg) scale(${p})`}}>
    <Img src={staticFile(o.src)} style={{width: '100%', display: 'block'}}/></div>;
};

// Nested zoom-out: photo i-1 sits inside photo i. Scaling around the slot's own centre can never uncover an edge.
const Nested = ({s, f}) => {
  const {fps, width, height} = useVideoConfig();
  const steps = s.steps ?? [2.2, 1.45, 1], sec = s.stepSeconds ?? 0.28;
  const n = Math.floor(f / fps / sec + 1e-6), i = Math.min(s.photos.length - 1, Math.floor(n / steps.length));
  const k = Math.floor(n / steps.length) > i ? steps[steps.length - 1] : steps[n % steps.length];
  const slot = (j) => ({x: 0.5, y: 0.3, w: 0.28, ...s.photos[j].slot});
  const layer = (j, depth) => <AbsoluteFill>
    <Img src={staticFile(s.photos[j].src)} style={{...cover, objectPosition: s.photos[j].position}}/>
    {j > 0 && depth > 0 ? <div style={{position: 'absolute', width, height, transformOrigin: '0 0', transform: `translate(${(slot(j).x - slot(j).w / 2) * width}px,${(slot(j).y - slot(j).w / 2) * height}px) scale(${slot(j).w})`, overflow: 'hidden'}}>{layer(j - 1, depth - 1)}</div> : null}
  </AbsoluteFill>;
  const drift = 1 + (s.drift ?? 0.02) * (1 - ((f / fps / sec) % 1));
  return <AbsoluteFill style={{transformOrigin: `${slot(i).x * 100}% ${slot(i).y * 100}%`, transform: `scale(${k * drift})`}}>{layer(i, 3)}</AbsoluteFill>;
};

const Scene = ({s, i}) => {
  const f = useCurrentFrame(), {fps, width, height} = useVideoConfig();
  const [z0, z1] = s.zoom ?? [1, 1], tr = s.transition ?? 'cut';
  const punch = (s.punch ?? []).reduce((v, p) => v + (p.by ?? 0.3) * (f >= p.at ? pop(f - p.at, fps) : 0), 0);
  const beat = s.beatFrames ? 0.06 * Math.exp(-(f % s.beatFrames) / 5) : 0;
  const whip = tr.includes('whip') ? interpolate(f, [0, 5], [1, 0], clamp) : 0;
  const shake = (s.shake ?? 0) * Math.exp(-f / 3);
  // Extra scale hides the edges that a whip or shake would otherwise expose as black strips.
  const scale = (z0 + (z1 - z0) * f / s.frames + punch + beat) * (1 + 0.65 * whip + 2.4 * shake / Math.min(width, height));
  const move = `translate(${shake * Math.sin(f * 2.4)}px,${whip * (i % 2 ? 1 : -1) * height * 0.26 + shake * Math.cos(f * 3)}px) scale(${scale})`;
  const q = s.sequence;
  return <AbsoluteFill style={{overflow: 'hidden', background: s.color ?? '#000'}}>
    <AbsoluteFill style={{transform: move, transformOrigin: s.origin, filter: [s.grade, whip > 0 ? `blur(${whip * 24}px)` : ''].join(' ').trim() || undefined}}>
      {s.type === 'video' ? <OffthreadVideo muted src={staticFile(s.src)} trimBefore={s.trim ?? 0} style={{...cover, objectPosition: s.position}}/> : null}
      {s.type === 'image' ? <Img src={staticFile(s.src)} style={{...cover, objectPosition: s.position}}/> : null}
      {s.type === 'nested' ? <Nested s={s} f={f}/> : null}
    </AbsoluteFill>
    {s.dim ? <AbsoluteFill style={{background: '#07080d', opacity: s.dim}}/> : null}
    {(s.images ?? []).filter((o) => visible(o, f)).map((o, k) => <Overlay key={k} o={o} f={f}/>)}
    {q ? <Img src={staticFile(`${q.dir}/${String(Math.min(f, q.count - 1)).padStart(3, '0')}.png`)} style={{position: 'absolute', width, height, top: (q.offsetY ?? 0) * height, filter: 'drop-shadow(0 26px 40px rgba(0,0,0,.55))'}}/> : null}
    {(s.texts ?? []).filter((o) => visible(o, f)).map((o, k) => <Text key={k} o={o} f={f}/>)}
    {tr.includes('flash') ? <AbsoluteFill style={{background: '#fff', opacity: interpolate(f, [0, 4], [0.45, 0], clamp)}}/> : null}
  </AbsoluteFill>;
};

const withStarts = (scenes) => { let at = 0; return scenes.map((s) => { const r = {...s, start: at}; at += s.frames; return r; }); };
const Captions = ({words, scenes, style, fps}) => {
  const f = useCurrentFrame(), {width, height} = useVideoConfig(), t = f / fps, lead = 0.04;
  const groups = React.useMemo(() => {
    const out = [], max = style.captionWords ?? 3;
    scenes.forEach((s) => {
      if (s.captions === false) return;
      const a = s.start / fps, b = (s.start + s.frames) / fps;
      const w = words.filter((x) => { const m = (x.s + x.e) / 2; return m >= a && m < b; });
      let g = [];
      w.forEach((x, k) => { g.push(x); const n = w[k + 1];
        if (!n || g.length >= max || n.s - x.e > 0.6 || /[.!?,]$/.test(x.t)) { out.push({w: g, end: n ? Math.min(n.s, x.e + 0.8) : Math.min(b, x.e + 0.8)}); g = []; } });
    });
    return out;
  }, [words, scenes, style, fps]);
  const g = groups.find((x) => t >= x.w[0].s - lead && t < x.end - lead);
  if (!g) return null;
  const size = style.captionSize ?? width * 0.096;
  return <div style={{position: 'absolute', left: '6%', right: '6%', top: (style.captionY ?? 0.66) * height, transform: 'translateY(-50%)', display: 'flex', flexWrap: 'wrap', justifyContent: 'center', gap: '0 .25em', fontSize: size}}>
    {g.w.map((w, k) => { const on = t >= w.s - lead, active = on && (k === g.w.length - 1 || t < g.w[k + 1].s - lead);
      const clean = w.t.replace(/[^\p{L}\p{M}\p{N}'’%&$₹€£+-]/gu, '');
      return <span key={k} style={{display: 'inline-block', fontFamily: style.captionFont ?? FONT, fontWeight: 900, lineHeight: 1.12, letterSpacing: '-0.03em', opacity: on ? 1 : 0,
        color: active ? style.highlight ?? '#ffd23f' : style.captionColor ?? '#fff', transform: `scale(${on ? 0.7 + 0.3 * pop((t - w.s + lead) * fps, fps) : 0.7})`,
        WebkitTextStroke: '.135em #08090d', paintOrder: 'stroke fill', textShadow: '0 .1em .3em rgba(0,0,0,.6)'}}>{style.uppercase === false ? clean : clean.toUpperCase()}</span>; })}
  </div>;
};

const Reel = (p) => {
  const f = useCurrentFrame(), scenes = React.useMemo(() => withStarts(p.scenes), [p.scenes]);
  const total = scenes.reduce((n, s) => n + s.frames, 0), style = p.style ?? {};
  return <AbsoluteFill style={{background: '#000'}}>
    {scenes.map((s, i) => <Sequence key={i} from={s.start} durationInFrames={s.frames}><Scene s={s} i={i}/></Sequence>)}
    {p.captions?.length ? <Captions words={p.captions} scenes={scenes} style={style} fps={p.fps}/> : null}
    {style.progressBar ? <div style={{position: 'absolute', top: 0, left: 0, height: 10, width: `${(f / total) * 100}%`, background: '#fff'}}/> : null}
    {(p.audio ?? []).map((x, k) => <Sequence key={k} from={x.at ?? 0} layout="none"><Audio src={staticFile(x.src)} trimBefore={x.trim ?? 0} volume={x.volume ?? 1}/></Sequence>)}
  </AbsoluteFill>;
};

registerRoot(() => <Composition id="Reel" component={Reel} defaultProps={DEFAULTS} width={1080} height={1920} fps={30} durationInFrames={30}
  calculateMetadata={({props}) => ({width: props.width, height: props.height, fps: props.fps, durationInFrames: props.scenes.reduce((n, s) => n + s.frames, 0)})}/>);
