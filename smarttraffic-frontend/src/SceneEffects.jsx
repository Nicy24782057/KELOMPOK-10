import { useEffect, useMemo, useRef } from 'react';
import { useFrame, useThree } from '@react-three/fiber';
import * as THREE from 'three';
import lighting from './lighting.json';
import { getTraffic } from './traffic.js';
import { mix } from './themeMotion.js';
import { FAST_POINT_LIGHTS } from './fastPointLights.js';

function gradientTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 128;
  const ctx = canvas.getContext('2d');
  const g = ctx.createRadialGradient(64,64,0,64,64,64);
  g.addColorStop(0, 'rgba(255,255,255,0.96)');
  g.addColorStop(.20, 'rgba(255,255,255,0.54)');
  g.addColorStop(.55, 'rgba(255,255,255,0.16)');
  g.addColorStop(1, 'rgba(255,255,255,0)');
  ctx.fillStyle = g; ctx.fillRect(0,0,128,128);
  return new THREE.CanvasTexture(canvas);
}
const signalColors = {red:'#ff351c',yellow:'#ffc426',green:'#29ff95'};
const stateIndex = {red:1,yellow:0,green:-1};
const vector = v => new THREE.Vector3(...v);
function surface(points, indices) {
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(points.flat(),3));
  geometry.setIndex(indices); geometry.computeBoundingSphere();
  return geometry;
}
function scanner(data, index) {
  const [origin,a,b,c,d] = data.points;
  const group = new THREE.Group();
  const material = new THREE.MeshBasicMaterial({color:'#70e2fa',opacity:.065,transparent:true,depthWrite:false,side:THREE.DoubleSide, toneMapped:false});
  group.add(new THREE.Mesh(surface([origin,a,b,c,d],[0,1,2,0,2,3,0,3,4,0,4,1]),material));
  const edges = new THREE.BufferGeometry().setFromPoints([vector(origin),vector(a),vector(origin),vector(c)]);
  const edgeMat = new THREE.LineBasicMaterial({color:'#91efff',opacity:.34,transparent:true,depthWrite:false,toneMapped:false});
  group.add(new THREE.LineSegments(edges,edgeMat));
  const scrollMesh = new THREE.Mesh(surface([origin,a,b],[0,1,2]),new THREE.MeshBasicMaterial({color:'#65d9ef',opacity:.11,transparent:true,depthWrite:false,side:THREE.DoubleSide,toneMapped:false}));
  scrollMesh.frustumCulled=false;
  group.add(scrollMesh);
  const scanLine = new THREE.Line(new THREE.BufferGeometry().setFromPoints([vector(a),vector(b)]),new THREE.LineBasicMaterial({color:'#9df4ff',opacity:.85,transparent:true,depthWrite:false,toneMapped:false}));
  scanLine.frustumCulled=false;group.add(scanLine);
  const nearA=vector(a), farA=vector(d), nearB=vector(b), farB=vector(c), p=vector(a),q=vector(b);
  function update(t,blend) {
    const phase=.5-.5*Math.cos(t*2*Math.PI/2.67+index*2.03);
    p.copy(nearA).lerp(farA,phase);q.copy(nearB).lerp(farB,phase);
    const attr=scrollMesh.geometry.attributes.position;
    attr.setXYZ(1,p.x,p.y,p.z);attr.setXYZ(2,q.x,q.y,q.z);attr.needsUpdate=true;
    const la=scanLine.geometry.attributes.position;la.setXYZ(0,p.x,p.y+.025,p.z);la.setXYZ(1,q.x,q.y+.025,q.z);la.needsUpdate=true;
    material.opacity=mix(.045,.065,blend);edgeMat.opacity=mix(.26,.45,blend);
    scrollMesh.material.opacity=mix(.075,.12,blend);
  }
  return {group,update};
}
export default function SceneEffects({ runtime, night, vehicles }) {
  const {camera,invalidate}=useThree();
  const items=useMemo(()=>{
    const group=new THREE.Group(),tex=gradientTexture();
    const nightOnly=new THREE.Group();group.add(nightOnly);
    const nightLights=new THREE.Group();group.add(nightLights);
    const nightPoints=[];
    function addNightPoint(x,y,z,color,intensity,distance) {
      const light=new THREE.PointLight(color,0,distance,2);
      light.position.set(x,y,z);nightLights.add(light);nightPoints.push({light,intensity});
    }
    lighting.shops.slice(0,6).forEach(({position:[x,y,z],width})=>addNightPoint(x,Math.max(1.7,y-.3),z+1,'#ffc078',width*10+28,9.5));
    addNightPoint(9.9,2.4,12.4,'#ffbd79',28,6);
    addNightPoint(-11,5.2,14.5,'#ffbc79',58,9);
    const scans=lighting.scans.map(scanner);scans.forEach(s=>group.add(s.group));
    const glowMat=(color,opacity)=>new THREE.MeshBasicMaterial({map:tex,color,opacity,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,toneMapped:false});
    const plane=new THREE.PlaneGeometry(1,1);
    function pool(parent,x,y,z,w,h,color,opacity) {
      const o=new THREE.Mesh(plane,glowMat(color,opacity));
      o.rotation.x=-Math.PI/2;o.position.set(x,y,z);o.scale.set(w,h,1);
      o.userData.baseOpacity=opacity;parent.add(o);return o;
    }
    lighting.bollards.forEach(([x,y,z])=>pool(nightOnly,x,.214,z,4.6,4.6,'#ff9b3a',.55));
    lighting.shops.forEach(({position:[x,y,z],width})=>pool(nightOnly,x,.218,z+1.85,width+2.7,5.2,'#ff9a48',.48));
    pool(nightOnly,9.90,.22,12.43,5,4,'#ffb467',.45);
    const lights=lighting.signals.map(({position,front,label,role})=>{
      const facing=vector(front);const center=vector(position),hanging=role==='Gantung';const initialScale=hanging?1.18:.91;
      const halo = new THREE.Sprite(new THREE.SpriteMaterial({map:tex,color:'#ff3923',opacity:.7,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,toneMapped:false}));
      halo.scale.setScalar(initialScale);
      group.add(halo);
      const point=hanging?new THREE.PointLight('#ffffff',0,3.5,2):null;if(point)group.add(point);
      const visible = facing.dot(camera.position.clone().sub(center).normalize())>.06;
      const base=center.clone().addScaledVector(facing,.66*(hanging?1.032:.878));
      const puddle=hanging?pool(group,base.x+front[0]*1.2,.025,base.z+front[2]*1.2,4.7,4.1,'#ffffff',.20):null;
      return {label,hanging,halo,point,base,visible,puddle};
    });
    const headlamps=Array.from(vehicles,([id,{object}])=>{
      const len=id===6?4.2:id===7?3.0:id>=8?1.1:2.15;
      const front=pool(nightOnly,0,.028,0,id>=8?2.4:4.3,id>=8?3.2:4.5,'#ffcf8a',.26);
      const rear=pool(nightOnly,0,.028,0,id>=8?1.65:2.8,2.4,'#ff391b',.16);
      return {object,front,rear,len};
    });
    return {group,scans,lights,nightOnly,headlamps,nightLights,nightPoints,tex};
  },[camera,vehicles]);
  // These effects are created per canvas, unlike the cached GLB. Release
  // them on route changes so repeated Home/Login transitions do not leak.
  useEffect(() => () => {
    const geometries = new Set(), materials = new Set();
    items.group.traverse(object => {
      if (object.geometry) geometries.add(object.geometry);
      if (object.material) for (const material of [object.material].flat()) materials.add(material);
    });
    geometries.forEach(geometry => geometry.dispose());
    materials.forEach(material => material.dispose());
    items.tex.dispose();
  }, [items]);
  const prev=useRef('');
  const prevBlend=useRef(null);
  const headPosition = useMemo(()=>new THREE.Vector3(),[]);
  const tailPosition = useMemo(()=>new THREE.Vector3(),[]);
  useEffect(()=>{ invalidate(); },[night,invalidate]);
  useFrame(()=>{
    const t=runtime.current.t, sample=runtime.current.sample || getTraffic(t);
    const blend=runtime.current.nightBlend ?? (night ? 1 : 0);
    // A constant light count prevents shader recreation on toggle.
    // Zero-intensity and out-of-range point lights are skipped by the shader.
    // Fall back to the original behaviour on an unsupported Three version.
    items.nightOnly.visible=blend>0;
    items.nightLights.visible=FAST_POINT_LIGHTS || night || blend>0;
    const lightingChanged=prevBlend.current!==blend;
    if(lightingChanged) {
      for(const mesh of items.nightOnly.children) mesh.material.opacity=mesh.userData.baseOpacity*blend;
      for(const {light,intensity} of items.nightPoints) light.intensity=intensity*blend;
      prevBlend.current=blend;
    }
    if(blend>0) for(const {object,front,rear,len} of items.headlamps) {
      front.visible=rear.visible=object.visible && object.scale.x>.01;
      if(!front.visible) continue;
      const a=headPosition.set(len+1.8,0,0).applyMatrix4(object.matrixWorld);
      const b=tailPosition.set(-len-.55,0,0).applyMatrix4(object.matrixWorld);
      front.position.set(a.x,.027,a.z);rear.position.set(b.x,.027,b.z);
    }
    items.scans.forEach(scan=>scan.update(t,blend));
    const signature=sample.phase.b+sample.state;
    const phaseChanged=prev.current!==signature;
    if(phaseChanged || lightingChanged) {
      for(const item of items.lights) {
        if (phaseChanged) {
          const state=sample.lanes.find(lane=>lane.label===item.label)?.state||'red';
          const color=signalColors[state];
          item.halo.visible=item.visible;
          item.halo.material.color.set(color);
          item.halo.position.copy(item.base);
          item.halo.position.y+=stateIndex[state]*.645*(item.hanging?1.032:.878);
          if(item.point){item.point.position.copy(item.halo.position);item.point.color.set(color);}
          if(item.puddle)item.puddle.material.color.set(color);
        }
        item.halo.material.opacity=mix(.35,.81,blend);
        if(item.point)item.point.intensity=mix(1,5,blend);
        if(item.puddle)item.puddle.material.opacity=mix(.12,.46,blend);
      }
      prev.current=signature;
    }
  });
  return <primitive object={items.group} />;
}
