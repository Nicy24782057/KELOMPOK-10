const icons = {
  back: <><path d="M20 12H4m6-6-6 6 6 6"/></>,
  box: <><rect x="4" y="4" width="16" height="16" rx="2" strokeDasharray="3 3"/><path d="M9 12h6m-3-3v6"/></>,
  motor: <><circle cx="5" cy="17" r="3.5"/><circle cx="19" cy="17" r="3.5"/><path d="M5 17l5-8h4l5 8M10 9h4l3-5h3M8 9H4"/></>,
  truck: <><rect x="2" y="5" width="12" height="13" rx="1.5"/><path d="M14 9h4l4 4v5h-8"/><circle cx="6" cy="19" r="2"/><circle cx="18" cy="19" r="2"/></>,
  bus: <><rect x="4" y="3" width="16" height="17" rx="4"/><path d="M4 11h16M8 6h8M8 16h.1M16 16h.1M8 20v2m8-2v2"/></>,
  download: <><path d="M12 3v12m-5-5 5 5 5-5M4 17v4h16v-4"/></>,

  overview: <><rect x="3" y="3" width="7" height="7" rx="1.2"/><rect x="14" y="3" width="7" height="7" rx="1.2"/><rect x="3" y="14" width="7" height="7" rx="1.2"/><rect x="14" y="14" width="7" height="7" rx="1.2"/></>,
  camera: <><rect x="3" y="6" width="13" height="12" rx="2"/><path d="m16 10 5-3v10l-5-3z"/></>,
  signal: <><rect x="7" y="2" width="10" height="20" rx="3"/><circle cx="12" cy="6" r="1.5"/><circle cx="12" cy="12" r="1.5"/><circle cx="12" cy="18" r="1.5"/></>,
  chart: <><path d="M3 3v18h18M7 14l4-4 4 3 6-7"/></>,
  history: <><path d="M3 12a9 9 0 1 0 3-6.7L3 8m0-5v5h5m4-1v5l3 2"/></>,
  cpu: <><rect x="5" y="5" width="14" height="14" rx="2"/><rect x="9" y="9" width="6" height="6" rx="1"/><path d="M9 2v3m6-3v3m-6 14v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3"/></>,
  gear: <><circle cx="12" cy="12" r="3"/><path d="m10 3-1 3-3 1-3-1-1 4 2 2-2 2 1 4 3-1 3 1 1 3h4l1-3 3-1 3 1 1-4-2-2 2-2-1-4-3 1-3-1-1-3z"/></>,
  logout: <><path d="M10 17l5-5-5-5m5 5H3m10-9h7v18h-7"/></>,
  public: <><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c-5 5-5 13 0 18m0-18c5 5 5 13 0 18"/></>,
  sun: <><circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l2 2m10 10 2 2M5 19l2-2M17 7l2-2"/></>,
  moon: <><path d="M20.5 14a8.5 8.5 0 0 1-10.5-10.5A9 9 0 1 0 20.5 14Z"/></>,
  car: <><path d="m5 9 2-5h10l2 5M5 9h14l2 3v6H3v-6l2-3Zm0 9v2m14-2v2M7 13h1m8 0h1"/></>,
  warning: <><path d="M12 3 2 20h20L12 3Zm0 6v4m0 3v.5"/></>,
  expand: <><path d="M8 3H3v5m13-5h5v5m0 8v5h-5m-8 0H3v-5"/></>,
  chevron: <><path d="m9 18 6-6-6-6"/></>,
  chevdown: <><path d="m6 9 6 6 6-6"/></>,
  arrow: <><path d="M4 12h15m-6-6 6 6-6 6"/></>,
  check: <><path d="m5 12 4 4L19 6"/></>,
  clock: <><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></>,
  wifi: <><path d="M3 8a15 15 0 0 1 18 0M6 12a10 10 0 0 1 12 0m-9 3a5 5 0 0 1 6 0m-3 4h.01"/></>,
  info: <><circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-8h.01"/></>,
  close: <><path d="m6 6 12 12M18 6 6 18"/></>,
};
export default function AdminIcon({ name, size = 20 }) {
  return <svg aria-hidden="true" width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.65" strokeLinecap="round" strokeLinejoin="round">{icons[name]}</svg>;
}
