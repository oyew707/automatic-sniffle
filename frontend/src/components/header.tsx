/**
 * -------------------------------------------------------
 * Header Component for the Automatic Sniffle frontend application
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { useState, useEffect } from 'react';
import { Search, Menu } from 'lucide-react';
import { SignInButton, UserButton, useUser } from '@clerk/clerk-react';
import { useTrieSearch } from '../hooks/trieSearch';
import automatic_sniffle_logo from '../assets/automatic_sniffle.png';
import { getSongIndex, getPlaylistIndex, getArtistIndex } from '../api';
import type { SongIndexEntry, PlaylistIndexEntry, ArtistIndexEntry, HeaderItemType } from '../types';

// Constants
export interface HeaderItem {
  id: string;
  name: string;
  type: HeaderItemType;
  owners?: string[];
}

interface HeaderProps {
  onMenuClick: () => void;
  onSelectItem: (item: HeaderItem) => void;
}

/**
 * -------------------------------------------------------
 * The header component for the Automatic Sniffle frontend application
 * -------------------------------------------------------
 * @returns The rendered header component
 * -------------------------------------------------------
 */
export function Header({ onMenuClick, onSelectItem }: HeaderProps) {
  const [searchOpen, setSearchOpen] = useState(false);
  const { isSignedIn } = useUser();
  const [searchItems, setSearchItems] = useState<HeaderItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  const { query: trieQuery, setQuery: setTrieQuery, results } = useTrieSearch(searchItems, 'name');

  useEffect(() => {
    async function loadIndices() {
      try {
        const [songs, playlists, artists] = await Promise.all([
          getSongIndex(),
          getPlaylistIndex(),
          getArtistIndex(),
        ]);

        const normalizedSongs: HeaderItem[] = songs.map((s: SongIndexEntry) => ({
          id: s.song_id,
          name: s.title,
          type: 'songs',
          owners: s.artist_names || [],
        }));

        const normalizedPlaylists: HeaderItem[] = playlists.map((p: PlaylistIndexEntry) => ({
          id: p.playlist_id,
          name: p.name,
          type: 'playlists',
        }));

        const normalizedArtists: HeaderItem[] = artists.map((a: ArtistIndexEntry) => ({
          id: a.person_id,
          name: a.name,
          type: 'artists',
        }));

        setSearchItems([...normalizedSongs, ...normalizedPlaylists, ...normalizedArtists]);
      } catch (error) {
        console.error('Failed to load search indices:', error);
      } finally {
        setIsLoading(false);
      }
    }
    loadIndices();
  }, []);

  return (
    <header className={`app-header-glass ${searchOpen ? 'header--search-open' : ''}`}>
      {/* Hamburger — mobile only, lives here in the header */}
      <button type="button" className="header__menu-btn" aria-label="Menu" onClick={onMenuClick}>
        <Menu size={22} aria-hidden="true" />
      </button>

      <div className="header__brand">
        <div className="header__logo-badge">
          <img src={automatic_sniffle_logo} className="header__logo-img" alt="Sniffle Logo" />
        </div>
        <div className="header__logo">
          <span className="header__logo-text">Sniffle</span>
        </div>
      </div>

      <div className={`header__search ${searchOpen ? 'header__search--open' : ''}`}>
        <Search size={16} className="header__search-icon" />
        <input
          className="header__search-input"
          placeholder="Search songs, artists, playlists…"
          value={trieQuery}
          onChange={(e) => setTrieQuery(e.target.value)}
          autoFocus={searchOpen}
        />
        {/* Close button — only visible when expanded on mobile */}
        <button
          className="header__search-close"
          onClick={() => { setSearchOpen(false); setTrieQuery(''); }}
        >
          ✕
        </button>

        {/* Search Results Dropdown */}
        {trieQuery.length > 0 && (
          <div className="header__search-results">
            {isLoading ? (
              <div className="search-status">Loading...</div >
            ) : results.length > 0 ? (
              <ul >
                {results.map((item) => (
                  <li
                    key={item.id}
                    className="header__search-result-item"
                    onClick={() => {
                      onSelectItem(item);
                      setTrieQuery('');
                      setSearchOpen(false);
                    }}
                  >
                    <span className="result-type">{item.type}</span>
                    <span className="result-name">{item.name}</span>
                  </li>
                )
                )}
              </ul>
            ) : (
              <div className="search-status">No results found</div >
            )}
          </div>
        )}
      </div>

      {/* Search icon trigger — only visible on mobile when collapsed */}
      {!searchOpen && (
        <button
          type="button"
          className="header__search-trigger"
          aria-label="Open search"
          onClick={() => setSearchOpen(true)}
        >
          <Search size={20} aria-hidden="true" />
        </button>
      )}

      <div className="header__auth">
        {isSignedIn ? <UserButton /> : <SignInButton mode="modal" />}
      </div>
    </header>
  );
}