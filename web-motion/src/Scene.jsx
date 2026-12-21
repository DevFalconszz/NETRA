import React, { Component, useMemo, useRef } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import * as THREE from 'three';
import { buildShapes } from './shapes.js';
import { fragmentShader, vertexShader } from './shaders.js';

// Estado compartilhado, atualizado pelo GSAP fora do React.
export const sceneState = { stage: 0, intro: 0, pointerX: 0, pointerY: 0 };

function Particles({ count }) {
  const group = useRef();
  const material = useRef();
  const { shapes, seeds } = useMemo(() => buildShapes(count), [count]);
  const uniforms = useMemo(() => ({
    uTime: { value: 0 }, uStage: { value: 0 }, uIntro: { value: 0 }, uPixel: { value: 1 },
    uPointer: { value: new THREE.Vector2() }, uOpacity: { value: 1 },
  }), []);
  const smooth = useRef(new THREE.Vector2());

  useFrame((state, delta) => {
    const u = material.current?.uniforms;
    if (!u) return;
    u.uTime.value = state.clock.elapsedTime;
    u.uStage.value = sceneState.stage;
    u.uIntro.value = sceneState.intro;
    u.uPixel.value = state.viewport.dpr * (state.size.width < 760 ? 1.5 : 2.2);
    const wide = state.size.width / state.size.height > 1.1;
    smooth.current.lerp(new THREE.Vector2(sceneState.pointerX, sceneState.pointerY), Math.min(1, delta * 5));
    // Converte o ponteiro (-1..1) para o plano do mundo, onde as partículas vivem.
    u.uPointer.value.set(
      smooth.current.x * state.viewport.width * 0.5 - (wide ? 2.4 : 0),
      smooth.current.y * state.viewport.height * 0.5 - (wide ? 0 : state.viewport.height * 0.2),
    );
    u.uOpacity.value = wide ? 1 : 0.95;
    if (group.current) {
      group.current.position.x = wide ? 2.4 : 0;
      group.current.position.y = wide ? 0 : state.viewport.height * 0.2;
      // Em retrato, a escala acompanha a largura para a forma nunca vazar da tela.
      group.current.scale.setScalar(wide ? 1 : Math.min(0.62, state.viewport.width / 8.2));
    }
  });

  return (
    <group ref={group}>
      <points frustumCulled={false}>
        <bufferGeometry>
          <bufferAttribute attach="attributes-position" args={[shapes[0], 3]} />
          {shapes.map((s, i) => <bufferAttribute key={i} attach={`attributes-aS${i}`} args={[s, 3]} />)}
          <bufferAttribute attach="attributes-aSeed" args={[seeds, 1]} />
        </bufferGeometry>
        <shaderMaterial ref={material} uniforms={uniforms} vertexShader={vertexShader} fragmentShader={fragmentShader}
          transparent depthWrite={false} blending={THREE.AdditiveBlending} />
      </points>
    </group>
  );
}

export class SceneBoundary extends Component {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  componentDidCatch() { document.documentElement.classList.remove('gl'); }
  render() { return this.state.failed ? null : this.props.children; }
}

export default function Scene({ count }) {
  return (
    <SceneBoundary>
      <Canvas camera={{ position: [0, 0, 9], fov: 45 }} dpr={[1, 1.75]}
        gl={{ alpha: true, antialias: false, powerPreference: 'high-performance' }}
        onCreated={({ gl }) => {
          gl.domElement.addEventListener('webglcontextlost', () => document.documentElement.classList.remove('gl'), { once: true });
          document.documentElement.classList.add('gl');
        }}>
        <Particles count={count} />
      </Canvas>
    </SceneBoundary>
  );
}
