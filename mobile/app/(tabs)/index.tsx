/**
 * -------------------------------------------------------
 * Home Screen — Greeting, Recently Played, Trending Now, Songs of the Week
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Imports
import { useEffect, useState } from 'react';
import {
  Image,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useRouter } from 'expo-router';
import * as Haptics from 'expo-haptics';
import { Pause, Play, Sparkles } from 'lucide-react-native';
import { fetchCatalogSongs } from '../../src/api/client';
import { AiBadge } from '../../src/components/AiBadge';
import { PressableScale } from '../../src/components/PressableScale';
import { TrackArtwork } from '../../src/components/TrackArtwork';
import { MOCK_SONGS } from '../../src/data/mockData';
import { useMobilePlayerStore } from '../../src/store/playerStore';
import { colors, MIN_TOUCH_TARGET, radii, spacing } from '../../src/theme/tokens';
import { formatDuration, isAiGeneratedSong, type Song } from '../../src/types';

// eslint-disable-next-line @typescript-eslint/no-require-imports
const SNIFFLE_LOGO = require('../../assets/automatic_sniffle.png');

/**
 * -------------------------------------------------------
 * Render the Home screen with greeting, Recently Played, Trending, and Weekly songs.
 * -------------------------------------------------------
 * @returns Home tab screen (JSX.Element)
 * -------------------------------------------------------
 */
export default function HomeScreen() {
  const insets = useSafeAreaInsets();
  const router = useRouter();
  const {
    currentTrack,
    isPlaying,
    position,
    duration,
    recentlyPlayed,
    authToken,
    useMockData,
    playSong,
    togglePlayPause,
  } = useMobilePlayerStore();

  const [catalog, setCatalog] = useState<Song[]>(MOCK_SONGS);
  const [refreshing, setRefreshing] = useState(false);

  const loadCatalog = async () => {
    try {
      const songs = await fetchCatalogSongs(authToken);
      if (songs.length > 0) setCatalog(songs);
    } catch {
      // Fall back to existing state if offline
    }
  };

  useEffect(() => {
    loadCatalog();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [useMockData, authToken]);

  const onRefresh = async () => {
    setRefreshing(true);
    await loadCatalog();
    setRefreshing(false);
  };

  const handlePlay = async (song: Song, list: Song[], openPlayer = false) => {
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
    const idx = list.findIndex((s) => s.song_id === song.song_id);
    const upcoming = idx >= 0 ? list.slice(idx + 1) : [];
    await playSong(song, upcoming);
    if (openPlayer) {
      router.push('/player');
    }
  };

  const recentFour = (recentlyPlayed.length > 0 ? recentlyPlayed : catalog).slice(0, 4);
  const trending = catalog.slice(0, 5);
  const weekly = catalog.slice(0, 4);

  return (
    <ScrollView
      style={styles.screen}
      contentContainerStyle={[
        styles.content,
        { paddingTop: insets.top + spacing.md, paddingBottom: insets.bottom + 156 },
      ]}
      showsVerticalScrollIndicator={false}
      refreshControl={
        <RefreshControl
          refreshing={refreshing}
          onRefresh={onRefresh}
          tintColor={colors.accent}
        />
      }
    >
      {/* Top Greeting Bar */}
      <View style={styles.header}>
        <View style={styles.headerLeft}>
          <Image source={SNIFFLE_LOGO} style={styles.avatar} resizeMode="contain" />
          <View>
            <Text style={styles.greeting}>Hi, Einstein!</Text>
            {useMockData && (
              <Text style={styles.modeCaption}>Offline Preview</Text>
            )}
          </View>
        </View>
        <PressableScale
          onPress={() => router.push('/(tabs)/explore')}
          style={styles.headerAction}
          accessibilityLabel="Generate AI track"
        >
          <Sparkles size={18} color={colors.accent} strokeWidth={1.9} />
        </PressableScale>
      </View>

      {/* Recently Played — 2-column compact tiles */}
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>Recently played</Text>
        <View style={styles.recentGrid}>
          {recentFour.map((song) => {
            const active = currentTrack?.song_id === song.song_id;
            return (
              <PressableScale
                key={song.song_id}
                onPress={() => handlePlay(song, recentFour)}
                style={[styles.recentTile, active && styles.recentTileActive]}
                accessibilityLabel={`Play ${song.title} by ${song.artist_names.join(', ')}`}
              >
                <TrackArtwork song={song} size={44} borderRadius={radii.sm} />
                <View style={styles.recentMeta}>
                  <Text style={styles.recentArtist} numberOfLines={1}>
                    {song.artist_names.join(', ')}
                  </Text>
                  <Text style={styles.recentTitle} numberOfLines={1}>
                    {song.title}
                  </Text>
                </View>
              </PressableScale>
            );
          })}
        </View>
      </View>

      {/* Trending Now — horizontal square cards with centered play overlay */}
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>Trending now</Text>
        <ScrollView
          horizontal
          showsHorizontalScrollIndicator={false}
          contentContainerStyle={styles.trendingRow}
        >
          {trending.map((song) => {
            const active = currentTrack?.song_id === song.song_id && isPlaying;
            return (
              <PressableScale
                key={song.song_id}
                onPress={() => handlePlay(song, trending, true)}
                style={styles.trendingCard}
                accessibilityLabel={`Play ${song.title}`}
              >
                <View style={styles.trendingArtWrap}>
                  <TrackArtwork song={song} size={136} borderRadius={radii.lg} />
                  <View style={styles.playOverlay} accessibilityElementsHidden>
                    {active ? (
                      <Pause size={18} color={colors.text} fill={colors.text} />
                    ) : (
                      <Play size={18} color={colors.text} fill={colors.text} style={{ marginLeft: 2 }} />
                    )}
                  </View>
                </View>
                <View style={styles.trendingTitleRow}>
                  <Text style={styles.trendingTitle} numberOfLines={1}>
                    {song.title}
                  </Text>
                </View>
                <Text style={styles.trendingArtist} numberOfLines={1}>
                  {song.artist_names.join(', ')}
                </Text>
              </PressableScale>
            );
          })}
        </ScrollView>
      </View>

      {/* Songs of the Week — ranked list with inline progress on active track */}
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>Songs of the week</Text>
        <View style={styles.weeklyList}>
          {weekly.map((song) => {
            const isCurrent = currentTrack?.song_id === song.song_id;
            const progressRatio =
              isCurrent && duration > 0 ? Math.min(1, Math.max(0, position / duration)) : 0;

            return (
              <PressableScale
                key={song.song_id}
                onPress={() =>
                  isCurrent ? togglePlayPause() : handlePlay(song, weekly, false)
                }
                style={[styles.weeklyRow, isCurrent && styles.weeklyRowActive]}
                accessibilityLabel={`${isCurrent && isPlaying ? 'Pause' : 'Play'} ${song.title}`}
              >
                <View style={styles.weeklyTop}>
                  <TrackArtwork song={song} size={46} borderRadius={radii.sm} />
                  <View style={styles.weeklyMeta}>
                    <Text style={styles.weeklyArtist} numberOfLines={1}>
                      {song.artist_names.join(', ')}
                    </Text>
                    <View style={styles.weeklyTitleRow}>
                      <Text style={styles.weeklyTitle} numberOfLines={1}>
                        {song.title}
                      </Text>
                      {isAiGeneratedSong(song) && <AiBadge compact />}
                    </View>
                  </View>

                  {isCurrent ? (
                    <View style={styles.weeklyPlayBtn}>
                      {isPlaying ? (
                        <Pause size={15} color={colors.text} fill={colors.text} />
                      ) : (
                        <Play size={15} color={colors.text} fill={colors.text} style={{ marginLeft: 2 }} />
                      )}
                    </View>
                  ) : song.weeklyGrowth ? (
                    <View style={styles.growthPill}>
                      <Text style={styles.growthText}>+{song.weeklyGrowth}%</Text>
                    </View>
                  ) : (
                    <Text style={styles.durationText}>
                      {formatDuration(song.meta.duration)}
                    </Text>
                  )}
                </View>

                {isCurrent && (
                  <View style={styles.inlineProgressWrap}>
                    <Text style={styles.inlineTime}>{formatDuration(position)}</Text>
                    <View style={styles.inlineBarTrack}>
                      <View
                        style={[
                          styles.inlineBarFill,
                          { width: `${Math.round(progressRatio * 100)}%` },
                        ]}
                      />
                    </View>
                    <Text style={styles.inlineTime}>{formatDuration(duration)}</Text>
                  </View>
                )}
              </PressableScale>
            );
          })}
        </View>
      </View>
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
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  headerLeft: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
  },
  avatar: {
    width: 40,
    height: 40,
    borderRadius: radii.pill,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
  },
  greeting: {
    color: colors.text,
    fontSize: 22,
    fontWeight: '700',
    letterSpacing: -0.4,
  },
  modeCaption: {
    color: colors.textMuted,
    fontSize: 12,
    marginTop: 1,
  },
  headerAction: {
    width: MIN_TOUCH_TARGET,
    height: MIN_TOUCH_TARGET,
    borderRadius: radii.pill,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
    alignItems: 'center',
    justifyContent: 'center',
  },
  section: {
    gap: spacing.md,
  },
  sectionTitle: {
    color: colors.text,
    fontSize: 18,
    fontWeight: '700',
    letterSpacing: -0.3,
  },
  recentGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: spacing.sm,
  },
  recentTile: {
    width: '48.5%',
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radii.md,
    padding: spacing.sm,
  },
  recentTileActive: {
    borderColor: colors.accentBorder,
    backgroundColor: colors.accentBg,
  },
  recentMeta: {
    flex: 1,
    minWidth: 0,
  },
  recentArtist: {
    color: colors.textMuted,
    fontSize: 11,
  },
  recentTitle: {
    color: colors.text,
    fontSize: 13,
    fontWeight: '600',
    marginTop: 2,
  },
  trendingRow: {
    gap: spacing.md,
    paddingRight: spacing.lg,
  },
  trendingCard: {
    width: 136,
    gap: 6,
  },
  trendingArtWrap: {
    position: 'relative',
    width: 136,
    height: 136,
  },
  playOverlay: {
    position: 'absolute',
    top: '50%',
    left: '50%',
    width: 40,
    height: 40,
    marginTop: -20,
    marginLeft: -20,
    borderRadius: radii.pill,
    backgroundColor: 'rgba(9, 9, 11, 0.72)',
    borderWidth: 1,
    borderColor: colors.borderStrong,
    alignItems: 'center',
    justifyContent: 'center',
  },
  trendingTitleRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    marginTop: 2,
  },
  trendingTitle: {
    color: colors.text,
    fontSize: 14,
    fontWeight: '600',
    flex: 1,
  },
  trendingArtist: {
    color: colors.textMuted,
    fontSize: 12,
  },
  weeklyList: {
    gap: spacing.sm,
  },
  weeklyRow: {
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radii.md,
    padding: spacing.md,
    gap: spacing.md,
  },
  weeklyRowActive: {
    borderColor: colors.accentBorder,
  },
  weeklyTop: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
  },
  weeklyMeta: {
    flex: 1,
    minWidth: 0,
    gap: 2,
  },
  weeklyArtist: {
    color: colors.textMuted,
    fontSize: 12,
  },
  weeklyTitleRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  weeklyTitle: {
    color: colors.text,
    fontSize: 15,
    fontWeight: '600',
    flexShrink: 1,
  },
  weeklyPlayBtn: {
    width: 34,
    height: 34,
    borderRadius: radii.pill,
    backgroundColor: colors.accent,
    alignItems: 'center',
    justifyContent: 'center',
  },
  growthPill: {
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: radii.pill,
    backgroundColor: colors.accentBg,
    borderWidth: 1,
    borderColor: colors.accentBorder,
  },
  growthText: {
    color: colors.accent,
    fontSize: 12,
    fontWeight: '600',
    fontVariant: ['tabular-nums'],
  },
  durationText: {
    color: colors.textMuted,
    fontSize: 12,
    fontVariant: ['tabular-nums'],
  },
  inlineProgressWrap: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
  },
  inlineTime: {
    color: colors.textMuted,
    fontSize: 11,
    fontVariant: ['tabular-nums'],
  },
  inlineBarTrack: {
    flex: 1,
    height: 3,
    borderRadius: radii.pill,
    backgroundColor: colors.surface2,
    overflow: 'hidden',
  },
  inlineBarFill: {
    height: '100%',
    backgroundColor: colors.accent,
    borderRadius: radii.pill,
  },
});
