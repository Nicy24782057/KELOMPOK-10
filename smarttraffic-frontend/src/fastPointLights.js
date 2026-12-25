import { ShaderChunk } from 'three';

// Three's physical shader normally calls the full BRDF for every point light,
// even at fragments outside its range. All DELTA point lights are finite-range
// and the built-in attenuation is exactly zero beyond that range.
// Keep the same number of lights and shader variant in both themes, and skip
// only lighting that would make a zero contribution. The resulting lighting
// and point-light parameters are unchanged.
export function guardPointLights(chunk) {
  const start = chunk.indexOf('#if ( NUM_POINT_LIGHTS > 0 ) && defined( RE_Direct )');
  const end = chunk.indexOf('#if ( NUM_SPOT_LIGHTS > 0 )', start);
  if (start < 0 || end < 0) return null;
  let section = chunk.slice(start, end);
  const declaration = 'PointLight pointLight;';
  const assignment = 'pointLight = pointLights[ i ];';
  const loopEnd = /\n\s*\}\s*\n\s*#pragma unroll_loop_end/;
  if (!section.includes(declaration) || !section.includes(assignment) ||
      !section.includes('RE_Direct( directLight,') || !loopEnd.test(section)) return null;
  section = section
    .replace(declaration, declaration + '\n\tvec3 deltaPointOffset;')
    .replace(assignment, assignment + `
      deltaPointOffset = pointLight.position - geometryPosition;
      if ( pointLight.color != vec3( 0.0 ) &&
           ( pointLight.distance <= 0.0 ||
             dot( deltaPointOffset, deltaPointOffset ) < pointLight.distance * pointLight.distance ) ) {
    `)
    .replace('RE_Direct( directLight,', 'if ( directLight.visible ) RE_Direct( directLight,')
    .replace(loopEnd, '\n\t\t}\n\t}\n\t#pragma unroll_loop_end');
  return chunk.slice(0, start) + section + chunk.slice(end);
}

const chunk = guardPointLights(ShaderChunk.lights_fragment_begin);
export const FAST_POINT_LIGHTS = !!chunk;
const installed = new WeakSet();

export function optimizePointLights(material) {
  if (!FAST_POINT_LIGHTS || !material.isMeshStandardMaterial || installed.has(material)) return;
  installed.add(material);
  const previousCompile = material.onBeforeCompile;
  const previousKey = material.customProgramCacheKey;
  material.onBeforeCompile = function(shader, renderer) {
    previousCompile.call(this, shader, renderer);
    shader.fragmentShader = shader.fragmentShader.replace('#include <lights_fragment_begin>', chunk);
  };
  material.customProgramCacheKey = function() {
    return previousKey.call(this) + ':delta-point-range-v1';
  };
  material.needsUpdate = true;
}
