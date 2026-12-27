import DeltaReplay from './DeltaReplay.jsx';
import './DeltaShortQueue.css';
import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import AdminIcon from './AdminIcon.jsx';
import DeltaLogo from './DeltaLogo.jsx';
import { formatTime, formatDate, formatTimestamp, formatDuration, cycleLabel, classInfo } from './adminTraffic.js';
import { request } from './api/client.js';
import { feedStatus, useTraffic } from './api/traffic.js';
import { phaseTitle, phaseLocation } from './phaseLabels.js';
import { usePolling } from './api/usePolling.js';
import './AdminDashboard.css';

const cx = name => 'ad-' + name;
const I = AdminIcon;
const shortQueueLabel = { text: 'Antrean Pendek', tone: 'neutral' };
const densityLabels = {
  low: { text: 'Rendah', tone: 'green' },
  medium: { text: 'Sedang', tone: 'amber' },
  high: { text: 'Tinggi', tone: 'red' },
};
const signalLabels = { green: 'Hijau', yellow: 'Kuning', red: 'Merah', null: 'Belum terpantau' };
const unknownDensity = { text: 'Belum ada data', tone: 'neutral' };
const show = value => value ?? '—';
const fmtTime = value => value == null ? '—' : formatTimestamp(value);
const modeLabel = mode => ({ adaptive: 'Mode adaptif', static: 'Mode cadangan', transition: 'Transisi fase' })[mode] ?? 'Menunggu status ESP32';
const safeMedia = url => typeof url === 'string' && /^\/api\/instansi\/(?!\/)/.test(url) ? url : undefined;
const menu = [
  ['overview','overview','Ikhtisar'],
  ['cctv','camera','Monitoring & Lampu'],
  ['analytics','chart','Analitik & Riwayat'],
];
const validLanes = ['a','b','c','barat','timur','selatan'];
function routeFromHash() {
  const [,raw,lane] = location.hash.split('/');
  const section = raw==='cctv' || raw==='controls' ? 'cctv' :
    raw==='analytics' || raw==='history' ? 'analytics' : 'overview';
  return {section, lane:section==='cctv' && validLanes.includes(lane) ? lane : null};
}
const titleBySection = Object.fromEntries(menu.map(([id,,label]) => [id,label]));
const subtitles = {
  overview:'Ringkasan kondisi lalu lintas dan status sistem di tiga lajur.',
  cctv:'Pantauan tiga lajur, hasil deteksi YOLO, dan fase lampu lalu lintas.',
  analytics:'Pantau tren kendaraan dan riwayat pengamatan dalam satu halaman.',
};
const defaultOptions = {yolo:true,roi:true};
const numberID = n => Intl.NumberFormat('id-ID',{maximumFractionDigits:1}).format(n);
const densityFormatter = new Intl.NumberFormat('id-ID', { maximumFractionDigits: 0 });
const showDensity = value => Number.isFinite(value) ? densityFormatter.format(value) : '—';

function Pill({ tone, children }) {
  return <span className={`ad-state-pill ${cx(tone)}`}><i aria-hidden="true"/>{children}</span>;
}
function DensityPill({ lane }) {
  if (lane.shortQueue) return (
    <span className="ad-short-queue-pill">
      <Pill tone="neutral">Antrean Pendek</Pill>
    </span>
  );
  const item = densityLabels[lane.density] ?? { ...unknownDensity, text: lane.measurementStatus };
  return <Pill tone={item.tone}>{item.text}</Pill>;
}
function Dot() { return <i className="ad-status-dot" aria-hidden="true"/>; }
function Arrow() { return <I name="arrow" size={16}/>; }
function ModeButton({ night, toggleTheme }) {
  return <button className="ad-toggle" onClick={toggleTheme}
    aria-label={night?'Aktifkan mode siang':'Aktifkan mode malam'} aria-pressed={night}>
    <span className="ad-theme-icon"><I name={night?'moon':'sun'}/></span>{night?'Malam':'Siang'}
  </button>;
}
function Sidebar({ section, go, onExit, night, toggleTheme, onPublic }) {
  return <aside className="ad-side">
    <button type="button" onClick={() => go('overview')} className="ad-brand" aria-label="DELTA — Ikhtisar admin">
      <DeltaLogo night={night} compactOnSidebar/>
    </button>
    <div className="ad-mobile-actions ad-only-mobile">
      <ModeButton night={night} toggleTheme={toggleTheme}/>
      <button className="ad-public" onClick={onPublic} aria-label="Halaman publik"><I name="public" size={17}/><span>Publik</span></button>
      <button className="ad-public" onClick={onExit} aria-label="Keluar"><I name="logout" size={17}/></button>
    </div>
    <div className="ad-side-label">Workspace admin</div>
    <nav className="ad-nav-list" aria-label="Navigasi admin">
      {menu.map(([id,icon,label]) => (
        <a key={id} href={id==='overview'?'#admin':`#admin/${id}`} className={`ad-nav-item${section===id?' ad-active':''}`} style={{textDecoration:'none'}}
          title={label} aria-label={label} aria-current={section===id?'page':undefined}>
          <I name={icon}/><span>{label}</span>{section===id && <I name="chevron" size={16}/>}
        </a>
      ))}
    </nav>
    <div className="ad-side-bottom">
      <div className="ad-sys"><I name="wifi"/><div><b>Sistem terhubung</b>ESP32 · 3 kamera</div><Dot/></div>
      <button type="button" className="ad-nav-item ad-logout" onClick={onExit} aria-label="Keluar"><I name="logout"/><span>Keluar</span></button>
    </div>
  </aside>;
}
function Topbar({ section, lane, night, toggleTheme, onPublic, onExit, username }) {
  const profile = useRef(null);
  useEffect(() => {
    function dismiss(event) {
      if (profile.current?.open && !profile.current.contains(event.target)) profile.current.open = false;
    }
    function escape(event) {
      if (event.key === 'Escape' && profile.current?.open) {
        profile.current.open = false;
        profile.current.querySelector('summary')?.focus();
      }
    }
    document.addEventListener('pointerdown', dismiss);
    document.addEventListener('keydown', escape);
    return () => {
      document.removeEventListener('pointerdown', dismiss);
      document.removeEventListener('keydown', escape);
    };
  }, []);
  return <header className="ad-topbar">
    <div className="ad-crumb">Admin <I name="chevron" size={14}/> <b>{titleBySection[section]}</b>{lane && <><I name="chevron" size={14}/><b>{phaseTitle(lane)} · {phaseLocation(lane)}</b></>}</div>
    <div className="ad-top-actions">
      <button className="ad-public" onClick={onPublic}><I name="public" size={17}/> Halaman publik</button>
      <ModeButton night={night} toggleTheme={toggleTheme}/>
      <details className="ad-menu-wrap" ref={profile}>
        <summary className="ad-profile">
          <span className="ad-avatar">OP</span>
          <div><strong>{username}</strong><small>Petugas DELTA</small></div>
          <I name="chevdown" size={14}/>
        </summary>
        <div className="ad-account-menu">
          <button onClick={onExit}><I name="logout" size={17}/>Keluar</button>
        </div>
      </details>
    </div>
  </header>;
}
function Kpis({ model }) {
  const high = model.lanes.filter(lane => lane.density === 'high').map(lane => lane.name).join(', ');
  const items = [
    {icon:'camera',label:'Kamera aktif',value:<>{show(model.activeCameras)}<span>/{model.lanes.length}</span></>,note:'Snapshot segar',tone:'green',dot:true},
    {icon:'car',label:'Kendaraan dalam ROI',value:show(model.totalVehicles),note:`${model.measuredLanes}/3 lajur terukur`,tone:'orange'},
    {icon:'warning',label:'Kepadatan tinggi',value:<>{show(model.highDensity)} <span>lajur</span></>,note:high || `${model.densityLanes}/3 lajur dengan kategori`,tone:'red'},
    {icon:'cpu',label:'Koneksi ESP32',value:model.espStatus,note:model.espUpdatedAt,tone:model.mode?'green':'amber',dot:Boolean(model.mode),connected:true},
  ];
  return <div className="ad-kpis">{items.map(item => <article key={item.label} className="ad-kpi">
    <div className="ad-kpi-top"><span className={`ad-kpi-icon ${cx(item.tone)}`}><I name={item.icon}/></span><span>{item.label}</span></div>
    <div className={`ad-kpi-val${item.connected?' ad-connected':''}`}>{item.value}</div>
    <div className="ad-kpi-note">{item.dot && <Dot/>}{item.note}</div>
  </article>)}</div>;
}
function Head({ title, desc, children }) {
  return <div className="ad-section-head"><div><h2>{title}</h2><p>{desc}</p></div>{children}</div>;
}
function ModePill({ mode }) {
  return <span className="ad-mode-pill"><i aria-hidden="true"/>{modeLabel(mode)}</span>;
}
function Light({ lane }) {
  return <div className={`ad-mini-signal ${cx(lane.state)}`} aria-label={`Lampu ${signalLabels[lane.state]}`}><i/><i/><i/></div>;
}
function Countdown({ lane, compact = false }) {
  return <div className={`${compact?'signal-panel':'phase-middle'} ${cx(lane.state)}`} data-state={lane.state}>
    <Light lane={lane}/><div><span>Sisa waktu</span><strong className="ad-time">{show(lane.remainingSeconds)} <small>detik</small></strong></div>
    <div className={compact?'green-plan':'phase-next'}><span>Rencana hijau</span><b>{show(lane.greenSeconds)} <small>dtk</small></b></div>
  </div>;
}
function SignalStatus({ model }) {
  return <section className="ad-card phase-panel">
    <Head title="Status lampu lalu lintas" desc="Fase aktif dan rekomendasi hijau untuk setiap lajur."><ModePill mode={model.mode}/></Head>
    <div className="phase-grid">{model.lanes.map(lane=><article className={`phase-unit ${cx(lane.state)}`} data-lane={lane.id} data-state={lane.state} key={lane.id}>
      <div className="phase-top"><div className="lane-name"><span className="ad-initial" aria-hidden="true">{lane.cameraId}</span><div className="ad-phase-heading"><b>{phaseTitle(lane)}</b><small>{phaseLocation(lane)}</small></div></div><Pill tone={lane.state}>{signalLabels[lane.state]}</Pill></div>
      <Countdown lane={lane}/>
      <div className="phase-base"><span>Kepadatan</span><DensityPill lane={lane}/></div>
    </article>)}</div>
  </section>;
}
function DensitySummary({ lanes }) {
  const max = Math.max(1,...lanes.map(lane=>lane.densityK));
  return <section className="ad-card density-card">
    <Head title="Kepadatan per lajur" desc="Perbandingan kepadatan saat ini"/>
    {lanes.map(lane=><div className="density-line" key={lane.id}>
      <div className="density-label"><span className="ad-initial">{lane.cameraId}</span><div className="ad-phase-heading"><b>{phaseTitle(lane)}</b><small className="ad-phase-location">{phaseLocation(lane)}</small><small>{showDensity(lane.densityK)} kend/km/lajur</small></div><DensityPill lane={lane}/></div>
      <div className={`density-track ${cx((densityLabels[lane.density] ?? unknownDensity).tone)}`} aria-label={lane.densityK == null ? lane.measurementStatus : `Kepadatan relatif ${lane.name}: ${Math.round(lane.densityK/max*100)} persen dari nilai tertinggi`}><i style={{width:lane.densityK/max*100+'%'}}/></div>
      <div className="density-foot"><span>Kendaraan dalam ROI</span><b>{show(lane.count)} kendaraan</b></div>
    </div>)}
  </section>;
}
function Chart({ lanes, records, full = false }) {
  const ref = useRef(null);
  const [width,setWidth] = useState(700);
  useLayoutEffect(()=>{
    const el=ref.current;
    const measure=()=>setWidth(Math.max(250,Math.round(el.getBoundingClientRect().width)));
    measure();
    const observer=new ResizeObserver(measure);observer.observe(el);
    return ()=>observer.disconnect();
  },[]);
  const height = full ? 205 : 181;
  const left=31,right=14,top=11,bottom=27;
  const first=records[0]?.completedAt||0,last=records.at(-1)?.completedAt||first;
  const x=record=>records.length===1?(left+width-right)/2:left+(record.completedAt-first)*(width-left-right)/Math.max(last-first,1);
  const maxCount=Math.max(24,...records.flatMap(r=>lanes.map(lane=>r.counts[lane.id])));
  const max=Math.ceil(maxCount/4)*4;
  const y=n=>top+(height-top-bottom)*(1-n/max);
  const labelStep=Math.max(1,Math.ceil(records.length/Math.max(2,Math.floor((width-left-right)/75))));
  return <>
    <div ref={ref} className={`trend-frame ${full?'trend-full':''}`}>
      <svg className="trend-svg" viewBox={`0 0 ${width} ${height}`} preserveAspectRatio="none" role="img" aria-label={`Grafik jumlah kendaraan per siklus: ${lanes.map(l=>l.name).join(', ')}`}>
        {[0,1,2,3,4].map(i=>{const n=i*max/4;return <g key={n}><line x1={left} x2={width-right} y1={y(n)} y2={y(n)} stroke="var(--grid)" strokeDasharray="4 4"/><text x={left-9} y={y(n)+4} textAnchor="end">{n}</text></g>})}
        {records.map((r,j)=>(j===records.length-1||j%labelStep===0&&j<records.length-1-labelStep/2)&&<text key={r.number} x={x(r)} y={height-6} textAnchor={j===records.length-1?'end':j===0?'start':'middle'}>{formatTime(r.completedAt)}</text>)}
        {lanes.map(lane=>{
          let line = '';
          let previousValid = false;
          const points = records.flatMap(record => {
            const count = record.counts[lane.id];
            if (count == null) {
              previousValid = false;
              return [];
            }
            const px = x(record), py = y(count);
            line += `${previousValid ? 'L' : 'M'}${px},${py} `;
            previousValid = true;
            return [{ record, px, py, count }];
          });
          return <g key={lane.id}><path d={line} fill="none" stroke={lane.color} strokeWidth="2.8" strokeLinecap="round" strokeLinejoin="round"/>
            {points.map(({ record, px, py, count }) => <circle key={record.number} cx={px} cy={py} r="3.5" fill={lane.color} stroke="var(--card)" strokeWidth="1.5">
              <title>{lane.name} · {cycleLabel(record.number)} · {formatTimestamp(record.completedAt)}: {count} kendaraan</title>
            </circle>)}</g>;
        })}
      </svg>
    </div>
    {!records.length && <p className="muted-text">Belum ada rekap siklus.</p>}
    <div className="ad-legend">{lanes.map(lane=><span key={lane.id}><i style={{background:lane.color}}/>{lane.name}</span>)}</div>
  </>;
}
function Overview({ model, go }) {
  return <>
    <Kpis model={model}/>
    <SignalStatus model={model}/>
    <div className="overview-lower">
      <section className="ad-card trend-card">
        <Head title="Tren kendaraan" desc="Rekap kendaraan dalam ROI per siklus"><span className="muted-text">7 siklus terakhir</span></Head>
        <Chart lanes={model.lanes} records={model.history.slice(-7)}/>
        <div className="link-line"><button className="text-link" type="button" onClick={()=>go('analytics')}>Lihat analitik &amp; riwayat <Arrow/></button></div>
      </section>
      <DensitySummary lanes={model.lanes}/>
    </div>
  </>;
}
function useFrameDetails(lane, onDenied) {
  const url = safeMedia(lane.frame?.deteksi_url);
  const [detail, setDetail] = useState(null);

  useEffect(() => {
    if (!url) return;
    const controller = new AbortController();
    request(url.slice('/api/'.length), { signal: controller.signal }).then(data => {
      if (!controller.signal.aborted && data.camera_id === 'cctv-' + lane.phase && data.frame_id === lane.frameId) {
        setDetail({ url, data });
      }
    }).catch(error => {
      if (!controller.signal.aborted && [401, 403].includes(error.status)) onDenied();
    });
    return () => controller.abort();
  }, [url, lane.phase, lane.frameId, onDenied]);
  return detail?.url === url ? detail?.data : null;
}

function CameraToolbar({ lane, options, change, onExpand, detail }) {
  return <div className="cam-toolbar" aria-label={`Tampilan CCTV ${lane.name}`}>
    <div className="video-switch" role="group" aria-label={`Mode deteksi ${lane.name}`}>
      <button type="button" className={options.yolo?'selected':''} aria-pressed={options.yolo} onClick={()=>change({yolo:true})}>YOLO</button>
      <button type="button" className={!options.yolo?'selected':''} aria-pressed={!options.yolo} onClick={()=>change({yolo:false})}>Asli</button>
    </div>
    <div className="cam-actions"><button className={`small-button roi-button${options.yolo && options.roi?'':' inactive'}`} type="button" disabled={!options.yolo || !detail || !lane.frame?.asli_url} aria-label={`Tampilkan ROI ${lane.name}`} aria-pressed={options.yolo && options.roi} onClick={()=>change({roi:!options.roi})}><I name="box" size={14}/> ROI</button>
      {onExpand && <button type="button" className="small-button" onClick={onExpand} aria-label={`Layar penuh CCTV ${lane.name}`} title="Layar penuh"><I name="expand" size={17}/></button>}
    </div>
  </div>;
}

function CameraFeed({ lane, options, onExpand, detailed = false, detail, active = true }) {
  const [failed, setFailed] = useState(null);
  // Asli must always be the recorded source, never an ROI snapshot or external live HLS.
  if (!options.yolo) {
    return <div className={`camera-img${detailed?' live-view':''}`} role="group" aria-label={`Rekaman CCTV ${lane.name}`}>
      <div className="camera-empty" role="status">Menyiapkan rekaman CCTV…</div>
      {active && <DeltaReplay phase={lane.phase}/>}
      {onExpand && <button className="expand" type="button" aria-label={`Perbesar CCTV ${lane.name}`} onClick={onExpand}><I name="expand" size={17}/></button>}
    </div>;
  }
  const paired = safeMedia(lane.frame?.asli_url);
  const overlay = Boolean(detail && paired);
  const source = 'Frame YOLO';
  const timeLabel = Number.isFinite(lane.measuredAt) ? formatTimestamp(lane.measuredAt) : '';
  const src = overlay ? paired : safeMedia(lane.frame?.url);
  const visible = src && failed !== src;
  return <div className={`camera-img${detailed?' live-view':''}`} role="group" aria-label={`CCTV ${lane.name}`}>
    {visible ? <div className="camera-media">
      <img src={src} alt={`${source} ${lane.name}`} onError={()=>setFailed(src)}/>
      {overlay && <svg className="camera-overlay" viewBox={`0 0 ${detail.width} ${detail.height}`} preserveAspectRatio="xMidYMid meet" aria-hidden="true">
        {Array.isArray(detail.roi) && <polygon className={options.roi ? undefined : 'ad-roi-mobile-only'} points={detail.roi.map(point => point.join(',')).join(' ')} fill="#f45c1322" stroke="#ffb23e" strokeWidth="3"/>}
        {options.yolo && detail.detections.filter(box => box.counted).map((box, i) => {
          const [x, y, x2, y2] = box.bbox_xyxy;
          return <g key={i} fill="#b8ff7b"><rect x={x} y={y} width={x2-x} height={y2-y} fill="none" stroke="currentColor" color="#b8ff7b" strokeWidth="3"/><text x={x} y={Math.max(20, y-4)} fontSize="20">{box.class_name} {confidence(box)}</text></g>;
        })}
      </svg>}
    </div> : <div className="camera-empty">{src ? 'Media tidak dapat dimuat' : 'Frame YOLO belum tersedia'}</div>}
    {visible && <span className="feed-tag">CCTV {lane.cameraId} · {source}</span>}
    {onExpand && <button className="expand" type="button" aria-label={`Perbesar CCTV ${lane.name}`} onClick={onExpand}><I name="expand" size={17}/></button>}
    {visible && <span className="sample-tag">{timeLabel}</span>}
  </div>;
}
function confidence(box) {
  return typeof box.confidence === 'number' ? `${numberID(box.confidence * 100)}%` : '—';
}
function CameraName({ lane, detail = false }) {
  return <div className="lane-name"><span className="ad-initial">{lane.cameraId}</span><div>
    <h2>{detail?`CCTV ${lane.cameraId} · ${phaseTitle(lane)}`:phaseTitle(lane)}</h2>
    <span className="ad-phase-location">{phaseLocation(lane)}</span>
    <span className="ad-camera-status">Kamera {lane.cameraId} · <Dot/> {lane.cameraStatus}</span>
  </div></div>;
}
function DensityStatus({ lane }) {
  const info=lane.shortQueue ? shortQueueLabel : (densityLabels[lane.density] ?? { ...unknownDensity, text: lane.measurementStatus });
  const level={low:1,medium:2,high:3}[lane.density];
  return <div className={`ad-density-status ${cx(info.tone)}`} data-density={lane.shortQueue ? 'short' : lane.density}>
    <div className="ad-density-top"><div><span>Status kepadatan</span><strong>{info.text}</strong></div></div>
    <div className="ad-density-scale" aria-hidden="true">{[1,2,3].map(n=><i key={n} className={n<=level?'on':''}/>)}</div>
    <div className="ad-density-labels">{['Rendah','Sedang','Tinggi'].map((label,i)=><span key={label} className={i+1===level?'current':''}>{label}</span>)}</div>
  </div>;
}
function CameraCard({ lane, options, change, onDenied }) {
  const [expanded,setExpanded]=useState(false);
  const detail = useFrameDetails(lane, onDenied);
  return <article className="ad-card cam-card" data-lane={lane.id} data-signal-state={lane.state}>
    <div className="cam-head"><CameraName lane={lane}/><Pill tone={detail?"green":"neutral"}>{detail ? "ROI tersedia" : "Metadata ROI belum ada"}</Pill></div>
    <CameraToolbar lane={lane} options={options} change={change} detail={detail}/>
    <CameraFeed lane={lane} options={options} onExpand={()=>setExpanded(true)} detail={detail} active={!expanded}/>
    <div className="cam-stats"><div><span>Kendaraan dalam ROI</span><strong>{show(lane.count)} <small>kend.</small></strong></div><div><span>Kepadatan (K)</span><strong>{showDensity(lane.densityK)} <small>kend/km/lajur</small></strong></div></div>
    <DensityStatus lane={lane}/>
    <div className="signal-divider"/>
    <div className="cam-signal-head"><b>Status lampu lalu lintas</b><Pill tone={lane.state}>{signalLabels[lane.state]}</Pill></div>
    <Countdown lane={lane} compact/>
    <div className="cam-detail-foot"><span>{modeLabel(lane.mode)}</span><a className="detail-link" href={`#admin/cctv/${lane.id}`} aria-label={`Lihat detail lajur ${lane.name}`}>Lihat detail <Arrow/></a></div>
    {expanded && <FullscreenCamera lane={lane} options={options} change={change} detail={detail} onClose={()=>setExpanded(false)}/>}
  </article>;
}
function Monitoring({ model, optionsByLane, setOptions, onDenied }) {
  return <>
    <div className="monitor-bar"><div><ModePill mode={model.mode}/><span className="online-summary"><Dot/> {show(model.activeCameras)} snapshot segar</span></div><span className="ad-current-cycle">{model.espStatus}</span></div>
    <section className="cam-grid" aria-label="Tiga kamera dan status lampu">{model.lanes.map(lane=><CameraCard key={lane.id} lane={lane} options={optionsByLane[lane.id]||defaultOptions} change={patch=>setOptions(lane.id,patch)} onDenied={onDenied}/>)}</section>
    <div className="monitor-bottom"><div><I name="info" size={18}/><span>Pilih <b>Lihat detail</b> untuk memperbesar CCTV dan meninjau confidence setiap deteksi.</span></div></div>
  </>;
}
function saveCsv(filename, rows) {
  const content='\uFEFF'+rows.map(row=>row.map(x=>'"'+String(x ?? '').replaceAll('"','""')+'"').join(',')).join('\r\n');
  const url=URL.createObjectURL(new Blob([content],{type:'text/csv;charset=utf-8'}));
  const a=document.createElement('a');a.href=url;a.download=filename;document.body.appendChild(a);a.click();a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function FullscreenCamera({ lane, options, change, onClose, detail }) {
  const ref=useRef(null);
  useEffect(()=>{
    const dlg=ref.current;
    dlg.showModal();
    const prev=document.body.style.overflow;document.body.style.overflow='hidden';
    return ()=>{document.body.style.overflow=prev;};
  },[]);
  return <dialog className="ad-full-camera-dialog" ref={ref} aria-label={`Layar penuh CCTV ${lane.name}`} onCancel={e=>{e.preventDefault();onClose();}}>
    <div className="fullscreen-head"><h2>{phaseTitle(lane)} · {phaseLocation(lane)}</h2><button type="button" onClick={onClose} className="ad-close" aria-label="Tutup layar penuh" autoFocus><I name="close"/></button></div>
    <CameraToolbar lane={lane} options={options} change={change} detail={detail}/>
    <CameraFeed lane={lane} options={options} detailed detail={detail}/>
  </dialog>;
}
function DetectionSummary({ lane, detail }) {
  const detections = detail?.detections.filter(box => box.counted && typeof box.confidence === 'number') ?? [];
  const avg = detections.length ? detections.reduce((sum, box) => sum + box.confidence, 0) / detections.length : null;
  return <section className="ad-card summary-card">
    <div className="card-head"><div><h2>Hasil deteksi YOLO</h2><p>Rekap kendaraan dalam area ROI</p></div><DensityPill lane={lane}/></div>
    <div className="ad-detail-mobile-only ad-detail-metrics">
      <div><span>Kendaraan dalam ROI</span><strong>{show(detail?.vehicle_count ?? lane.count)}</strong></div>
      <div><span>Kepadatan (K)</span><strong>{showDensity(lane.densityK)}</strong><small>kend/km/lajur</small></div>
    </div>
    <div className="total"><div><div className="total-number"><strong>{show(detail?.vehicle_count ?? lane.count)}</strong><small>kendaraan</small></div><p>Total pada lajur {lane.name}</p></div><span className="ad-kpi-icon ad-orange"><I name="car" size={24}/></span></div>
    <div className="class-lines">{classInfo.map(({id,label,key})=>{
      const count = detail?.class_counts?.[key];
      return <div key={id} className="class-line"><div className={`class-icon ${id}`}><I name={id} size={18}/></div><div className="class-desc"><div><b>{label}</b><strong>{show(count)}</strong></div><div className="progress"><i className={id} style={{width:(count ?? 0)/Math.max(1,detail?.vehicle_count ?? 0)*100+'%'}}/></div></div></div>;
    })}</div>
    <div className="stat-bottom"><span>Confidence rata-rata</span><b>{confidence({ confidence: avg })}</b></div>
  </section>;
}
function CameraDetail({ lane, model, options, change, go, onDenied }) {
  const [expanded,setExpanded]=useState(false);
  const detail = useFrameDetails(lane, onDenied);
  const recordingList = usePolling('instansi/rekaman/', 60000, onDenied);
  const recordings = recordingList?.data?.rekaman?.filter(item => item.camera_id === 'cctv-' + lane.phase && safeMedia(item.url)) ?? [];
  const [recording, setRecording] = useState('');
  const activeRecording = recordings.find(item => item.url === recording);
  const detections = [...(detail?.detections ?? [])].sort((first, second) => (second.confidence ?? 0) - (first.confidence ?? 0));
  const exportDetections=()=>saveCsv(`DELTA-deteksi-${lane.id}.csv`,[
    ['Waktu pengukuran (WIB)','Lajur','ID pengukuran','ID frame','Jenis kendaraan','Confidence (%)','Dalam ROI','x1','y1','x2','y2'],
    ...detections.map(box=>[fmtTime(lane.measuredAt), lane.name, lane.measurementId, lane.frameId,
      box.class_name, typeof box.confidence === 'number' ? box.confidence * 100 : null, box.counted ? 'Ya' : 'Tidak', ...box.bbox_xyxy])
  ]);
  return <>
    <div className="cam-choices" aria-label="Pilih lajur CCTV">{model.lanes.map(item=><button key={item.id} type="button" className={`cam-choice${item.id===lane.id?' selected':''}`} aria-pressed={item.id===lane.id} onClick={()=>go('cctv',item.id)}>
      <span className="ad-initial">{item.phase}</span><span className="cam-label"><b>{phaseTitle(item)}</b><span className="ad-phase-location">{phaseLocation(item)}</span><span className="ad-detail-phase-count"><span className="ad-detail-camera-prefix">Kamera {item.cameraId} · </span>{show(item.count)} kendaraan</span></span><DensityPill lane={item}/><I name="chevron" size={16}/>
    </button>)}</div>
    <div className="detail-grid">
      <div className="main-detail">
        <section className="ad-card camera-card">
          <div className="camera-head"><div className="ad-camera-name"><span className="ad-initial">{lane.cameraId}</span><div><h2>{phaseTitle(lane)}</h2><p>{phaseLocation(lane)}</p></div></div>
            <div className="ad-detail-mobile-only ad-detail-roi-status"><Pill tone={detail?'green':'neutral'}>{detail?'ROI tersedia':'Metadata ROI belum ada'}</Pill></div>
            <CameraToolbar lane={lane} options={options} change={change} onExpand={()=>setExpanded(true)} detail={detail}/>
          </div>
          <CameraFeed lane={lane} options={options} detailed detail={detail} active={!expanded}/>
          <div className="camera-foot"><div><Dot/><b>{detail ? 'ROI tersedia' : 'Metadata ROI belum tersedia'}</b><span>{detail && `· ${detections.length} deteksi`}</span></div></div>
          {recordings.length > 0 && <div className="camera-foot ad-detail-recording-picker"><label>Rekaman CCTV <select value={recording} onChange={event=>setRecording(event.target.value)}>
            <option value="">Pilih rekaman MP4</option>{recordings.map(item=><option key={item.url} value={item.url}>{item.nama}</option>)}
          </select></label></div>}
          {activeRecording && <video className="ad-recording" controls preload="metadata" src={activeRecording.url} aria-label={`Rekaman CCTV ${lane.name}`}/>}
        </section>
        <section className="ad-card data-table"><div className="card-head"><div><h2>Deteksi pada cuplikan</h2><p>{detail ? `${detections.length} hasil dari frame pengukuran` : 'Data deteksi terstruktur belum tersedia.'}</p></div><button type="button" className="tool" disabled={!detail} onClick={exportDetections}><I name="download" size={15}/> Ekspor data</button></div>
          <div className="results-list">{detections.map((box,i)=>{
            const info = classInfo.find(item => item.key === box.class_name);
            return <div className="detect-row" key={i}><span className={`class-icon ${info?.id ?? 'car'}`}><I name={info?.id ?? 'car'} size={16}/></span><b>{info?.label ?? box.class_name}</b><span className="confidence"><i style={{width:typeof box.confidence === 'number' ? `${box.confidence * 100}%` : '0%'}}/></span><strong>{confidence(box)}</strong><span className="det-status">{box.counted ? 'Dalam ROI' : 'Luar ROI'}</span></div>;
          })}</div>
        </section>
        <section className="ad-card processing"><div className="card-head"><div><h2>Informasi pemrosesan</h2><p>{fmtTime(lane.measuredAt)}</p></div></div><div className="proc-grid"><div><span>Resolusi frame</span><b>{detail ? `${detail.width} × ${detail.height}` : '—'}</b></div><div><span>Versi ROI</span><b>{show(detail?.roi_version)}</b></div></div></section>
      </div>
      <div className="right-detail">
        <DetectionSummary lane={lane} detail={detail}/>
        <section className="ad-card status-card"><div className="card-head"><div><h2>Status lalu lintas</h2><p>Fase dan rekomendasi durasi hijau</p></div><ModePill mode={model.mode}/></div>
          <Countdown lane={lane} compact/>
          <div className="status-stats"><div><span>Warna lampu</span><strong>{signalLabels[lane.state]}</strong></div><div><span>Hijau dijalankan</span><strong>{show(lane.actualGreen)} <small>detik</small></strong></div></div>
        </section>
        <section className="ad-card processing"><div className="card-head"><div><h2>Status kamera</h2><p>Kamera {lane.cameraId}</p></div><Pill tone={lane.cameraOnline?'green':'neutral'}>{lane.cameraStatus}</Pill></div>
          <div className="proc-grid"><div><span>Snapshot terakhir</span><b>{lane.snapshot?.waktu ? fmtTime(Date.parse(lane.snapshot.waktu)) : '—'}</b></div><div><span>Model deteksi</span><b>{show(detail?.model_version)}</b></div></div>
        </section>
      </div>
    </div>
    {expanded && <FullscreenCamera lane={lane} options={options} change={change} detail={detail} onClose={()=>setExpanded(false)}/>}
  </>;
}
function CycleProgress({ model }) {
  return <div className="ad-cycle-progress">
    <div className="ad-cycle-summary"><span className="ad-kpi-icon ad-orange"><I name="clock"/></span><div><b>Status fase perangkat</b><span>{model.espStatus}</span></div></div>
    <div className="ad-cycle-steps" aria-label="Urutan fase A, B, C">{[...model.lanes].sort((a,b)=>a.phase.localeCompare(b.phase)).map((lane,i)=><span key={lane.id} className={`ad-cycle-step${lane.state === 'green' || lane.state === 'yellow' ? ' active' : ''}`}><i>{i+1}</i>{lane.name}</span>)}</div>
    <div className="ad-cycle-remaining"><span>Siklus terakhir selesai</span><b>{fmtTime(model.history.at(-1)?.completedAt)}</b></div>
  </div>;
}
function sumMeasured(values) {
  const measured = values.filter(Number.isFinite);
  return measured.length ? measured.reduce((a,b)=>a+b,0) : null;
}
function cycleRecord(record) {
  const phases = Object.entries(record.fase);
  return {
    number: record.id, startedAt: Date.parse(record.mulai), completedAt: Date.parse(record.selesai),
    durationSeconds: record.durasi_ms / 1000,
    total: record.total_terukur, measuredLanes: record.lajur_terukur,
    counts: Object.fromEntries(phases.map(([phase, item])=>[phase.toLowerCase(), item.vehicle_count])),
    greens: Object.fromEntries(phases.map(([phase, item])=>[phase.toLowerCase(), item.green_ms == null ? null : item.green_ms / 1000])),
    phases: Object.fromEntries(phases.map(([phase, item])=>[phase.toLowerCase(), item.status])),
  };
}
function Analytics({ model, onDenied }) {
  const [range,setRange]=useState('7');
  const [selected,setSelected]=useState('all');
  const [older,setOlder]=useState({ rows: [], before: null });
  const [loading,setLoading]=useState(false);
  const [error,setError]=useState(false);
  const inFlight=useRef(null);
  useEffect(()=>()=>inFlight.current?.abort(),[]);
  const before = older.rows.length ? older.before : model.historyBefore;
  async function more() {
    if (!before || inFlight.current) return;
    const controller=new AbortController();
    inFlight.current=controller;
    setLoading(true);
    setError(false);
    try {
      const page = await request(`instansi/siklus/?limit=100&before=${before}`, { signal: controller.signal });
      if (!controller.signal.aborted) setOlder(current=>({rows:[...page.siklus.map(cycleRecord).reverse(),...current.rows],before:page.before}));
    } catch (error) {
      if (!controller.signal.aborted) {
        if ([401,403].includes(error.status)) onDenied();
        else setError(true);
      }
    } finally {
      inFlight.current=null;
      if (!controller.signal.aborted) setLoading(false);
    }
  }
  const filtered = selected==='all' ? model.lanes : model.lanes.filter(lane=>lane.id===selected);
  const allRecords = new Map([...older.rows,...model.history].map(row=>[row.number,row]));
  const records=range==='all' ? [...allRecords.values()].sort((a,b)=>a.completedAt-b.completedAt || a.number-b.number) :
    model.history.slice(-Number(range));
  const total = record => sumMeasured(filtered.map(lane=>record.counts[lane.id]));
  const totals=records.map(total);
  const available=totals.filter(Number.isFinite);
  const avg=available.length ? sumMeasured(available)/available.length : null;
  const peak=available.length ? Math.max(...available) : null;
  const last=records.at(-1),peakRecord=peak == null ? null : records[totals.indexOf(peak)];
  const items=[
    {icon:'car',tone:'orange',label:'Kendaraan siklus terakhir',value:show(totals.at(-1)),note:last?cycleLabel(last.number)+' · '+formatTime(last.completedAt)+' WIB':'Belum ada siklus selesai'},
    {icon:'chart',tone:'green',label:'Rata-rata per siklus',value:avg == null ? '—' : numberID(avg),note:available.length+' siklus terukur'},
    {icon:'warning',tone:'red',label:'Puncak kendaraan per siklus',value:show(peak),note:peakRecord?cycleLabel(peakRecord.number)+' · '+formatTime(peakRecord.completedAt)+' WIB':'Belum ada siklus terukur'},
  ];
  const exportHistory=()=>saveCsv('DELTA-riwayat-siklus.csv',[
    ['ID siklus','Mulai (WIB)','Selesai (WIB)','Durasi (detik)',...filtered.map(l=>l.name+' (kendaraan)'),...filtered.map(l=>l.name+' (hijau detik)'),...model.lanes.map(l=>l.name+' (status fase)'),'Total kendaraan terukur','Lajur terukur'],
    ...[...records].reverse().map(r=>[r.number,fmtTime(r.startedAt),fmtTime(r.completedAt),r.durationSeconds,...filtered.map(l=>r.counts[l.id]),...filtered.map(l=>r.greens[l.id]),...model.lanes.map(l=>r.phases[l.id]),r.total,r.measuredLanes])
  ]);
  return <>
    <div className="analytics-kpis">{items.map(item=><article className="ad-kpi" key={item.label}><div className="ad-kpi-top"><span className={`ad-kpi-icon ${cx(item.tone)}`}><I name={item.icon}/></span><span>{item.label}</span></div><div className="ad-kpi-val">{item.value}</div><div className="ad-kpi-note">{item.note}</div></article>)}</div>
    <CycleProgress model={model}/>
    <section className="ad-card analytics-chart"><Head title="Tren jumlah kendaraan" desc="Jumlah kendaraan dalam ROI dari setiap siklus yang selesai.">
      <div className="filterbar"><label className="small-button"><I name="clock" size={16}/><select aria-label="Rentang siklus" value={range} onChange={e=>setRange(e.target.value)}>{[3,7,15].map(n=><option key={n} value={n}>{n} siklus terakhir</option>)}<option value="all">Semua siklus</option></select></label><label className="small-button"><select aria-label="Filter lajur" value={selected} onChange={e=>setSelected(e.target.value)}><option value="all">Semua lajur</option>{model.lanes.map(l=><option key={l.id} value={l.id}>Lajur {l.name}</option>)}</select></label><button type="button" className="export-button" disabled={!records.length} onClick={exportHistory}><I name="download" size={17}/> Ekspor data</button></div>
    </Head><Chart lanes={filtered} records={records} full/></section>
    <section className="ad-card history-card"><Head title="Riwayat pengamatan" desc="Satu rekap setelah ketiga fase selesai dijalankan perangkat."><span className="muted-text">{records.length} siklus selesai</span></Head>
    <div className="ad-table-wrap"><table className="history-table ad-cycle-history">
      <thead><tr><th scope="col">Siklus</th><th scope="col">Mulai / selesai (WIB)</th><th scope="col">Durasi siklus</th>{filtered.map(l=><th key={l.id} scope="col"><i style={{background:l.color}}/>{l.name}</th>)}<th scope="col">Total kend.</th><th scope="col">Fase</th></tr></thead>
      <tbody>{[...records].reverse().map(r=><tr key={r.number} data-cycle={r.number}><td><b>{cycleLabel(r.number)}</b></td><td><b>{formatTime(r.completedAt)} WIB</b><small className="ad-history-date">{formatDate(r.completedAt)}</small><small className="ad-history-date">Mulai {fmtTime(r.startedAt)}</small></td><td>{formatDuration(Math.round(r.durationSeconds))}</td>{filtered.map(l=><td key={l.id}><b>{show(r.counts[l.id])}</b><small className="ad-history-date">Hijau {show(r.greens[l.id])} dtk</small></td>)}<td className="total-cell">{show(r.total)} <small>({r.measuredLanes}/3)</small></td><td><Pill tone="green">{Object.values(r.phases).filter(status=>status==='selesai').length}/3 selesai</Pill></td></tr>)}</tbody>
    </table></div>{range==='all' && before && <button type="button" className="small-button" disabled={loading} onClick={more}>{loading ? "Memuat…" : "Muat siklus lebih lama"}</button>}{error && <p role="status">Siklus lebih lama tidak dapat dimuat.</p>}<p className="ad-history-note">Hitungan ROI mencerminkan kendaraan yang terukur pada pengamatan masing-masing fase.</p></section>
  </>;
}
export default function AdminDashboard({ night, toggleTheme, onPublic, onExit, onDenied, username, message }) {
  const { lanes, cameras, signal } = useTraffic('instansi', true, onDenied);
  const [route,setRoute]=useState(routeFromHash);
  const history = usePolling(route.section === 'cctv' ? null : 'instansi/siklus/?limit=30', 30000, onDenied);
  const [optionsByLane,setOptionsByLane]=useState({});
  const activeLane = lanes.find(lane => lane.state);
  const mode = activeLane?.mode;
  const lastSeen = signal?.data?.terakhir_diterima ?? signal?.data?.aktif?.waktu;
  const cameraError = feedStatus(cameras);
  const signalError = feedStatus(signal);
  const model = {
    lanes, mode,
    activeCameras: cameraError || !cameras?.data?.kamera?.length ? null : lanes.filter(lane=>lane.cameraOnline).length,
    measuredLanes: lanes.filter(lane=>Number.isFinite(lane.count)).length,
    totalVehicles: sumMeasured(lanes.map(lane=>lane.count)),
    densityLanes: lanes.filter(lane=>lane.density).length,
    highDensity: lanes.some(lane=>lane.density) ? lanes.filter(lane=>lane.density==='high').length : null,
    espStatus: activeLane ? 'Terhubung' : signalError || (lastSeen ? 'Telemetri terlambat' : 'Menunggu telemetri'),
    espUpdatedAt: lastSeen ? fmtTime(Date.parse(lastSeen)) : 'Status terakhir belum tersedia',
    history: (history?.data?.siklus ?? []).map(cycleRecord).reverse(),
    historyBefore: history?.data?.before,
  };

  // DELTA_PHASE_LABELS
  model.lanes = model.lanes.map(lane => ({
    ...lane,
    name: ['A','B','C'].includes(lane.phase)
      ? `Fase ${lane.phase}`
      : lane.name
  }));

  const setOptions=(id,patch)=>setOptionsByLane(old=>({...old,[id]:{...(old[id]||defaultOptions),...patch}}));
  const go=(section,lane=null)=>{
    const hash=section==='overview'?'#admin':`#admin/${section}${lane?'/'+lane:''}`;
    if(location.hash!==hash) {
      if(section==='cctv') location.hash=hash;
      else history.pushState(null,'',hash);
    }
    setRoute({section,lane});window.scrollTo({top:0,behavior:'instant'});
  };
  useEffect(()=>{
    const onHash=()=>{if(location.hash==='#admin'||location.hash.startsWith('#admin/')){setRoute(routeFromHash());window.scrollTo({top:0,behavior:'instant'});}};
    window.addEventListener('hashchange',onHash);
    return ()=>window.removeEventListener('hashchange',onHash);
  },[]);
  const {section}=route;
  const lane=model.lanes.find(l=>l.id===route.lane || route.lane && l.direction?.toLowerCase()===route.lane);
  const title=section==='overview'?<>Dashboard <span>admin.</span></>:section==='cctv'?(lane?<>Monitoring <span>CCTV.</span></>:<>Monitoring CCTV &amp; <span>lampu.</span></>):<>Analitik &amp; <span>riwayat.</span></>;
  return <div className={`ad-page${night?' ad-night':''}${section==='overview'?' ad-overview-page':''}${lane?' ad-detail-page':''}`}>
    <div className="ad-shell">
      <Sidebar section={section} go={go} onExit={onExit} night={night} toggleTheme={toggleTheme} onPublic={onPublic}/>
      <div className="ad-workspace">
        <Topbar section={section} lane={lane} night={night} toggleTheme={toggleTheme} onPublic={onPublic} onExit={onExit} username={username}/>
        <section className="ad-intro">
          <div className={lane?'heading-pack':undefined}>{lane&&<button type="button" className="back" aria-label="Kembali ke semua CCTV" onClick={()=>go('cctv')}><I name="back"/></button>}{lane&&<span className="ad-detail-mobile-only ad-detail-context">Monitoring &amp; Lampu</span>}<div><h1>{title}</h1><p>{lane?<><span className="ad-detail-desktop-copy">Pilih lajur untuk melihat kamera dan hasil deteksi YOLO secara detail.</span><span className="ad-detail-mobile-only ad-detail-mobile-copy">Pilih fase untuk melihat hasil deteksi YOLO.</span></>:subtitles[section]}</p></div></div>
          <div className="ad-meta"><span role="status">{message || cameraError || (cameras?.data?.galat_indeks ? "Pengukuran belum terjangkau" : signalError) || (history?.error ? feedStatus(history) : null)}</span></div>
        </section>
        {section==='overview'&&<Overview model={model} go={go}/>}
        {section==='cctv'&&(lane?<CameraDetail key={lane.id} lane={lane} model={model} options={optionsByLane[lane.id]||defaultOptions} change={patch=>setOptions(lane.id,patch)} go={go} onDenied={onDenied}/>:<Monitoring model={model} optionsByLane={optionsByLane} setOptions={setOptions} go={go} onDenied={onDenied}/>)}
        {section==='analytics'&&<Analytics model={model} onDenied={onDenied}/>}
        <footer className="ad-footer"><span>DELTA · {titleBySection[section]}</span></footer>
      </div>
    </div>
  </div>;
}
