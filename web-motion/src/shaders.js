export const vertexShader = /* glsl */ `
  attribute vec3 aS0; attribute vec3 aS1; attribute vec3 aS2; attribute vec3 aS3;
  attribute vec3 aS4; attribute vec3 aS5; attribute vec3 aS6;
  attribute float aSeed;
  uniform float uTime;
  uniform float uStage;
  uniform float uIntro;
  uniform float uPixel;
  uniform vec2 uPointer;
  varying vec3 vColor;
  varying float vAlpha;

  vec3 pick(float i) {
    if (i < 0.5) return aS0;
    if (i < 1.5) return aS1;
    if (i < 2.5) return aS2;
    if (i < 3.5) return aS3;
    if (i < 4.5) return aS4;
    if (i < 5.5) return aS5;
    return aS6;
  }

  mat3 rotY(float a) { float c = cos(a), s = sin(a); return mat3(c, 0., -s, 0., 1., 0., s, 0., c); }

  void main() {
    float s = clamp(uStage, 0.0, 5.999);
    float f = floor(s);
    float t = fract(s);
    float e = t * t * (3.0 - 2.0 * t);
    // Cada partícula parte em um instante ligeiramente diferente: a transição "escorre" em vez de colar.
    float delayed = clamp((e - aSeed * 0.35) / 0.65, 0.0, 1.0);
    vec3 p = mix(pick(f), pick(f + 1.0), delayed);

    float turb = sin(clamp(t, 0.0, 1.0) * 3.14159);
    p += vec3(sin(aSeed * 40.0 + uTime * 1.3), cos(aSeed * 55.0 + uTime), sin(aSeed * 31.0 - uTime * 1.1)) * turb * 0.85;
    p += 0.05 * vec3(sin(uTime * 0.6 + aSeed * 20.0), cos(uTime * 0.5 + aSeed * 17.0), sin(uTime * 0.7 + aSeed * 13.0));

    p *= mix(0.2, 1.0, uIntro);
    p = rotY(sin(uTime * 0.12) * 0.28 + uPointer.x * 0.05) * p;

    vec2 d = p.xy - uPointer;
    float k = exp(-dot(d, d) * 0.55);
    p.xy += normalize(d + 1e-4) * k * 0.6;
    p.z += k * 0.55;

    vec4 mv = modelViewMatrix * vec4(p, 1.0);
    gl_Position = projectionMatrix * mv;
    gl_PointSize = uPixel * (0.9 + aSeed * 1.9 + k * 1.5) * (7.0 / -mv.z);

    vec3 deep = vec3(0.07, 0.55, 0.33);
    vec3 bright = vec3(0.62, 1.0, 0.8);
    vColor = mix(deep, bright, smoothstep(0.2, 1.0, aSeed)) + k * 0.4;
    if (aSeed > 0.985) vColor = vec3(0.95, 1.0, 0.96);
    vAlpha = (0.32 + 0.68 * aSeed) * uIntro;
  }
`;

export const fragmentShader = /* glsl */ `
  uniform float uOpacity;
  varying vec3 vColor;
  varying float vAlpha;
  void main() {
    float d = length(gl_PointCoord - 0.5);
    if (d > 0.5) discard;
    float a = pow(1.0 - smoothstep(0.0, 0.5, d), 1.6);
    gl_FragColor = vec4(vColor, a * vAlpha * uOpacity);
  }
`;
