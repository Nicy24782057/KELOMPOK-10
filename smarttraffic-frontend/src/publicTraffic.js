// Illustrative traffic cycles, shared by the public and admin demos.
// NOT a traffic-control algorithm or a connection to any real equipment.
const lanes = [
  {id:'barat', name:'Barat', angle:225},
  {id:'timur', name:'Timur', angle:45},
  {id:'selatan', name:'Selatan', angle:135},
];
// Display order remains Barat, Timur, Selatan. The cycle itself uses this order.
export const DEMO_PHASE_ORDER = ['barat','selatan','timur'];
const YELLOW=3, ALL_RED=1;
export const DEMO_INITIAL_SECONDS=16;
export const DEMO_SEEDED_CYCLES=7;
export const DEMO_HISTORY_LIMIT=30;

const profiles = [
  [18,10,6],[13,16,8],[9,11,7],[20,8,10],
  [8,7,13],[16,11,6],[11,14,8],[15,9,10],
];
const densityFor=count=>count<=7?'low':count<=13?'medium':'high';
// Demo-only category-based duration; not validated for road operation.
const greenFor=count=>({low:18,medium:28,high:42}[densityFor(count)]);
let periodDuration=0;
const plans=profiles.map(values=>{
  const counts=Object.fromEntries(lanes.map((lane,i)=>[lane.id,values[i]]));
  let duration=0;
  const phases=DEMO_PHASE_ORDER.map(id=>{
    const count=counts[id],green=greenFor(count),start=duration,endGreen=start+green,endYellow=endGreen+YELLOW;
    duration=endYellow+ALL_RED;
    return {id,count,green,start,endGreen,endYellow,end:duration};
  });
  const plan={offset:periodDuration,duration,counts,phases};
  periodDuration+=duration;
  return plan;
});
function cycleAtIndex(index){
  const period=Math.floor(index/plans.length),slot=index-period*plans.length;
  const plan=plans[slot];
  return {...plan,index,number:index+DEMO_SEEDED_CYCLES+1,start:period*periodDuration+plan.offset};
}
function locateCycle(t){
  const period=Math.floor(t/periodDuration),within=t-period*periodDuration;
  const slot=plans.findIndex(plan=>within<plan.offset+plan.duration);
  return cycleAtIndex(period*plans.length+Math.max(slot,0));
}
export function getDemoState(elapsedSeconds=0){
  const t=Math.max(0,Math.floor(elapsedSeconds+DEMO_INITIAL_SECONDS));
  const cycle=locateCycle(t),previous=cycleAtIndex(cycle.index-1),next=cycleAtIndex(cycle.index+1);
  const local=t-cycle.start;
  const active=cycle.phases.find(phase=>local<phase.end);
  const completedPhases=cycle.phases.filter(phase=>local>=phase.end).length;
  const phaseState=local<active.endGreen?'green':local<active.endYellow?'yellow':'clearance';
  const data=lanes.map(lane=>{
    const phase=cycle.phases.find(p=>p.id===lane.id);
    let state,remainingSeconds,phaseDurationSeconds;
    if(local>=phase.start&&local<phase.endGreen){
      state='green';remainingSeconds=phase.endGreen-local;phaseDurationSeconds=phase.green;
    }else if(local>=phase.endGreen&&local<phase.endYellow){
      state='yellow';remainingSeconds=phase.endYellow-local;phaseDurationSeconds=YELLOW;
    }else{
      state='red';
      const previousPhase=previous.phases.find(p=>p.id===lane.id);
      const nextPhase=next.phases.find(p=>p.id===lane.id);
      const before=local<phase.start;
      const redStart=before?previous.start+previousPhase.endYellow:cycle.start+phase.endYellow;
      const redEnd=before?cycle.start+phase.start:next.start+nextPhase.start;
      remainingSeconds=redEnd-t;
      phaseDurationSeconds=redEnd-redStart;
    }
    return {...lane,count:phase.count,density:densityFor(phase.count),state,remainingSeconds,phaseDurationSeconds,greenSeconds:phase.green};
  });
  return {lanes:data,cycle:{number:cycle.number,index:cycle.index,startSeconds:cycle.start-DEMO_INITIAL_SECONDS,
    durationSeconds:cycle.duration,elapsedSeconds:local,remainingSeconds:cycle.duration-local,
    completedPhases,activeLane:active.id,phaseState}};
}
export function getDemoDashboard(elapsedSeconds=0){return getDemoState(elapsedSeconds).lanes;}

// Seed a few explicitly illustrative completed cycles, then add exactly one
// record per actual completed demo cycle. No timer-based batch sampling.
// The timestamp is tied to the boundary, not the moment the page refreshes.
export function getCompletedDemoCycles(elapsedSeconds,epochMs,limit=DEMO_HISTORY_LIMIT){
  const current=getDemoState(elapsedSeconds).cycle;
  const anchor=epochMs-DEMO_INITIAL_SECONDS*1000;
  const first=Math.max(-DEMO_SEEDED_CYCLES,current.index-Math.max(1,limit));
  const result=[];
  for(let index=first;index<current.index;index++){
    const cycle=cycleAtIndex(index);
    result.push({
      number:cycle.number,completedAt:anchor+(cycle.start+cycle.duration)*1000,
      durationSeconds:cycle.duration,counts:{...cycle.counts},
      greens:Object.fromEntries(cycle.phases.map(p=>[p.id,p.green])),
      completedPhases:3,seeded:index<0,
    });
  }
  return result;
}
