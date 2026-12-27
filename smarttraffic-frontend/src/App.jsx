import { lazy, Suspense, useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import PublicDashboard from './PublicDashboard.jsx';
import LoginPage from './LoginPage.jsx';
import DeltaLogo from './DeltaLogo.jsx';
import { ApiError, session } from './api/client.js';
import './App.css';
import './PublicDashboard.css';

const TrafficScene = lazy(() => import('./TrafficScene.jsx'));
const AdminDashboard = lazy(() => import('./AdminDashboard.jsx'));
const asset = (path) => import.meta.env.BASE_URL + path;
const routeFromHash = () => location.hash === '#login' ? 'login'
  : (location.hash === '#admin' || location.hash.startsWith('#admin/')) ? 'admin'
  : location.hash === '#dashboard' ? 'dashboard' : 'home';
const surfaceOf = target => target === 'login' || target === 'admin' ? target : 'public';
const initialView = () => routeFromHash() === 'dashboard' ? 'dashboard' : 'home';
const NAV_IDLE_MS = 4000;

function Arrow() {
  return <span aria-hidden="true" className="arrow">→</span>;
}

function ThemeIcon({ night }) {
  return night ? <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><path d="M20.9 13.4A9 9 0 0 1 10.6 3.1a9 9 0 1 0 10.3 10.3Z"/></svg>
    : <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M4.9 4.9l1.4 1.4m11.4 11.4 1.4 1.4m0-14.2-1.4 1.4M6.3 17.7l-1.4 1.4"/></svg>;
}

function ScenePoster({ night, loading = false }) {
  return <div className="scene-viewport" aria-label="Simulasi persimpangan">
    <img className="scene-poster" style={{objectFit:'cover'}} src={asset(night ? 'images/intersection-night.webp' : 'images/intersection-preview.webp')} alt="" />
    {loading && <div className="scene-state" role="status"><span className="spinner"/> Memuat model 3D…</div>}
  </div>;
}

function App() {
  const [page, setPage] = useState(() => surfaceOf(routeFromHash()));
  const isLogin = page === 'login';
  const [account, setAccount] = useState(null);
  const [sessionMessage, setSessionMessage] = useState('');
  const [sessionError, setSessionError] = useState(false);
  const [sessionAttempt, setSessionAttempt] = useState(0);
  const denyAdmin = useCallback((message = 'Sesi petugas berakhir. Silakan masuk kembali.') => {
    setAccount(null);
    setSessionMessage(message);
    history.replaceState(null, '', '#login');
    setPage('login');
  }, []);
  const isAdmin = page === 'admin';
  const isPublic = page === 'public';
  const [view, setView] = useState(initialView);
  const [navIdle, setNavIdle] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [scrolled, setScrolled] = useState(() => initialView() === 'dashboard');
  const [sceneVisible, setSceneVisible] = useState(() => routeFromHash() === 'home');
  const [sceneStarted, setSceneStarted] = useState(() => routeFromHash() === 'home');
  const [loginVisible, setLoginVisible] = useState(false);
  const headerRef = useRef(null);
  const menuButtonRef = useRef(null);
  const heroRef = useRef(null);
  const appRef = useRef(null);
  const [night, setNight] = useState(() => {
    try { return localStorage.getItem('delta-theme') === 'night'; } catch { return false; }
  });
  const [sceneNight, setSceneNight] = useState(night);
  const toggleTheme = () => setNight(value => !value);
  // Only run the WebGL transition when the landing scene can be seen.
  useEffect(() => { if (sceneVisible) setSceneNight(night); }, [night, sceneVisible]);
  useEffect(() => {
    try { localStorage.setItem('delta-theme', night ? 'night' : 'day'); } catch { /* optional storage */ }
    const favicon = document.querySelector('link[rel="icon"]');
    if (favicon) favicon.href = asset('images/delta-symbol-' + (night ? 'night' : 'day') + '.svg');
  }, [night]);
  const [sceneStatus,setSceneStatus] = useState('loading');
  const [playing,setPlaying] = useState(() => !window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  const runtime = useRef({ t: 337/30, playing: playing && sceneVisible });

  // Only the public dashboard uses idle auto-hide. Activity anywhere in
  // the page resets the timer, without interfering with scrolling or WebGL.
  useEffect(() => {
    setNavIdle(false);
    if (!isPublic || view !== 'dashboard' || mobileMenuOpen) return;
    let timer;
    const arm = () => {
      window.clearTimeout(timer);
      timer = window.setTimeout(() => {
        // Keep keyboard-focused navigation accessible.
        if (headerRef.current?.querySelector(':focus-visible')) {
          arm();
          return;
        }
        setNavIdle(true);
      }, NAV_IDLE_MS);
    };
    const wake = () => {
      setNavIdle(false);
      arm();
    };
    const events = ['pointermove', 'pointerdown', 'touchstart', 'touchmove', 'wheel', 'scroll', 'keydown', 'focusin', 'click'];
    events.forEach(type => window.addEventListener(type, wake, { passive: true }));
    const onVisibility = () => { if (!document.hidden) wake(); };
    document.addEventListener('visibilitychange', onVisibility);
    arm();
    return () => {
      window.clearTimeout(timer);
      events.forEach(type => window.removeEventListener(type, wake));
      document.removeEventListener('visibilitychange', onVisibility);
    };
  }, [view, isPublic, mobileMenuOpen]);

  // The menu overlays the public page; opening it does not change header height.
  useEffect(() => {
    if (!mobileMenuOpen || !isPublic) return;
    const desktop = window.matchMedia('(min-width: 850px)');
    if (desktop.matches) {
      setMobileMenuOpen(false);
      return;
    }
    headerRef.current?.querySelector('.nav-open a')?.focus({ preventScroll: true });
    const closeOutside = event => {
      if (!headerRef.current?.contains(event.target)) setMobileMenuOpen(false);
    };
    const onKeyDown = event => {
      if (event.key === 'Escape') {
        setMobileMenuOpen(false);
        menuButtonRef.current?.focus({ preventScroll: true });
      }
    };
    const onBreakpoint = event => {
      if (event.matches) setMobileMenuOpen(false);
    };
    document.addEventListener('pointerdown', closeOutside);
    document.addEventListener('keydown', onKeyDown);
    desktop.addEventListener('change', onBreakpoint);
    return () => {
      document.removeEventListener('pointerdown', closeOutside);
      document.removeEventListener('keydown', onKeyDown);
      desktop.removeEventListener('change', onBreakpoint);
    };
  }, [mobileMenuOpen, isPublic]);

  const scrollToSection = (target, behavior = 'smooth') => {
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const motion = reduced ? 'instant' : behavior;
    if (target === 'home') window.scrollTo({ top: 0, behavior: motion });
    else document.getElementById('dashboard')?.scrollIntoView({ block: 'start', behavior: motion });
  };

  useLayoutEffect(() => {
    if (!isPublic) {
      // Public WebGL unmounts when leaving Home. Login owns its own cropped
      // view; Admin uses CCTV stills only and mounts no WebGL scene.
      setSceneVisible(false);
      setSceneStarted(false);
      setSceneStatus('loading');
      setScrolled(false);
      window.scrollTo({ top: 0, behavior: 'instant' });
      return;
    }
    const measureHeader = () => {
      const height = headerRef.current?.getBoundingClientRect().height || 80;
      appRef.current?.style.setProperty('--header-height', `${Math.ceil(height)}px`);
      return height;
    };
    const sync = () => {
      const height = measureHeader();
      const hero = heroRef.current?.getBoundingClientRect();
      const dashboard = document.getElementById('dashboard')?.getBoundingClientRect();
      if (!hero || !dashboard) return;
      const visible = hero.bottom > height + 2 && hero.top < window.innerHeight;
      setSceneVisible(visible);
      if (visible) setSceneStarted(true);
      setView(dashboard.top <= Math.max(height + 48, window.innerHeight * .4) ? 'dashboard' : 'home');
      setScrolled(window.scrollY > 32);
    };
    // Direct anchor links must land at the dashboard without first starting WebGL.
    measureHeader();
    scrollToSection(initialView(), 'instant');
    sync();
    let raf = 0;
    const onScroll = () => {
      if (!raf) raf = requestAnimationFrame(() => { raf = 0; sync(); });
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('resize', onScroll);
    const observer = new ResizeObserver(onScroll);
    observer.observe(headerRef.current);
    observer.observe(heroRef.current);
    return () => {
      observer.disconnect();
      cancelAnimationFrame(raf);
      window.removeEventListener('scroll', onScroll);
      window.removeEventListener('resize', onScroll);
    };
  }, [page]);

  // Support direct URLs, browser Back/Forward and external hash navigation.
  useEffect(() => {
    const onHash = () => {
      setMobileMenuOpen(false);
      const target = routeFromHash();
      const nextPage = surfaceOf(target);
      if (page === 'admin' && nextPage !== 'admin') {
        setAccount(null);
        setSessionMessage('');
        setSessionError(false);
      }
      if (nextPage !== page) {
        if (nextPage === 'public') setView(target);
        setPage(nextPage);
      } else if (nextPage === 'public') {
        scrollToSection(target, 'instant');
      }
    };
    window.addEventListener('hashchange', onHash);
    return () => window.removeEventListener('hashchange', onHash);
  }, [page]);

  useLayoutEffect(() => {
    runtime.current.playing = playing && (isLogin ? loginVisible : isPublic && sceneVisible);
  }, [playing, sceneVisible, loginVisible, isLogin, isPublic]);

  const navigate = (target, event) => {
    if (event?.metaKey || event?.ctrlKey || event?.shiftKey || event?.altKey || event?.button > 0) return;
    event?.preventDefault();
    setMobileMenuOpen(false);
    const hash = '#' + target;
    if (location.hash !== hash) history.pushState(null, '', hash);
    const nextPage = surfaceOf(target);
    if (nextPage !== page) {
      if (nextPage === 'public') setView(target);
      setPage(nextPage);
    } else if (nextPage === 'public') {
      scrollToSection(target);
    }
  };

  useEffect(() => {
    if (!isAdmin) return;
    const controller = new AbortController();
    session.current(controller.signal).then(result => {
      if (controller.signal.aborted) return;
      if (!result.login || !result.petugas) denyAdmin('Masuk dengan akun petugas untuk membuka dashboard.');
      else setAccount(result);
    }).catch(() => {
      if (!controller.signal.aborted) {
        setAccount(null);
        setSessionError(true);
      }
    });
    return () => controller.abort();
  }, [isAdmin, sessionAttempt, denyAdmin]);

  async function login(username, password) {
    const result = await session.login(username, password);
    if (!result.petugas) {
      await session.logout();
      throw new ApiError(403);
    }
    setAccount(result);
    setSessionMessage('');
    setSessionError(false);
    navigate('admin');
  }

  async function logout() {
    try {
      await session.logout();
      denyAdmin('');
    } catch {
      setSessionMessage('Logout gagal. Periksa koneksi dan coba lagi.');
    }
  }

  const togglePlay = () => setPlaying(value => !value);
  if (isAdmin) return <main ref={appRef} className={`app admin-page ${night?'night':'day'}`}>
    {account?.petugas ? <Suspense fallback={<div className="admin-loading" role="status">Memuat dashboard admin…</div>}>
      <AdminDashboard night={night} toggleTheme={toggleTheme} username={account.username}
        onPublic={() => { setAccount(null); navigate('dashboard'); }} onExit={logout} onDenied={denyAdmin} message={sessionMessage}/>
    </Suspense> : <div className="admin-loading" role="status">{sessionError ? <>
      Sesi tidak dapat diperiksa. <button type="button" onClick={() => {
        setSessionError(false);
        setSessionAttempt(value => value + 1);
      }}>Coba lagi</button>
    </> : 'Memeriksa sesi petugas…'}</div>}
  </main>;
  return <main ref={appRef} id={isLogin ? 'login' : 'home'} className={`app ${isLogin ? 'login-page' : 'home one-page'} ${night ? 'night' : 'day'}${!isLogin && scrolled ? ' is-scrolled' : ''}`}>
    <header className={`topbar${!isLogin && view === 'dashboard' && navIdle ? ' nav-idle' : ''}`} ref={headerRef}>
      <a href="#home" className="brand" onClick={event => navigate('home', event)} aria-label="DELTA — Home">
        <DeltaLogo night={night}/>
      </a>
      <nav id="delta-main-navigation" className={`nav-pill${isPublic && mobileMenuOpen ? ' nav-open' : ''}`} aria-label="Navigasi utama">
        <a className={!isLogin && view==='home' ? 'current' : ''} href="#home" onClick={event => navigate('home', event)} aria-current={!isLogin && view==='home'?'location':undefined}>Home</a>
        <a className={!isLogin && view==='dashboard' ? 'current' : ''} href="#dashboard" onClick={event => navigate('dashboard', event)} aria-current={!isLogin && view==='dashboard'?'location':undefined}>Dashboard</a>
      </nav>
      <div className="header-actions">
        <button className="theme-button" aria-label={night ? 'Aktifkan mode siang' : 'Aktifkan mode malam'} aria-pressed={night} title={night ? 'Aktifkan mode siang' : 'Aktifkan mode malam'} onClick={toggleTheme}><ThemeIcon night={night}/><span>{night ? 'Malam' : 'Siang'}</span></button>
        <button className={`login-button${isLogin ? ' login-current' : ''}`} aria-current={isLogin ? 'page' : undefined} onClick={() => navigate('login')}><span className="login-symbol" aria-hidden="true">⇥</span> Login</button>
        {isPublic && <button type="button" className="mobile-menu-button" ref={menuButtonRef}
          aria-label={mobileMenuOpen ? 'Tutup navigasi' : 'Buka navigasi'}
          aria-expanded={mobileMenuOpen} aria-controls="delta-main-navigation"
          onClick={() => setMobileMenuOpen(open => !open)}>
          <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
            {mobileMenuOpen ? <path d="m6 6 12 12M18 6 6 18"/> : <path d="M4 6h16M4 12h16M4 18h16"/>}
          </svg>
        </button>}
      </div>
    </header>

    {isLogin ? <LoginPage Scene={TrafficScene} runtime={runtime} playing={playing} night={night}
      onVisibility={setLoginVisible} onTogglePlay={togglePlay} onLogin={login} sessionMessage={sessionMessage} /> : <>
    <div className="composition" ref={heroRef}>
      <div className="scene-shell">
        {sceneStarted ? <Suspense fallback={<ScenePoster night={night} loading />}>
          <TrafficScene runtime={runtime} playing={playing && sceneVisible} night={sceneNight} onStatus={setSceneStatus} />
        </Suspense> : <ScenePoster night={night} />}
        <div className="scene-wash" />
      </div>
      <div className="hero-copy">
        <h1>Kepadatan diestimasi,<br className="desktop-break"/> <em>durasi hijau teralokasi.</em></h1>
        <p>Pantau hasil estimasi kepadatan kendaraan melalui CCTV serta alokasi durasi lampu hijau secara adaptif dalam satu dashboard terintegrasi.</p>
        <button className="primary-button" onClick={() => navigate('dashboard')}>Lihat Pantauan <Arrow /></button>
      </div>
      <div className="scene-footer">
        <button className="icon-button" aria-label={playing?'Jeda animasi':'Putar animasi'} title={playing?'Jeda animasi':'Putar animasi'} onClick={togglePlay} disabled={sceneStatus!=='ready'}>{playing ? 'Ⅱ' : '▶'}</button>
      </div>
    </div>
    <div id="dashboard" className="dashboard-section">
      <PublicDashboard enabled={view === 'dashboard'} />
    </div>
    </>}
  </main>;
}
export default App;
