/**
 * -------------------------------------------------------
 * Floating Glass Mini-Player Bar anchored above NativeTabs
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Imports
import { StyleSheet, Text, View } from 'react-native';
import { BlurView } from 'expo-blur';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useRouter } from 'expo-router';
import * as Haptics from 'expo-haptics';
import { Pause, Play, SkipForward } from 'lucide-react-native';
import { useMobilePlayerStore } from '../store/playerStore';
import { colors, MIN_TOUCH_TARGET, radii, spacing } from '../theme/tokens';
import { isAiGeneratedSong } from '../types';
import { AiBadge } from './AiBadge';
import { PressableScale } from './PressableScale';
import { TrackArtwork } from './TrackArtwork';

/**
 * -------------------------------------------------------
 * Render the floating glass mini-player bar above NativeTabs.
 * -------------------------------------------------------
 * @returns mini-player overlay or null (JSX.Element | null)
 * -------------------------------------------------------
 */
export function MiniPlayerBar() {
  const insets = useSafeAreaInsets();
  const router = useRouter();
  const { currentTrack, isPlaying, position, duration, togglePlayPause, playNext } =
    useMobilePlayerStore();

  if (!currentTrack) return null;

  const progressPct =
    duration > 0 ? Math.min(100, Math.max(0, (position / duration) * 100)) : 0;

  return (
    <View
      style={[styles.wrapper, { bottom: insets.bottom + 58 }]}
      pointerEvents="box-none"
    >
      <BlurView intensity={45} tint="dark" style={styles.blurCard}>
        <PressableScale
          onPress={() => router.push('/player')}
          style={styles.mainTap}
          accessibilityLabel={`Open Now Playing for ${currentTrack.title}`}
        >
          <TrackArtwork song={currentTrack} size={42} borderRadius={radii.sm} />
          <View style={styles.meta}>
            <View style={styles.titleRow}>
              <Text style={styles.title} numberOfLines={1}>
                {currentTrack.title}
              </Text>
              {isAiGeneratedSong(currentTrack) && <AiBadge compact />}
            </View>
            <Text style={styles.artist} numberOfLines={1}>
              {currentTrack.artist_names.join(', ')}
            </Text>
          </View>
        </PressableScale>

        <View style={styles.controls}>
          <PressableScale
            onPress={() => {
              Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
              togglePlayPause();
            }}
            style={styles.iconBtn}
            accessibilityLabel={isPlaying ? 'Pause' : 'Play'}
          >
            {isPlaying ? (
              <Pause size={19} color={colors.text} fill={colors.text} />
            ) : (
              <Play size={19} color={colors.text} fill={colors.text} style={{ marginLeft: 2 }} />
            )}
          </PressableScale>

          <PressableScale
            onPress={() => {
              Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
              playNext();
            }}
            style={styles.iconBtn}
            accessibilityLabel="Next track"
          >
            <SkipForward size={19} color={colors.text} />
          </PressableScale>
        </View>

        <View style={styles.progressTrack} accessibilityElementsHidden>
          <View style={[styles.progressFill, { width: `${progressPct}%` }]} />
        </View>
      </BlurView>
    </View>
  );
}

const styles = StyleSheet.create({
  wrapper: {
    position: 'absolute',
    left: spacing.md,
    right: spacing.md,
    zIndex: 20,
  },
  blurCard: {
    flexDirection: 'row',
    alignItems: 'center',
    borderRadius: radii.lg,
    overflow: 'hidden',
    backgroundColor: colors.glass,
    borderWidth: 1,
    borderColor: colors.borderStrong,
    paddingHorizontal: spacing.sm,
    paddingVertical: spacing.sm,
    gap: spacing.sm,
  },
  mainTap: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    minWidth: 0,
  },
  meta: {
    flex: 1,
    minWidth: 0,
  },
  titleRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  title: {
    color: colors.text,
    fontSize: 14,
    fontWeight: '600',
    flexShrink: 1,
  },
  artist: {
    color: colors.textMuted,
    fontSize: 12,
    marginTop: 1,
  },
  controls: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  iconBtn: {
    width: MIN_TOUCH_TARGET,
    height: MIN_TOUCH_TARGET,
    alignItems: 'center',
    justifyContent: 'center',
  },
  progressTrack: {
    position: 'absolute',
    left: 0,
    right: 0,
    bottom: 0,
    height: 2,
    backgroundColor: 'rgba(255, 255, 255, 0.08)',
  },
  progressFill: {
    height: '100%',
    backgroundColor: colors.accent,
  },
});
