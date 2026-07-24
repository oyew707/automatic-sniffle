/**
 * -------------------------------------------------------
 * Tests for Header component
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports 
import { jest, test, describe, beforeEach, expect } from '@jest/globals';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom/jest-globals';
import { Header } from '../src/components/header';
import { useTrieSearch } from '../src/hooks/trieSearch';
import { getSongIndex, getPlaylistIndex, getArtistIndex } from '../src/api';

// Mocks
jest.mock('../src/hooks/trieSearch', () => ({
  useTrieSearch: jest.fn(),
}));

jest.mock('../src/api', () => ({
  getSongIndex: jest.fn(),
  getPlaylistIndex: jest.fn(),
  getArtistIndex: jest.fn(),
}));

jest.mock('@clerk/clerk-react', () => ({
  useUser: jest.fn(() => ({ isSignedIn: false })),
  SignInButton: () => <button>Sign In</button>,
  UserButton: () => <button>User</button>,
}));

// Constants
const mockedUseTrieSearch = useTrieSearch as jest.Mock;
const mockedGetSongIndex = getSongIndex as jest.Mock;
const mockedGetPlaylistIndex = getPlaylistIndex as jest.Mock;
const mockedGetArtistIndex = getArtistIndex as jest.Mock;

const SONGS = [
  { song_id: '1', title: 'Bohemian Rhapsody', artist_ids: ['1'], artist_names: ['Queen'] },
  { song_id: '2', title: 'Stairway to Heaven', artist_ids: ['2'], artist_names: ['Led Zeppelin'] },
];

const PLAYLISTS = [
  { playlist_id: 'p1', name: 'Chill Vibes' },
];

const ARTISTS = [
  { person_id: 'a1', name: 'Queen' },
];

const NORMALIZED_SONGS = SONGS.map((s) => ({ id: s.song_id, name: s.title, type: 'songs', owners: s.artist_names }));
const NORMALIZED_PLAYLISTS = PLAYLISTS.map((p) => ({ id: p.playlist_id, name: p.name, type: 'playlists' }));
const NORMALIZED_ARTISTS = ARTISTS.map((a) => ({ id: a.person_id, name: a.name, type: 'artists' }));
const ALL_ITEMS = [...NORMALIZED_SONGS, ...NORMALIZED_PLAYLISTS, ...NORMALIZED_ARTISTS];

const defaultProps = {
  onMenuClick: jest.fn(),
  onSelectItem: jest.fn(),
};

function renderHeader(overrides = {}) {
  return {
    ...render(<Header {...defaultProps} {...overrides} />),
    onMenuClick: defaultProps.onMenuClick,
    onSelectItem: defaultProps.onSelectItem,
  };
}

function mockSuccessfulFetch() {
  jest.mocked(mockedGetSongIndex).mockImplementation(() => {
    return Promise.resolve(SONGS);
  });
  jest.mocked(mockedGetPlaylistIndex).mockImplementation(() => {
    return Promise.resolve(PLAYLISTS);
  });
  jest.mocked(mockedGetArtistIndex).mockImplementation(() => {
    return Promise.resolve(ARTISTS);
  });
}

describe('Header Component', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    mockedUseTrieSearch.mockReturnValue({
      query: '',
      setQuery: jest.fn(),
      results: [],
    });
    mockSuccessfulFetch();
  });

  // -------------------------------------------------------

  describe('static rendering', () => {
    test('renders the Sniffle logo text', () => {
      renderHeader();
      expect(screen.getByText('Sniffle')).toBeInTheDocument();
    });

    test('renders the logo image with correct alt text', () => {
      renderHeader();
      expect(screen.getByAltText('Sniffle Logo')).toBeInTheDocument();
    });

    test('renders the search input', () => {
      renderHeader();
      expect(
        screen.getByPlaceholderText('Search songs, artists, playlists…')
      ).toBeInTheDocument();
    });

    test('renders the Sign In button when user is not signed in', () => {
      renderHeader();
      expect(screen.getByText('Sign In')).toBeInTheDocument();
    });

    test('renders the hamburger menu button', () => {
      renderHeader();
      // lucide renders an svg; check via role or aria
      expect(screen.getByRole('button', { name: /Menu/ })).toBeInTheDocument();
    });
  });

  // -------------------------------------------------------

  describe('index fetching', () => {
    test('calls all three index fetchers exactly once on mount', async () => {
      renderHeader();
      await waitFor(() => {
        expect(mockedGetSongIndex).toHaveBeenCalledTimes(1);
        expect(mockedGetPlaylistIndex).toHaveBeenCalledTimes(1);
        expect(mockedGetArtistIndex).toHaveBeenCalledTimes(1);
      });
    });

    test('passes normalized items from all three indices to useTrieSearch', async () => {
      renderHeader();
      await waitFor(() => {
        expect(mockedUseTrieSearch).toHaveBeenLastCalledWith(ALL_ITEMS, 'name');
      });
    });

    test('passes the search field "name" to useTrieSearch', async () => {
      renderHeader();
      await waitFor(() => {
        const calls = mockedUseTrieSearch.mock.calls;
        const [, field] = calls[calls.length - 1];
        expect(field).toBe('name');
      });
    });

    test('logs an error and does not throw when a fetch fails', async () => {
      const consoleErrorSpy = jest
        .spyOn(console, 'error')
        .mockImplementation(() => {});
      (mockedGetSongIndex as jest.Mock).mockImplementation(() => {
        return Promise.reject(new Error('Network down'));
      });

      renderHeader();

      await waitFor(() => {
        expect(consoleErrorSpy).toHaveBeenCalledWith(
          'Failed to load search indices:',
          expect.any(Error)
        );
      });
      consoleErrorSpy.mockRestore();
    });

    test('does not update state after unmount when fetch resolves late', async () => {
      let resolveFetch!: (songs: typeof SONGS) => void;
      mockedGetSongIndex.mockReturnValue(
        new Promise<typeof SONGS>((resolve) => { resolveFetch = resolve; })
      );
      const consoleErrorSpy = jest
        .spyOn(console, 'error')
        .mockImplementation(() => {});

      const { unmount } = renderHeader();
      unmount();
      resolveFetch(SONGS);
      await Promise.resolve();
      await Promise.resolve();

      expect(consoleErrorSpy).not.toHaveBeenCalledWith(
        expect.stringContaining("Can't perform a React state update")
      );
      consoleErrorSpy.mockRestore();
    });
  });

  // -------------------------------------------------------

  describe('search input', () => {
    test('reflects the query value from the trie hook', () => {
      mockedUseTrieSearch.mockReturnValue({
        query: 'stair',
        setQuery: jest.fn(),
        results: [],
      });

      renderHeader();

      expect(screen.getByDisplayValue('stair')).toBeInTheDocument();
    });

    test('calls setQuery with the typed value when the user types', async () => {
      const setQuery = jest.fn();
      mockedUseTrieSearch.mockReturnValue({ query: '', setQuery, results: [] });
      const user = userEvent.setup();

      renderHeader();
      const input = screen.getByPlaceholderText('Search songs, artists, playlists…');
      await user.type(input, 'queen');

      expect(setQuery).toHaveBeenCalled();
      expect(setQuery).toHaveBeenLastCalledWith('n');
    });
  });

  // -------------------------------------------------------

  describe('search results dropdown', () => {
    test('does not show the dropdown when query is empty', () => {
      mockedUseTrieSearch.mockReturnValue({ query: '', setQuery: jest.fn(), results: NORMALIZED_SONGS });

      renderHeader();

      expect(screen.queryByRole('list')).not.toBeInTheDocument();
    });

    test('shows a loading indicator while indices are being fetched', () => {
      // Never resolves — keeps isLoading true
      mockedGetSongIndex.mockReturnValue(new Promise(() => {}));
      mockedUseTrieSearch.mockReturnValue({ query: 'q', setQuery: jest.fn(), results: [] });

      renderHeader();

      expect(screen.getByText('Loading...')).toBeInTheDocument();
    });

    test('shows results once data has loaded and query is non-empty', async () => {
      mockedUseTrieSearch.mockReturnValue({
        query: 'bohemian',
        setQuery: jest.fn(),
        results: [NORMALIZED_SONGS[0]],
      });

      renderHeader();

      await waitFor(() => {
        expect(screen.getByText('Bohemian Rhapsody')).toBeInTheDocument();
        expect(screen.getByText('songs')).toBeInTheDocument();
      });
    });

    test('renders one list item per result returned by the trie hook', async () => {
      mockedUseTrieSearch.mockReturnValue({
        query: 'a',
        setQuery: jest.fn(),
        results: ALL_ITEMS,
      });

      renderHeader();

      await waitFor(() => {
        expect(screen.getAllByRole('listitem')).toHaveLength(ALL_ITEMS.length);
      });
    });

    test('shows "No results found" when query is non-empty but results are empty', async () => {
      mockedUseTrieSearch.mockReturnValue({ query: 'zzz', setQuery: jest.fn(), results: [] });

      renderHeader();

      await waitFor(() => {
        expect(screen.getByText('No results found')).toBeInTheDocument();
      });
    });

    test('displays the item type badge alongside the item name', async () => {
      mockedUseTrieSearch.mockReturnValue({
        query: 'chill',
        setQuery: jest.fn(),
        results: [NORMALIZED_PLAYLISTS[0]],
      });

      renderHeader();

      await waitFor(() => {
        expect(screen.getByText('playlists')).toBeInTheDocument();
        expect(screen.getByText('Chill Vibes')).toBeInTheDocument();
      });
    });
  });

  // -------------------------------------------------------

  describe('selecting a result', () => {
    test('calls onSelectItem with the clicked item', async () => {
      const onSelectItem = jest.fn();
      const user = userEvent.setup();
      mockedUseTrieSearch.mockReturnValue({
        query: 'queen',
        setQuery: jest.fn(),
        results: [NORMALIZED_ARTISTS[0]],
      });

      renderHeader({ onSelectItem });
      const result = await screen.findByText('Queen');
      await user.click(result);

      expect(onSelectItem).toHaveBeenCalledTimes(1);
      expect(onSelectItem).toHaveBeenCalledWith(NORMALIZED_ARTISTS[0]);
    });

    test('clears the query after selecting an item', async () => {
      const setQuery = jest.fn();
      const user = userEvent.setup();
      mockedUseTrieSearch.mockReturnValue({
        query: 'queen',
        setQuery,
        results: [NORMALIZED_ARTISTS[0]],
      });

      renderHeader();
      const result = await screen.findByText('Queen');
      await user.click(result);

      expect(setQuery).toHaveBeenCalledWith('');
    });

    test('does not call onSelectItem before any result is clicked', async () => {
      const onSelectItem = jest.fn();
      mockedUseTrieSearch.mockReturnValue({
        query: 'stair',
        setQuery: jest.fn(),
        results: NORMALIZED_SONGS,
      });

      renderHeader({ onSelectItem });
      await screen.findAllByRole('listitem');

      expect(onSelectItem).not.toHaveBeenCalled();
    });
  });

  // -------------------------------------------------------

  describe('mobile search toggle', () => {
    test('renders the search trigger button when search is collapsed', () => {
      renderHeader();
      const triggers = screen.getAllByRole('button');
      expect(triggers.length).toBeGreaterThan(0); 
      expect(
        document.querySelector('.header--search-open')
      ).toBeNull();
    });

    test('calls onMenuClick when the hamburger button is clicked', async () => {
      const onMenuClick = jest.fn();
      const user = userEvent.setup();

      renderHeader({ onMenuClick });
      const menuBtn = screen.getByRole('button', { name: /Menu/ });
      await user.click(menuBtn);

      expect(onMenuClick).toHaveBeenCalledTimes(1);
    });

    test('hides the search trigger and clears query when the close button is clicked', async () => {
      const setQuery = jest.fn();
      const user = userEvent.setup();
      mockedUseTrieSearch.mockReturnValue({ query: 'q', setQuery, results: [] });

      renderHeader();
      const closeBtn = screen.getByText('✕');
      await user.click(closeBtn);

      expect(setQuery).toHaveBeenCalledWith('');
    });
  });
});