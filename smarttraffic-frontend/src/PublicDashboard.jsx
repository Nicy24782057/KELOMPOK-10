import { feedStatus, useTraffic } from './api/traffic.js';
import { phaseTitle, phaseLocation } from './phaseLabels.js';

const states = { green: 'Hijau', yellow: 'Kuning', red: 'Merah' };
const densities = { low: 'Rendah', medium: 'Sedang', high: 'Tinggi' };
const levels = { low: 1, medium: 2, high: 3 };
const signalColors = ['red', 'yellow', 'green'];

function TrafficCard({ lane }) {
  const level = levels[lane.density];
  const label = densities[lane.density] ?? lane.measurementStatus;
  const progress = Math.min(1, Math.max(0, lane.phaseDurationSeconds ? lane.remainingSeconds / lane.phaseDurationSeconds : 0));
  return (
    <article className={`pd-card pd-${lane.state}`} aria-labelledby={`pd-title-${lane.id}`}>
      <div className="pd-card-head">
        <span className="pd-direction" aria-hidden="true">{lane.phase}</span>
        <div className="pd-phase-heading">
          <h3 id={`pd-title-${lane.id}`}>{phaseTitle(lane)}</h3>
          <p>{phaseLocation(lane)}</p>
        </div>
      </div>
      <div className="pd-signal">
        <div className="pd-signal-top">
          <span>Status lampu</span>
          <span className="pd-pill"><i aria-hidden="true" />{states[lane.state] ?? 'Belum terpantau'}</span>
        </div>
        <div className="pd-main-display">
          <div className="pd-count-ring" style={{ '--progress': `${progress * 360}deg` }}>
            <div className="pd-count-core">
              <span className="pd-count-label">Sisa waktu</span>
              <strong className="pd-count-value">{lane.remainingSeconds ?? '—'}</strong>
              <span className="pd-count-unit">detik</span>
            </div>
          </div>
          <div className="pd-lamp-assembly" aria-hidden="true">
            <div className="pd-post" />
            <div className="pd-base" />
            <div className="pd-traffic">
              {signalColors.map(color => <i key={color} className={`pd-bulb${color === lane.state ? ' pd-active' : ''}`} />)}
            </div>
          </div>
        </div>
      </div>
      <div className={`pd-density pd-${lane.density}`}>
        <div className="pd-density-head">
          <div><div className="pd-density-title">Kepadatan lalu lintas</div><div className="pd-density-value">{label}</div></div>
          <div className="pd-density-art" aria-hidden="true">
            {[11, 17, 23, 29, 35, 42].map((height, index) => (
              <i key={height} style={{ '--h': `${height}px` }} className={index < level * 2 ? 'pd-on' : ''} />
            ))}
          </div>
        </div>
        <div className="pd-density-scale" aria-hidden="true">
          {[1, 2, 3].map(index => <i key={index} className={index <= level ? 'pd-on' : ''} />)}
        </div>
        <div className="pd-scale-labels" aria-hidden="true">
          {['Rendah', 'Sedang', 'Tinggi'].map(name => name === label ? <strong key={name}>{name}</strong> : <span key={name}>{name}</span>)}
        </div>
      </div>
    </article>
  );
}

export default function PublicDashboard({ enabled }) {
  const { lanes, signal, cameras } = useTraffic('publik', enabled);
  const status = feedStatus(signal) || feedStatus(cameras) ||
    (!lanes.some(lane => lane.state) ? 'Menunggu status ESP32' : 'Pantauan perangkat');
  return (
    <section className="public-dashboard" aria-labelledby="pd-heading">
      <div className="pd-content">
      <div className="pd-intro">
        <div>
          <h2 id="pd-heading">Pantauan <span>lalu lintas.</span></h2>
          <p>Informasi lampu lalu lintas dan tingkat kepadatan di tiga lajur.</p>
        </div>
        <div className="pd-example"><i aria-hidden="true" />{status}</div>
      </div>
      <div className="pd-grid">
        {lanes.map(lane => <TrafficCard key={lane.id} lane={lane} />)}
      </div>
      <p className="pd-note"><span className="pd-info-dot" aria-hidden="true">i</span> Informasi publik untuk pemantauan lalu lintas.</p>
      </div>
    </section>
  );
}
