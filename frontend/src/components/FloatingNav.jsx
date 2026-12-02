import { useEffect, useState } from 'react';
import BrandLogos from './BrandLogos';
import MobileNavMenu from './MobileNavMenu';
import { NAV_LINKS } from '../landingNav.js';

// Di atas batas ini navbar atas yang tampil; navbar melayang hanya muncul setelahnya
const SHOW_AFTER = 80;
const MIN_DELTA = 6;

// Isi navbar: logo, tautan bagian, dan tombol Masuk. Dipakai navbar atas dan navbar melayang.
export function LandingNavBar({ loggedIn, onLogin, logoSize = 30 }) {
  return (
    <div className="lc-nav-inner">
      <button type="button" className="lc-brand" onClick={() => window.scrollTo({ top: 0, behavior: 'smooth' })} aria-label="Kembali ke atas">
        <BrandLogos size={logoSize} />
        <span className="lc-brand-name">CASA<span>·</span>AI</span>
      </button>

      <nav className="lc-nav-links" aria-label="Navigasi halaman">
        {NAV_LINKS.map((link) => <a key={link.href} href={link.href}>{link.label}</a>)}
      </nav>

      <div className="lc-nav-action">
        <button
          type="button"
          onClick={onLogin}
          className="lc-btn lc-btn-dark lc-btn-sm"
          title={loggedIn ? 'Buka Dashboard' : 'Masuk untuk staf laboratorium dan pasien'}
        >
          {loggedIn ? 'Dashboard' : 'Masuk'}
        </button>
        <MobileNavMenu links={NAV_LINKS} />
      </div>
    </div>
  );
}

// Navbar melayang: muncul saat gulir ke atas, hilang saat gulir ke bawah
export default function FloatingNav({ loggedIn, onLogin }) {
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    let lastY = window.scrollY;
    let ticking = false;

    // Tampilkan/sembunyikan navbar sesuai arah gulir.
    const update = () => {
      ticking = false;
      const y = window.scrollY;
      const delta = y - lastY;
      if (Math.abs(delta) < MIN_DELTA) return;
      lastY = y;
      if (y < SHOW_AFTER || delta > 0) {
        setVisible(false);
        return;
      }
      // Saat panggung 3D menempel di layar, navbar tidak boleh menutupi model
      const stage = document.querySelector('.c3d-scroller');
      if (stage) {
        const rect = stage.getBoundingClientRect();
        if (rect.top <= 0 && rect.bottom >= window.innerHeight) {
          setVisible(false);
          return;
        }
      }
      setVisible(true);
    };

    // Batasi pembaruan navbar ke satu kali per frame animasi.
    const onScroll = () => {
      if (ticking) return;
      ticking = true;
      window.requestAnimationFrame(update);
    };

    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  return (
    <header className={`lc-float-nav${visible ? ' visible' : ''}`} aria-hidden={!visible} inert={!visible}>
      <LandingNavBar loggedIn={loggedIn} onLogin={onLogin} logoSize={26} />
    </header>
  );
}
