/**
 * -------------------------------------------------------
 * Admin Catalog Page — Upload, Batch Pairing, Enrichment & Metadata CRUD
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Imports
import { useCallback, useEffect, useMemo, useState } from 'react';
import { useAuth } from '@clerk/clerk-react';
import {
  AlertCircle,
  AlertTriangle,
  Check,
  CheckCircle2,
  Clock,
  FolderUp,
  Music,
  Pencil,
  RefreshCw,
  Search,
  Sparkles,
  Trash2,
  Upload,
  X,
} from 'lucide-react';
import {
  deleteAdminSong,
  getAdminSongs,
  requeueAdminSong,
  scanMissingEnrichments,
  updateAdminSong,
  uploadAdminSong,
} from '../api';
import { USE_MOCK_DATA } from '../env';
import {
  isAiGeneratedSong,
  missingTasksFor,
  type AdminBatchUploadResult,
  type AdminSongRecord,
  type EnrichmentTask,
  type UploadProgress,
} from '../types';

type CatalogFilter = 'all' | 'missing' | 'ai';
type UploadTab = 'single' | 'batch';
type BatchRowStatus = 'queued' | 'uploading' | 'done' | 'failed';

interface BatchPair {
  stem: string;
  audio: File;
  infoJson?: File;
  cover?: File;
}

interface SingleProgressState {
  filename: string;
  loaded: number;
  total: number;
  percent: number;
  startedAt: number;
}

interface BatchProgressState {
  currentIndex: number;
  totalTracks: number;
  currentFilename: string;
  currentLoaded: number;
  currentTotal: number;
  currentPercent: number;
  completedBytes: number;
  totalBytes: number;
  succeededCount: number;
  failedCount: number;
  startedAt: number;
}

// Constants
const AUDIO_EXT_RE = /\.(flac|mp3|wav|m4a)$/i;
const IMAGE_EXT_RE = /\.(png|jpe?g|webp)$/i;
const INFO_JSON_RE = /\.info\.json$/i;

const ENRICHMENT_PILLS: Array<{
  task: EnrichmentTask;
  label: string;
  readyKey: 'has_embedding' | 'has_genres' | 'has_lyrics' | 'has_audio_features';
}> = [
  { task: 'get_embedding', label: 'Embed', readyKey: 'has_embedding' },
  { task: 'get_genre', label: 'Genre', readyKey: 'has_genres' },
  { task: 'get_lyrics', label: 'Lyrics', readyKey: 'has_lyrics' },
  { task: 'get_audio_features', label: 'Audio', readyKey: 'has_audio_features' },
];

/**
 * -------------------------------------------------------
 * Format a duration in seconds as "m:ss".
 * -------------------------------------------------------
 * @param seconds - Track duration in seconds (number | undefined)
 * @returns Formatted duration string or em-dash (string)
 * -------------------------------------------------------
 */
function formatDuration(seconds?: number): string {
  if (!seconds || seconds <= 0) return '—';
  const m = Math.floor(seconds / 60);
  const s = String(Math.floor(seconds % 60)).padStart(2, '0');
  return `${m}:${s}`;
}

/**
 * -------------------------------------------------------
 * Format a byte count into human-readable B / KB / MB units.
 * -------------------------------------------------------
 * @param bytes - File size in bytes (number)
 * @returns Formatted size string (string)
 * -------------------------------------------------------
 */
function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

/**
 * -------------------------------------------------------
 * Format a duration in seconds as tqdm-style "mm:ss".
 * -------------------------------------------------------
 * @param seconds - Elapsed or estimated remaining seconds (number)
 * @returns Zero-padded mm:ss string or "--:--" when unknown (string)
 * -------------------------------------------------------
 */
function formatTqdmTime(seconds: number): string {
  if (!Number.isFinite(seconds) || seconds < 0) return '--:--';
  const totalSec = Math.floor(seconds);
  const mins = Math.floor(totalSec / 60);
  const secs = totalSec % 60;
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
}

/**
 * -------------------------------------------------------
 * Calculate total bytes for a paired upload (audio + optional metadata/cover).
 * -------------------------------------------------------
 * @param pair - Paired track upload entry (BatchPair)
 * @returns Total byte size of all files in the pair (number)
 * -------------------------------------------------------
 */
function pairTotalBytes(pair: BatchPair): number {
  return pair.audio.size + (pair.infoJson?.size ?? 0) + (pair.cover?.size ?? 0);
}

/**
 * -------------------------------------------------------
 * Render a tqdm-style upload progress meter with percentage,
 * byte throughput, elapsed time, and ETA.
 * -------------------------------------------------------
 * @param props - Progress display label, counts, bytes, timing, and optional sub-status
 * @returns Rendered progress block (JSX.Element)
 * -------------------------------------------------------
 */
function TqdmProgressBar({
  label,
  percent,
  loadedBytes,
  totalBytes,
  startedAt,
  extraMeta,
  subLabel,
  subPercent,
}: {
  label: string;
  percent: number;
  loadedBytes: number;
  totalBytes: number;
  startedAt: number;
  extraMeta?: string;
  subLabel?: string;
  subPercent?: number;
}) {
  const clamped = Math.max(0, Math.min(100, Math.round(percent)));
  const elapsedSec = Math.max(0.001, (Date.now() - startedAt) / 1000);
  const bytesPerSec = loadedBytes > 0 ? loadedBytes / elapsedSec : 0;
  const remainingBytes = Math.max(0, totalBytes - loadedBytes);
  const etaSec = bytesPerSec > 0 ? remainingBytes / bytesPerSec : Number.NaN;
  const rateText = bytesPerSec > 0 ? `${formatBytes(bytesPerSec)}/s` : '—';
  const isServerProcessing = loadedBytes >= totalBytes && totalBytes > 0 && clamped >= 100;

  return (
    <div className="tqdm-box" aria-live="polite">
      <div className="tqdm-header">
        <span className="tqdm-label" title={label}>{label}</span>
        <span className="tqdm-pct">{clamped}%</span>
      </div>
      <div
        className="tqdm-track"
        role="progressbar"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={clamped}
      >
        <div
          className={`tqdm-fill ${isServerProcessing ? 'tqdm-fill--processing' : ''}`}
          style={{ width: `${clamped}%` }}
        />
      </div>
      <div className="tqdm-stats">
        <span>
          {formatBytes(loadedBytes)} / {formatBytes(totalBytes)}
          {extraMeta ? ` · ${extraMeta}` : ''}
        </span>
        <span>
          [{formatTqdmTime(elapsedSec)}&lt;{isServerProcessing ? '00:00' : formatTqdmTime(etaSec)}, {rateText}]
        </span>
      </div>
      {subLabel && (
        <div className="tqdm-sub">
          <span className="tqdm-sub__text" title={subLabel}>{subLabel}</span>
          {typeof subPercent === 'number' && (
            <div className="tqdm-track tqdm-track--thin">
              <div className="tqdm-fill" style={{ width: `${Math.max(0, Math.min(100, subPercent))}%` }} />
            </div>
          )}
        </div>
      )}
    </div>
  );
}

/**
 * -------------------------------------------------------
 * Extract the filename stem, stripping compound .info.json suffixes.
 * -------------------------------------------------------
 * @param filename - Original uploaded filename (string)
 * @returns Stem used to pair audio, metadata, and cover files (string)
 * -------------------------------------------------------
 */
function getFileStem(filename: string): string {
  if (INFO_JSON_RE.test(filename)) return filename.replace(INFO_JSON_RE, '');
  return filename.replace(/\.[^.]+$/, '');
}

/**
 * -------------------------------------------------------
 * Pair batch-selected audio files with matching .info.json and cover images.
 * -------------------------------------------------------
 * @param files - Selected File objects from folder/multi-file picker (File[])
 * @returns Sorted list of paired upload entries (BatchPair[])
 * -------------------------------------------------------
 */
function pairBatchFiles(files: File[]): BatchPair[] {
  const byKey = new Map<string, { audio?: File; infoJson?: File; cover?: File }>();

  for (const file of files) {
    const baseName = file.name;
    const relPath = (file as File & { webkitRelativePath?: string }).webkitRelativePath || baseName;
    const lastSlash = relPath.lastIndexOf('/');
    const dirPart = lastSlash >= 0 ? relPath.slice(0, lastSlash).toLowerCase() : '';
    const stem = getFileStem(baseName).toLowerCase();
    const key = dirPart ? `${dirPart}/${stem}` : stem;
    const entry = byKey.get(key) ?? {};

    if (AUDIO_EXT_RE.test(baseName)) {
      entry.audio = file;
    } else if (INFO_JSON_RE.test(baseName)) {
      entry.infoJson = file;
    } else if (IMAGE_EXT_RE.test(baseName)) {
      entry.cover = file;
    }
    byKey.set(key, entry);
  }

  const pairs: BatchPair[] = [];
  for (const [key, entry] of byKey.entries()) {
    if (entry.audio) {
      pairs.push({
        stem: key,
        audio: entry.audio,
        infoJson: entry.infoJson,
        cover: entry.cover,
      });
    }
  }
  return pairs.sort((a, b) => a.audio.name.localeCompare(b.audio.name));
}

/**
 * -------------------------------------------------------
 * Admin catalog management view for uploading, editing, deleting,
 * and monitoring enrichment health of songs.
 * -------------------------------------------------------
 * @returns The rendered AdminPage component (JSX.Element)
 * -------------------------------------------------------
 */
export function AdminPage() {
  const { getToken } = useAuth();

  // Catalog state
  const [songs, setSongs] = useState<AdminSongRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [banner, setBanner] = useState<{ kind: 'success' | 'error'; text: string } | null>(null);

  // Filters
  const [searchQuery, setSearchQuery] = useState('');
  const [filter, setFilter] = useState<CatalogFilter>('all');

  // Upload workspace
  const [uploadOpen, setUploadOpen] = useState(false);
  const [uploadTab, setUploadTab] = useState<UploadTab>('single');

  // Single upload form
  const [audioFile, setAudioFile] = useState<File | null>(null);
  const [coverFile, setCoverFile] = useState<File | null>(null);
  const [infoFile, setInfoFile] = useState<File | null>(null);
  const [singleTitle, setSingleTitle] = useState('');
  const [singleArtists, setSingleArtists] = useState('');
  const [singleAlbum, setSingleAlbum] = useState('');
  const [singleGenres, setSingleGenres] = useState('');
  const [singleReleaseDate, setSingleReleaseDate] = useState('');
  const [singleExplicit, setSingleExplicit] = useState(false);
  const [singleDescription, setSingleDescription] = useState('');
  const [singleError, setSingleError] = useState<string | null>(null);
  const [singleSubmitting, setSingleSubmitting] = useState(false);
  const [singleProgress, setSingleProgress] = useState<SingleProgressState | null>(null);

  // Batch upload form
  const [batchFiles, setBatchFiles] = useState<File[]>([]);
  const [batchSubmitting, setBatchSubmitting] = useState(false);
  const [batchProgress, setBatchProgress] = useState<BatchProgressState | null>(null);
  const [batchRowStatuses, setBatchRowStatuses] = useState<Record<string, BatchRowStatus>>({});
  const [batchReport, setBatchReport] = useState<AdminBatchUploadResult | null>(null);

  // Scan missing
  const [scanning, setScanning] = useState(false);

  // Inline edit
  const [editingSongId, setEditingSongId] = useState<string | null>(null);
  const [editTitle, setEditTitle] = useState('');
  const [editArtists, setEditArtists] = useState('');
  const [editAlbum, setEditAlbum] = useState('');
  const [editGenres, setEditGenres] = useState('');
  const [editReleaseDate, setEditReleaseDate] = useState('');
  const [editExplicit, setEditExplicit] = useState(false);
  const [editDescription, setEditDescription] = useState('');
  const [editCoverArt, setEditCoverArt] = useState('');
  const [savingEdit, setSavingEdit] = useState(false);

  // Inline two-step delete & per-row requeue
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);
  const [busyRowId, setBusyRowId] = useState<string | null>(null);

  const resolveToken = useCallback(async (): Promise<string> => {
    if (USE_MOCK_DATA) return 'mock-admin-token';
    const token = await getToken();
    if (!token) {
      throw new Error('Sign in with an admin account to manage the catalog.');
    }
    return token;
  }, [getToken]);

  const loadCatalog = useCallback(async () => {
    try {
      const token = await resolveToken();
      const data = await getAdminSongs(token);
      setSongs(data);
      setLoadError(null);
    } catch (err) {
      setLoadError(err instanceof Error ? err.message : 'Failed to load catalog.');
    } finally {
      setLoading(false);
    }
  }, [resolveToken]);

  useEffect(() => {
    loadCatalog();
  }, [loadCatalog]);

  const missingCount = useMemo(
    () => songs.filter((s) => missingTasksFor(s).length > 0).length,
    [songs],
  );

  const filteredSongs = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return songs.filter((song) => {
      if (filter === 'missing' && missingTasksFor(song).length === 0) return false;
      if (filter === 'ai' && !isAiGeneratedSong(song)) return false;
      if (!q) return true;
      const inTitle = song.title.toLowerCase().includes(q);
      const inArtists = song.artist_names?.some((a) => a.toLowerCase().includes(q));
      const inGenres = (song.meta?.genres ?? song.genres ?? []).some((g) => g.toLowerCase().includes(q));
      return Boolean(inTitle || inArtists || inGenres);
    });
  }, [songs, searchQuery, filter]);

  const batchPairs = useMemo(() => pairBatchFiles(batchFiles), [batchFiles]);

  // ── Handlers ────────────────────────────────────────────────────────────────

  const handleScanMissing = async () => {
    setScanning(true);
    setBanner(null);
    try {
      const token = await resolveToken();
      const res = await scanMissingEnrichments(token);
      const taskWord = res.jobs_enqueued === 1 ? 'task' : 'tasks';
      setBanner({
        kind: 'success',
        text: `Scanned ${res.songs_scanned} tracks — queued ${res.jobs_enqueued} ${taskWord}.`,
      });
      await loadCatalog();
    } catch (err) {
      setBanner({
        kind: 'error',
        text: err instanceof Error ? err.message : 'Failed to scan missing enrichments.',
      });
    } finally {
      setScanning(false);
    }
  };

  const handleSingleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!audioFile) {
      setSingleError('Select an audio file (.flac, .mp3, .wav, or .m4a) to upload.');
      return;
    }

    setSingleSubmitting(true);
    setSingleError(null);
    setBanner(null);

    const startedAt = Date.now();
    const estimatedTotal = audioFile.size + (coverFile?.size ?? 0) + (infoFile?.size ?? 0);
    setSingleProgress({
      filename: audioFile.name,
      loaded: 0,
      total: estimatedTotal,
      percent: 0,
      startedAt,
    });

    try {
      const token = await resolveToken();
      const fd = new FormData();
      fd.append('audio_file', audioFile);
      if (coverFile) fd.append('cover_file', coverFile);
      if (infoFile) fd.append('info_json', infoFile);
      if (singleTitle.trim()) fd.append('title', singleTitle.trim());
      if (singleArtists.trim()) fd.append('artists', singleArtists.trim());
      if (singleAlbum.trim()) fd.append('album', singleAlbum.trim());
      if (singleGenres.trim()) fd.append('genres', singleGenres.trim());
      if (singleReleaseDate.trim()) fd.append('release_date', singleReleaseDate.trim());
      if (singleExplicit) fd.append('explicit', 'true');
      if (singleDescription.trim()) fd.append('description', singleDescription.trim());

      const res = await uploadAdminSong(fd, token, (p: UploadProgress) => {
        setSingleProgress({
          filename: audioFile.name,
          loaded: p.loaded,
          total: p.total,
          percent: p.percent,
          startedAt,
        });
      });
      const taskList = res.enqueued_tasks.length
        ? res.enqueued_tasks.map((t) => t.replace(/^get_/, '').replace('_', ' ')).join(', ')
        : 'none';
      setBanner({
        kind: 'success',
        text: `Uploaded "${res.song.title}" — queued: ${taskList}.`,
      });
      setAudioFile(null);
      setCoverFile(null);
      setInfoFile(null);
      setSingleTitle('');
      setSingleArtists('');
      setSingleAlbum('');
      setSingleGenres('');
      setSingleReleaseDate('');
      setSingleExplicit(false);
      setSingleDescription('');
      await loadCatalog();
    } catch (err) {
      setSingleError(err instanceof Error ? err.message : 'Upload failed.');
    } finally {
      setSingleProgress(null);
      setSingleSubmitting(false);
    }
  };

  const handleBatchUpload = async () => {
    if (batchPairs.length === 0) return;
    setBatchSubmitting(true);
    setBatchReport(null);
    setBanner(null);

    const startedAt = Date.now();
    const totalBytes = batchPairs.reduce((sum, pair) => sum + pairTotalBytes(pair), 0);
    const initialStatuses: Record<string, BatchRowStatus> = {};
    for (const pair of batchPairs) {
      initialStatuses[pair.stem] = 'queued';
    }
    setBatchRowStatuses(initialStatuses);

    const succeeded: AdminBatchUploadResult['succeeded'] = [];
    const failed: AdminBatchUploadResult['failed'] = [];
    let completedBytes = 0;

    try {
      for (let i = 0; i < batchPairs.length; i += 1) {
        const pair = batchPairs[i];
        const pairBytes = pairTotalBytes(pair);
        setBatchRowStatuses((prev) => ({ ...prev, [pair.stem]: 'uploading' }));
        setBatchProgress({
          currentIndex: i + 1,
          totalTracks: batchPairs.length,
          currentFilename: pair.audio.name,
          currentLoaded: 0,
          currentTotal: pairBytes,
          currentPercent: 0,
          completedBytes,
          totalBytes,
          succeededCount: succeeded.length,
          failedCount: failed.length,
          startedAt,
        });

        try {
          const token = await resolveToken();
          const fd = new FormData();
          fd.append('audio_file', pair.audio);
          if (pair.cover) fd.append('cover_file', pair.cover);
          if (pair.infoJson) fd.append('info_json', pair.infoJson);

          const res = await uploadAdminSong(fd, token, (p: UploadProgress) => {
            setBatchProgress({
              currentIndex: i + 1,
              totalTracks: batchPairs.length,
              currentFilename: pair.audio.name,
              currentLoaded: p.loaded,
              currentTotal: p.total,
              currentPercent: p.percent,
              completedBytes,
              totalBytes,
              succeededCount: succeeded.length,
              failedCount: failed.length,
              startedAt,
            });
          });
          succeeded.push({
            filename: pair.audio.name,
            song: res.song,
            enqueued_tasks: res.enqueued_tasks,
          });
          setBatchRowStatuses((prev) => ({ ...prev, [pair.stem]: 'done' }));
        } catch (err) {
          failed.push({
            filename: pair.audio.name,
            error: err instanceof Error ? err.message : 'Upload failed.',
          });
          setBatchRowStatuses((prev) => ({ ...prev, [pair.stem]: 'failed' }));
        } finally {
          completedBytes += pairBytes;
        }
      }

      setBatchReport({ succeeded, failed });
      setBanner({
        kind: failed.length > 0 && succeeded.length === 0 ? 'error' : 'success',
        text: `Batch complete: ${succeeded.length} uploaded, ${failed.length} failed.`,
      });
      if (succeeded.length > 0) {
        setBatchFiles([]);
        setBatchRowStatuses({});
        await loadCatalog();
      }
    } catch (err) {
      setBanner({
        kind: 'error',
        text: err instanceof Error ? err.message : 'Batch upload failed.',
      });
    } finally {
      setBatchProgress(null);
      setBatchSubmitting(false);
    }
  };

  const startEditing = (song: AdminSongRecord) => {
    setConfirmDeleteId(null);
    setEditingSongId(song.song_id);
    setEditTitle(song.title);
    setEditArtists((song.artist_names ?? []).join(', '));
    setEditAlbum(song.meta?.album ?? '');
    setEditGenres((song.meta?.genres ?? song.genres ?? []).join(', '));
    setEditReleaseDate(song.meta?.release_date ?? '');
    setEditExplicit(Boolean(song.meta?.explicit));
    setEditDescription(song.meta?.description ?? '');
    setEditCoverArt(song.meta?.cover_art ?? song.cover_art ?? '');
  };

  const handleSaveEdit = async (songId: string) => {
    setSavingEdit(true);
    setBanner(null);
    try {
      const token = await resolveToken();
      const artists = editArtists.split(',').map((s) => s.trim()).filter(Boolean);
      const genres = editGenres.split(',').map((s) => s.trim()).filter(Boolean);
      await updateAdminSong(
        songId,
        {
          title: editTitle.trim() || undefined,
          artists: artists.length ? artists : undefined,
          album: editAlbum.trim() || null,
          genres,
          release_date: editReleaseDate.trim() || undefined,
          explicit: editExplicit,
          description: editDescription.trim() || null,
          cover_art: editCoverArt.trim() || null,
        },
        token,
      );
      setEditingSongId(null);
      setBanner({ kind: 'success', text: `Saved changes to "${editTitle.trim()}".` });
      await loadCatalog();
    } catch (err) {
      setBanner({
        kind: 'error',
        text: err instanceof Error ? err.message : 'Failed to update song.',
      });
    } finally {
      setSavingEdit(false);
    }
  };

  const handleRequeue = async (song: AdminSongRecord) => {
    setBusyRowId(song.song_id);
    setBanner(null);
    try {
      const token = await resolveToken();
      const res = await requeueAdminSong(song.song_id, null, token);
      setBanner({
        kind: 'success',
        text: `Re-queued ${res.enqueued_tasks.length} task(s) for "${song.title}".`,
      });
      await loadCatalog();
    } catch (err) {
      setBanner({
        kind: 'error',
        text: err instanceof Error ? err.message : 'Failed to re-queue tasks.',
      });
    } finally {
      setBusyRowId(null);
    }
  };

  const handleDelete = async (song: AdminSongRecord) => {
    setBusyRowId(song.song_id);
    setBanner(null);
    try {
      const token = await resolveToken();
      await deleteAdminSong(song.song_id, token);
      setConfirmDeleteId(null);
      if (editingSongId === song.song_id) setEditingSongId(null);
      setBanner({ kind: 'success', text: `Deleted "${song.title}" from catalog.` });
      await loadCatalog();
    } catch (err) {
      setBanner({
        kind: 'error',
        text: err instanceof Error ? err.message : 'Failed to delete song.',
      });
    } finally {
      setBusyRowId(null);
    }
  };

  const enrichmentWord = missingCount === 1 ? 'needs enrichment' : 'need enrichment';

  return (
    <div className="view admin-view">
      {/* Top Action Bar */}
      <header className="admin-header">
        <div className="admin-header__title-group">
          <h1 className="admin-header__title">Catalog Admin</h1>
          <span className="admin-header__summary">
            {songs.length} {songs.length === 1 ? 'track' : 'tracks'} · {missingCount} {enrichmentWord}
          </span>
        </div>
        <div className="admin-header__actions">
          <button
            type="button"
            className="lib-btn"
            onClick={handleScanMissing}
            disabled={scanning}
          >
            <RefreshCw size={15} aria-hidden="true" />
            {scanning ? 'Scanning…' : 'Scan Missing'}
          </button>
          <button
            type="button"
            className="lib-btn lib-btn--primary"
            onClick={() => setUploadOpen((prev) => !prev)}
            aria-expanded={uploadOpen}
          >
            {uploadOpen ? <X size={15} aria-hidden="true" /> : <Upload size={15} aria-hidden="true" />}
            {uploadOpen ? 'Close Upload' : 'Upload Songs'}
          </button>
        </div>
      </header>

      {/* Inline status feedback */}
      {banner && (
        <div
          className={`ai-feedback ai-feedback--${banner.kind} admin-banner`}
          role={banner.kind === 'error' ? 'alert' : 'status'}
        >
          {banner.kind === 'success'
            ? <CheckCircle2 size={16} aria-hidden="true" />
            : <AlertCircle size={16} aria-hidden="true" />
          }
          <span className="ai-feedback__text">{banner.text}</span>
          <button
            type="button"
            className="admin-icon-btn"
            onClick={() => setBanner(null)}
            aria-label="Dismiss notification"
          >
            <X size={14} aria-hidden="true" />
          </button>
        </div>
      )}

      {/* Inline Collapsible Upload Workspace */}
      {uploadOpen && (
        <section className="admin-upload" aria-label="Upload workspace">
          <div className="admin-segmented" role="tablist" aria-label="Upload mode">
            <button
              type="button"
              role="tab"
              aria-selected={uploadTab === 'single'}
              className={`admin-segmented__btn ${uploadTab === 'single' ? 'admin-segmented__btn--active' : ''}`}
              onClick={() => setUploadTab('single')}
            >
              Single Track
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={uploadTab === 'batch'}
              className={`admin-segmented__btn ${uploadTab === 'batch' ? 'admin-segmented__btn--active' : ''}`}
              onClick={() => setUploadTab('batch')}
            >
              Batch Folder
            </button>
          </div>

          {uploadTab === 'single' ? (
            <form className="admin-form" onSubmit={handleSingleUpload} noValidate>
              <div className="admin-file-row">
                <label className="admin-field admin-field--file">
                  <span className="admin-field__label">Audio File (required)</span>
                  <input
                    type="file"
                    accept=".flac,.mp3,.wav,.m4a"
                    onChange={(e) => {
                      setAudioFile(e.target.files?.[0] ?? null);
                      setSingleError(null);
                    }}
                  />
                  {audioFile && (
                    <span className="admin-field__meta">
                      {audioFile.name} ({formatBytes(audioFile.size)})
                    </span>
                  )}
                </label>

                <label className="admin-field admin-field--file">
                  <span className="admin-field__label">Cover Image (optional)</span>
                  <input
                    type="file"
                    accept=".png,.jpg,.jpeg,.webp"
                    onChange={(e) => setCoverFile(e.target.files?.[0] ?? null)}
                  />
                  {coverFile && <span className="admin-field__meta">{coverFile.name}</span>}
                </label>

                <label className="admin-field admin-field--file">
                  <span className="admin-field__label">.info.json (optional)</span>
                  <input
                    type="file"
                    accept=".json"
                    onChange={(e) => setInfoFile(e.target.files?.[0] ?? null)}
                  />
                  {infoFile && <span className="admin-field__meta">{infoFile.name}</span>}
                </label>
              </div>

              <div className="admin-form-grid">
                <label className="admin-field">
                  <span className="admin-field__label">Title</span>
                  <input
                    className="admin-input"
                    value={singleTitle}
                    onChange={(e) => setSingleTitle(e.target.value)}
                    placeholder="Inferred from file if blank"
                  />
                </label>
                <label className="admin-field">
                  <span className="admin-field__label">Artists (comma-separated)</span>
                  <input
                    className="admin-input"
                    value={singleArtists}
                    onChange={(e) => setSingleArtists(e.target.value)}
                    placeholder="Khruangbin, Leon Bridges"
                  />
                </label>
                <label className="admin-field">
                  <span className="admin-field__label">Album</span>
                  <input
                    className="admin-input"
                    value={singleAlbum}
                    onChange={(e) => setSingleAlbum(e.target.value)}
                    placeholder="Album or EP"
                  />
                </label>
                <label className="admin-field">
                  <span className="admin-field__label">Genres (comma-separated)</span>
                  <input
                    className="admin-input"
                    value={singleGenres}
                    onChange={(e) => setSingleGenres(e.target.value)}
                    placeholder="Jazz Hop, Lo-Fi"
                  />
                </label>
                <label className="admin-field">
                  <span className="admin-field__label">Release Date</span>
                  <input
                    className="admin-input"
                    value={singleReleaseDate}
                    onChange={(e) => setSingleReleaseDate(e.target.value)}
                    placeholder="YYYY-MM-DD"
                  />
                </label>
                <label className="admin-field admin-field--checkbox">
                  <input
                    type="checkbox"
                    checked={singleExplicit}
                    onChange={(e) => setSingleExplicit(e.target.checked)}
                  />
                  <span className="admin-field__label">Explicit lyrics</span>
                </label>
              </div>

              <label className="admin-field">
                <span className="admin-field__label">Description</span>
                <textarea
                  className="admin-input admin-textarea"
                  rows={2}
                  value={singleDescription}
                  onChange={(e) => setSingleDescription(e.target.value)}
                  placeholder="Optional liner notes"
                />
              </label>

              {singleError && (
                <p className="admin-field-error" role="alert">{singleError}</p>
              )}

              {singleProgress && (
                <TqdmProgressBar
                  label={
                    singleProgress.percent >= 100
                      ? `Processing ${singleProgress.filename} on server…`
                      : `Uploading ${singleProgress.filename}`
                  }
                  percent={singleProgress.percent}
                  loadedBytes={singleProgress.loaded}
                  totalBytes={singleProgress.total}
                  startedAt={singleProgress.startedAt}
                />
              )}

              <div className="admin-form__footer">
                <button
                  type="submit"
                  className="lib-btn lib-btn--primary"
                  disabled={singleSubmitting}
                >
                  <Upload size={15} aria-hidden="true" />
                  {singleSubmitting ? 'Uploading…' : 'Upload & Queue Enrichment'}
                </button>
              </div>
            </form>
          ) : (
            <div className="admin-batch">
              <label className="admin-batch__picker">
                <FolderUp size={18} aria-hidden="true" />
                <span>Select folder or files (.flac, .mp3, .wav, .m4a + matching .info.json &amp; cover)</span>
                <input
                  type="file"
                  multiple
                  // @ts-expect-error webkitdirectory is standard in Chromium/Safari/Firefox
                  webkitdirectory=""
                  onChange={(e) => {
                    const list = Array.from(e.target.files ?? []);
                    setBatchFiles(list);
                    setBatchRowStatuses({});
                    setBatchReport(null);
                  }}
                />
              </label>

              {batchProgress && (() => {
                const overallLoaded = Math.min(
                  batchProgress.totalBytes,
                  batchProgress.completedBytes + batchProgress.currentLoaded,
                );
                const overallPercent = batchProgress.totalBytes > 0
                  ? Math.round((overallLoaded / batchProgress.totalBytes) * 100)
                  : Math.round(((batchProgress.currentIndex - 1) / batchProgress.totalTracks) * 100);
                const trackStatusText = batchProgress.currentPercent >= 100
                  ? `${batchProgress.currentFilename} — Processing on server…`
                  : `${batchProgress.currentFilename} — ${formatBytes(batchProgress.currentLoaded)} / ${formatBytes(batchProgress.currentTotal)} (${batchProgress.currentPercent}%)`;
                return (
                  <TqdmProgressBar
                    label={`Batch ${batchProgress.currentIndex}/${batchProgress.totalTracks} tracks`}
                    percent={overallPercent}
                    loadedBytes={overallLoaded}
                    totalBytes={batchProgress.totalBytes}
                    startedAt={batchProgress.startedAt}
                    extraMeta={`${batchProgress.succeededCount} ok · ${batchProgress.failedCount} failed`}
                    subLabel={trackStatusText}
                    subPercent={batchProgress.currentPercent}
                  />
                );
              })()}

              {batchPairs.length > 0 && (
                <div className="admin-batch__preview">
                  <table className="admin-table admin-table--compact">
                    <thead>
                      <tr>
                        <th>Audio File</th>
                        <th>Size</th>
                        <th>.info.json</th>
                        <th>Cover Art</th>
                        <th>Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {batchPairs.map((pair) => {
                        const rowStatus = batchRowStatuses[pair.stem];
                        return (
                          <tr key={pair.stem}>
                            <td>{pair.audio.name}</td>
                            <td className="admin-num">{formatBytes(pair.audio.size)}</td>
                            <td>{pair.infoJson ? pair.infoJson.name : '—'}</td>
                            <td>{pair.cover ? pair.cover.name : '—'}</td>
                            <td>
                              {rowStatus === 'done' && (
                                <span className="health-pill health-pill--ready">Done</span>
                              )}
                              {rowStatus === 'uploading' && (
                                <span className="health-pill health-pill--queued">Uploading</span>
                              )}
                              {rowStatus === 'failed' && (
                                <span className="health-pill health-pill--failed">Failed</span>
                              )}
                              {(!rowStatus || rowStatus === 'queued') && (
                                <span className="admin-batch__status-idle">Queued</span>
                              )}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                  <div className="admin-form__footer">
                    <button
                      type="button"
                      className="lib-btn lib-btn--primary"
                      onClick={handleBatchUpload}
                      disabled={batchSubmitting}
                    >
                      <Upload size={15} aria-hidden="true" />
                      {batchSubmitting && batchProgress
                        ? `Uploading ${batchProgress.currentIndex}/${batchProgress.totalTracks}…`
                        : batchSubmitting
                          ? 'Uploading…'
                          : `Upload ${batchPairs.length} ${batchPairs.length === 1 ? 'Track' : 'Tracks'}`}
                    </button>
                  </div>
                </div>
              )}

              {batchReport && (
                <div className="admin-batch__report">
                  <p className="admin-batch__report-summary">
                    {batchReport.succeeded.length} uploaded · {batchReport.failed.length} failed
                  </p>
                  {batchReport.failed.length > 0 && (
                    <ul className="admin-batch__errors">
                      {batchReport.failed.map((f) => (
                        <li key={f.filename}>
                          <strong>{f.filename}:</strong> {f.error}
                        </li>
                      ))}
                    </ul>
                  )}
                </div>
              )}
            </div>
          )}
        </section>
      )}

      {/* Filter Bar */}
      <div className="admin-toolbar">
        <div className="admin-search">
          <Search size={15} className="admin-search__icon" aria-hidden="true" />
          <input
            type="search"
            className="admin-search__input"
            placeholder="Search catalog by title, artist, or genre…"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            aria-label="Search catalog"
          />
        </div>
        <div className="admin-segmented" role="group" aria-label="Filter catalog">
          {([
            { key: 'all', label: 'All' },
            { key: 'missing', label: 'Missing Enrichment' },
            { key: 'ai', label: 'AI Generated' },
          ] as const).map((tab) => (
            <button
              key={tab.key}
              type="button"
              className={`admin-segmented__btn ${filter === tab.key ? 'admin-segmented__btn--active' : ''}`}
              aria-pressed={filter === tab.key}
              onClick={() => setFilter(tab.key)}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {/* Catalog Table */}
      {loading ? (
        <div aria-busy="true" aria-label="Loading catalog">
          <div className="skeleton-row" />
          <div className="skeleton-row" />
          <div className="skeleton-row" />
          <div className="skeleton-row" />
        </div>
      ) : loadError ? (
        <div className="ai-feedback ai-feedback--error" role="alert">
          <AlertCircle size={16} aria-hidden="true" />
          <span className="ai-feedback__text">{loadError}</span>
          <button type="button" className="lib-btn" onClick={() => { setLoading(true); loadCatalog(); }}>
            <RefreshCw size={14} aria-hidden="true" /> Retry
          </button>
        </div>
      ) : filteredSongs.length === 0 ? (
        <div className="gen-empty">
          <Music size={22} className="gen-empty__icon" aria-hidden="true" />
          <h2 className="gen-empty__title">
            {songs.length === 0 ? 'No songs in catalog yet' : 'No matching tracks'}
          </h2>
          <p className="gen-empty__copy">
            {songs.length === 0
              ? 'Upload a single track or batch folder above to populate your Sniffle catalog.'
              : 'Try clearing your search query or switching the filter back to All.'}
          </p>
        </div>
      ) : (
        <div className="admin-table-wrap">
          <table className="admin-table">
            <thead>
              <tr>
                <th>Track</th>
                <th>Duration</th>
                <th>Enrichment Health</th>
                <th className="admin-table__actions-col">Actions</th>
              </tr>
            </thead>
            <tbody>
              {filteredSongs.map((song) => {
                const missing = missingTasksFor(song);
                const pendingSet = new Set(song.pending_tasks ?? []);
                const isEditing = editingSongId === song.song_id;
                const isConfirmingDelete = confirmDeleteId === song.song_id;
                const isBusy = busyRowId === song.song_id;
                const cover = song.cover_art ?? song.meta?.cover_art;

                return (
                  <AdminSongRowGroup
                    key={song.song_id}
                    song={song}
                    cover={cover}
                    missing={missing}
                    pendingSet={pendingSet}
                    isEditing={isEditing}
                    isConfirmingDelete={isConfirmingDelete}
                    isBusy={isBusy}
                    editState={{
                      title: editTitle,
                      artists: editArtists,
                      album: editAlbum,
                      genres: editGenres,
                      releaseDate: editReleaseDate,
                      explicit: editExplicit,
                      description: editDescription,
                      coverArt: editCoverArt,
                      saving: savingEdit,
                    }}
                    onEditChange={{
                      setTitle: setEditTitle,
                      setArtists: setEditArtists,
                      setAlbum: setEditAlbum,
                      setGenres: setEditGenres,
                      setReleaseDate: setEditReleaseDate,
                      setExplicit: setEditExplicit,
                      setDescription: setEditDescription,
                      setCoverArt: setEditCoverArt,
                    }}
                    onStartEdit={() => startEditing(song)}
                    onCancelEdit={() => setEditingSongId(null)}
                    onSaveEdit={() => handleSaveEdit(song.song_id)}
                    onRequeue={() => handleRequeue(song)}
                    onRequestDelete={() => setConfirmDeleteId(song.song_id)}
                    onCancelDelete={() => setConfirmDeleteId(null)}
                    onConfirmDelete={() => handleDelete(song)}
                  />
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

interface AdminSongRowGroupProps {
  song: AdminSongRecord;
  cover?: string | null;
  missing: EnrichmentTask[];
  pendingSet: Set<string>;
  isEditing: boolean;
  isConfirmingDelete: boolean;
  isBusy: boolean;
  editState: {
    title: string;
    artists: string;
    album: string;
    genres: string;
    releaseDate: string;
    explicit: boolean;
    description: string;
    coverArt: string;
    saving: boolean;
  };
  onEditChange: {
    setTitle: (v: string) => void;
    setArtists: (v: string) => void;
    setAlbum: (v: string) => void;
    setGenres: (v: string) => void;
    setReleaseDate: (v: string) => void;
    setExplicit: (v: boolean) => void;
    setDescription: (v: string) => void;
    setCoverArt: (v: string) => void;
  };
  onStartEdit: () => void;
  onCancelEdit: () => void;
  onSaveEdit: () => void;
  onRequeue: () => void;
  onRequestDelete: () => void;
  onCancelDelete: () => void;
  onConfirmDelete: () => void;
}

/**
 * -------------------------------------------------------
 * Render a catalog admin song row and its optional inline edit panel.
 * -------------------------------------------------------
 * @param props - song record, health state, and edit/delete callbacks (AdminSongRowGroupProps)
 * @returns table row fragment (JSX.Element)
 * -------------------------------------------------------
 */
function AdminSongRowGroup({
  song,
  cover,
  missing,
  pendingSet,
  isEditing,
  isConfirmingDelete,
  isBusy,
  editState,
  onEditChange,
  onStartEdit,
  onCancelEdit,
  onSaveEdit,
  onRequeue,
  onRequestDelete,
  onCancelDelete,
  onConfirmDelete,
}: AdminSongRowGroupProps) {
  return (
    <>
      <tr className="admin-row">
        <td>
          <div className="admin-track-cell">
            {cover ? (
              <img src={cover} alt="" className="admin-track-thumb" />
            ) : (
              <div className="admin-track-thumb admin-track-thumb--empty" aria-hidden="true">
                <Music size={16} />
              </div>
            )}
            <div className="admin-track-meta">
              <div className="admin-track-title-row">
                <span className="admin-track-title">{song.title}</span>
                {isAiGeneratedSong(song) && (
                  <span className="ai-badge ai-badge--compact">
                    <Sparkles size={10} aria-hidden="true" />
                    AI
                  </span>
                )}
              </div>
              <span className="admin-track-artist">
                {song.artist_names?.join(', ') || 'Unknown Artist'}
              </span>
            </div>
          </div>
        </td>
        <td className="admin-num">
          {formatDuration(song.duration ?? song.meta?.duration)}
        </td>
        <td>
          <div className="admin-health-pills">
            {ENRICHMENT_PILLS.map(({ task, label, readyKey }) => {
              const isReady = song[readyKey];
              const isQueued = !isReady && pendingSet.has(task);
              const state = isReady ? 'ready' : isQueued ? 'queued' : 'missing';
              const stateWord = isReady ? 'Ready' : isQueued ? 'Queued' : 'Missing';

              return (
                <span
                  key={task}
                  className={`health-pill health-pill--${state}`}
                  aria-label={`${label}: ${stateWord}`}
                  title={`${label}: ${stateWord}`}
                >
                  {isReady ? (
                    <Check size={11} aria-hidden="true" />
                  ) : isQueued ? (
                    <Clock size={11} aria-hidden="true" />
                  ) : (
                    <AlertTriangle size={11} aria-hidden="true" />
                  )}
                  {label}
                </span>
              );
            })}
          </div>
        </td>
        <td className="admin-table__actions-col">
          <div className="admin-row-actions">
            {isConfirmingDelete ? (
              <>
                <button
                  type="button"
                  className="admin-action-btn admin-action-btn--danger"
                  onClick={onConfirmDelete}
                  disabled={isBusy}
                >
                  Confirm Delete
                </button>
                <button
                  type="button"
                  className="admin-action-btn"
                  onClick={onCancelDelete}
                  disabled={isBusy}
                >
                  Cancel
                </button>
              </>
            ) : (
              <>
                <button
                  type="button"
                  className="admin-action-btn"
                  onClick={isEditing ? onCancelEdit : onStartEdit}
                  disabled={isBusy}
                >
                  <Pencil size={13} aria-hidden="true" />
                  Edit
                </button>
                {missing.length > 0 && (
                  <button
                    type="button"
                    className="admin-action-btn"
                    onClick={onRequeue}
                    disabled={isBusy}
                  >
                    <RefreshCw size={13} aria-hidden="true" />
                    Re-queue
                  </button>
                )}
                <button
                  type="button"
                  className="admin-action-btn admin-action-btn--muted-danger"
                  onClick={onRequestDelete}
                  disabled={isBusy}
                >
                  <Trash2 size={13} aria-hidden="true" />
                  Delete
                </button>
              </>
            )}
          </div>
        </td>
      </tr>

      {isEditing && (
        <tr className="admin-edit-row">
          <td colSpan={4}>
            <div className="admin-edit-panel">
              <div className="admin-form-grid">
                <label className="admin-field">
                  <span className="admin-field__label">Edit Title</span>
                  <input
                    className="admin-input"
                    aria-label="Edit Title"
                    value={editState.title}
                    onChange={(e) => onEditChange.setTitle(e.target.value)}
                  />
                </label>
                <label className="admin-field">
                  <span className="admin-field__label">Artists</span>
                  <input
                    className="admin-input"
                    value={editState.artists}
                    onChange={(e) => onEditChange.setArtists(e.target.value)}
                  />
                </label>
                <label className="admin-field">
                  <span className="admin-field__label">Album</span>
                  <input
                    className="admin-input"
                    value={editState.album}
                    onChange={(e) => onEditChange.setAlbum(e.target.value)}
                  />
                </label>
                <label className="admin-field">
                  <span className="admin-field__label">Genres</span>
                  <input
                    className="admin-input"
                    value={editState.genres}
                    onChange={(e) => onEditChange.setGenres(e.target.value)}
                  />
                </label>
                <label className="admin-field">
                  <span className="admin-field__label">Release Date</span>
                  <input
                    className="admin-input"
                    value={editState.releaseDate}
                    onChange={(e) => onEditChange.setReleaseDate(e.target.value)}
                  />
                </label>
                <label className="admin-field">
                  <span className="admin-field__label">Cover Art URL</span>
                  <input
                    className="admin-input"
                    value={editState.coverArt}
                    onChange={(e) => onEditChange.setCoverArt(e.target.value)}
                  />
                </label>
              </div>
              <div className="admin-edit-row__bottom">
                <label className="admin-field admin-field--grow">
                  <span className="admin-field__label">Description</span>
                  <input
                    className="admin-input"
                    value={editState.description}
                    onChange={(e) => onEditChange.setDescription(e.target.value)}
                  />
                </label>
                <label className="admin-field admin-field--checkbox">
                  <input
                    type="checkbox"
                    checked={editState.explicit}
                    onChange={(e) => onEditChange.setExplicit(e.target.checked)}
                  />
                  <span className="admin-field__label">Explicit</span>
                </label>
                <div className="admin-edit-actions">
                  <button
                    type="button"
                    className="lib-btn"
                    onClick={onCancelEdit}
                    disabled={editState.saving}
                  >
                    Cancel
                  </button>
                  <button
                    type="button"
                    className="lib-btn lib-btn--primary"
                    onClick={onSaveEdit}
                    disabled={editState.saving}
                  >
                    {editState.saving ? 'Saving…' : 'Save'}
                  </button>
                </div>
              </div>
            </div>
          </td>
        </tr>
      )}
    </>
  );
}
