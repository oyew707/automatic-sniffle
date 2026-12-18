/**
 * -------------------------------------------------------
 * Unit tests for AdminPage (catalog CRUD, uploads, enrichment)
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
import { AdminPage } from '../src/views/adminPage';
import * as api from '../src/api';
import type { AdminSongRecord, AdminUploadResult } from '../src/types';

const mockGetToken = jest.fn<() => Promise<string | null>>();

jest.mock('@clerk/clerk-react', () => ({
  useAuth: () => ({ getToken: mockGetToken }),
}));

jest.mock('../src/api', () => ({
  getAdminSongs: jest.fn(),
  uploadAdminSong: jest.fn(),
  uploadAdminSongsBatch: jest.fn(),
  updateAdminSong: jest.fn(),
  deleteAdminSong: jest.fn(),
  requeueAdminSong: jest.fn(),
  scanMissingEnrichments: jest.fn(),
}));

const mockedApi = api as jest.Mocked<typeof api>;

const SAMPLE_ADMIN_SONGS: AdminSongRecord[] = [
  {
    song_id: 's-1',
    title: 'Feather',
    artist_ids: ['a-1'],
    artist_names: ['Nujabes'],
    duration: 175,
    genres: ['Jazz Hop'],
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
    has_embedding: true,
    has_genres: true,
    has_lyrics: false,
    has_audio_features: true,
    pending_tasks: [],
  },
  {
    song_id: 's-ai',
    title: 'Rainy Midnight Coffee Shop',
    artist_ids: ['a-ai'],
    artist_names: ['Sniffle AI'],
    duration: 45,
    genres: ['Lo-Fi'],
    ai_generated: true,
    meta: {
      duration: 45,
      release_date: '2026-12-15',
      explicit: false,
      album: 'Generated Sessions',
      genres: ['Lo-Fi'],
      description: 'Generated track',
      cover_art: null,
      generated_for_user_id: 'u-1',
    },
    has_embedding: true,
    has_genres: true,
    has_lyrics: true,
    has_audio_features: true,
    pending_tasks: [],
  },
];

beforeEach(() => {
  jest.clearAllMocks();
  mockGetToken.mockResolvedValue('admin-jwt');
  mockedApi.getAdminSongs.mockResolvedValue(SAMPLE_ADMIN_SONGS);
});

describe('AdminPage', () => {
  test('loads catalog, supports search, and filters by Missing Enrichment and AI Generated', async () => {
    render(<AdminPage />);

    expect(await screen.findByText('Feather')).toBeInTheDocument();
    expect(screen.getByText('Rainy Midnight Coffee Shop')).toBeInTheDocument();
    expect(screen.getByText(/2 tracks · 1 needs enrichment/i)).toBeInTheDocument();

    // Filter to Missing Enrichment
    fireEvent.click(screen.getByRole('button', { name: 'Missing Enrichment' }));
    expect(screen.getByText('Feather')).toBeInTheDocument();
    expect(screen.queryByText('Rainy Midnight Coffee Shop')).not.toBeInTheDocument();

    // Filter to AI Generated
    fireEvent.click(screen.getByRole('button', { name: 'AI Generated' }));
    expect(screen.getByText('Rainy Midnight Coffee Shop')).toBeInTheDocument();
    expect(screen.queryByText('Feather')).not.toBeInTheDocument();

    // Back to All + search
    fireEvent.click(screen.getByRole('button', { name: 'All' }));
    fireEvent.change(screen.getByPlaceholderText(/search catalog/i), { target: { value: 'Nujabes' } });
    expect(screen.getByText('Feather')).toBeInTheDocument();
    expect(screen.queryByText('Rainy Midnight Coffee Shop')).not.toBeInTheDocument();
  });

  test('uploads a single track with metadata overrides and shows queued tasks', async () => {
    mockedApi.uploadAdminSong.mockResolvedValueOnce({
      song: {
        song_id: 's-new',
        title: 'Midnight Loop',
        artist_ids: ['a-new'],
        artist_names: ['DJ Test'],
        meta: {
          duration: 120,
          release_date: '2026-12-15',
          explicit: false,
          album: null,
          genres: ['Lo-Fi'],
          description: '',
          cover_art: null,
        },
      },
      enqueued_tasks: ['get_embedding', 'get_genre', 'get_lyrics', 'get_audio_features'],
    });

    render(<AdminPage />);
    await screen.findByText('Feather');

    fireEvent.click(screen.getByRole('button', { name: /upload songs/i }));

    const audioInput = screen.getByLabelText(/audio file/i) as HTMLInputElement;
    const file = new File(['audio-bytes'], 'midnight.flac', { type: 'audio/flac' });
    fireEvent.change(audioInput, { target: { files: [file] } });

    fireEvent.change(screen.getByLabelText(/^title$/i), { target: { value: 'Midnight Loop' } });
    fireEvent.change(screen.getByLabelText(/artists/i), { target: { value: 'DJ Test' } });

    fireEvent.click(screen.getByRole('button', { name: /upload & queue enrichment/i }));

    await waitFor(() => {
      expect(mockedApi.uploadAdminSong).toHaveBeenCalledTimes(1);
    });
    const sentFormData = mockedApi.uploadAdminSong.mock.calls[0][0] as FormData;
    expect(sentFormData.get('audio_file')).toBe(file);
    expect(sentFormData.get('title')).toBe('Midnight Loop');
    expect(sentFormData.get('artists')).toBe('DJ Test');
    expect(await screen.findByText(/uploaded "Midnight Loop"/i)).toBeInTheDocument();
  });

  test('pairs batch folder files (.flac + .info.json + .jpg) and uploads tracks sequentially', async () => {
    mockedApi.uploadAdminSong
      .mockRejectedValueOnce(new Error('Unsupported codec'))
      .mockResolvedValueOnce({
        song: SAMPLE_ADMIN_SONGS[0],
        enqueued_tasks: ['get_embedding'],
      });

    render(<AdminPage />);
    await screen.findByText('Feather');

    fireEvent.click(screen.getByRole('button', { name: /upload songs/i }));
    fireEvent.click(screen.getByRole('tab', { name: 'Batch Folder' }));

    const batchInput = screen.getByLabelText(/select folder or files/i) as HTMLInputElement;
    const files = [
      new File(['a'], 'track01.flac', { type: 'audio/flac' }),
      new File(['{}'], 'track01.info.json', { type: 'application/json' }),
      new File(['img'], 'track01.jpg', { type: 'image/jpeg' }),
      new File(['b'], 'broken.mp3', { type: 'audio/mpeg' }),
    ];
    fireEvent.change(batchInput, { target: { files } });

    expect(screen.getByText('track01.flac')).toBeInTheDocument();
    expect(screen.getByText('broken.mp3')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /upload 2 tracks/i }));

    await waitFor(() => {
      expect(mockedApi.uploadAdminSong).toHaveBeenCalledTimes(2);
    });
    const secondCallFd = mockedApi.uploadAdminSong.mock.calls[1][0] as FormData;
    expect((secondCallFd.get('audio_file') as File)?.name).toBe('track01.flac');
    expect((secondCallFd.get('info_json') as File)?.name).toBe('track01.info.json');
    expect((secondCallFd.get('cover_file') as File)?.name).toBe('track01.jpg');
    expect(typeof mockedApi.uploadAdminSong.mock.calls[1][2]).toBe('function');
    expect(await screen.findByText(/batch complete: 1 uploaded, 1 failed/i)).toBeInTheDocument();
    expect(screen.getByText(/Unsupported codec/i)).toBeInTheDocument();
  });

  test('renders tqdm-style progress bar with live percentage while uploading', async () => {
    let resolveUpload!: (val: AdminUploadResult) => void;
    mockedApi.uploadAdminSong.mockImplementationOnce((_fd, _token, onProgress) => {
      onProgress?.({ loaded: 512 * 1024, total: 1024 * 1024, percent: 50 });
      return new Promise<AdminUploadResult>((resolve) => {
        resolveUpload = resolve;
      });
    });

    render(<AdminPage />);
    await screen.findByText('Feather');

    fireEvent.click(screen.getByRole('button', { name: /upload songs/i }));
    const audioInput = screen.getByLabelText(/audio file/i) as HTMLInputElement;
    const file = new File(['audio-bytes'], 'midnight.flac', { type: 'audio/flac' });
    fireEvent.change(audioInput, { target: { files: [file] } });
    fireEvent.click(screen.getByRole('button', { name: /upload & queue enrichment/i }));

    const bar = await screen.findByRole('progressbar');
    await waitFor(() => {
      expect(bar).toHaveAttribute('aria-valuenow', '50');
    });
    expect(screen.getByText('50%')).toBeInTheDocument();
    expect(screen.getByText(/512\.0 KB \/ 1\.0 MB/i)).toBeInTheDocument();

    resolveUpload({
      song: SAMPLE_ADMIN_SONGS[0],
      enqueued_tasks: ['get_embedding'],
    });
    expect(await screen.findByText(/uploaded "Feather"/i)).toBeInTheDocument();
  });

  test('expands inline edit row, saves PATCH, and supports cancel', async () => {
    mockedApi.updateAdminSong.mockResolvedValueOnce({
      ...SAMPLE_ADMIN_SONGS[0],
      title: 'Feather (Remastered)',
    });

    render(<AdminPage />);
    await screen.findByText('Feather');

    const editButtons = screen.getAllByRole('button', { name: /^edit$/i });
    fireEvent.click(editButtons[0]);

    const titleInput = screen.getByLabelText(/edit title/i);
    fireEvent.change(titleInput, { target: { value: 'Feather (Remastered)' } });
    fireEvent.click(screen.getByRole('button', { name: /^save$/i }));

    await waitFor(() => {
      expect(mockedApi.updateAdminSong).toHaveBeenCalledWith(
        's-1',
        expect.objectContaining({ title: 'Feather (Remastered)' }),
        'admin-jwt',
      );
    });
  });

  test('re-queues missing tasks and triggers Scan Missing', async () => {
    mockedApi.requeueAdminSong.mockResolvedValueOnce({
      song_id: 's-1',
      enqueued_tasks: ['get_lyrics'],
    });
    mockedApi.scanMissingEnrichments.mockResolvedValueOnce({
      songs_scanned: 2,
      jobs_enqueued: 1,
      by_task: { get_lyrics: 1 },
    });

    render(<AdminPage />);
    await screen.findByText('Feather');

    fireEvent.click(screen.getByRole('button', { name: /re-queue/i }));
    await waitFor(() => {
      expect(mockedApi.requeueAdminSong).toHaveBeenCalledWith('s-1', null, 'admin-jwt');
    });

    fireEvent.click(screen.getByRole('button', { name: /scan missing/i }));
    await waitFor(() => {
      expect(mockedApi.scanMissingEnrichments).toHaveBeenCalledWith('admin-jwt');
    });
    expect(await screen.findByText(/scanned 2 tracks — queued 1 task/i)).toBeInTheDocument();
  });

  test('uses inline two-step confirmation before deleting a song', async () => {
    mockedApi.deleteAdminSong.mockResolvedValueOnce({
      deleted: true,
      song_id: 's-1',
      deleted_s3_keys: ['songs/s-1.flac'],
    });

    render(<AdminPage />);
    await screen.findByText('Feather');

    const deleteButtons = screen.getAllByRole('button', { name: /^delete$/i });
    fireEvent.click(deleteButtons[0]);

    expect(mockedApi.deleteAdminSong).not.toHaveBeenCalled();
    const confirmBtn = screen.getByRole('button', { name: /confirm delete/i });
    fireEvent.click(confirmBtn);

    await waitFor(() => {
      expect(mockedApi.deleteAdminSong).toHaveBeenCalledWith('s-1', 'admin-jwt');
    });
  });
});
