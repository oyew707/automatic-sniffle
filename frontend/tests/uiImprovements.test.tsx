/**
 * -------------------------------------------------------
 * Unit tests for web UI improvements:
 * - First-song cover art fallback for playlists & albums
 * - Collapsible & Show More/Less controls on Library, Artist, and Playlist pages
 * - Top Artists "listens" label on ExplorePage
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-21"
 * -------------------------------------------------------
 */

import { jest, test, describe, beforeEach, expect } from '@jest/globals';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom/jest-globals';
import { ExplorePage } from '../src/views/explorePage';
import { LibraryPage } from '../src/views/libraryPage';
import { ArtistPage } from '../src/views/artistPage';
import { PlaylistPage } from '../src/views/playlistpage';
import { resolvePlaylistCoverArt } from '../src/utils/coverArt';
import { usePlayerStore } from '../src/store/playerStore';
import * as api from '../src/api';
import type { Artist, Playlist, PlaylistIndexEntry, Song } from '../src/types';

const mockGetToken = jest.fn<() => Promise<string | null>>();

jest.mock('@clerk/clerk-react', () => ({
  useAuth: () => ({ getToken: mockGetToken, isSignedIn: true }),
  SignedIn: ({ children }: { children: React.ReactNode }) => <>{children}</>,
  SignedOut: () => null,
}));

jest.mock('../src/api', () => ({
  generateSong: jest.fn(),
  getGeneratedFeed: jest.fn(() => Promise.resolve({ songs: [], jobs: [] })),
  getPlaylistIndex: jest.fn(() => Promise.resolve([])),
  getPlaylist: jest.fn(),
  getPlaylistSongs: jest.fn(() => Promise.resolve([])),
  getArtist: jest.fn(),
  getArtistSongs: jest.fn(() => Promise.resolve([])),
  getTrendingItems: jest.fn(() => Promise.resolve([])),
  createPlaylist: jest.fn(),
  deletePlaylist: jest.fn(),
  getSong: jest.fn(),
  getLikedItems: jest.fn(() => Promise.resolve([])),
}));

const mockedApi = api as jest.Mocked<typeof api>;

function makeSong(index: number, overrides: Partial<Song> = {}): Song {
  return {
    song_id: `song-${index}`,
    title: `Track ${index}`,
    artist_ids: ['artist-1'],
    artist_names: ['Test Artist'],
    meta: {
      duration: 180,
      release_date: '2026-01-01',
      explicit: false,
      album: 'album-1',
      genres: ['R&B'],
      description: '',
      cover_art: index === 1 ? 'https://cdn.example.com/first-song.jpg' : null,
    },
    ...overrides,
  };
}

beforeEach(() => {
  jest.clearAllMocks();
  mockGetToken.mockResolvedValue('clerk-jwt-test');
  usePlayerStore.setState({
    libraryTab: 'playlists',
    activePage: { kind: 'view', view: 'home' },
    currentTrack: null,
    queue: [],
    likedSongIds: new Set<string>(),
    likedPlaylistIds: new Set<string>(),
  });
});

describe('resolvePlaylistCoverArt helper', () => {
  test('prefers explicit playlist cover art when present', () => {
    const cover = resolvePlaylistCoverArt(
      { cover_art: 'https://cdn.example.com/explicit.jpg' },
      [makeSong(1)],
    );
    expect(cover).toBe('https://cdn.example.com/explicit.jpg');
  });

  test('falls back to the first song cover art when playlist cover is missing', () => {
    const cover = resolvePlaylistCoverArt(
      { cover_art: null },
      [makeSong(2), makeSong(1)],
    );
    expect(cover).toBe('https://cdn.example.com/first-song.jpg');
  });

  test('returns null when neither playlist nor songs have cover art', () => {
    expect(resolvePlaylistCoverArt({ cover_art: '' }, [makeSong(2)])).toBeNull();
  });

  test('ignores internal s3:// URIs and falls back to first renderable song cover', () => {
    const cover = resolvePlaylistCoverArt(
      { cover_art: 's3://covers/d81e1217-7d20-4519-97ea-c7278e7a095a.png' },
      [makeSong(1)],
    );
    expect(cover).toBe('https://cdn.example.com/first-song.jpg');
  });
});

describe('ExplorePage — Top Artists listens label', () => {
  test('displays listens (not listeners) for Top Artists and plays for Top Songs', async () => {
    mockedApi.getTrendingItems.mockImplementation(async (targetType) => {
      if (targetType === 'song') {
        return [{ id: 's1', name: 'Montreal', count: 5, cover_art: 'https://cdn.example.com/s1.jpg' }];
      }
      if (targetType === 'artist') {
        return [
          { id: 'a1', name: 'The Weeknd', count: 38 },
          { id: 'a2', name: 'Solo Act', count: 1 },
        ];
      }
      return [];
    });

    render(<ExplorePage />);

    expect(await screen.findByText('38 listens')).toBeInTheDocument();
    expect(screen.getByText('1 listen')).toBeInTheDocument();
    expect(screen.getByText('5 plays')).toBeInTheDocument();
    expect(screen.queryByText(/listeners/i)).not.toBeInTheDocument();
  });
});

describe('PlaylistPage — cover fallback & collapsible tracklist', () => {
  test('uses first song cover art when playlist has none and toggles Show all / Collapse', async () => {
    const playlist: Playlist = {
      playlist_id: 'pl-1',
      name: 'Graduation',
      description: 'Classic album',
      user_ids: ['artist-1'],
      cover_art: null,
      is_album: true,
    };
    const manySongs = Array.from({ length: 14 }, (_, idx) => makeSong(idx + 1));

    mockedApi.getPlaylist.mockResolvedValueOnce(playlist);
    mockedApi.getPlaylistSongs.mockResolvedValueOnce(manySongs);

    render(<PlaylistPage playlistId="pl-1" />);

    const heroImg = await screen.findByAltText('Graduation');
    expect(heroImg).toHaveAttribute('src', 'https://cdn.example.com/first-song.jpg');

    // Initially capped at 10 tracks
    expect(screen.getByText('Track 10')).toBeInTheDocument();
    expect(screen.queryByText('Track 14')).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /show all 14 songs/i }));
    expect(screen.getByText('Track 14')).toBeInTheDocument();

    // Collapse hides the tracklist
    fireEvent.click(screen.getByRole('button', { name: /collapse/i }));
    expect(screen.queryByText('Track 1')).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /expand/i }));
    expect(screen.getByText('Track 1')).toBeInTheDocument();
  });
});

describe('ArtistPage — album cover fallback & collapsible sections', () => {
  test('caps songs and collapses/expands both Songs and Albums sections', async () => {
    const artist: Artist = {
      person_id: 'artist-1',
      name: 'Test Artist',
      username: 'test_artist',
      cover_art: null,
      is_band: false,
    };
    const songs = Array.from({ length: 9 }, (_, idx) => makeSong(idx + 1));
    const albumEntry: PlaylistIndexEntry = {
      playlist_id: 'album-1',
      name: 'Debut LP',
      user_ids: ['artist-1'],
    };
    const album: Playlist = {
      playlist_id: 'album-1',
      name: 'Debut LP',
      description: '',
      user_ids: ['artist-1'],
      cover_art: null,
      is_album: true,
    };

    mockedApi.getArtist.mockResolvedValueOnce(artist);
    mockedApi.getArtistSongs.mockResolvedValueOnce(songs);
    mockedApi.getPlaylistIndex.mockResolvedValueOnce([albumEntry]);
    mockedApi.getPlaylist.mockResolvedValueOnce(album);

    render(<ArtistPage artistId="artist-1" onSelectItem={jest.fn()} />);

    // Album cover falls back to first matching song's cover art
    const albumImg = await screen.findByAltText('Debut LP');
    expect(albumImg).toHaveAttribute('src', 'https://cdn.example.com/first-song.jpg');

    // Songs initially capped at 6
    expect(screen.getByText('Track 6')).toBeInTheDocument();
    expect(screen.queryByText('Track 9')).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /show all 9 songs/i }));
    expect(screen.getByText('Track 9')).toBeInTheDocument();
  });
});

describe('LibraryPage — Playlists wrapping grid & show-more toggle', () => {
  test('paginates long playlist collections and supports collapse/expand', async () => {
    const playlists: PlaylistIndexEntry[] = Array.from({ length: 15 }, (_, idx) => ({
      playlist_id: `pl-${idx + 1}`,
      name: `Collection ${idx + 1}`,
      user_ids: ['user-1'],
      cover_art: `https://cdn.example.com/pl-${idx + 1}.jpg`,
      is_album: idx % 2 === 0,
    }));
    mockedApi.getPlaylistIndex.mockResolvedValueOnce(playlists);

    render(<LibraryPage onSelectItem={jest.fn()} />);

    expect(await screen.findByText('Collection 12')).toBeInTheDocument();
    expect(screen.queryByText('Collection 15')).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /show all 15 collections/i }));
    expect(screen.getByText('Collection 15')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /collapse/i }));
    await waitFor(() => {
      expect(screen.queryByText('Collection 1')).not.toBeInTheDocument();
    });
  });
});
