// Shared page-lifetime clock for public and operator demo dashboards.
// Wall-clock epoch anchors cycle-completion timestamps; elapsed time is monotonic.
import { useEffect, useState } from 'react';

let epoch = null;
let epochMs = null;
function start(){
  if(epoch===null){epoch=performance.now();epochMs=Date.now();}
}
function elapsed(){
  start();
  return Math.floor((performance.now()-epoch)/1000);
}
export function getDemoEpochMs(){start();return epochMs;}
export function useDemoElapsed(){
  const [seconds,setSeconds]=useState(elapsed);
  useEffect(()=>{
    const tick=()=>setSeconds(elapsed());
    tick();
    const timer=window.setInterval(tick,200);
    document.addEventListener('visibilitychange',tick);
    return ()=>{
      window.clearInterval(timer);
      document.removeEventListener('visibilitychange',tick);
    };
  },[]);
  return seconds;
}
