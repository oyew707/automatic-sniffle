/**
 * -------------------------------------------------------
 * Library Screen — Playlists, Liked Songs & Server Connection Switcher
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Imports
import { useState } from 'react';
import { Image, ScrollView, StyleSheet, Switch, Text, TextInput, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useRouter } from 'expo-router';
import * as Haptics from 'expo-haptics';
import { Heart, Server } from 'lucide-react-native';
import { AiBadge } from '../../src/components/AiBadge';
import { PressableScale } from '../../src/components/PressableScale';
import { TrackArtwork } from '../../src/components/TrackArtwork';
import { MOCK_PLAYLISTS, MOCK_SONGS } from '../../src/data/mockData';
import { useMobilePlayerStore } from '../../src/store/playerStore';
import { colors, MIN_TOUCH_TARGET, radii, spacing } from '../../src/theme/tokens';
import { formatDuration, isAiGeneratedSong } from '../../src/types';

/**
 * -------------------------------------------------------
 * Render the Library screen with playlists, liked songs, and server switcher.
 * -------------------------------------------------------
 * @returns Library tab screen (JSX.Element)
 * -------------------------------------------------------
 */
export default function LibraryScreen() {
  const insets = useSafeAreaInsets();
  const router = useRouter();
  const {
    likedSongIds,
    playSong,
    useMockData,
    setMockMode,
    apiBaseUrl,
    updateApiBaseUrl,
  } = useMobilePlayerStore();

  const [urlDraft, setUrlDraft] = useState(apiBaseUrl);
  const likedSongs = MOCK_SONGS.filter((s) => likedSongIds.includes(s.song_id));

  const handlePlayPlaylist = async (songIds: string[]) => {
    const tracks = MOCK_SONGS.filter((s) => songIds.includes(s.song_id));
    if (tracks.length === 0) return;
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
    await playSong(tracks[0], tracks.slice(1));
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
    >
      <Text style={styles.pageTitle}>Library</Text>

      {/* Playlists */}
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>Playlists</Text>
        <View style={styles.list}>
          {MOCK_PLAYLISTS.map((pl) => (
            <PressableScale
              key={pl.playlist_id}
              onPress={() => handlePlayPlaylist(pl.song_ids)}
              style={styles.row}
              accessibilityLabel={`Play playlist ${pl.name}`}
            >
              {pl.localCover ? (
                <Image source={pl.localCover} style={styles.thumb} resizeMode="cover" />
              ) : (
                <View style={styles.thumb} />
              )}
              <View style={styles.rowMeta}>
                <Text style={styles.rowTitle}>{pl.name}</Text>
                <Text style={styles.rowSub} numberOfLines={1}>
                  {pl.song_ids.length} tracks · {pl.description}
                </Text>
              </View>
            </PressableScale>
          ))}
        </View>
      </View>

      {/* Liked Songs */}
      <View style={styles.section}>
        <View style={styles.sectionHeader}>
          <Text style={styles.sectionTitle}>Liked Songs</Text>
          <Text style={styles.countText}>{likedSongs.length}</Text>
        </View>
        {likedSongs.length === 0 ? (
          <Text style={styles.emptyText}>Tap the heart on any track to save it here.</Text>
        ) : (
          <View style={styles.list}>
            {likedSongs.map((song, idx) => (
              <PressableScale
                key={song.song_id}
                onPress={async () => {
                  Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
                  await playSong(song, likedSongs.slice(idx + 1));
                  router.push('/player');
                }}
                style={styles.row}
              >
                <TrackArtwork song={song} size={46} borderRadius={radii.sm} />
                <View style={styles.rowMeta}>
                  <View style={styles.titleRow}>
                    <Text style={styles.rowTitle} numberOfLines={1}>{song.title}</Text>
                    {isAiGeneratedSong(song) && <AiBadge compact />}
                  </View>
                  <Text style={styles.rowSub} numberOfLines={1}>
                    {song.artist_names.join(', ')}
                  </Text>
                </View>
                <Heart size={15} color={colors.like} fill={colors.like} />
                <Text style={styles.durText}>{formatDuration(song.meta.duration)}</Text>
              </PressableScale>
            ))}
          </View>
        )}
      </View>

      {/* Server Connection (clean flip from offline mock to live Raspberry Pi) */}
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>Server Connection</Text>
        <View style={styles.serverCard}>
          <View style={styles.serverRow}>
            <View style={styles.serverLabelWrap}>
              <Server size={16} color={colors.accent} />
              <View>
                <Text style={styles.rowTitle}>Offline Mock Mode</Text>
                <Text style={styles.rowSub}>
                  Turn off once your Raspberry Pi server is online
                </Text>
              </View>
            </View>
            <Switch
              value={useMockData}
              onValueChange={(v) => {
                Haptics.selectionAsync();
                setMockMode(v);
              }}
              trackColor={{ false: colors.surface2, true: colors.accent }}
              thumbColor={colors.text}
            />
          </View>

          <View style={styles.urlRow}>
            <TextInput
              style={styles.urlInput}
              value={urlDraft}
              onChangeText={setUrlDraft}
              placeholder="http://sniffle-pi.local:8000"
              placeholderTextColor={colors.textMuted}
              autoCapitalize="none"
              autoCorrect={false}
              keyboardType="url"
              accessibilityLabel="Raspberry Pi API base URL"
            />
            <PressableScale
              onPress={() => {
                Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
                updateApiBaseUrl(urlDraft.trim());
              }}
              style={styles.saveBtn}
            >
              <Text style={styles.saveBtnText}>Save</Text>
            </PressableScale>
          </View>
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
  pageTitle: {
    color: colors.text,
    fontSize: 28,
    fontWeight: '700',
    letterSpacing: -0.5,
  },
  section: {
    gap: spacing.md,
  },
  sectionHeader: {
    flexDirection: 'row',
    alignItems: 'baseline',
    justifyContent: 'space-between',
  },
  sectionTitle: {
    color: colors.text,
    fontSize: 18,
    fontWeight: '700',
    letterSpacing: -0.3,
  },
  countText: {
    color: colors.textMuted,
    fontSize: 13,
    fontVariant: ['tabular-nums'],
  },
  list: {
    gap: spacing.sm,
  },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radii.md,
    padding: spacing.sm,
  },
  thumb: {
    width: 48,
    height: 48,
    borderRadius: radii.sm,
    backgroundColor: colors.surface2,
  },
  rowMeta: {
    flex: 1,
    minWidth: 0,
    gap: 2,
  },
  titleRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  rowTitle: {
    color: colors.text,
    fontSize: 15,
    fontWeight: '600',
    flexShrink: 1,
  },
  rowSub: {
    color: colors.textMuted,
    fontSize: 12,
  },
  durText: {
    color: colors.textMuted,
    fontSize: 12,
    fontVariant: ['tabular-nums'],
    paddingRight: 4,
  },
  emptyText: {
    color: colors.textMuted,
    fontSize: 14,
  },
  serverCard: {
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radii.lg,
    padding: spacing.lg,
    gap: spacing.md,
  },
  serverRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: spacing.md,
  },
  serverLabelWrap: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    flex: 1,
  },
  urlRow: {
    flexDirection: 'row',
    gap: spacing.sm,
  },
  urlInput: {
    flex: 1,
    minHeight: MIN_TOUCH_TARGET,
    backgroundColor: colors.bg,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radii.sm,
    paddingHorizontal: spacing.md,
    color: colors.text,
    fontSize: 13,
  },
  saveBtn: {
    minHeight: MIN_TOUCH_TARGET,
    paddingHorizontal: spacing.lg,
    borderRadius: radii.sm,
    backgroundColor: colors.surface2,
    borderWidth: 1,
    borderColor: colors.border,
    alignItems: 'center',
    justifyContent: 'center',
  },
  saveBtnText: {
    color: colors.text,
    fontSize: 13,
    fontWeight: '600',
  },
});
