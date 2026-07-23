/**
 * -------------------------------------------------------
 * Header Component for the Automatic Sniffle frontend application
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { useState } from 'react';
import { Search, Menu } from 'lucide-react';
import { SignInButton, UserButton, useUser } from '@clerk/clerk-react';
import automatic_sniffle_logo from '../assets/automatic_sniffle.png';

// Constants
interface HeaderProps {
  onMenuClick: () => void;
}

/**
 * -------------------------------------------------------
 * The header component for the Automatic Sniffle frontend application
 * -------------------------------------------------------
 * @returns The rendered header component
 * -------------------------------------------------------
 */
export function Header({ onMenuClick }: HeaderProps) {
  const [query, setQuery] = useState('');
  const [searchOpen, setSearchOpen] = useState(false);
  const { isSignedIn } = useUser();

  return (
    <header className={`app-header-glass ${searchOpen ? 'header--search-open' : ''}`}>
      {/* Hamburger — mobile only, lives here in the header */}
      <button className="header__menu-btn" onClick={onMenuClick}>
        <Menu size={24} />
      </button>

      <img src={automatic_sniffle_logo} className="header__logo-img" alt="Sniffle Logo" />
      <div className="header__logo">
        <span className="header__logo-text">Sniffle</span>
      </div>

      <div className={`header__search ${searchOpen ? 'header__search--open' : ''}`}>
        <Search size={16} className="header__search-icon" />
        <input
          className="header__search-input"
          placeholder="Search songs, artists, playlists…"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          autoFocus={searchOpen}
        />
        {/* Close button — only visible when expanded on mobile */}
        <button
          className="header__search-close"
          onClick={() => { setSearchOpen(false); setQuery(''); }}
        >
          ✕
        </button>
      </div>

      {/* Search icon trigger — only visible on mobile when collapsed */}
      {!searchOpen && (
        <button className="header__search-trigger" onClick={() => setSearchOpen(true)}>
          <Search size={20} />
        </button>
      )}

      <div className="header__auth">
        {isSignedIn ? <UserButton afterSignOutUrl="/" /> : <SignInButton mode="modal" />}
      </div>
    </header>
  );
}