// Subtle procedural surface texture for the cartoon sets. Each face's kind
// rides in its vertex color alpha (32 * kind + 16, or + 8 for a pattern turned a
// quarter turn on the face): 0 plain, 1 fabric, 2 carpet, 3 wood, 4 metal,
// 5 hammered metal, 6 flagstone, 7 striped damask wallpaper (turned: plain
// horizontal stripes, for below a dado). Turned plain is open ground, turned carpet is thatch.
// + 24 is the outdoor family: 0 brick, 1 cobbles, 2 hexagonal paving, 3 glazed tiles,
// 4 fluted metal, 5 stucco, 6 upright planks, 7 a distant tower's windows.
// Patterns are triplanar in object space (every seat copy matches) and fade
// out where they'd be smaller than a pixel.
export function addSurfaceTexture(material) {
  material.onBeforeCompile = shader => {
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vOPos;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvOPos = position;');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', `#include <common>
varying vec3 vOPos;
float sh_hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float sh_noise(vec2 p) {
  vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(sh_hash(i), sh_hash(i + vec2(1.0, 0.0)), f.x), mix(sh_hash(i + vec2(0.0, 1.0)), sh_hash(i + vec2(1.0, 1.0)), f.x), f.y);
}
float sh_fbm(vec2 p) { float v = 0.0, a = 0.5; for (int i = 0; i < 3; i++) { v += a * sh_noise(p); p *= 2.03; a *= 0.5; } return v; }
float sh_aa(vec2 p, float freq) { return clamp(1.0 - length(fwidth(p)) * freq * 0.35, 0.0, 1.0); }
// across = coordinate that changes across the grain/weave, along = along it
float sh_turn = 0.0, sh_out = 0.0;
// outdoor patterns; p.y is up on walls
float sh_row(vec2 p, vec2 size, float gap, float vary, float soft) {   // running bond: bricks, cobbles, tiles
  vec2 q = p / size; float row = floor(q.y); q.x += 0.5 * mod(row, 2.0) + soft * (sh_hash(vec2(row, 3.0)) - 0.5);
  vec2 f = fract(q); vec2 e = min(f, 1.0 - f) * size; float d = min(e.x, e.y);
  float aa = sh_aa(p, 2.2 / size.y);
  float joint = (1.0 - smoothstep(gap * 0.5, gap * 1.3, d)) * aa;
  return (1.0 + vary * (sh_hash(vec2(floor(q.x), row)) - 0.5) * clamp(aa * 1.5, 0.0, 1.0)) * (1.0 - 0.5 * joint) * (1.0 - 0.16 * (1.0 - smoothstep(gap, gap * 3.0, d)) * aa);
}
float sh_outdoor(vec2 p, float kind) {
  float mott = 1.0 + 0.3 * (sh_fbm(p * 0.35) - 0.5) + 0.22 * (sh_noise(p * 6.0) - 0.5) * sh_aa(p, 6.0);
  if (kind < 0.5) return sh_row(p, vec2(2.6, 1.0), 0.1, 0.5, 0.0) * mott;
  if (kind < 1.5) return sh_row(p.yx + 0.12 * vec2(sh_noise(p * 1.3), sh_noise(p * 1.3 + 9.0)), vec2(2.9, 1.6), 0.16, 0.55, 0.6) * (1.0 + 0.5 * (sh_fbm(p * 0.12) - 0.5)) * mott;
  if (kind < 2.5) {                                        // hexagons, each its own shade
    vec2 h = p / 2.7, s = vec2(1.0, 1.7320508);
    vec2 a = mod(h, s) - s * 0.5, b = mod(h - s * 0.5, s) - s * 0.5;
    vec2 g = dot(a, a) < dot(b, b) ? a : b; vec2 id = h - g; g = abs(g);
    float d = 0.5 - max(g.x, dot(g, vec2(0.5, 0.8660254))), aa = sh_aa(p, 1.3);
    return (1.0 + 0.3 * (sh_hash(floor(id * 2.0 + 0.5)) - 0.5) * aa) * (1.0 - 0.42 * (1.0 - smoothstep(0.015, 0.06, d)) * aa) * mott;
  }
  if (kind < 3.5) return sh_row(p, vec2(4.6, 2.5), 0.13, 0.3, 0.0) * (1.0 + 0.2 * (sh_fbm(p * 0.5) - 0.5));
  if (kind < 4.5) return 1.0 + 0.42 * sin(p.x * 3.6) * sh_aa(p, 3.6);
  if (kind < 5.5) return 1.0 + 0.55 * (sh_fbm(p * 0.22) - 0.5) + 0.42 * (sh_fbm(p * 1.1) - 0.5) * sh_aa(p, 1.5) + 0.2 * (sh_noise(p * 5.0) - 0.5) * sh_aa(p, 5.0);
  if (kind < 6.5) {
    float u = p.x / 1.9, f = fract(u), e = min(f, 1.0 - f) * 1.9;
    return (1.0 + 0.35 * (sh_hash(vec2(floor(u), 1.0)) - 0.5)) * (1.0 - 0.55 * (1.0 - smoothstep(0.04, 0.14, e)) * sh_aa(p, 4.0)) * (1.0 + 0.4 * (sh_noise(vec2(p.x * 5.0, p.y * 0.3)) - 0.5) * sh_aa(p, 5.0));
  }
  vec2 t = fract(p / vec2(2.4, 3.1));                      // a tower far off: rows of windows
  return 1.0 - 0.22 * step(0.3, t.x) * step(0.35, t.y) * sh_aa(p, 0.8) + 0.16 * (sh_fbm(p * 0.05) - 0.5);
}
float sh_surf(vec2 p, float across, float along, float kind) {
  if (sh_out > 0.5) return sh_outdoor(p, kind);
  if (sh_turn > 0.5) { p = p.yx; float a_ = across; across = along; along = a_; }
  if (kind < 0.5 && sh_turn > 0.5)     // open ground: patches at every size, from a stride to a hillside
    return 1.0 + 0.55 * (sh_fbm(p * 0.045) - 0.5) + 0.6 * (sh_fbm(p * 0.23 + 5.0) - 0.5) + 0.4 * (sh_fbm(p * vec2(1.1, 1.6)) - 0.5) * sh_aa(p, 1.5)
               + 0.25 * (sh_noise(p * 6.0) - 0.5) * sh_aa(p, 6.0);
  if (kind < 0.5) return 1.0 + 0.21 * (sh_fbm(p * 0.8) - 0.5) + 0.13 * (sh_noise(p * 10.0) - 0.5) * sh_aa(p, 10.0);
  if (kind < 1.5) {
    float w = sin(p.x * 26.0) * sin(p.y * 26.0);
    return 1.0 + 0.31 * w * sh_aa(p, 26.0) + 0.25 * (sh_fbm(p * 2.5) - 0.5);
  }
  if (kind > 1.5 && kind < 2.5 && sh_turn > 0.5)   // thatch: long straws running down the slope
    return 1.0 + 0.5 * (sh_noise(vec2(p.y * 1.5, p.x * 0.25)) - 0.5) * sh_aa(p, 1.5) + 0.6 * (sh_noise(vec2(p.y * 3.7, p.x * 0.45) + 9.0) - 0.5) * sh_aa(p, 3.7) + 0.45 * (sh_noise(vec2(p.y * 7.5, p.x * 0.9) + 3.0) - 0.5) * sh_aa(p, 7.5)
               + 0.35 * (sh_fbm(p * 0.35) - 0.5);
  if (kind < 2.5) return 1.0 + 0.42 * (sh_noise(p * 3.2) - 0.5) * sh_aa(p, 3.2) + 0.34 * (sh_fbm(p * 0.55) - 0.5);
  if (kind < 3.5) {
    // fine grain lines that wander and change their spacing, broad lighter and darker
    // stretches (no two boards alike), and the odd long dark streak
    float g = sh_fbm(vec2(along * 0.45, across * 5.0));
    float fig = sh_fbm(vec2(along * 0.07, across * 0.8) + 7.3);
    float tone = sh_fbm(vec2(along * 0.11, across * 0.3) + 3.1);
    float streak = sh_noise(vec2(along * 0.12, across * 11.0) + 1.7);
    float lines = sin(across * (7.0 + 7.0 * fig) + g * 7.0 + fig * 12.0) * sh_aa(vec2(across), 14.0);
    return 1.0 + 0.2 * lines + 0.14 * (g - 0.5) + 0.36 * (tone - 0.5)
               - 0.17 * smoothstep(0.6, 0.85, streak) * sh_aa(vec2(across), 11.0);
  }
  if (kind < 4.5) return 1.0 + 0.21 * (sh_noise(vec2(along * 1.5, across * 60.0)) - 0.5) * sh_aa(vec2(across), 60.0);
  if (kind > 5.5 && kind < 6.5) {
    // flagstones: staggered rows of slabs of uneven length, each its own shade and tint,
    // worn darker toward the grout, with mottling, pits and the odd hairline crack
    vec2 q = p / vec2(1.0, 3.8);
    float row = floor(q.y);
    float off = sh_hash(vec2(row, 7.0)) * 5.0;
    float u = p.x + off;
    // slab boundaries along the row at uneven spacing (3.2 to 6.2 apart)
    float seg = floor(u / 4.7);
    float j0 = (sh_hash(vec2(seg, row)) - 0.5) * 1.5, j1 = (sh_hash(vec2(seg + 1.0, row)) - 0.5) * 1.5;
    float a0 = seg * 4.7 + j0, a1 = (seg + 1.0) * 4.7 + j1;
    float cellx = u < a0 ? seg - 1.0 : (u > a1 ? seg + 1.0 : seg);
    float ex = min(abs(u - a0), abs(a1 - u));
    float fy = fract(q.y), ey = min(fy, 1.0 - fy) * 3.8;
    float e = min(ex, ey);
    vec2 cell = vec2(cellx, row);
    float grout = 1.0 - smoothstep(0.06, 0.2, e);
    float bevel = 1.0 - 0.18 * (1.0 - smoothstep(0.2, 0.7, e));
    float slab = 0.72 + 0.5 * sh_hash(cell + 3.1);
    float mott = 1.0 + 0.42 * (sh_fbm(p * 0.75 + cell * 7.0) - 0.5) + 0.22 * (sh_noise(p * 3.5) - 0.5) * sh_aa(p, 3.5);
    float pits = 1.0 - 0.35 * smoothstep(0.78, 0.9, sh_noise(p * 9.0 + cell)) * sh_aa(p, 9.0);
    float crack = 1.0 - 0.45 * (1.0 - smoothstep(0.0, 0.035, abs(sh_noise(p * 0.9 + cell * 3.0) - 0.5))) * step(0.55, sh_hash(cell + 9.0)) * sh_aa(p, 6.0);
    return slab * bevel * mott * pits * crack * (1.0 - 0.6 * grout * sh_aa(p, 4.0));
  }
  if (kind > 6.5) {
    // striped damask wallpaper (as in 1995): broad pale stripes carrying a column of
    // flame-shaped motifs on a half-drop, narrower darker stripes between, fine pinstripes
    // at their edges, and a faint paper grain
    float sx = mod(p.x, 5.6) - 2.8;                  // across the stripe pair, motif column at 0
    float pale = 1.0 - smoothstep(1.55, 1.75, abs(sx));
    float pin = 1.0 - smoothstep(0.03, 0.08, abs(abs(sx) - 1.95));
    vec2 q = p / vec2(5.6, 4.3);
    float col = floor(q.x); q.y += 0.5 * mod(col, 2.0);
    vec2 f = fract(q) - 0.5; f *= vec2(5.6, 4.3);
    float r = length(vec2(f.x / 0.8, (f.y + 0.25) / 1.1));
    float tip = step(0.0, f.y) * smoothstep(1.8, 0.6, f.y) * (1.0 - smoothstep(0.0, 0.42 - 0.2 * f.y, abs(f.x)));
    float motif = max(1.0 - smoothstep(0.85, 1.0, r), tip);
    float leaf = 1.0 - smoothstep(0.32, 0.42, length(vec2(abs(f.x) - 0.9, f.y + 1.3) / vec2(0.5, 0.28)));
    motif = max(motif, leaf) * sh_aa(p, 1.2);
    float paper = 1.0 + 0.07 * (sh_noise(vec2(p.x * 40.0, p.y * 3.0)) - 0.5) * sh_aa(p, 40.0) + 0.1 * (sh_fbm(p * 0.6) - 0.5);
    if (sh_turn > 0.5) {
      // turned (the paper below a dado): narrower stripes, a small quatrefoil repeating
      // along each pale one and a dot between them in the dark ones
      float sy = mod(p.x, 2.4) - 1.2;
      float band = 1.0 - smoothstep(0.55, 0.65, abs(sy));
      float pin2 = 1.0 - smoothstep(0.02, 0.06, abs(abs(sy) - 0.85));
      vec2 g = vec2(sy, mod(p.y, 1.6) - 0.8);
      float qf = 1.0 - smoothstep(0.0, 0.05, length(g) - (0.24 + 0.09 * cos(4.0 * atan(g.y, g.x))));
      float dt = 1.0 - smoothstep(0.05, 0.09, length(vec2(abs(sy) - 1.2, mod(p.y + 0.8, 1.6) - 0.8)));
      return (0.84 + 0.2 * band) * (1.0 - 0.22 * pin2 * sh_aa(p, 8.0)) * (1.0 - 0.17 * qf * sh_aa(p, 3.0))
             * (1.0 - 0.12 * dt * sh_aa(p, 6.0)) * paper;
    }
    return (0.82 + 0.22 * pale) * (1.0 - 0.36 * motif) * (1.0 - 0.25 * pin * sh_aa(p, 8.0)) * paper;
  }
  // hammered metal (the door): big soft dents plus fine speckle
  return 1.0 + 0.3 * (sh_fbm(p * 1.4) - 0.5) + 0.2 * (sh_noise(p * 7.0) - 0.5) * sh_aa(p, 7.0) + 0.1 * (sh_noise(p * 18.0) - 0.5) * sh_aa(p, 18.0);
}`)
      .replace('#include <color_fragment>', `#include <color_fragment>
{
  vec3 fn = normalize(cross(dFdx(vOPos), dFdy(vOPos)));
  vec3 bw = pow(abs(fn), vec3(4.0)); bw /= (bw.x + bw.y + bw.z + 1e-5);
#ifdef USE_COLOR_ALPHA
  float a8 = vColor.a * 255.0;
  float kind = floor(a8 / 32.0 + 0.01);
  sh_turn = step(mod(a8 + 0.5, 32.0), 12.0); sh_out = step(20.0, mod(a8 + 0.5, 32.0));
#else
  float kind = 0.0;
#endif
  vec3 p = vOPos;
  // wood grain runs along z (armrests, tables); on z-facing ends, along x
  // flat faces mostly face one axis: skip projections that barely contribute
  float t = 0.0;
  if (bw.x > 0.02) t += sh_surf(p.zy, p.y, p.z, kind) * bw.x;
  if (bw.y > 0.02) t += sh_surf(p.xz, p.x, p.z, kind) * bw.y;
  if (bw.z > 0.02) t += sh_surf(p.xy, p.y, p.x, kind) * bw.z;
  t /= max(bw.x * step(0.02, bw.x) + bw.y * step(0.02, bw.y) + bw.z * step(0.02, bw.z), 1e-3);
  diffuseColor.rgb *= t;
  diffuseColor.a = 1.0;
}`);
  };
  material.customProgramCacheKey = () => 'surface-texture-v13';
  return material;
}

// What you see through the windows: a lavender sky over a deck of clouds,
// looked up by view direction so it sits infinitely far away (no parallax
// error in a headset). Unlit, and written straight to the screen.
export function makeSky(THREE) {
  // a big sphere around everything, drawn first and never in front of anything: the
  // windows are real openings, so whatever flies past outside shows against it
  const m = makeSkyMaterial(THREE); m.side = THREE.BackSide; m.depthWrite = false;
  const sky = new THREE.Mesh(new THREE.SphereGeometry(150, 32, 16), m);
  sky.renderOrder = -1; sky.frustumCulled = false;
  // keep it centered on the viewer: it's looked up by direction, so moving it changes nothing,
  // but a sphere left at the origin falls past the far clip plane behind sets built far from it
  sky.onBeforeRender = (r, s, cam) => { const e = cam.matrixWorld.elements; sky.matrixWorld.setPosition(e[12], e[13], e[14]); };
  return sky;
}

// A moonlit night: deep blue, ragged grey clouds, a bright patch where the moon hides.
export function makeNightSky(THREE) {
  const m = makeNightSkyMaterial(THREE); m.side = THREE.BackSide; m.depthWrite = false;
  const sky = new THREE.Mesh(new THREE.SphereGeometry(150, 32, 16), m);
  sky.renderOrder = -1; sky.frustumCulled = false;
  // keep it centered on the viewer: it's looked up by direction, so moving it changes nothing,
  // but a sphere left at the origin falls past the far clip plane behind sets built far from it
  sky.onBeforeRender = (r, s, cam) => { const e = cam.matrixWorld.elements; sky.matrixWorld.setPosition(e[12], e[13], e[14]); };
  return sky;
}

export function makeNightSkyMaterial(THREE) {
  return new THREE.ShaderMaterial({
    side: THREE.DoubleSide, toneMapped: false,
    vertexShader: `varying vec3 vWorld;
      void main() { vec4 w = modelMatrix * vec4(position, 1.0); vWorld = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `varying vec3 vWorld;
      float h3(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
      float vn(vec3 x) { vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
        return mix(mix(mix(h3(i), h3(i + vec3(1,0,0)), f.x), mix(h3(i + vec3(0,1,0)), h3(i + vec3(1,1,0)), f.x), f.y),
                   mix(mix(h3(i + vec3(0,0,1)), h3(i + vec3(1,0,1)), f.x), mix(h3(i + vec3(0,1,1)), h3(i + vec3(1,1,1)), f.x), f.y), f.z); }
      float fbm(vec3 p) { float a = 0.5, s = 0.0; for (int i = 0; i < 4; i++) { s += a * vn(p); p = p * 2.03 + 17.1; a *= 0.5; } return s; }
      void main() {
        vec3 d = normalize(vWorld - cameraPosition);
        vec3 col = mix(vec3(0.10, 0.11, 0.24), vec3(0.03, 0.03, 0.10), smoothstep(-0.1, 0.7, d.y));
        float cov = fbm(vec3(d.x * 2.6, d.y * 6.0, d.z * 2.6) + 3.0) * 0.8 + fbm(vec3(d.x * 8.0, d.y * 14.0, d.z * 8.0)) * 0.35;
        vec3 moonDir = normalize(vec3(0.25, 0.45, -1.0));
        float glow = pow(max(dot(d, moonDir), 0.0), 18.0);
        vec3 cloud = mix(vec3(0.30, 0.32, 0.45), vec3(0.62, 0.64, 0.78), glow * 1.5 + 0.2);
        col = mix(col, cloud, smoothstep(0.42, 0.72, cov) * 0.85);
        col += vec3(0.55, 0.58, 0.7) * glow * 0.6;
        gl_FragColor = vec4(col, 1.0);
      }`
  });
}

export function makeSkyMaterial(THREE) {
  return new THREE.ShaderMaterial({
    side: THREE.DoubleSide, toneMapped: false,
    vertexShader: `varying vec3 vWorld;
      void main() { vec4 w = modelMatrix * vec4(position, 1.0); vWorld = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `varying vec3 vWorld;
      float h3(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
      float vn(vec3 x) { vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
        return mix(mix(mix(h3(i), h3(i + vec3(1,0,0)), f.x), mix(h3(i + vec3(0,1,0)), h3(i + vec3(1,1,0)), f.x), f.y),
                   mix(mix(h3(i + vec3(0,0,1)), h3(i + vec3(1,0,1)), f.x), mix(h3(i + vec3(0,1,1)), h3(i + vec3(1,1,1)), f.x), f.y), f.z); }
      float fbm(vec3 p) { float a = 0.5, s = 0.0; for (int i = 0; i < 4; i++) { s += a * vn(p); p = p * 2.03 + 17.1; a *= 0.5; } return s; }
      void main() {
        vec3 d = normalize(vWorld - cameraPosition);
        vec3 col = mix(vec3(0.80, 0.78, 0.99), vec3(0.52, 0.55, 0.93), smoothstep(-0.05, 0.6, d.y));
        // soft, diffuse cloud everywhere (like the original's mottled sky), denser toward and below the horizon
        float c1 = fbm(vec3(d.x * 2.2, d.y * 4.0, d.z * 2.2) + 4.0);
        float c2 = fbm(vec3(d.x * 7.0, d.y * 11.0, d.z * 7.0) + 9.0);
        float cov = c1 * 0.75 + c2 * 0.35 + 0.12 * (1.0 - smoothstep(-0.3, 0.5, d.y));
        // mostly white, mottled with violet at two scales
        float m = smoothstep(0.36, 0.66, cov);
        col = mix(vec3(0.52, 0.52, 0.92), vec3(0.86, 0.85, 0.99), 0.7 * smoothstep(0.2, 0.5, cov));
        col = mix(col, vec3(1.0, 0.99, 1.0), m * 0.7);
        gl_FragColor = vec4(col, 1.0);
      }`
  });
}

// The jungle's evening: deep blue, lighter toward the horizon, with streaks of soft grey-white cloud.
export function makeDuskSky(THREE) {
  const m = makeNightSkyMaterial(THREE); m.side = THREE.BackSide; m.depthWrite = false;
  const head = m.fragmentShader.slice(0, m.fragmentShader.indexOf('void main()'));
  m.fragmentShader = head + `void main() {
        vec3 d = normalize(vWorld - cameraPosition);
        // the 1995 sky: about (62, 78, 140) everywhere, clouds about (120, 130, 165)
        vec3 col = mix(vec3(0.29, 0.36, 0.60), vec3(0.20, 0.26, 0.50), smoothstep(0.0, 0.5, d.y));
        vec2 q = d.xz / (0.25 + max(d.y, 0.0));
        float c = fbm(vec3(q * 1.3, 2.0) + 5.0) * 0.75 + fbm(vec3(q * vec2(4.0, 5.0), 7.0)) * 0.4;
        col = mix(col, vec3(0.50, 0.54, 0.68), smoothstep(0.5, 0.78, c) * 0.8);
        gl_FragColor = vec4(col, 1.0);
      }`;
  const sky = new THREE.Mesh(new THREE.SphereGeometry(150, 32, 16), m);
  sky.renderOrder = -1; sky.frustumCulled = false;
  sky.onBeforeRender = (r, s, cam) => { const e = cam.matrixWorld.elements; sky.matrixWorld.setPosition(e[12], e[13], e[14]); };
  return sky;
}

// The street's afternoon: violet-blue, with long banks of white cloud that close up toward the horizon.
export function makeDaySky(THREE) {
  const m = makeNightSkyMaterial(THREE); m.side = THREE.BackSide; m.depthWrite = false;
  const head = m.fragmentShader.slice(0, m.fragmentShader.indexOf('void main()'));
  m.fragmentShader = head + `void main() {
        vec3 d = normalize(vWorld - cameraPosition);
        vec3 col = mix(vec3(0.60, 0.66, 0.91), vec3(0.40, 0.46, 0.80), smoothstep(0.0, 0.5, d.y));
        vec2 q = d.xz / (0.22 + max(d.y, 0.0));
        float c = fbm(vec3(q * vec2(1.3, 0.9), 2.0) + 5.0) * 0.75 + fbm(vec3(q * vec2(4.6, 3.2), 7.0)) * 0.4;
        col = mix(col, vec3(0.93, 0.94, 0.99), smoothstep(0.42, 0.74, c) * 0.9);
        gl_FragColor = vec4(mix(vec3(0.72, 0.77, 0.94), col, smoothstep(-0.02, 0.12, d.y)), 1.0);
      }`;
  const sky = new THREE.Mesh(new THREE.SphereGeometry(150, 32, 16), m);
  sky.renderOrder = -1; sky.frustumCulled = false;
  sky.onBeforeRender = (r, s, cam) => { const e = cam.matrixWorld.elements; sky.matrixWorld.setPosition(e[12], e[13], e[14]); };
  return sky;
}

// A backdrop's picture (3DMM's blue sky, its stars) all the way around: seen from the movie's
// camera it fills the view as in 3DMM, and beyond the picture's edges it carries on mirrored.
export function makePictureDome(THREE, url, cam, loaded) {
  const tex = new THREE.TextureLoader().load(url, loaded);
  tex.wrapS = tex.wrapT = THREE.MirroredRepeatWrapping;       // (written straight to the screen: no color conversion)
  const r = cam.rot, v = cam.fov * Math.PI / 180, h = 2 * Math.atan(Math.tan(v / 2) * 16 / 9);
  const m = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, toneMapped: false,
    uniforms: { map: { value: tex }, toCam: { value: new THREE.Matrix3().set(...r[0], ...r[1], ...r[2]) }, span: { value: new THREE.Vector2(h, v) } },
    vertexShader: `varying vec3 vWorld;
      void main() { vec4 w = modelMatrix * vec4(position, 1.0); vWorld = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
    fragmentShader: `varying vec3 vWorld; uniform sampler2D map; uniform mat3 toCam; uniform vec2 span;
      void main() {
        vec3 d = toCam * normalize(vWorld - cameraPosition);
        // turning a full circle has to come back to the same place: a whole, even number of pictures around
        float n = 2.0 * floor(6.2831853 / span.x / 2.0 + 0.5);
        float a = atan(d.x, -d.z), b = atan(d.y, length(d.xz));
        vec2 flat_ = vec2(d.x / -d.z / tan(span.x * 0.5), d.y / -d.z / tan(span.y * 0.5));   // as the camera sees it
        vec2 round_ = vec2(a * n / 3.14159265, b / span.y * 2.0);
        float inside = d.z < 0.0 ? 1.0 - smoothstep(1.0, 1.5, max(abs(flat_.x), abs(flat_.y))) : 0.0;
        gl_FragColor = vec4(mix(texture2D(map, round_ * 0.5 + 0.5).rgb, texture2D(map, flat_ * 0.5 + 0.5).rgb, inside), 1.0);
      }`
  });
  const dome = new THREE.Mesh(new THREE.SphereGeometry(150, 32, 16), m);
  dome.renderOrder = -1; dome.frustumCulled = false;
  dome.onBeforeRender = (rr, s, cm) => { const e = cm.matrixWorld.elements; dome.matrixWorld.setPosition(e[12], e[13], e[14]); };
  return dome;
}
