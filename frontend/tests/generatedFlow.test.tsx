/**
 * -------------------------------------------------------
 * Unit tests for Explore mood generation and Library Generated tab
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Imports
import { jest, test, describe, beforeEach } from '@jest/globals';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom';
import { ExplorePage } from '../src/views/explorePage';
import { LibraryPage } from '../src/views/libraryPage';
import { usePlayerStore } from '../src/store/playerStore';
import * as api from '../src/api';
import type { Song } from '../src/types';

const mockGetToken = jest.fn<() => Promise<string | null>>();

jest.mock('@clerk/clerk-react', () => ({
  useAuth: () => ({ getToken: mockGetToken, isSignedIn: true }),
  SignedIn: ({ children }: { children: React.ReactNode }) => <>{children}</>,
  SignedOut: () => null,
}));

jest.mock('../src/api', () => ({
  generateSong: jest.fn(),
  getGeneratedFeed: jest.fn(),
  getPlaylistIndex: jest.fn(() => Promise.resolve([])),
  getTrendingItems: jest.fn(() => Promise.resolve([])),
  createPlaylist: jest.fn(),
  deletePlaylist: jest.fn(),
  getSong: jest.fn(),
  getPlaylist: jest.fn(),
}));

const mockedApi = api as jest.Mocked<typeof api>;

const SAMPLE_AI_SONG: Song = {
  song_id: 'ai-song-1',
  title: 'Rainy Midnight Coffee Shop',
  artist_ids: ['art-sniffle-ai'],
  artist_names: ['Sniffle AI'],
  ai_generated: true,
  meta: {
    duration: 45,
    release_date: '2026-12-15',
    explicit: false,
    album: 'Generated Sessions',
    genres: ['Lo-Fi'],
    description: 'Generated offline',
    cover_art: null,
    generated_for_user_id: 'user_1',
    generation_mood: 'rainy midnight coffee shop lo-fi',
  },
};

beforeEach(() => {
  jest.clearAllMocks();
  mockGetToken.mockResolvedValue('clerk-jwt-123');
  usePlayerStore.setState({
    libraryTab: 'playlists',
    activePage: { kind: 'view', view: 'explore' },
    currentTrack: null,
    queue: [],
  });
});

describe('ExplorePage — Made For You AI generator', () => {
  test('ignores blank or whitespace-only mood submissions', async () => {
    render(<ExplorePage />);
    const input = screen.getByPlaceholderText(/describe a mood/i);
    fireEvent.change(input, { target: { value: '   ' } });
    fireEvent.click(screen.getByRole('button', { name: /generate/i }));

    expect(mockedApi.generateSong).not.toHaveBeenCalled();
  });

  test('submits mood + selected duration and lets user jump to Library Generated tab', async () => {
    mockedApi.generateSong.mockResolvedValueOnce({
      job_id: 'job-99',
      status: 'pending',
      mood: 'rainy midnight coffee shop',
      duration_seconds: 45,
    });

    render(<ExplorePage />);
    const input = screen.getByPlaceholderText(/describe a mood/i);
    fireEvent.change(input, { target: { value: 'rainy midnight coffee shop' } });
    fireEvent.click(screen.getByRole('button', { name: '45s' }));
    fireEvent.click(screen.getByRole('button', { name: /generate/i }));

    await waitFor(() => {
      expect(mockedApi.generateSong).toHaveBeenCalledWith(
        { mood: 'rainy midnight coffee shop', duration_seconds: 45 },
        'clerk-jwt-123',
      );
    });

    expect(await screen.findByText(/queued/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /view in generated/i }));

    expect(usePlayerStore.getState().activePage).toEqual({ kind: 'view', view: 'library' });
    expect(usePlayerStore.getState().libraryTab).toBe('generated');
  });

  test('shows inline sign-in prompt when user is signed out', async () => {
    mockGetToken.mockResolvedValueOnce(null);
    render(<ExplorePage />);
    const input = screen.getByPlaceholderText(/describe a mood/i);
    fireEvent.change(input, { target: { value: 'warm vinyl chill' } });
    fireEvent.click(screen.getByRole('button', { name: /generate/i }));

    expect(await screen.findByText(/sign in/i)).toBeInTheDocument();
    expect(mockedApi.generateSong).not.toHaveBeenCalled();
  });
});

describe('LibraryPage — Generated tab', () => {
  test('renders active queue jobs, failed job reason, and completed AI tracks', async () => {
    usePlayerStore.setState({ activePage: { kind: 'view', view: 'library' }, libraryTab: 'generated' });
    mockedApi.getGeneratedFeed.mockResolvedValueOnce({
      jobs: [
        { job_id: 'j1', status: 'processing', mood: 'tokyo train lo-fi', duration_seconds: 45 },
        { job_id: 'j2', status: 'failed', mood: 'glitch storm', error: 'Worker out of VRAM' },
      ],
      songs: [SAMPLE_AI_SONG],
    });

    render(<LibraryPage />);

    expect(await screen.findByText('tokyo train lo-fi')).toBeInTheDocument();
    expect(screen.getByText('Generating')).toBeInTheDocument();
    expect(screen.getByText('glitch storm')).toBeInTheDocument();
    expect(screen.getByText(/Worker out of VRAM/i)).toBeInTheDocument();
    expect(screen.getByText('Rainy Midnight Coffee Shop')).toBeInTheDocument();
  });

  test('renders actionable empty state CTA that navigates to Explore', async () => {
    usePlayerStore.setState({ activePage: { kind: 'view', view: 'library' }, libraryTab: 'generated' });
    mockedApi.getGeneratedFeed.mockResolvedValueOnce({ jobs: [], songs: [] });

    render(<LibraryPage />);

    const cta = await screen.findByRole('button', { name: /generate a lo-fi track/i });
    fireEvent.click(cta);

    expect(usePlayerStore.getState().activePage).toEqual({ kind: 'view', view: 'explore' });
  });
});
