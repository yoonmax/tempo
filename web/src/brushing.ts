import type { MeshStandardMaterial } from 'three'

// Vary the finish in object space so the grain stays registered to each part.
// The model is quantized per assembly by meshopt, then rescaled by its node.
export function finish(material: MeshStandardMaterial) {
  material.onBeforeCompile = (shader) => {
    shader.vertexShader =
      'varying vec3 vMetal;\n' +
      shader.vertexShader.replace(
        '#include <begin_vertex>',
        `#include <begin_vertex>
      vMetal = position * vec3(length(modelMatrix[0].xyz), length(modelMatrix[1].xyz), length(modelMatrix[2].xyz));`,
      )
    shader.fragmentShader =
      'varying vec3 vMetal;\n' +
      shader.fragmentShader
        .replace(
          '#include <shadowmap_pars_fragment>',
          `#include <shadowmap_pars_fragment>
        #include <shadowmask_pars_fragment>`,
        )
        .replace(
          '#include <roughnessmap_fragment>',
          `#include <roughnessmap_fragment>
        float radius = length(vMetal.xy);
        float radial = radius * 71.;
        float linear = (vMetal.x + .03 * vMetal.y) * 65.;
        float stroke = mix(linear, radial, smoothstep(.1, .6, roughness));
        float finish = sin(stroke) * sin(stroke * .39) / (1. + fwidth(stroke));
        float grain = fract(52.982 * fract(dot(vMetal.xy, vec2(3.127, 2.718)))) - .5;
        roughnessFactor = clamp(roughnessFactor + finish * .05 + grain * .018, .04, 1.);
        diffuseColor.rgb *= 1. + metalness * (grain * .08 + finish * .25);`,
        )
        .replace(
          '#include <opaque_fragment>',
          `
        // Occlude the studio reflection in the narrow gaps under bridges.
        outgoingLight *= mix(.24, 1., getShadowMask());
        #include <opaque_fragment>`,
        )
  }
}
