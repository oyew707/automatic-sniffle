/**
 * -------------------------------------------------------
 * Unit tests for player AI badges, auth streaming, and next-track preloading
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Imports
import { jest, test, describe, beforeEach } from '@jest/globals';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import '@testing-library/jest-dom';
import { GlobalAudioPlayer } from '../src/components/GlobalAudioPlayer';
import { SongRow } from '../src/components/songRow';
import { useTrackPreload } from '../src/hooks/useTrackPreload';
import { usePlayerStore } from '../src/store/playerStore';
import type { Song } from '../src/types';

const mockGetToken = jest.fn<() => Promise<string | null>>();

jest.mock('@clerk/clerk-react', () => ({
  useAuth: () => ({ getToken: mockGetToken }),
}));

jest.mock('music-metadata', () => ({
  parseBlob: jest.fn(),
}), { virtual: true });

jest.mock('react-h5-audio-player', () => ({
  __esModule: true,
  default: ({ src }: { src?: string }) => <div data-testid="audio-player" data-src={src ?? ''} />,
}));

jest.mock('../src/api', () => {
  const actual = jest.requireActual<typeof import('../src/api')>('../src/api');
  return {
    ...actual,
    getSongMetadata: jest.fn(() => Promise.resolve({
      duration: 45,
      release_date: '2026-12-15',
      explicit: false,
      album: 'Generated Sessions',
      genres: ['Lo-Fi'],
      description: 'Offline render',
      cover_art: null,
      generated_for_user_id: 'u1',
      generation_mood: 'rainy midnight coffee shop lo-fi',
    })),
    getLyrics: jest.fn(() => Promise.resolve([])),
  };
});

const AI_SONG: Song = {
  song_id: 'ai-1',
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
    description: 'Offline render',
    cover_art: null,
    generated_for_user_id: 'u1',
    generation_mood: 'rainy midnight coffee shop lo-fi',
  },
};

const REGULAR_SONG: Song = {
  song_id: 'reg-1',
  title: 'Feather',
  artist_ids: ['art-nujabes'],
  artist_names: ['Nujabes'],
  ai_generated: false,
  meta: {
    duration: 175,
    release_date: '2005-11-11',
    explicit: false,
    album: 'Modal Soul',
    genres: ['Jazz Hop'],
    description: 'Modal Soul track',
    cover_art: null,
  },
};

/**
 * -------------------------------------------------------
 * Test harness component mounting useTrackPreload with controlled props.
 * -------------------------------------------------------
 * @param props - next track, auth token, and preload toggle
 * @returns null
 * -------------------------------------------------------
 */
function PreloadHarness({
  nextTrack,
  authToken,
  shouldPreload,
}: {
  nextTrack?: Song;
  authToken: string | null;
  shouldPreload: boolean;
}) {
  useTrackPreload(nextTrack, authToken, shouldPreload);
  return null;
}

beforeEach(() => {
  jest.clearAllMocks();
  mockGetToken.mockResolvedValue('jwt-abc');
  global.fetch = jest.fn(() =>
    Promise.resolve({ ok: true, blob: () => Promise.resolve(new Blob()) } as Response),
  ) as unknown as typeof fetch;
  usePlayerStore.setState({
    currentTrack: null,
    queue: [],
    playerOpen: false,
    isPlaying: false,
    lyricsVisible: false,
    activePage: { kind: 'view', view: 'home' },
  });
});

describe('AI Generated badges & authenticated streaming', () => {
  test('GlobalAudioPlayer (fullscreen) shows AI Generated badge, mood prompt, clickable artist, and token stream URL', async () => {
    usePlayerStore.setState({ currentTrack: AI_SONG, playerOpen: true, isPlaying: true });
    render(<GlobalAudioPlayer />);

    expect(screen.getByText('AI Generated')).toBeInTheDocument();
    expect(screen.getByText(/Prompt: rainy midnight coffee shop lo-fi/i)).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByTestId('audio-player')).toHaveAttribute(
        'data-src',
        '/api/stream/ai-1?token=jwt-abc',
      );
    });

    fireEvent.click(screen.getByRole('button', { name: 'Sniffle AI' }));
    expect(usePlayerStore.getState().activePage).toEqual({ kind: 'artist', id: 'art-sniffle-ai' });
    expect(usePlayerStore.getState().playerOpen).toBe(false);
  });

  test('GlobalAudioPlayer (fullscreen) hides AI Generated badge for regular tracks', async () => {
    usePlayerStore.setState({ currentTrack: REGULAR_SONG, playerOpen: true });
    render(<GlobalAudioPlayer />);

    expect(screen.queryByText('AI Generated')).not.toBeInTheDocument();
  });

  test('GlobalAudioPlayer (mini) shows AI badge for AI tracks and passes token to streamUrl', async () => {
    usePlayerStore.setState({ currentTrack: AI_SONG, playerOpen: false });
    render(<GlobalAudioPlayer />);

    expect(screen.getByText('AI')).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByTestId('audio-player')).toHaveAttribute(
        'data-src',
        '/api/stream/ai-1?token=jwt-abc',
      );
    });
  });

  test('GlobalAudioPlayer (mini) hides AI badge for regular tracks', () => {
    usePlayerStore.setState({ currentTrack: REGULAR_SONG, playerOpen: false });
    render(<GlobalAudioPlayer />);
    expect(screen.queryByText('AI')).not.toBeInTheDocument();
  });

  test('SongRow shows AI badge only for AI tracks', () => {
    const { rerender } = render(
      <ul>
        <SongRow song={AI_SONG} index={0} source={{ kind: 'catalog' }} allSongs={[AI_SONG]} />
      </ul>,
    );
    expect(screen.getByText('AI')).toBeInTheDocument();

    rerender(
      <ul>
        <SongRow song={REGULAR_SONG} index={0} source={{ kind: 'catalog' }} allSongs={[REGULAR_SONG]} />
      </ul>,
    );
    expect(screen.queryByText('AI')).not.toBeInTheDocument();
  });
});

describe('useTrackPreload', () => {
  test('prefetches initial byte range once when shouldPreload turns true and aborts on unmount', async () => {
    const fetchSpy = jest.fn(() => Promise.resolve({ ok: true } as Response));
    global.fetch = fetchSpy as unknown as typeof fetch;

    const { rerender, unmount } = render(
      <PreloadHarness nextTrack={REGULAR_SONG} authToken="jwt-abc" shouldPreload={false} />,
    );
    expect(fetchSpy).not.toHaveBeenCalled();

    rerender(<PreloadHarness nextTrack={REGULAR_SONG} authToken="jwt-abc" shouldPreload={true} />);

    await waitFor(() => {
      expect(fetchSpy).toHaveBeenCalledTimes(1);
    });

    const [calledUrl, calledInit] = fetchSpy.mock.calls[0] as unknown as [string, RequestInit];
    expect(calledUrl).toBe('/api/stream/reg-1');
    expect(calledInit.headers).toEqual({
      Range: 'bytes=0-262143',
      Authorization: 'Bearer jwt-abc',
    });
    const signal = calledInit.signal as AbortSignal;
    expect(signal.aborted).toBe(false);

    // Re-rendering with same track does not re-fetch
    rerender(<PreloadHarness nextTrack={REGULAR_SONG} authToken="jwt-abc" shouldPreload={true} />);
    expect(fetchSpy).toHaveBeenCalledTimes(1);

    unmount();
    expect(signal.aborted).toBe(true);
  });
});
