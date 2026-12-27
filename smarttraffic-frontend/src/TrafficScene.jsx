import { Component, Suspense, useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { Canvas, useFrame, useLoader, useThree } from '@react-three/fiber';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { simulation, getTraffic, advanceTime } from './traffic.js';
import SceneEffects from './SceneEffects.jsx';
import { createThemeMotion, stepTheme, mix, FRAME_UP } from './themeMotion.js';
import { optimizePointLights } from './fastPointLights.js';

const asset = (path) => import.meta.env.BASE_URL + path;
const modelUrl = asset('models/SmartTraffic_YOLO.glb') + '?v=6';
const lamps = {
  green: { on: '#19ff72', off: '#113c25', name: 'Hijau' },
  yellow: { on: '#ffbf24', off: '#68401b', name: 'Kuning' },
  red: { on: '#ff4236', off: '#59231f', name: 'Merah' },
};
const lightPosition = [-28, 45, 17];
const lightingColors = [
  ['#f2eff3','#151a2a'], ['#ffffff','#b7c7ff'], ['#aaa0af','#555064'],
  ['#ffffff','#859ac8'], ['#fff4e5','#a9b9f1'], ['#dae6ff','#b5bdeb'],
].map(pair => pair.map(value => new THREE.Color(value)));

// Keep the Blender rotation, zoom and camera transform. Pan the orthographic
// image upward by shifting only its vertical projection window downward.
// All annotations use the same FRAME_UP offset; the canvas still fills the view.
function buildCamera() {
  const w = simulation.cameraWidth;
  const h = w * simulation.height / simulation.width;
  const offset = FRAME_UP * h / simulation.height;
  const camera = new THREE.OrthographicCamera(-w/2, w/2, h/2-offset, -h/2-offset, 0.1, 220);
  new THREE.Matrix4().fromArray(simulation.cameraMatrix).decompose(camera.position, camera.quaternion, camera.scale);
  camera.manual = true;
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);
  return camera;
}

class SceneBoundary extends Component {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  componentDidCatch(error) { this.props.onError(error); }
  render() { return this.state.failed ? null : this.props.children; }
}

function CityModel({ runtime, onReady, onTick, playing, night, renderDpr, onQuality, maxDpr }) {
  const gltf = useLoader(GLTFLoader, modelUrl);
  // New scene nodes per mount; share the cached geometry and materials.
  // This prevents route changes from reparenting the same animated objects.
  const city = useMemo(() => gltf.scene.clone(true), [gltf.scene]);
  const mixer = useMemo(() => new THREE.AnimationMixer(city), [city]);
  const light = useRef(null);
  const hemi = useRef(null);
  const ambient = useRef(null);
  const fill = useRef(null);
  const theme = useRef(createThemeMotion(night));
  const lastBlend = useRef(null);
  const reducedMotion = useMemo(() => window.matchMedia('(prefers-reduced-motion: reduce)'), []);
  const { gl, invalidate } = useThree();
  const quality = useRef({ dpr: renderDpr, elapsed: 0, frames: 0, fast: 0 });
  const lastShadow = useRef(0);
  const lastTime = useRef(null);
  const lowPower = useMemo(() => {
    const context = gl.getContext();
    const info = context.getExtension('WEBGL_debug_renderer_info');
    const renderer = info ? context.getParameter(info.UNMASKED_RENDERER_WEBGL) : '';
    return /swiftshader|llvmpipe|software/i.test(renderer);
  }, [gl]);
  useEffect(() => {
    if (lowPower) {
      quality.current.dpr = Math.min(quality.current.dpr, .75);
      onQuality(quality.current.dpr);
    }
  }, [lowPower, onQuality]);
  useEffect(() => {
    const previous = gl.shadowMap.autoUpdate;
    gl.shadowMap.autoUpdate = false;
    gl.shadowMap.needsUpdate = true;
    return () => { gl.shadowMap.autoUpdate = previous; gl.shadowMap.needsUpdate = true; };
  }, [gl]);
  // Theme colors/intensities don't change shadow geometry or direction.
  // Reuse the existing shadow map rather than triggering a costly fresh pass.
  useEffect(() => { invalidate(); }, [night, invalidate]);
  useEffect(() => {
    if (!playing) gl.shadowMap.needsUpdate = true;
    invalidate();
  }, [playing, invalidate, gl]);
  useEffect(() => {
    const resume = () => {
      quality.current.elapsed = quality.current.frames = quality.current.fast = 0;
      lastTime.current = null;
      if (!document.hidden) invalidate();
    };
    document.addEventListener('visibilitychange', resume);
    return () => document.removeEventListener('visibilitychange', resume);
  }, [invalidate]);
  // Match each simulated detection to a real animated object in the repaired GLB.
  const vehicles = useMemo(() => {
    const map = new Map();
    city.traverse((object) => {
      const id = object.userData.deltaVehicleId;
      if (!id) return;
      const meshes = [];
      object.traverse((part) => {
        if (part.isMesh && part.geometry?.attributes?.position?.count > 2) {
          part.geometry.computeBoundingBox();
          const bounds = part.geometry.boundingBox;
          if (!bounds.isEmpty() && bounds.getSize(new THREE.Vector3()).lengthSq() > 1e-8) meshes.push(part);
        }
      });
      if (meshes.length) map.set(id, { object, meshes });
    });
    return map;
  }, [city]);
  const visible = useMemo(() => new Array(simulation.vehicles.length).fill(false), []);
  const palette = useMemo(() => {
    const materials = new Set();
    city.traverse((obj) => {
      if (!obj.isMesh) return;
      obj.castShadow = true;
      obj.receiveShadow = true;
      for (const material of Array.isArray(obj.material) ? obj.material : [obj.material]) {
        materials.add(material);
      }
    });
    const result = [];
    const glowing = [];
    for (const material of materials) {
      optimizePointLights(material);
      // Blender-specific window shader nodes were flattened to white by glTF.
      // Restore the warm glass colors of the supplied design.
      if (/Jendela lantai dua|Kaca etalase/.test(material.name)) {
        material.color.set('#ffcc75');
        material.emissive.set('#ff9e48');
        material.emissiveIntensity = 0.68;
        glowing.push({material,day:.40,night:2.55});
        material.metalness = 0.03;
        material.roughness = 0.6;
      }
      if (/Lampu • (putih|hangat)|Kaca • kuning madu/.test(material.name)) {
        material.emissive.set('#ffc87b');glowing.push({material,day:.30,night:3.0});
      }
      if (/^Rem  \/|CCTV  \/  aktif/.test(material.name)) {material.emissive.set(material.name.startsWith('Rem')?'#ff3013':'#46f5d8');glowing.push({material,day:.45,night:1.8});}
      if (!material.name.startsWith('APILL')) continue;
      material.toneMapped = false;
      for (const signal of simulation.signals) {
        for (const [state, config] of Object.entries(lamps)) {
          if (material.name.includes(signal.label) && material.name.includes(config.name)) {
            result.push({ material, lane: signal.key, state, config });
          }
        }
      }
    }
    return { lamps:result, glowing };
  }, [city]);

  useLayoutEffect(() => {
    // The optimized file contains one synchronized clip, including every wheel.
    const clip = gltf.animations[0];
    if (!clip) throw new Error('Animasi kendaraan tidak ditemukan pada GLB.');
    const action = mixer.clipAction(clip);
    action.play();
    mixer.setTime(runtime.current.t);
    if (light.current) {
      light.current.target.position.set(0, 0, 0);
      light.current.target.updateMatrixWorld();
    }
    onReady();
    return () => {
      action.stop();
      mixer.stopAllAction();
      mixer.uncacheRoot(city);
    };
  }, [city, gltf.animations, mixer, onReady, runtime]);

  const previous = useRef('');
  useFrame((state, delta) => {
    const control = runtime.current;
    if (control.playing && !document.hidden) control.t = advanceTime(control.t, delta);
    const moved = lastTime.current !== control.t;
    if (moved) {
      mixer.setTime(control.t);
      for (const {object} of vehicles.values()) {
        object.visible = Math.min(object.scale.x, object.scale.y, object.scale.z) >= .01;
      }
      lastTime.current = control.t;
      city.updateMatrixWorld(true);
    }
    const sample = getTraffic(control.t);
    control.sample = sample;
    const transitioning = stepTheme(theme.current, night, delta * 1000, reducedMotion.matches);
    const blend = theme.current.value;
    control.nightBlend = blend;
    const lightingChanged = lastBlend.current !== blend;
    if (lightingChanged) {
      const color = (target, i) => target?.lerpColors(lightingColors[i][0], lightingColors[i][1], blend);
      if (state.scene.background?.isColor) color(state.scene.background,0);
      if (hemi.current) {
        color(hemi.current.color,1); color(hemi.current.groundColor,2);
        hemi.current.intensity = mix(1.15,.76,blend);
      }
      if (ambient.current) {
        color(ambient.current.color,3); ambient.current.intensity = mix(.37,.14,blend);
      }
      if (light.current) {
        color(light.current.color,4); light.current.intensity = mix(1.85,.46,blend);
      }
      if (fill.current) {
        color(fill.current.color,5); fill.current.intensity = mix(.36,.40,blend);
      }
      for (const {material,day,night:dark} of palette.glowing) material.emissiveIntensity = mix(day,dark,blend);
      lastBlend.current = blend;
    }

    // Keep the exact timeline, but scale pixel workload on slower devices.
    // A rolling measurement avoids rapidly oscillating quality.
    const q = quality.current;
    if (control.playing && !transitioning && !document.hidden && delta > 0 && Number.isFinite(delta)) {
      q.elapsed += Math.min(delta, 4); q.frames++;
      if (q.elapsed >= 1.5) {
        const fps = q.frames / q.elapsed;
        const maximum = Math.min(window.devicePixelRatio || 1, maxDpr);
        let next = q.dpr;
        if (fps < 43) { next = Math.max(.60, q.dpr * .84); q.fast = 0; }
        else if (fps > 57 && ++q.fast >= 3) { next = Math.min(maximum, q.dpr * 1.10); q.fast = 0; }
        else if (fps <= 57) q.fast = 0;
        if (Math.abs(next - q.dpr) > .025) { q.dpr = next; onQuality(next); }
        q.elapsed = 0; q.frames = 0;
      }
    } else { q.elapsed = q.frames = q.fast = 0; }
    // The directional shadow is the same design and resolution; only its
    // refresh cadence is capped on weaker hardware. No extra pass while paused.
    const now = performance.now();
    if (moved && !lowPower && now - lastShadow.current >= (q.dpr < .80 ? 75 : transitioning ? 50 : 32)) {
      gl.shadowMap.needsUpdate = true;
      lastShadow.current = now;
    }
    const signature = sample.phase.b + sample.state;
    const phaseChanged = signature !== previous.current;
    if (phaseChanged || lightingChanged) {
      for (const {material, lane, state, config} of palette.lamps) {
        const isOn = sample.lanes.find((item) => item.key === lane)?.state === state;
        if (phaseChanged) {
          material.color.set(isOn ? config.on : config.off);
          material.emissive.set(isOn ? config.on : '#000000');
          material.metalness = 0;
          material.roughness = 0.64;
          if (material.clearcoat !== undefined) material.clearcoat = 0;
        }
        material.emissiveIntensity = isOn ? mix(1.15,3,blend) : 0;
      }
      previous.current = signature;
    }
    // Do not draw a box for an absent or hidden GLB vehicle, even if a
    // precomputed annotation exists at this time.
    for (let index = 0; index < simulation.vehicles.length; index++) {
      const model = vehicles.get(simulation.vehicles[index].id);
      visible[index] = !!(simulation.boxes[sample.frame][index] && model && model.object.visible &&
        Math.min(model.object.scale.x, model.object.scale.y, model.object.scale.z) >= .01 &&
        model.meshes.some(mesh => {
          const e = mesh.matrixWorld.elements;
          return mesh.visible && (e[0]*e[0]+e[1]*e[1]+e[2]*e[2]) > 1e-10 &&
            (e[4]*e[4]+e[5]*e[5]+e[6]*e[6]) > 1e-10 &&
            (e[8]*e[8]+e[9]*e[9]+e[10]*e[10]) > 1e-10;
        }));
    }
    onTick(sample, visible);
    if ((control.playing || transitioning) && !document.hidden) state.invalidate();
  }, -1);

  return <>
    <color attach="background" args={['#f2eff3']} />
    <hemisphereLight ref={hemi} args={['#ffffff','#aaa0af',1.15]} />
    <ambientLight ref={ambient} color="#ffffff" intensity={.37} />
    <directionalLight ref={light} position={lightPosition} intensity={1.85} color="#fff4e5"
      castShadow={!lowPower} shadow-mapSize={[1536, 1536]} shadow-camera-left={-45} shadow-camera-right={45}
      shadow-camera-top={45} shadow-camera-bottom={-45} shadow-camera-near={1} shadow-camera-far={120}
      shadow-bias={-0.00015} shadow-normalBias={0.035} />
    <directionalLight ref={fill} position={[30,18,-25]} color="#dae6ff" intensity={.36} />
    <primitive object={city} dispose={null} />
    <SceneEffects runtime={runtime} night={night} vehicles={vehicles} />
  </>;
}

// Render only the panel's crop of the original orthographic view. The
// annotations still use the unchanged full-frame stage coordinates below.
function PanelCrop({ fullWidth, fullHeight, x, y, width, height }) {
  const { camera, invalidate } = useThree();
  useLayoutEffect(() => {
    camera.setViewOffset(fullWidth, fullHeight, -x, -y, width, height);
    invalidate();
  }, [camera, invalidate, fullWidth, fullHeight, x, y, width, height]);
  return null;
}

export default function TrafficScene({ runtime, onStatus, playing, night, embedded = false }) {
  const container = useRef(null);
  const boxes = useRef([]);
  const signals = useRef([]);
  const [size, setSize] = useState({ width: 1280, height: 720 });
  const [status, setStatus] = useState('loading');
  const [attempt, setAttempt] = useState(0);
  const maxDpr = embedded ? 1 : 1.25;
  const [renderDpr, setRenderDpr] = useState(() => Math.min(window.devicePixelRatio || 1, maxDpr));
  const camera = useMemo(buildCamera, []);
  const onStatusRef = useRef(onStatus);
  onStatusRef.current = onStatus;

  useLayoutEffect(() => {
    const measure = () => {
      const rect = container.current?.getBoundingClientRect();
      if (rect?.width > 0 && rect?.height > 0) setSize({width: rect.width, height: rect.height});
    };
    measure();
    const ro = new ResizeObserver(measure);
    if (container.current) ro.observe(container.current);
    return () => ro.disconnect();
  }, []);

  const scale = Math.max(size.width / 1920, size.height / 1080);
  const stageWidth = simulation.width * scale;
  const stageHeight = simulation.height * scale;
  const desktop = size.width >= 850;
  const shift = !embedded && desktop ? size.width * 0.09 : 0;
  const x = embedded ? (size.width-stageWidth)*.57 : (size.width-stageWidth)/2+shift;
  const y = (size.height-stageHeight)/2;
  const layout = useRef(null);
  layout.current = { scale, sw:size.width, sh:size.height, x, y };
  // Keep canvas size equal to the visible login panel, not the wider 16:9
  // stage. The crop and annotation coordinates describe the same projection.
  const panelStyle = embedded ? {width:size.width,height:size.height,left:-x,top:-y,right:'auto',bottom:'auto'} : undefined;
  const mounted = useRef(true);
  const currentCanvas = useRef(null);
  useEffect(() => {
    mounted.current = true;
    return () => { mounted.current = false; currentCanvas.current = null; };
  }, []);
  const ready = useCallback(() => { setStatus('ready'); onStatusRef.current('ready'); }, []);
  const fail = useCallback((error) => { console.warn('DELTA 3D:', error); setStatus('error'); onStatusRef.current('error'); }, []);
  const annotationCache = useRef([]);
  const tick = useCallback((sample, visible) => {
    const nextFrame = simulation.boxes[Math.min(sample.frame+1, simulation.boxes.length-1)];
    const fraction = Math.max(0, Math.min(1, sample.t * simulation.fps - sample.frame));
    const {x,y,sw,sh,scale} = layout.current;
    for (const [index, box] of simulation.boxes[sample.frame].entries()) {
      const node = boxes.current[index];
      if (!node) continue;
      const cached = annotationCache.current[index] || (annotationCache.current[index] = {});
      const hide = () => { if (cached.node !== node || cached.shown !== false) node.style.display = 'none'; cached.node = node; cached.shown = false; };
      if (!box || !visible[index]) { hide(); continue; }
      const following = nextFrame[index];
      // The baked boxes have 30 fps samples but playback is 0.7x.
      // Interpolate only continuous tracks; never bridge a teleport or absence.
      const interpolate = following && Math.abs(following[0]-box[0]) < 75 &&
        Math.abs(following[1]-box[1]) < 75 && Math.abs(following[2]-box[2]) < 75 && Math.abs(following[3]-box[3]) < 75;
      const lerp = i => (box[i] + (interpolate ? (following[i]-box[i])*fraction : 0) - (i % 2 ? FRAME_UP : 0))*scale;
      const left=lerp(0),top=lerp(1),right=lerp(2),bottom=lerp(3);
      const overlapX = Math.min(x+right,sw)-Math.max(x+left,0);
      const overlapY = Math.min(y+bottom,sh)-Math.max(y+top,0);
      if (overlapX < (right-left)*.65 || overlapY < (bottom-top)*.65) { hide(); continue; }
      const transform = 'translate3d('+left.toFixed(2)+'px,'+top.toFixed(2)+'px,0)';
      const width=(right-left).toFixed(2)+'px', height=(bottom-top).toFixed(2)+'px';
      const fresh=cached.node !== node;
      if (fresh || !cached.shown) node.style.display = '';
      if (fresh || cached.transform !== transform) node.style.transform = transform;
      if (fresh || cached.width !== width) node.style.width = width;
      if (fresh || cached.height !== height) node.style.height = height;
      Object.assign(cached,{node,shown:true,transform,width,height});
    }
    for (const [index, lane] of sample.lanes.entries()) {
      const node = signals.current[index];
      if (!node) continue;
      if (node.dataset.state !== lane.state) node.dataset.state = lane.state;
      const time = node.querySelector('.signal-time');
      const text = lane.seconds === null ? '' : lane.seconds + 's';
      if (time.textContent !== text) time.textContent = text;
    }
  }, []);

  useEffect(() => {
    if (status !== 'loading') return;
    const timeout = setTimeout(() => fail(new Error('Waktu pemuatan 3D habis.')), 60000);
    return () => clearTimeout(timeout);
  }, [status, fail, attempt]);

  const retry = () => {
    currentCanvas.current = null;
    useLoader.clear(GLTFLoader, modelUrl);
    setStatus('loading'); onStatusRef.current('loading');
    setAttempt(n => n + 1);
  };
  return <div className="scene-viewport" ref={container} aria-label="Simulasi persimpangan 3D dengan kamera isometrik tetap">
    <div className="scene-stage" style={{ width: stageWidth, height: stageHeight, left:x, top:y, '--ui-scale': Math.max(0.48,scale) }}>
      <img src={asset('images/intersection-preview.webp')} className="scene-poster poster-day" alt="" aria-hidden="true" />
      <img src={asset('images/intersection-night.webp')} className="scene-poster poster-night" alt="" aria-hidden="true" />
      <SceneBoundary key={attempt} onError={fail}>
        <div className={`webgl-layer ${status === 'ready' ? 'show' : ''}`} style={panelStyle}>
          <Canvas camera={camera} dpr={renderDpr} shadows frameloop="demand" gl={{ antialias: true, alpha: false, powerPreference: 'high-performance', toneMapping: THREE.NeutralToneMapping, toneMappingExposure: 0.93 }} fallback={<div>WebGL tidak tersedia.</div>} onCreated={({gl}) => {
            gl.outputColorSpace = THREE.SRGBColorSpace;
            currentCanvas.current = gl.domElement;
            gl.domElement.addEventListener('webglcontextlost', () => {
              if (mounted.current && currentCanvas.current === gl.domElement) fail(new Error('WebGL context lost'));
            }, {once:true});
          }}>
            {embedded && <PanelCrop fullWidth={stageWidth} fullHeight={stageHeight} x={x} y={y} width={size.width} height={size.height} />}
            <Suspense fallback={null}>
              <CityModel runtime={runtime} onReady={ready} onTick={tick} playing={playing} night={night} renderDpr={renderDpr} onQuality={setRenderDpr} maxDpr={maxDpr} />
            </Suspense>
          </Canvas>
        </div>
      </SceneBoundary>
      <div className={`scene-annotations ${status === 'ready' ? 'show' : ''}`} aria-hidden="true">
        {simulation.vehicles.map((v, index) => <div className="detection" key={v.id} ref={node => boxes.current[index] = node} style={{display:'none'}}>
          <span className="vehicle-label">{v.type}</span>
        </div>)}
        {simulation.signals.map((signal,index) => <div key={signal.key} ref={node => signals.current[index] = node} className="signal-label" data-state="red" style={{left:signal.x/19.2+'%', top:(signal.y-FRAME_UP)/10.8+'%'}}>
          <span className="micro-dot"/>{{ B: 'Fase A', T: 'Fase C', S: 'Fase B' }[signal.key] ?? signal.label}<b className="signal-time"/>
        </div>)}
      </div>
    </div>
    {status !== 'ready' && <div className="scene-state" role="status">
      {status === 'loading' ? <><span className="spinner"/> Memuat model 3D…</> : <>Tampilan cadangan · 3D tidak dapat dimuat <button onClick={retry}>Coba lagi</button></>}
    </div>}
  </div>;
}
