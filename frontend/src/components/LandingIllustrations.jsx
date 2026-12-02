// Ilustrasi datar untuk hero landing page. Urutan mengikuti alur kerja:
// registrasi, sampel berlabel, analisis video, hasil motilitas, persetujuan dokter.
// Warna diambil dari variabel CSS di .landing (landing.css): teal dan lime CASA-AI.

const INK = 'var(--ill-ink)';
const MID = 'var(--ill-mid)';
const SOFT = 'var(--ill-soft)';
const PAPER = 'var(--ill-paper)';
const OK = 'var(--ill-ok)';
const SUN = 'var(--ill-sun)';
const LIME = 'var(--ill-lime)';
const REC = 'var(--ill-rec)';

// Garis tanah ilustrasi.
function Ground({ x = 20, width = 200, y = 166 }) {
  return <rect x={x} y={y} width={width} height="4" rx="2" fill={SOFT} />;
}

// Hiasan kilau.
function Sparkle({ x, y, size = 5, color = MID }) {
  const s = size;
  return (
    <path
      d={`M${x} ${y - s} Q${x} ${y} ${x + s} ${y} Q${x} ${y} ${x} ${y + s} Q${x} ${y} ${x - s} ${y} Q${x} ${y} ${x} ${y - s} Z`}
      fill={color}
    />
  );
}

// Gambar sperma sederhana.
function Sperm({ x, y, angle = 0, scale = 1, color = INK }) {
  return (
    <g transform={`translate(${x} ${y}) rotate(${angle}) scale(${scale})`}>
      <ellipse cx="0" cy="0" rx="6" ry="4.2" fill={color} />
      <path d="M6 0 q5 -5 10 0 t10 0 t9 0" stroke={color} strokeWidth="2" strokeLinecap="round" fill="none" />
    </g>
  );
}

// Lingkaran tanda centang.
function Check({ cx, cy, r }) {
  const k = r / 16;
  return (
    <g>
      <circle cx={cx} cy={cy} r={r} fill={OK} />
      <path
        d={`M${cx - 7 * k} ${cy} l${5 * k} ${5 * k} l${9 * k} ${-10 * k}`}
        stroke="#FFFFFF"
        strokeWidth={3.5 * k}
        strokeLinecap="round"
        strokeLinejoin="round"
        fill="none"
      />
    </g>
  );
}

// Ilustrasi registrasi pasien.
function Registration() {
  return (
    <svg preserveAspectRatio="xMidYMax meet" viewBox="0 0 240 180" role="img" aria-label="Registrasi pasien">
      <Ground />
      <rect x="70" y="40" width="96" height="124" rx="10" fill={PAPER} stroke={INK} strokeWidth="4" />
      <rect x="96" y="30" width="44" height="18" rx="6" fill={INK} />
      <circle cx="96" cy="72" r="9" fill={INK} />
      <path d="M81 98 a15 13 0 0 1 30 0 z" fill={INK} />
      <rect x="118" y="66" width="34" height="5" rx="2.5" fill={INK} />
      <rect x="118" y="78" width="24" height="5" rx="2.5" fill={MID} />
      <rect x="84" y="116" width="68" height="6" rx="3" fill={SOFT} />
      <rect x="84" y="130" width="52" height="6" rx="3" fill={SOFT} />
      <rect x="84" y="144" width="60" height="6" rx="3" fill={SOFT} />
      <circle cx="184" cy="60" r="16" fill={PAPER} stroke={INK} strokeWidth="3" strokeDasharray="4 4" />
      <path d="M184 52 v16 M176 60 h16" stroke={INK} strokeWidth="3" strokeLinecap="round" />
      <circle cx="44" cy="66" r="7" fill={SUN} />
      <Sparkle x={210} y={118} color={LIME} />
      <Sparkle x={46} y={130} size={4} />
    </svg>
  );
}

// Ilustrasi sampel di bawah mikroskop.
function Sample() {
  const tubes = [
    { x: 78, fill: 46 },
    { x: 109, fill: 64 },
    { x: 140, fill: 30 },
  ];
  return (
    <svg preserveAspectRatio="xMidYMax meet" viewBox="0 0 240 180" role="img" aria-label="Sampel berlabel QR">
      <Ground />
      {tubes.map((tube) => (
        <g key={tube.x}>
          <rect x={tube.x} y="48" width="22" height="104" rx="11" fill={PAPER} stroke={INK} strokeWidth="3.5" />
          <rect x={tube.x + 4} y={148 - tube.fill} width="14" height={tube.fill} rx="7" fill={MID} />
          <rect x={tube.x - 2} y="40" width="26" height="10" rx="3" fill={INK} />
        </g>
      ))}
      <rect x="58" y="118" width="124" height="14" rx="4" fill={INK} />
      <rect x="66" y="132" width="8" height="32" rx="2" fill={INK} />
      <rect x="166" y="132" width="8" height="32" rx="2" fill={INK} />
      <g transform="rotate(8 196 74)">
        <rect x="178" y="56" width="36" height="36" rx="5" fill={PAPER} stroke={INK} strokeWidth="3" />
        <rect x="184" y="62" width="9" height="9" fill={INK} />
        <rect x="199" y="62" width="9" height="9" fill={INK} />
        <rect x="184" y="77" width="9" height="9" fill={INK} />
        <rect x="199" y="78" width="4" height="4" fill={INK} />
        <rect x="204" y="83" width="4" height="4" fill={INK} />
      </g>
      <path d="M178 64 L152 56" stroke={INK} strokeWidth="2" strokeDasharray="3 3" />
      <Check cx={58} cy={46} r={15} />
      <Sparkle x={34} y={98} size={4} />
      <Sparkle x={214} y={130} color={LIME} />
    </svg>
  );
}

// Diekspor juga untuk panel kanan halaman login
export function VideoAnalysis() {
  return (
    <svg preserveAspectRatio="xMidYMax meet" viewBox="0 0 320 180" role="img" aria-label="Analisis video mikroskop">
      <Ground x={20} width={280} />
      <polygon points="112,106 172,50 172,138" fill={SOFT} opacity="0.75" />
      {/* Mikroskop menghadap kanan: alas, lengan, meja preparat, tabung, okuler, objektif */}
      <rect x="34" y="150" width="88" height="14" rx="6" fill={INK} />
      <path d="M58 150 V 118 C 58 92, 70 76, 90 66" stroke={INK} strokeWidth="12" strokeLinecap="round" fill="none" />
      <rect x="54" y="118" width="74" height="8" rx="3" fill={INK} />
      <line x1="84" y1="36" x2="102" y2="92" stroke={INK} strokeWidth="16" strokeLinecap="round" />
      <line x1="78" y1="16" x2="82" y2="30" stroke={INK} strokeWidth="20" strokeLinecap="round" />
      <line x1="103" y1="96" x2="107" y2="106" stroke={MID} strokeWidth="9" strokeLinecap="round" />
      <circle cx="58" cy="134" r="6" fill={MID} />
      <rect x="170" y="38" width="126" height="108" rx="10" fill={PAPER} stroke={INK} strokeWidth="4" />
      <rect x="178" y="46" width="110" height="92" rx="6" fill="var(--ill-screen)" />
      <path d="M192 124 Q 208 104 226 94" stroke={MID} strokeWidth="2" strokeDasharray="2 4" strokeLinecap="round" fill="none" />
      <rect x="212" y="74" width="44" height="34" rx="4" fill="none" stroke={MID} strokeWidth="2.5" strokeDasharray="5 4" />
      <rect x="212" y="62" width="30" height="10" rx="3" fill={MID} />
      <text x="217" y="70" fontSize="7.5" fontWeight="700" fill={INK} fontFamily="Inter, sans-serif">ID 4</text>
      <Sperm x={228} y={91} angle={-18} />
      <Sperm x={194} y={66} angle={30} scale={0.75} color={MID} />
      <Sperm x={262} y={124} angle={160} scale={0.75} color={MID} />
      <circle cx="282" cy="54" r="4" fill={REC} />
      <Sparkle x={150} y={22} color={LIME} />
      <Sparkle x={306} y={96} size={4} />
    </svg>
  );
}

// Ilustrasi hasil motilitas.
function MotilityResult() {
  return (
    <svg preserveAspectRatio="xMidYMax meet" viewBox="0 0 240 180" role="img" aria-label="Hasil motilitas">
      <Ground />
      <rect x="44" y="36" width="148" height="102" rx="10" fill={PAPER} stroke={INK} strokeWidth="4" />
      <rect x="110" y="138" width="20" height="16" fill={INK} />
      <rect x="86" y="152" width="68" height="8" rx="4" fill={INK} />
      <rect x="58" y="50" width="40" height="6" rx="3" fill={INK} />
      <line x1="58" y1="120" x2="124" y2="120" stroke={SOFT} strokeWidth="3" strokeLinecap="round" />
      <rect x="62" y="90" width="14" height="30" rx="3" fill={MID} />
      <rect x="83" y="70" width="14" height="50" rx="3" fill={LIME} />
      <rect x="104" y="110" width="14" height="10" rx="3" fill={SOFT} />
      <text x="62" y="131" fontSize="7" fontWeight="700" fill={INK} fontFamily="Inter, sans-serif">PR</text>
      <text x="83" y="131" fontSize="7" fontWeight="700" fill={INK} fontFamily="Inter, sans-serif">NP</text>
      <text x="105" y="131" fontSize="7" fontWeight="700" fill={INK} fontFamily="Inter, sans-serif">IM</text>
      <path d="M140 116 C 148 88, 158 118, 166 90 S 182 76, 178 60" stroke={MID} strokeWidth="3" strokeLinecap="round" fill="none" />
      <circle cx="140" cy="116" r="4" fill={INK} />
      <circle cx="178" cy="60" r="4" fill={MID} />
      <rect x="168" y="18" width="56" height="32" rx="8" fill={PAPER} stroke={INK} strokeWidth="3" />
      <rect x="176" y="26" width="26" height="5" rx="2.5" fill={INK} />
      <rect x="176" y="36" width="38" height="5" rx="2.5" fill={SOFT} />
      <Sparkle x={30} y={92} color={LIME} />
      <Sparkle x={214} y={120} size={4} />
    </svg>
  );
}

// Ilustrasi persetujuan dokter dan rilis laporan.
function PhysicianApproval() {
  return (
    <svg preserveAspectRatio="xMidYMax meet" viewBox="0 0 240 180" role="img" aria-label="Persetujuan dokter dan rilis laporan">
      <Ground />
      <rect x="70" y="24" width="100" height="134" rx="10" fill={PAPER} stroke={INK} strokeWidth="4" />
      <rect x="84" y="40" width="50" height="7" rx="3.5" fill={INK} />
      <rect x="84" y="56" width="70" height="5" rx="2.5" fill={SOFT} />
      <rect x="84" y="68" width="62" height="5" rx="2.5" fill={SOFT} />
      <rect x="84" y="80" width="70" height="5" rx="2.5" fill={SOFT} />
      <rect x="84" y="92" width="44" height="5" rx="2.5" fill={SOFT} />
      <path d="M86 128 c 8 -14 14 6 20 -6 s 10 10 18 -2 s 8 4 14 0" stroke={INK} strokeWidth="2.5" strokeLinecap="round" fill="none" />
      <rect x="84" y="136" width="60" height="2.5" rx="1.25" fill={INK} />
      <Check cx={170} cy={128} r={19} />
      <g transform="rotate(32 194 58)">
        <rect x="188" y="22" width="12" height="62" rx="3" fill={LIME} />
        <path d="M188 84 L194 97 L200 84 Z" fill={INK} />
      </g>
      <rect x="34" y="96" width="24" height="20" rx="4" fill={INK} />
      <path d="M39 96 v-6 a7 7 0 0 1 14 0 v6" stroke={INK} strokeWidth="3" fill="none" />
      <circle cx="46" cy="106" r="2.5" fill={PAPER} />
      <Sparkle x={44} y={52} />
      <Sparkle x={214} y={150} size={4} />
    </svg>
  );
}

const ITEMS = [
  { key: 'registration', Art: Registration },
  { key: 'sample', Art: Sample },
  { key: 'video', Art: VideoAnalysis, wide: true },
  { key: 'result', Art: MotilityResult },
  { key: 'approval', Art: PhysicianApproval },
];

// Deretan ilustrasi alur kerja di landing page.
export default function LandingIllustrations() {
  return (
    <div className="lc-illustrations" aria-hidden="false">
      {ITEMS.map(({ key, Art, wide }) => (
        <div key={key} className={`lc-ill${wide ? ' lc-ill-wide' : ''}`}>
          <Art />
        </div>
      ))}
    </div>
  );
}
