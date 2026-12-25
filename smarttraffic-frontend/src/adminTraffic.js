const clockFormatter=new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Jakarta',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'});
const dateFormatter=new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Jakarta',day:'2-digit',month:'2-digit',year:'numeric'});
export const formatTime=timestamp=>clockFormatter.format(timestamp);
export const formatDate=timestamp=>dateFormatter.format(timestamp);
export const formatTimestamp=timestamp=>formatDate(timestamp)+' · '+formatTime(timestamp)+' WIB';
export const formatDuration=seconds=>Math.floor(seconds/60)+' mnt '+String(seconds%60).padStart(2,'0')+' dtk';
export const cycleLabel=number=>'Siklus '+String(number).padStart(2,'0');

export const classInfo = [
  {id: 'motor', key: 'motorcycle', label: 'Motor'}, {id: 'car', key: 'car', label: 'Mobil'},
  {id: 'bus', key: 'bus', label: 'Bus'}, {id: 'truck', key: 'truck', label: 'Truk'},
];
