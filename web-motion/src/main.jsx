import React, { Component, Suspense, useEffect, useMemo, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { Canvas, useFrame } from '@react-three/fiber';
import * as THREE from 'three';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';

// É uma representação artística, nunca um indicador de saúde real.
const scroll = { progress: 0 };
const pointer = { x: 0, y: 0 };
const vertexShader = `
  uniform float uTime;
  varying vec3 vNormal;
  varying vec3 vPosition;
  varying float vWave;
  void main() {
    float wave = sin(position.y * 4.2 + uTime * 0.38) * cos(position.x * 3.5 - uTime * 0.27);
    vec3 displaced = position + normal * wave * 0.075;
    vWave = wave;
    vPosition = displaced;
    vNormal = normalize(normalMatrix * normal);
    gl_Position = projectionMatrix * modelViewMatrix * vec4(displaced, 1.0);
  }
`;
const fragmentShader = `
  varying vec3 vNormal;
  varying vec3 vPosition;
  varying float vWave;
  void main() {
    float rim = pow(1.0 - abs(dot(normalize(vNormal), vec3(0.0, 0.0, 1.0))), 2.2);
    float bands = smoothstep(0.87, 0.98, sin(vPosition.y * 19.0 + vWave * 0.7));
    vec3 base = mix(vec3(0.015, 0.065, 0.044), vec3(0.07, 0.40, 0.22), rim);
    vec3 color = base + vec3(0.22, 0.9, 0.48) * (rim * 0.7 + bands * 0.08);
    gl_FragColor = vec4(color, 1.0);
  }
`;

function Core() {
  const group = useRef();
  const globe = useRef();
  const uniforms = useMemo(() => ({ uTime: { value: 0 } }), []);
  const particles = useMemo(() => {
    const points = new Float32Array(420 * 3);
    // Distribuição determinística, sem uso de dados de rede.
    for (let i = 0; i < 420; i++) {
      const angle = i * 2.399963;
      const y = 1 - (i / 419) * 2;
      const radius = Math.sqrt(Math.max(0, 1 - y * y));
      const distance = 2.05 + (i % 13) * 0.025;
      points[i * 3] = Math.cos(angle) * radius * distance;
      points[i * 3 + 1] = y * distance;
      points[i * 3 + 2] = Math.sin(angle) * radius * distance;
    }
    return points;
  }, []);
  useFrame((state, delta) => {
    uniforms.uTime.value = state.clock.elapsedTime;
    if (group.current) {
      group.current.rotation.y = THREE.MathUtils.lerp(group.current.rotation.y,
        state.clock.elapsedTime * 0.08 + pointer.x * 0.35 + scroll.progress * 0.7, Math.min(delta * 3, 1));
      group.current.rotation.x = THREE.MathUtils.lerp(group.current.rotation.x, scroll.progress * 0.9 + pointer.y * 0.22, 0.05);
      group.current.position.y = THREE.MathUtils.lerp(group.current.position.y, -scroll.progress * 0.45, 0.05);
    }
    if (globe.current) globe.current.rotation.z = scroll.progress * 0.5;
  });
  return <group ref={group} rotation={[0.2, 0.1, 0]}>
    <mesh ref={globe}>
      <sphereGeometry args={[1.12, 64, 48]} />
      <shaderMaterial uniforms={uniforms} vertexShader={vertexShader} fragmentShader={fragmentShader} />
    </mesh>
    <mesh rotation={[Math.PI / 2.6, 0.35, 0]}>
      <torusGeometry args={[1.65, 0.007, 8, 192]} />
      <meshBasicMaterial color="#a9ffd0" transparent opacity={0.65} />
    </mesh>
    <mesh rotation={[0.35, 1.15, 0.3]}>
      <torusGeometry args={[1.82, 0.005, 8, 192]} />
      <meshBasicMaterial color="#4fcf89" transparent opacity={0.45} />
    </mesh>
    <mesh rotation={[1.25, 0.25, 0.75]}>
      <torusGeometry args={[2.03, 0.004, 8, 192]} />
      <meshBasicMaterial color="#b4ffd0" transparent opacity={0.25} />
    </mesh>
    <points>
      <bufferGeometry><bufferAttribute attach="attributes-position" args={[particles, 3]} /></bufferGeometry>
      <pointsMaterial color="#9dffbe" size={0.022} transparent opacity={0.72} sizeAttenuation />
    </points>
  </group>;
}

class SceneBoundary extends Component {
  constructor(props) { super(props); this.state = { failed: false }; }
  static getDerivedStateFromError() { return { failed: true }; }
  componentDidCatch() { document.documentElement.classList.remove('scene-ready'); }
  render() { return this.state.failed ? null : this.props.children; }
}

function Scene() {
  const [visible, setVisible] = useState(true);
  useEffect(() => {
    const el = document.querySelector('.hero-visual');
    if (!el || !('IntersectionObserver' in window)) return undefined;
    const observer = new IntersectionObserver(([entry]) => setVisible(entry.isIntersecting));
    observer.observe(el);
    return () => observer.disconnect();
  }, []);
  return <SceneBoundary><Canvas camera={{ position: [0, 0, 5.7], fov: 45 }} dpr={[1, 1.35]}
    frameloop={visible ? 'always' : 'never'} gl={{ alpha: true, antialias: true, powerPreference: 'low-power' }}
    onCreated={({ gl }) => {
      gl.domElement.addEventListener('webglcontextlost', () => document.documentElement.classList.remove('scene-ready'), { once: true });
      document.documentElement.classList.add('scene-ready');
    }}>
    <Suspense fallback={null}><Core /></Suspense>
  </Canvas></SceneBoundary>;
}

function hasWebGL() {
  try {
    const canvas = document.createElement('canvas');
    const gl = canvas.getContext('webgl2') || canvas.getContext('webgl');
    if (!gl) return false;
    gl.getExtension('WEBGL_lose_context')?.loseContext();
    return true;
  } catch (_) { return false; }
}

gsap.registerPlugin(ScrollTrigger);
const mm = gsap.matchMedia();
mm.add('(prefers-reduced-motion: no-preference)', () => {
  const scene = document.getElementById('netra-scene');
  let root;
  if (scene && !navigator.connection?.saveData && hasWebGL()) {
    root = createRoot(scene);
    root.render(<Scene />);
  }
  const hero = document.querySelector('.hero');
  const visual = document.querySelector('.hero-visual');
  const move = (event) => {
    const rect = visual.getBoundingClientRect();
    pointer.x = ((event.clientX - rect.left) / rect.width - 0.5) * 2;
    pointer.y = ((event.clientY - rect.top) / rect.height - 0.5) * 2;
  };
  const reset = () => { pointer.x = 0; pointer.y = 0; };
  if (visual && window.matchMedia('(hover: hover) and (pointer: fine)').matches) {
    visual.addEventListener('pointermove', move);
    visual.addEventListener('pointerleave', reset);
  }
  if (hero) gsap.to(scroll, { progress: 1, ease: 'none', scrollTrigger: { trigger: hero, start: 'top top', end: 'bottom top', scrub: 1 } });
  gsap.from('.hero-copy > *', { opacity: 0, y: 20, duration: 0.7, stagger: 0.07, ease: 'power3.out' });
  gsap.to('.scroll-progress', { scaleX: 1, ease: 'none', scrollTrigger: { trigger: document.documentElement, start: 'top top', end: 'bottom bottom', scrub: 0.3 } });
  const elements = gsap.utils.toArray('.intro-grid > *, .section-heading > *, .principles article, .flow-node, .module-list > a, .status-cards article, .roadmap-list > div, .docs-layout > *');
  elements.forEach((element) => {
    gsap.fromTo(element, { opacity: 0.35, y: 28 }, {
      opacity: 1, y: 0, duration: 0.8, ease: 'power3.out',
      scrollTrigger: { trigger: element, start: 'top 92%', once: true },
    });
  });
  return () => {
    root?.unmount();
    visual?.removeEventListener('pointermove', move);
    visual?.removeEventListener('pointerleave', reset);
    document.documentElement.classList.remove('scene-ready');
    scroll.progress = 0;
    reset();
  };
});
