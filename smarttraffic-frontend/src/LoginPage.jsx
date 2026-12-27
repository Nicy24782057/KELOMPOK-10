import { Suspense, useEffect, useRef, useState } from 'react';
import './LoginPage.css';

const asset = (path) => import.meta.env.BASE_URL + path;

function LoginVisual({ Scene, runtime, playing, night, onVisibility, onTogglePlay }) {
  const panel = useRef(null);
  const [visible, setVisible] = useState(false);
  const [started, setStarted] = useState(false);
  const [status, setStatus] = useState('loading');

  useEffect(() => {
    // On smaller screens the panel is below the form. Load lazily and
    // suspend playback outside the viewport, keeping the form responsive.
    const observer = new IntersectionObserver(([entry]) => {
      const inView = entry.isIntersecting && entry.intersectionRatio > 0;
      setVisible(inView);
      onVisibility(inView);
      if (inView) setStarted(true);
    }, { threshold: 0 });
    observer.observe(panel.current);
    return () => { observer.disconnect(); onVisibility(false); };
  }, [onVisibility]);

  const poster = <>
    <img className="lp-poster" src={asset('images/intersection-preview.webp')} alt="" aria-hidden="true" />
    <img className="lp-poster lp-poster-night" src={asset('images/intersection-night.webp')} alt="" aria-hidden="true" />
  </>;

  return <div className="lp-visual" ref={panel} aria-label="Simulasi lalu lintas">
    {started ? <Suspense fallback={<>{poster}<div className="scene-state" role="status"><span className="spinner" /> Memuat model 3D…</div></>}>
      <Scene embedded runtime={runtime} playing={playing && visible} night={night} onStatus={setStatus} />
    </Suspense> : poster}
    {status === 'ready' && <button className="icon-button lp-scene-control" type="button"
      aria-label={playing ? 'Jeda animasi login' : 'Putar animasi login'}
      title={playing ? 'Jeda animasi' : 'Putar animasi'} onClick={onTogglePlay}>
      {playing ? 'Ⅱ' : '▶'}
    </button>}
  </div>;
}

export default function LoginPage({ Scene, runtime, playing, night, onVisibility, onTogglePlay, onLogin, sessionMessage }) {
  const [showPassword, setShowPassword] = useState(false);
  const [message, setMessage] = useState('');

  const [busy, setBusy] = useState(false);
  async function submit(event) {
    event.preventDefault();
    if (busy) return;
    const fields = new FormData(event.currentTarget);
    setBusy(true);
    setMessage('');
    try {
      await onLogin(fields.get('username').trim(), fields.get('password'));
    } catch (error) {
      setMessage(error.status === 401 ? 'Username atau kata sandi salah.' :
        error.status === 403 ? 'Akses petugas ditolak. Periksa izin akun atau CSRF lalu coba lagi.' :
        'Layanan login tidak terjangkau. Coba lagi.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="lp-main" aria-labelledby="login-heading">
      <a className="lp-mobile-back" href="#home" aria-label="Kembali ke halaman utama"><span aria-hidden="true">‹</span> Kembali</a>
      <div className="lp-shell">
        <div className="lp-form-zone">
          <div className="lp-form-content">
            <div className="lp-operator"><i aria-hidden="true" />Akses operator</div>
            <h1 id="login-heading">Masuk ke <span>DELTA.</span></h1>
            <p className="lp-intro">Gunakan akun operator untuk mengakses dashboard pengelolaan lalu lintas.</p>
            <form className="lp-form" onSubmit={submit} onChange={() => message && setMessage('')}>
              <div className="lp-field-group">
                <label htmlFor="login-account">Username</label>
                <div className="lp-field">
                  <span className="lp-mail-icon" aria-hidden="true" />
                  <input id="login-account" name="username" autoComplete="username" placeholder="Masukkan username" required />
                </div>
              </div>
              <div className="lp-field-group">
                <label htmlFor="login-password">Kata sandi</label>
                <div className="lp-field">
                  <span className="lp-lock-icon" aria-hidden="true" />
                  <input id="login-password" name="password" type={showPassword ? 'text' : 'password'} autoComplete="current-password" placeholder="Masukkan kata sandi" required />
                  <button className="lp-eye-button" type="button" aria-label={showPassword ? 'Sembunyikan kata sandi' : 'Tampilkan kata sandi'} aria-pressed={showPassword} onClick={() => setShowPassword(value => !value)}>
                    <span className={`lp-eye${showPassword ? ' lp-eye-open' : ''}`} aria-hidden="true" />
                  </button>
                </div>
              </div>
              <button className="lp-submit" type="submit" disabled={busy}>{busy ? "Memeriksa…" : "Masuk"} <span aria-hidden="true">→</span></button>
              {(message || sessionMessage) && <p className="lp-message" role="status">{message || sessionMessage}</p>}
            </form>
            <p className="lp-support">Belum memiliki akun? <b>Hubungi administrator.</b></p>
          </div>
        </div>
        <LoginVisual Scene={Scene} runtime={runtime} playing={playing} night={night}
          onVisibility={onVisibility} onTogglePlay={onTogglePlay} />
      </div>
    </section>
  );
}
