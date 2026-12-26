#include <metal_stdlib>
using namespace metal;
struct Point {
  float4 pos;
  float4 norm;
};
struct Frame {
  float4x4 eye;
  float4 lens;
  float4 time;
  float4x4 model[96];
};
struct Material {
  float4 color;
  float4 finish;
};
struct Out {
  float4 position [[position]];
  float3 world;
  float3 local;
  float3 normal;
  float id [[flat]];
};
vertex Out vert(uint i [[vertex_id]], device const Point *data [[buffer(0)]],
                constant Frame &f [[buffer(1)]]) {
  Point v = data[i];
  float4x4 m = f.model[uint(v.pos.w)];
  float3 world = (m * float4(v.pos.xyz, 1)).xyz;
  float3 p = ((float4(world, 1) - f.eye[3]) * f.eye).xyz;
  float4 clip = float4(p.xy * f.lens.x * float2(1, 1.7777778),
                       world.z < -1000. ? -1. : .15, -p.z);
  clip.x += f.lens.y * clip.w;
  return {clip, world, v.pos.xyz, (m * float4(v.norm.xyz, 0)).xyz, v.norm.w};
}
float hash(float2 u) {
  float3 k = fract(float3(u.xyx) * float3(.1031, .103, .0973));
  k += dot(k, k.yzx + 33.33);
  return fract((k.x + k.y) * k.z);
}
float noise(float2 u) {
  float2 i = floor(u), f = fract(u);
  f = f * f * (3. - 2. * f);
  return mix(mix(hash(i), hash(i + float2(1, 0)), f.x),
             mix(hash(i + float2(0, 1)), hash(i + 1.), f.x), f.y);
}
// Studio strips. The apparent width and energy of a reflection depend on
// microfacet roughness.
float panel(float3 r, float3 axis, float3 tangent, float2 size, float feather) {
  float3 n = normalize(axis), x = normalize(cross(n, tangent)), y = cross(x, n);
  float d = dot(r, n);
  float2 uv = abs(float2(dot(r, x), dot(r, y))) - size * d;
  float2 w = 1 - smoothstep(float2(-feather), float2(feather), uv);
  return saturate(d * 3) * w.x * w.y;
}
float3 studio(float3 r, float rough, float spin) {
  float s = sin(spin), c = cos(spin);
  r.xy = float2(c * r.x + s * r.y, c * r.y - s * r.x);
  float3 cool = float3(.81, .903, 1.), gold = float3(1, .65, .34),
         linen = float3(1, .93, .84);
  float3 col = float3(.009, .011, .016) + .045 * saturate(r.z);
  float f = .016 + rough * rough * 2.85;
  col += cool *
         panel(r, float3(-.69, .55, .72), float3(.23, 1, .41), float2(.45, .82),
               .12 + f) *
         3.9;
  col += linen *
         panel(r, float3(.21, -.74, .61), float3(.3, 1, .45), float2(.16, .71),
               f + .04) *
         2.9;
  col += cool *
         panel(r, float3(-1, -.12, .06), float3(.21, .08, 1), float2(.079, 1.6),
               f) *
         5.5;
  col += gold *
         panel(r, float3(.83, .64, .26), float3(-.04, -.2, 1),
               float2(.113, 1.83), f) *
         6.8;
  col += linen *
         panel(r, float3(.9, .19, .3), float3(.08, -.13, 1), float2(.028, 1.52),
               f) *
         6.2;
  col += cool *
         panel(r, float3(-.4, -1, .05), float3(1, .2, -.12), float2(.054, .87),
               f) *
         2.9;
  col += linen *
         panel(r, float3(.74, -.45, -1), float3(.01, 1, -.24),
               float2(.48, 1.08), f) *
         2.3;
  col += cool *
         panel(r, float3(-.82, .42, -.9), float3(.15, 1, -.2), float2(.26, .86),
               f) *
         1.6;
  col +=
      linen *
      panel(r, float3(.11, 1, -.11), float3(1, 0, .06), float2(.09, .74), f) *
      3.6;
  col += linen *
         panel(r, float3(-.08, .12, 1), float3(.87, -.47, .05),
               float2(.48, .98), f + .22) *
         .39;
  return col / (1. + rough * 1.8);
}
float3 keySpace(float3 world) {
  float3 z = normalize(float3(-.69, .55, .88));
  float3 x = normalize(cross(float3(0, 1, 0), z)), y = cross(z, x);
  return float3(dot(world, x) / 36., dot(world, y) / 36.,
                .5 - dot(world, z) / 190.);
}
vertex float4 lightPass(uint i [[vertex_id]],
                        device const Point *data [[buffer(0)]],
                        constant Frame &f [[buffer(1)]]) {
  Point v = data[i];
  float4x4 m = f.model[uint(v.pos.w)];
  return float4(keySpace((m * float4(v.pos.xyz, 1)).xyz), 1.);
}
float visibility(float3 world, depth2d<float> depth) {
  constexpr sampler cmp(coord::normalized, filter::linear,
                        address::clamp_to_edge, compare_func::less_equal);
  float3 uv = keySpace(world);
  float limit = 1. - smoothstep(.85, 1., max(abs(uv.x), abs(uv.y)));
  float2 center = uv.xy * float2(.5, -.5) + .5;
  float sum = 0.;
  float2 d = float2(1., 0.);
  for (int i = 0; i < 20; i++) {
    float r = .00044 + .0036 * float(i) / 20.;
    sum += depth.sample_compare(cmp, center + r * d, uv.z - .00024 - r * .32);
    d = float2(-.73737 * d.x - .67549 * d.y, .67549 * d.x - .73737 * d.y);
  }
  return mix(1., sum * .05, limit);
}
fragment float4 shade(Out p [[stage_in]], depth2d<float> shadow [[texture(0)]],
                      constant Material *mat [[buffer(0)]],
                      constant Frame &f [[buffer(1)]]) {
  Material m = mat[uint(p.id)];
  float3 v = normalize(f.eye[3].xyz - p.world), n = normalize(p.normal);
  if (dot(n, v) < 0)
    n = -n;
  float3 base = m.color.rgb;
  float2 coord = p.local.xy + float2(.17, .61) * p.local.z;
  float2 grain = coord * float2(2.6, 108.);
  float g =
      (noise(grain) - .5) * .8 + (noise(grain * float2(1.7, .32)) - .5) * .45;
  g *= m.finish.w * (1. - smoothstep(.85, 5., length(fwidth(grain))));
  float rough = m.color.w + .12 * g;
  n = normalize(n + float3(.003, .042, .016) * g);
  float nv = saturate(dot(n, v));
  float3 r = reflect(-v, n);
  float3 spec = studio(r, rough, f.time.x);
  float3 tint = mix(float3(.038), base, m.finish.x);
  float3 fresnel = mix(tint, float3(.98), pow(1. - nv, 5.));
  float3 diffuse =
      base * (1. - m.finish.x) *
      (.34 + .68 * saturate(dot(n, normalize(float3(-.65, .55, .69)))));
  float3 result =
      diffuse + spec * fresnel + base * (.07 + .073 * g) * m.finish.x;
  result += base * m.finish.z * (1. - nv) * 1.3;
  // Negative fill between the chapter ring and the movement.
  float inside = (1 - smoothstep(14., 17.8, length(p.world.xy))) *
                 (1. - smoothstep(-2., 1.7, p.world.z));
  result *= 1. - inside * .24;
  result *= 1. - .71 * smoothstep(18., 22., length(p.world.xy)) *
                     (1. - smoothstep(-17., -3., p.world.z));
  result *= .265 + .735 * visibility(p.world, shadow);
  result *= .7 + .3 * smoothstep(-10., 10., p.world.y - p.world.x * .46);
  result *= .84 + .16 * sin(.31 * p.world.x + .13 * p.world.y + f.time.y * .88);
  return float4(result, 1. / p.position.w - f.lens.z);
}
fragment float4 crystal(Out p [[stage_in]],
                        constant Material *mat [[buffer(0)]],
                        constant Frame &f [[buffer(1)]]) {
  float3 v = normalize(f.eye[3].xyz - p.world), n = normalize(p.normal);
  float3 r = reflect(-v, n);
  float fr = .014 + .58 * pow(1. - abs(dot(v, n)), 5.);
  float3 light = studio(r, .071, f.time.x);
  float tilt = p.local.x + .34 * p.local.y;
  float wash = exp(-abs(tilt - 8. * sin(f.time.y * .86)) * .28);
  light += float3(.72, .86, 1.) * wash *
           (.19 + smoothstep(5., 30., p.world.z) * .92);
  float edge = 1. - abs(n.z);
  // Keep a narrow moving bounce on the unsupported crystal, with a bright edge.
  float freeGlass = smoothstep(5., 30., abs(p.world.z));
  float glint = exp(-abs(tilt - 12. * sin(.57 * f.time.y)) * .38);
  light = mix(light,
              light * (.045 + .19 * wash) +
                  float3(.88, .9, 1.) * (.06 + glint * 1.65),
              freeGlass * (1. - edge));
  return float4(light + float3(.025, .038, .06), min(.98, fr + .84 * edge));
}
constexpr sampler smp(coord::pixel, address::clamp_to_edge, filter::linear);
float3 atrium(float2 uv) {
  float d = uv.x + .28 * uv.y - .28;
  float key = exp(-19. * abs(d - .48)) * (d < .48 ? 1. : .26);
  float rim = exp(-13. * abs(d - .79)) * (d > .79 ? .68 : .09);
  return float3(.002, .0021, .0024) +
         float3(1., .923, .846) * (.033 * key + .018 * rim);
}
kernel void ambient(texture2d<float, access::sample> src [[texture(0)]],
                    texture2d<float, access::write> dst [[texture(1)]],
                    constant Frame &f [[buffer(0)]],
                    uint2 id [[thread_position_in_grid]]) {
  float2 res = float2(src.get_width(), src.get_height()), p = float2(id) + .5;
  float4 a = src.read(id);
  if (a.w < -120.) {
    dst.write(float4(atrium(p / res) + a.rgb, 0), id);
    return;
  }
  float scale = .5 * res.x * f.lens.x / (a.w + f.lens.z);
  float span = clamp(scale * 1.24, 6., res.x * .043);
  float angle = hash(p) * 6.28318;
  float2 d = float2(cos(angle), sin(angle));
  float occ = 0.;
  float3 bleed = 0;
  for (int k = 0; k < 16; k++) {
    float i = (float(k) + .5) / 16.;
    float rad = 2.2 + span * i * i;
    float4 b = src.sample(smp, p + d * rad);
    float dz = (a.w - b.w) * scale;
    float ao = smoothstep(.14, .96, (dz - .008 * scale) / rad) *
               (1. - smoothstep(.2, 2., dz / span)) * step(-120., b.w);
    occ += ao;
    bleed += min(b.rgb, 2.) * ao;
    d = float2(-.73737 * d.x - .67549 * d.y, .67549 * d.x - .73737 * d.y);
  }
  float3 c = a.rgb * exp(-occ * .139) + bleed * .0028;
  float coc = abs(a.w) / (a.w + f.lens.z) * (f.lens.x * 18.) *
              (f.lens.x * 18.) / (f.lens.w * 1000. * max(1., f.lens.z)) *
              res.x / 72.;
  dst.write(float4(c, clamp(coc, 0., res.x * .014)), id);
}
kernel void finish(texture2d<float, access::sample> src [[texture(0)]],
                   texture2d<float, access::read_write> accumulated
                   [[texture(2)]],
                   constant uint2 &exposure [[buffer(1)]],
                   texture2d<float, access::write> dst [[texture(1)]],
                   constant Frame &f [[buffer(0)]],
                   uint2 id [[thread_position_in_grid]]) {
  float2 res = float2(src.get_width(), src.get_height()), p = float2(id) + .5;
  float4 a = src.read(id);
  float3 c = a.rgb;
  if (a.w > .37) {
    float angle = hash(p) * 6.28318;
    float2 d = float2(cos(angle), sin(angle));
    int taps = a.w > 4. ? 60 : 18;
    float weight = 1.;
    for (int k = 0; k < taps; k++) {
      float r = sqrt((float(k) + .5) / float(taps)) * a.w;
      float4 b = src.sample(smp, p + d * r);
      float influence = .045 + .955 * smoothstep(r - 1., r + 1., b.a);
      c += b.rgb * influence;
      weight += influence;
      d = float2(-.73737 * d.x - .67549 * d.y, .67549 * d.x - .73737 * d.y);
    }
    c /= weight;
  }
  // Integrate light across the shutter before tone mapping or display transfer.
  if (exposure.x > 0)
    c += accumulated.read(id).rgb;
  if (exposure.x + 1 < exposure.y) {
    accumulated.write(float4(c, 1.), id);
    return;
  }
  c /= float(exposure.y);
  float2 uv = p / res - .5;
  c *= .76 - .91 * dot(uv, uv);
  // Soft shoulder followed by display transfer
  c = (c * (1.9 * c + .12)) / (c * (1.77 * c + .75) + .26);
  c = mix(float3(dot(c, float3(.2126, .7152, .0722))), c, .83);
  c = pow(saturate(c), float3(.4545));
  dst.write(float4(c, 1), id);
}
