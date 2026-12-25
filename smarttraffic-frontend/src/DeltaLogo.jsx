// Actual supplied DELTA wordmark, including its tagline. Use transparent
// light/dark variants rather than recoloring the red, yellow and green dots.
const asset = name => import.meta.env.BASE_URL + 'images/' + name;

export default function DeltaLogo({ night, compactOnSidebar = false }) {
  const mode = night ? 'night' : 'day';
  return <picture className="delta-logo" aria-hidden="true">
    {compactOnSidebar && <source
      media="(min-width: 641px) and (max-width: 1120px)"
      srcSet={asset('delta-symbol-' + mode + '.svg')}
    />}
    <img src={asset('delta-brand-' + mode + '.svg')} width="766" height="286" alt="" decoding="async" />
  </picture>;
}
