import React from 'react';
import { createRoot } from 'react-dom/client';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import { SplitText } from 'gsap/SplitText';
import Lenis from 'lenis';
import Scene, { sceneState } from './Scene.jsx';

gsap.registerPlugin(ScrollTrigger, SplitText);

const root = document.documentElement;
const $ = (s, c = document) => c.querySelector(s);
const $$ = (s, c = document) => [...c.querySelectorAll(s)];

function hasWebGL() {
  try {
    const canvas = document.createElement('canvas');
    const gl = canvas.getContext('webgl2') || canvas.getContext('webgl');
    if (!gl) return false;
    gl.getExtension('WEBGL_lose_context')?.loseContext();
    return true;
  } catch (_) { return false; }
}

const mm = gsap.matchMedia();

mm.add({ motion: '(prefers-reduced-motion: no-preference)', wide: '(min-width: 900px)', fine: '(hover: hover) and (pointer: fine)' }, (ctx) => {
  const { motion, wide, fine } = ctx.conditions;
  if (!motion) return undefined;
  const cleanups = [];

  // ── Rolagem suave sincronizada com ScrollTrigger ──────────────────────────
  const lenis = new Lenis({ lerp: 0.085, wheelMultiplier: 0.9 });
  lenis.on('scroll', ScrollTrigger.update);
  const tick = (time) => lenis.raf(time * 1000);
  gsap.ticker.add(tick);
  gsap.ticker.lagSmoothing(0);
  cleanups.push(() => { gsap.ticker.remove(tick); lenis.destroy(); });

  const anchorClick = (event) => {
    const link = event.target.closest('a[href^="#"]');
    if (!link) return;
    const target = $(link.getAttribute('href'));
    if (!target) return;
    event.preventDefault();
    lenis.scrollTo(target, { duration: 1.6, easing: (t) => 1 - Math.pow(1 - t, 4) });
    history.replaceState(null, '', link.getAttribute('href'));
  };
  document.addEventListener('click', anchorClick);
  cleanups.push(() => document.removeEventListener('click', anchorClick));

  // ── Palco 3D (partículas GLSL) ────────────────────────────────────────────
  const mount = $('#netra-canvas');
  let reactRoot = null;
  if (mount && !navigator.connection?.saveData && hasWebGL()) {
    reactRoot = createRoot(mount);
    reactRoot.render(<Scene count={window.innerWidth < 900 ? 6500 : 11000} />);
    gsap.to(sceneState, { intro: 1, duration: 2.8, ease: 'expo.out', delay: 0.15 });
    const move = (e) => {
      sceneState.pointerX = (e.clientX / window.innerWidth) * 2 - 1;
      sceneState.pointerY = -((e.clientY / window.innerHeight) * 2 - 1);
    };
    window.addEventListener('pointermove', move, { passive: true });
    cleanups.push(() => window.removeEventListener('pointermove', move));
  }
  cleanups.push(() => { reactRoot?.unmount(); root.classList.remove('gl'); sceneState.stage = 0; sceneState.intro = 0; });

  // ── Texto: máscara por linhas ─────────────────────────────────────────────
  $$('[data-split]').forEach((el) => {
    const hero = el.hasAttribute('data-hero');
    SplitText.create(el, {
      type: hero ? 'lines,chars' : 'lines', mask: 'lines', autoSplit: true,
      onSplit: (self) => gsap.from(hero ? self.chars : self.lines, {
        yPercent: 115, duration: hero ? 1.5 : 1.1, stagger: hero ? 0.07 : 0.09, ease: 'expo.out',
        delay: hero ? 0.35 : 0,
        scrollTrigger: hero ? undefined : { trigger: el, start: 'top 88%', once: true },
      }),
    });
  });
  $$('[data-reveal]').forEach((el) => {
    gsap.from(el, { opacity: 0, y: 26, duration: 1, ease: 'power3.out', delay: el.closest('#inicio') ? 0.9 : 0,
      scrollTrigger: { trigger: el, start: 'top 99%', once: true } });
  });
  $$('[data-stagger]').forEach((group) => {
    gsap.from(group.children, { opacity: 0, y: 30, duration: 0.9, stagger: 0.1, ease: 'power3.out',
      scrollTrigger: { trigger: group, start: 'top 85%', once: true } });
  });

  // ── Capítulos controlam a formação das partículas ─────────────────────────
  const setStage = (n) => gsap.to(sceneState, { stage: n, duration: 2.1, ease: 'power3.inOut', overwrite: 'auto' });
  const chapters = $$('[data-stage]');
  const rail = $$('.rail a');

  // ── Módulos: rolagem horizontal fixada em telas largas ────────────────────
  const modules = $('.modules');
  const track = $('.modules-track');
  if (modules && track && wide) {
    modules.classList.add('is-pinned');
    const distance = () => Math.max(0, track.scrollWidth - window.innerWidth + window.innerWidth * 0.08);
    gsap.to(track, { x: () => -distance(), ease: 'none',
      scrollTrigger: { trigger: modules, start: 'top top', end: () => '+=' + distance(), pin: true, scrub: 0.7,
        invalidateOnRefresh: true, anticipatePin: 1 } });
    $$('.module-card', track).forEach((card) => {
      gsap.from(card, { opacity: 0.25, scale: 0.94, ease: 'none',
        scrollTrigger: { trigger: card, containerAnimation: gsap.getTweensOf(track)[0], start: 'left 95%', end: 'left 60%', scrub: true } });
    });
    cleanups.push(() => modules.classList.remove('is-pinned'));
  }

  chapters.forEach((section, index) => {
    ScrollTrigger.create({ trigger: section, start: 'top 55%', end: 'bottom 55%',
      onToggle: (self) => {
        if (!self.isActive) return;
        setStage(Number(section.dataset.stage));
        rail.forEach((a) => a.classList.toggle('active', a.getAttribute('href') === '#' + section.id));
      } });
  });

  // ── Linha do caminho + barra de progresso ─────────────────────────────────
  const line = $('.path-line');
  if (line) gsap.fromTo(line, { scaleY: 0 }, { scaleY: 1, ease: 'none',
    scrollTrigger: { trigger: '.path', start: 'top 70%', end: 'bottom 60%', scrub: 0.5 } });
  gsap.to('.progress i', { scaleX: 1, ease: 'none',
    scrollTrigger: { trigger: root, start: 'top top', end: 'bottom bottom', scrub: 0.2 } });

  // ── Cursor próprio (apenas ponteiro fino) ─────────────────────────────────
  if (fine) {
    const cursor = $('.cursor');
    if (cursor) {
      root.classList.add('has-cursor');
      const x = gsap.quickTo(cursor, 'x', { duration: 0.35, ease: 'power3' });
      const y = gsap.quickTo(cursor, 'y', { duration: 0.35, ease: 'power3' });
      const move = (e) => { x(e.clientX); y(e.clientY); };
      const over = (e) => cursor.classList.toggle('hot', !!e.target.closest('a,button,summary'));
      window.addEventListener('pointermove', move, { passive: true });
      document.addEventListener('pointerover', over);
      cleanups.push(() => {
        window.removeEventListener('pointermove', move);
        document.removeEventListener('pointerover', over);
        root.classList.remove('has-cursor');
      });
    }
  }

  window.__netraReady = true;
  root.classList.add('ready');
  requestAnimationFrame(() => ScrollTrigger.refresh());
  return () => { cleanups.forEach((fn) => fn()); root.classList.remove('ready'); };
});

window.__netraReady = true;
