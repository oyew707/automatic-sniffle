/**
 * -------------------------------------------------------
 * Songs Tab Component Tests
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = \"2026-12-15\"
 * -------------------------------------------------------
 */

// Imports
import { describe, expect, jest, test, beforeEach } from '@jest/globals';
import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import '@testing-library/jest-dom/jest-globals';
import App from '../src/App';


declare module '@jest/expect' {
  interface Matchers<R> {
    toBeInTheDocument(): R;
    toHaveAttribute(attr: string, value?: string): R;
  }
}

jest.mock('@clerk/clerk-react', () => ({
  ClerkProvider: ({ children }: { children: React.ReactNode }) => <>{children}</>,
}));

jest.mock('../src/env', () => ({
  CLERK_PUBLISHABLE_KEY: 'test-key',
}));

jest.mock('framer-motion', () => ({
  AnimatePresence: ({ children }: { children: React.ReactNode }) => <>{children}</>,
  motion: {
    div: ({ children }: { children: React.ReactNode }) => <div>{children}</div>,
  },
}));

jest.mock('../src/components/sidebar', () => ({
  Sidebar: ({ isMobileOpen, onClose }: { isMobileOpen: boolean; onClose: () => void }) => (
    <div data-testid="sidebar" data-mobile-open={String(isMobileOpen)}>
      <button onClick={onClose}>Close Sidebar</button>
    </div>
  ),
}));

jest.mock('../src/components/header', () => ({
  Header: ({ onMenuClick }: { onMenuClick: () => void }) => (
    <div data-testid="header">
      <button onClick={onMenuClick}>Toggle Menu</button>
    </div>
  ),
}));

jest.mock('../src/components/fullscreenPlayer', () => ({
  FullscreenPlayer: () => <div data-testid="fullscreen-player" />,
}));

jest.mock('../src/components/miniPlayer', () => ({
  MiniPlayer: () => <div data-testid="mini-player" />,
}));

jest.mock('../src/components/queuePanel', () => ({
  QueuePanel: () => <div data-testid="queue-panel" />,
}));

jest.mock('../src/views/homePage',    () => ({ HomePage:    () => <div data-testid="home-page" />     }));
jest.mock('../src/views/explorePage', () => ({ ExplorePage: () => <div data-testid="explore-page" />  }));
jest.mock('../src/views/libraryPage', () => ({ LibraryPage: () => <div data-testid="library-page" />  }));
jest.mock('../src/views/adminPage',   () => ({ AdminPage:   () => <div data-testid="admin-page" />    }));
jest.mock('../src/views/artistPage',  () => ({ ArtistPage:  () => <div data-testid="artist-page" />   }));
jest.mock('../src/views/playlistpage',() => ({ PlaylistPage: () => <div data-testid="playlist-page" />}));

jest.mock('../src/api', () => ({
  getSongMetadata: jest.fn(),
}));

const mockStore = {
  activeView: 'home' as 'home' | 'explore' | 'library' | 'admin',
  activePage: { kind: 'none' } as { kind: string; id?: string },
  playSong: jest.fn(),
  setPlayerOpen: jest.fn(),
  setActivePage: jest.fn(),
  recentlyPlayed: [],
};

jest.mock('../src/store/playerStore', () => ({
  usePlayerStore: () => mockStore,
}));

describe('App', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    mockStore.activeView = 'home';
    mockStore.activePage = { kind: 'none' };
  });

  // --- Smoke test ---

  test('renders without crashing', () => {
    render(<App />);
    expect(screen.getByTestId('sidebar')).toBeInTheDocument();
    expect(screen.getByTestId('header')).toBeInTheDocument();
    expect(screen.getByTestId('mini-player')).toBeInTheDocument();
    expect(screen.getByTestId('fullscreen-player')).toBeInTheDocument();
    expect(screen.getByTestId('queue-panel')).toBeInTheDocument();
  });

  // --- ActiveView ---

  describe('ActiveView', () => {
    test('renders HomePage when activeView is "home"', () => {
      mockStore.activeView = 'home';
      render(<App />);
      expect(screen.getByTestId('home-page')).toBeInTheDocument();
    });

    test('renders ExplorePage when activeView is "explore"', () => {
      mockStore.activeView = 'explore';
      render(<App />);
      expect(screen.getByTestId('explore-page')).toBeInTheDocument();
    });

    test('renders LibraryPage when activeView is "library"', () => {
      mockStore.activeView = 'library';
      render(<App />);
      expect(screen.getByTestId('library-page')).toBeInTheDocument();
    });

    test('renders AdminPage when activeView is "admin"', () => {
      mockStore.activeView = 'admin';
      render(<App />);
      expect(screen.getByTestId('admin-page')).toBeInTheDocument();
    });

    test('renders ArtistPage when activePage is an artist', () => {
      mockStore.activePage = { kind: 'artist', id: 'artist-1' };
      render(<App />);
      expect(screen.getByTestId('artist-page')).toBeInTheDocument();
    });

    test('renders PlaylistPage when activePage is a playlist', () => {
      mockStore.activePage = { kind: 'playlist', id: 'playlist-1' };
      render(<App />);
      expect(screen.getByTestId('playlist-page')).toBeInTheDocument();
    });
  });

  // --- Mobile sidebar toggle ---

  describe('Layout — mobile sidebar toggle', () => {
    test('sidebar starts with isMobileOpen false', () => {
      render(<App />);
      expect(screen.getByTestId('sidebar')).toHaveAttribute('data-mobile-open', 'false');
    });

    test('opens the sidebar when the header menu button is clicked', () => {
      render(<App />);
      fireEvent.click(screen.getByText('Toggle Menu'));
      expect(screen.getByTestId('sidebar')).toHaveAttribute('data-mobile-open', 'true');
    });

    test('closes the sidebar when onClose is called', () => {
      render(<App />);
      fireEvent.click(screen.getByText('Toggle Menu'));   // open
      fireEvent.click(screen.getByText('Close Sidebar')); // close
      expect(screen.getByTestId('sidebar')).toHaveAttribute('data-mobile-open', 'false');
    });

    test('toggles the sidebar off again if clicked twice', () => {
      render(<App />);
      fireEvent.click(screen.getByText('Toggle Menu'));
      fireEvent.click(screen.getByText('Toggle Menu'));
      expect(screen.getByTestId('sidebar')).toHaveAttribute('data-mobile-open', 'false');
    });
  });
});