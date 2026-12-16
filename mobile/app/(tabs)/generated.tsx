/**
 * -------------------------------------------------------
 * Generated Tab — Active Queue Jobs, Quota & Completed Sniffle AI Tracks
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Imports
import { useCallback, useEffect, useState } from 'react';
import { RefreshControl, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useRouter } from 'expo-router';
import * as Haptics from 'expo-haptics';
import { AlertCircle, Clock, Sparkles } from 'lucide-react-native';
import { fetchGeneratedFeed } from '../../src/api/client';
import { AiBadge } from '../../src/components/AiBadge';
import { PressableScale } from '../../src/components/PressableScale';
import { TrackArtwork } from '../../src/components/TrackArtwork';
import { useMobilePlayerStore } from '../../src/store/playerStore';
import { colors, MIN_TOUCH_TARGET, radii, spacing } from '../../src/theme/tokens';
import { formatDuration, type GeneratedJob, type Song } from '../../src/types';

const STATUS_LABEL: Record<GeneratedJob['status'], string> = {
  pending: 'Queued',
  processing: 'Generating',
  completed: 'Completed',
  failed: 'Failed',
};

/**
 * -------------------------------------------------------
 * Render the Generated tab with quota count, active jobs, and AI tracks.
 * -------------------------------------------------------
 * @returns Generated tab screen (JSX.Element)
 * -------------------------------------------------------
 */
export default function GeneratedScreen() {
  const insets = useSafeAreaInsets();
  const router = useRouter();
  const { authToken, useMockData, playSong, currentTrack } = useMobilePlayerStore();

  const [songs, setSongs] = useState<Song[]>([]);
  const [jobs, setJobs] = useState<GeneratedJob[]>([]);
  const [quota, setQuota] = useState<{ limit: number; remaining: number } | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadFeed = useCallback(async () => {
    try {
      const feed = await fetchGeneratedFeed(authToken);
      setSongs(feed.songs ?? []);
      setJobs(feed.jobs ?? []);
      if (typeof feed.limit === 'number' && typeof feed.remaining === 'number') {
        setQuota({ limit: feed.limit, remaining: feed.remaining });
      }
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load generated tracks.');
    } finally {
      setLoading(false);
    }
  }, [authToken]);

  useEffect(() => {
    loadFeed();
  }, [loadFeed, useMockData]);

  const hasActiveJobs = jobs.some((j) => j.status === 'pending' || j.status === 'processing');

  useEffect(() => {
    if (!hasActiveJobs) return;
    const id = setInterval(() => {
      loadFeed();
    }, 10_000);
    return () => clearInterval(id);
  }, [hasActiveJobs, loadFeed]);

  const onRefresh = async () => {
    setRefreshing(true);
    await loadFeed();
    setRefreshing(false);
  };

  const handlePlay = async (song: Song, index: number) => {
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
    await playSong(song, songs.slice(index + 1));
    router.push('/player');
  };

  return (
    <ScrollView
      style={styles.screen}
      contentContainerStyle={[
        styles.content,
        { paddingTop: insets.top + spacing.md, paddingBottom: insets.bottom + 156 },
      ]}
      showsVerticalScrollIndicator={false}
      refreshControl={
        <RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor={colors.accent} />
      }
    >
      <View style={styles.headerRow}>
        <Text style={styles.pageTitle}>Generated</Text>
        {quota && (
          <Text style={styles.quotaText}>
            {quota.limit - quota.remaining} / {quota.limit}
          </Text>
        )}
      </View>

      {loading ? (
        <View style={styles.skeletonGroup}>
          <View style={styles.skeletonRow} />
          <View style={styles.skeletonRow} />
          <View style={styles.skeletonRow} />
        </View>
      ) : error ? (
        <View style={styles.errorBox} accessibilityRole="alert">
          <AlertCircle size={18} color={colors.danger} />
          <Text style={styles.errorText}>{error}</Text>
          <PressableScale onPress={loadFeed} style={styles.retryBtn}>
            <Text style={styles.retryText}>Retry</Text>
          </PressableScale>
        </View>
      ) : songs.length === 0 && jobs.length === 0 ? (
        <View style={styles.emptyCard}>
          <Sparkles size={22} color={colors.accent} />
          <Text style={styles.emptyTitle}>No generated tracks yet</Text>
          <Text style={styles.emptyCopy}>
            Describe a mood in Explore and Stable Audio will render an offline lo-fi track here.
          </Text>
          <PressableScale
            onPress={() => router.push('/(tabs)/explore')}
            style={styles.emptyBtn}
          >
            <Text style={styles.emptyBtnText}>Generate a Lo-Fi Track</Text>
          </PressableScale>
        </View>
      ) : (
        <>
          {jobs.length > 0 && (
            <View style={styles.section}>
              <Text style={styles.sectionTitle}>Active Queue</Text>
              <View style={styles.list}>
                {jobs.map((job) => (
                  <View key={job.job_id} style={styles.jobRow}>
                    <View style={styles.jobMain}>
                      <Text style={styles.jobMood}>{job.mood}</Text>
                      {job.error ? (
                        <Text style={styles.jobError}>{job.error}</Text>
                      ) : job.duration_seconds ? (
                        <Text style={styles.jobDur}>{job.duration_seconds}s</Text>
                      ) : null}
                    </View>
                    <View
                      style={[
                        styles.statusPill,
                        job.status === 'processing' && styles.statusProcessing,
                        job.status === 'failed' && styles.statusFailed,
                      ]}
                    >
                      {job.status === 'failed' ? (
                        <AlertCircle size={12} color={colors.danger} />
                      ) : (
                        <Clock
                          size={12}
                          color={job.status === 'processing' ? colors.accent : colors.textMuted}
                        />
                      )}
                      <Text
                        style={[
                          styles.statusText,
                          job.status === 'processing' && styles.statusTextAccent,
                          job.status === 'failed' && styles.statusTextDanger,
                        ]}
                      >
                        {STATUS_LABEL[job.status]}
                      </Text>
                    </View>
                  </View>
                ))}
              </View>
            </View>
          )}

          {songs.length > 0 && (
            <View style={styles.section}>
              <Text style={styles.sectionTitle}>Completed Tracks</Text>
              <View style={styles.list}>
                {songs.map((song, idx) => {
                  const active = currentTrack?.song_id === song.song_id;
                  return (
                    <PressableScale
                      key={song.song_id}
                      onPress={() => handlePlay(song, idx)}
                      style={[styles.songRow, active && styles.songRowActive]}
                      accessibilityLabel={`Play ${song.title}`}
                    >
                      <TrackArtwork song={song} size={50} borderRadius={radii.sm} />
                      <View style={styles.songMeta}>
                        <View style={styles.songTitleRow}>
                          <Text style={styles.songTitle} numberOfLines={1}>
                            {song.title}
                          </Text>
                          <AiBadge compact />
                        </View>
                        <Text style={styles.songPrompt} numberOfLines={1}>
                          {song.meta.generation_mood ?? 'Sniffle AI'}
                        </Text>
                      </View>
                      <Text style={styles.songDur}>
                        {formatDuration(song.meta.duration)}
                      </Text>
                    </PressableScale>
                  );
                })}
              </View>
            </View>
          )}
        </>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: colors.bg,
  },
  content: {
    paddingHorizontal: spacing.lg,
    gap: spacing.xl,
  },
  headerRow: {
    flexDirection: 'row',
    alignItems: 'baseline',
    justifyContent: 'space-between',
  },
  pageTitle: {
    color: colors.text,
    fontSize: 28,
    fontWeight: '700',
    letterSpacing: -0.5,
  },
  quotaText: {
    color: colors.textMuted,
    fontSize: 13,
    fontWeight: '600',
    fontVariant: ['tabular-nums'],
  },
  section: {
    gap: spacing.md,
  },
  sectionTitle: {
    color: colors.textMuted,
    fontSize: 14,
    fontWeight: '600',
  },
  list: {
    gap: spacing.sm,
  },
  jobRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radii.md,
    padding: spacing.md,
  },
  jobMain: {
    flex: 1,
    gap: 3,
  },
  jobMood: {
    color: colors.text,
    fontSize: 14,
    fontWeight: '500',
  },
  jobDur: {
    color: colors.textMuted,
    fontSize: 12,
    fontVariant: ['tabular-nums'],
  },
  jobError: {
    color: colors.danger,
    fontSize: 12,
  },
  statusPill: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
    paddingHorizontal: 10,
    paddingVertical: 5,
    borderRadius: radii.pill,
    backgroundColor: colors.surface2,
    borderWidth: 1,
    borderColor: colors.border,
  },
  statusProcessing: {
    backgroundColor: colors.accentBg,
    borderColor: colors.accentBorder,
  },
  statusFailed: {
    backgroundColor: colors.dangerBg,
    borderColor: 'rgba(239, 68, 68, 0.35)',
  },
  statusText: {
    color: colors.textMuted,
    fontSize: 12,
    fontWeight: '600',
  },
  statusTextAccent: {
    color: colors.accent,
  },
  statusTextDanger: {
    color: colors.danger,
  },
  songRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radii.md,
    padding: spacing.sm,
  },
  songRowActive: {
    borderColor: colors.accentBorder,
  },
  songMeta: {
    flex: 1,
    minWidth: 0,
    gap: 3,
  },
  songTitleRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  songTitle: {
    color: colors.text,
    fontSize: 15,
    fontWeight: '600',
    flexShrink: 1,
  },
  songPrompt: {
    color: colors.textMuted,
    fontSize: 12,
  },
  songDur: {
    color: colors.textMuted,
    fontSize: 12,
    fontVariant: ['tabular-nums'],
    paddingRight: 4,
  },
  skeletonGroup: {
    gap: spacing.sm,
  },
  skeletonRow: {
    height: 62,
    borderRadius: radii.md,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
  },
  errorBox: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    padding: spacing.md,
    borderRadius: radii.md,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: 'rgba(239, 68, 68, 0.35)',
  },
  errorText: {
    flex: 1,
    color: colors.text,
    fontSize: 13,
  },
  retryBtn: {
    paddingHorizontal: 12,
    paddingVertical: 8,
    borderRadius: radii.sm,
    backgroundColor: colors.surface2,
  },
  retryText: {
    color: colors.text,
    fontSize: 13,
    fontWeight: '600',
  },
  emptyCard: {
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radii.lg,
    padding: spacing.xl,
    gap: spacing.md,
    alignItems: 'flex-start',
  },
  emptyTitle: {
    color: colors.text,
    fontSize: 17,
    fontWeight: '700',
  },
  emptyCopy: {
    color: colors.textMuted,
    fontSize: 14,
    lineHeight: 20,
  },
  emptyBtn: {
    minHeight: MIN_TOUCH_TARGET,
    paddingHorizontal: spacing.lg,
    borderRadius: radii.md,
    backgroundColor: colors.accent,
    alignItems: 'center',
    justifyContent: 'center',
  },
  emptyBtnText: {
    color: colors.text,
    fontSize: 14,
    fontWeight: '600',
  },
});
