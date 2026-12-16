/**
 * -------------------------------------------------------
 * Now Playing Modal Sheet — Progress Ring, AI Badge, Waveform & Next Up
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Imports
import { Share, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useRouter } from 'expo-router';
import * as Haptics from 'expo-haptics';
import Svg, { Rect } from 'react-native-svg';
import {
  ChevronDown,
  Heart,
  ListMusic,
  Pause,
  Play,
  Repeat,
  Repeat1,
  Share2,
  Shuffle,
  SkipBack,
  SkipForward,
} from 'lucide-react-native';
import { AiBadge } from '../src/components/AiBadge';
import { PressableScale } from '../src/components/PressableScale';
import { TrackArtwork } from '../src/components/TrackArtwork';
import { WaveformScrubber } from '../src/components/WaveformScrubber';
import { useMobilePlayerStore } from '../src/store/playerStore';
import { colors, MIN_TOUCH_TARGET, radii, spacing } from '../src/theme/tokens';
import { formatDuration, isAiGeneratedSong } from '../src/types';

const ART_SIZE = 236;
const RING_SIZE = 264;
const RING_STROKE = 3;
const RING_RADIUS = 30;
const RING_INNER = RING_SIZE - RING_STROKE;
const RING_PERIMETER = 4 * (RING_INNER - 2 * RING_RADIUS) + 2 * Math.PI * RING_RADIUS;

/**
 * -------------------------------------------------------
 * Render the Now Playing modal sheet with progress ring, waveform, and Next Up.
 * -------------------------------------------------------
 * @returns Now Playing modal screen (JSX.Element)
 * -------------------------------------------------------
 */
export default function PlayerScreen() {
  const insets = useSafeAreaInsets();
  const router = useRouter();
  const {
    currentTrack,
    queue,
    isPlaying,
    position,
    duration,
    shuffle,
    repeatMode,
    togglePlayPause,
    playNext,
    playPrevious,
    seekTo,
    toggleLike,
    isLiked,
    toggleShuffle,
    cycleRepeat,
    playSong,
  } = useMobilePlayerStore();

  if (!currentTrack) {
    return (
      <View style={[styles.screen, styles.emptyWrap]}>
        <Text style={styles.emptyText}>No track selected</Text>
      </View>
    );
  }

  const progress = duration > 0 ? Math.min(1, Math.max(0, position / duration)) : 0;
  const dashOffset = RING_PERIMETER * (1 - progress);
  const liked = isLiked(currentTrack.song_id);
  const nextTrack = queue[0];
  const aiTrack = isAiGeneratedSong(currentTrack);

  const handleShare = async () => {
    Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
    try {
      await Share.share({
        message: `Listening to "${currentTrack.title}" by ${currentTrack.artist_names.join(', ')} on Sniffle`,
      });
    } catch {
      // User cancelled share sheet
    }
  };

  return (
    <View
      style={[
        styles.screen,
        {
          paddingTop: insets.top + spacing.sm,
          paddingBottom: Math.max(insets.bottom, spacing.lg),
        },
      ]}
    >
      {/* Top Bar */}
      <View style={styles.topBar}>
        <PressableScale
          onPress={() => router.back()}
          style={styles.topBtn}
          accessibilityLabel="Close player"
        >
          <ChevronDown size={24} color={colors.text} />
        </PressableScale>

        <Text style={styles.topTitle}>Listening now</Text>

        <PressableScale
          onPress={() => router.back()}
          style={styles.topBtn}
          accessibilityLabel="Queue"
        >
          <ListMusic size={20} color={colors.textMuted} />
        </PressableScale>
      </View>

      {/* Album Art framed by rounded-square progress ring */}
      <View style={styles.artSection}>
        <View style={styles.ringWrap}>
          <Svg
            width={RING_SIZE}
            height={RING_SIZE}
            style={StyleSheet.absoluteFill}
            accessibilityElementsHidden
          >
            <Rect
              x={RING_STROKE / 2}
              y={RING_STROKE / 2}
              width={RING_INNER}
              height={RING_INNER}
              rx={RING_RADIUS}
              ry={RING_RADIUS}
              stroke={colors.surface2}
              strokeWidth={RING_STROKE}
              fill="none"
            />
            <Rect
              x={RING_STROKE / 2}
              y={RING_STROKE / 2}
              width={RING_INNER}
              height={RING_INNER}
              rx={RING_RADIUS}
              ry={RING_RADIUS}
              stroke={colors.accent}
              strokeWidth={RING_STROKE}
              strokeLinecap="round"
              strokeDasharray={RING_PERIMETER}
              strokeDashoffset={dashOffset}
              fill="none"
            />
          </Svg>
          <TrackArtwork song={currentTrack} size={ART_SIZE} borderRadius={radii.xl} />
        </View>

        <Text style={styles.elapsedTime}>{formatDuration(position)}</Text>
      </View>

      {/* Track Info + Like / Share */}
      <View style={styles.metaRow}>
        <PressableScale
          onPress={() => {
            Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
            toggleLike(currentTrack.song_id);
          }}
          style={styles.sideAction}
          accessibilityLabel={liked ? 'Unlike track' : 'Like track'}
        >
          <Heart
            size={22}
            color={liked ? colors.like : colors.textMuted}
            fill={liked ? colors.like : 'none'}
          />
        </PressableScale>

        <View style={styles.metaCenter}>
          <Text style={styles.title} numberOfLines={1}>
            {currentTrack.title}
          </Text>
          <Text style={styles.artist} numberOfLines={1}>
            {currentTrack.artist_names.join(', ')}
          </Text>
          {aiTrack && (
            <View style={styles.aiWrap}>
              <AiBadge />
            </View>
          )}
          {currentTrack.meta?.generation_mood ? (
            <Text style={styles.promptCaption} numberOfLines={1}>
              Prompt: {currentTrack.meta.generation_mood}
            </Text>
          ) : null}
        </View>

        <PressableScale
          onPress={handleShare}
          style={styles.sideAction}
          accessibilityLabel="Share track"
        >
          <Share2 size={20} color={colors.textMuted} />
        </PressableScale>
      </View>

      {/* Interactive Waveform Scrubber */}
      <View style={styles.waveformWrap}>
        <WaveformScrubber
          bars={currentTrack.waveform}
          progress={progress}
          duration={duration}
          onSeek={seekTo}
        />
        <View style={styles.timeRow}>
          <Text style={styles.timeLabel}>{formatDuration(position)}</Text>
          <Text style={styles.timeLabel}>{formatDuration(duration)}</Text>
        </View>
      </View>

      {/* Transport Controls */}
      <View style={styles.transportRow}>
        <PressableScale
          onPress={() => {
            Haptics.selectionAsync();
            toggleShuffle();
          }}
          style={styles.transportSide}
          accessibilityLabel="Toggle shuffle"
          accessibilityState={{ selected: shuffle }}
        >
          <Shuffle size={20} color={shuffle ? colors.accent : colors.textMuted} />
        </PressableScale>

        <PressableScale
          onPress={() => {
            Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
            playPrevious();
          }}
          style={styles.transportBtn}
          accessibilityLabel="Previous track"
        >
          <SkipBack size={24} color={colors.text} fill={colors.text} />
        </PressableScale>

        <PressableScale
          onPress={() => {
            Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium);
            togglePlayPause();
          }}
          style={styles.playMainBtn}
          accessibilityLabel={isPlaying ? 'Pause' : 'Play'}
        >
          {isPlaying ? (
            <Pause size={26} color={colors.text} fill={colors.text} />
          ) : (
            <Play size={26} color={colors.text} fill={colors.text} style={{ marginLeft: 3 }} />
          )}
        </PressableScale>

        <PressableScale
          onPress={() => {
            Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
            playNext();
          }}
          style={styles.transportBtn}
          accessibilityLabel="Next track"
        >
          <SkipForward size={24} color={colors.text} fill={colors.text} />
        </PressableScale>

        <PressableScale
          onPress={() => {
            Haptics.selectionAsync();
            cycleRepeat();
          }}
          style={styles.transportSide}
          accessibilityLabel={`Repeat mode: ${repeatMode}`}
          accessibilityState={{ selected: repeatMode !== 'off' }}
        >
          {repeatMode === 'one' ? (
            <Repeat1 size={20} color={colors.accent} />
          ) : (
            <Repeat size={20} color={repeatMode === 'all' ? colors.accent : colors.textMuted} />
          )}
        </PressableScale>
      </View>

      {/* Compact "Next up" Card */}
      {nextTrack && (
        <View style={styles.nextUpSection}>
          <Text style={styles.nextUpHeading}>Next up</Text>
          <PressableScale
            onPress={() => {
              Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light);
              playSong(nextTrack, queue.slice(1));
            }}
            style={styles.nextUpCard}
            accessibilityLabel={`Play next track ${nextTrack.title}`}
          >
            <TrackArtwork song={nextTrack} size={42} borderRadius={radii.sm} />
            <View style={styles.nextUpMeta}>
              <Text style={styles.nextUpArtist} numberOfLines={1}>
                {nextTrack.artist_names.join(', ')}
              </Text>
              <Text style={styles.nextUpTitle} numberOfLines={1}>
                {nextTrack.title}
              </Text>
            </View>
            <View style={styles.nextUpPlayIcon} accessibilityElementsHidden>
              <Play size={14} color={colors.text} fill={colors.text} style={{ marginLeft: 2 }} />
            </View>
          </PressableScale>
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: colors.bg,
    paddingHorizontal: spacing.xl,
    justifyContent: 'space-between',
  },
  emptyWrap: {
    alignItems: 'center',
    justifyContent: 'center',
  },
  emptyText: {
    color: colors.textMuted,
    fontSize: 15,
  },
  topBar: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  topBtn: {
    width: MIN_TOUCH_TARGET,
    height: MIN_TOUCH_TARGET,
    alignItems: 'center',
    justifyContent: 'center',
  },
  topTitle: {
    color: colors.textMuted,
    fontSize: 14,
    fontWeight: '600',
  },
  artSection: {
    alignItems: 'center',
    gap: spacing.md,
  },
  ringWrap: {
    width: RING_SIZE,
    height: RING_SIZE,
    alignItems: 'center',
    justifyContent: 'center',
  },
  elapsedTime: {
    color: colors.textMuted,
    fontSize: 12,
    fontWeight: '500',
    fontVariant: ['tabular-nums'],
  },
  metaRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
  },
  sideAction: {
    width: MIN_TOUCH_TARGET,
    height: MIN_TOUCH_TARGET,
    alignItems: 'center',
    justifyContent: 'center',
  },
  metaCenter: {
    flex: 1,
    alignItems: 'center',
    gap: 3,
  },
  title: {
    color: colors.text,
    fontSize: 21,
    fontWeight: '700',
    letterSpacing: -0.3,
    textAlign: 'center',
  },
  artist: {
    color: colors.textMuted,
    fontSize: 15,
    textAlign: 'center',
  },
  aiWrap: {
    marginTop: 4,
  },
  promptCaption: {
    color: colors.textMuted,
    fontSize: 12,
    marginTop: 2,
    textAlign: 'center',
  },
  waveformWrap: {
    gap: 4,
  },
  timeRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  timeLabel: {
    color: colors.textMuted,
    fontSize: 11,
    fontVariant: ['tabular-nums'],
  },
  transportRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingHorizontal: spacing.sm,
  },
  transportSide: {
    width: MIN_TOUCH_TARGET,
    height: MIN_TOUCH_TARGET,
    alignItems: 'center',
    justifyContent: 'center',
  },
  transportBtn: {
    width: MIN_TOUCH_TARGET,
    height: MIN_TOUCH_TARGET,
    alignItems: 'center',
    justifyContent: 'center',
  },
  playMainBtn: {
    width: 60,
    height: 60,
    borderRadius: radii.pill,
    backgroundColor: colors.accent,
    alignItems: 'center',
    justifyContent: 'center',
  },
  nextUpSection: {
    gap: spacing.sm,
  },
  nextUpHeading: {
    color: colors.textMuted,
    fontSize: 13,
    fontWeight: '600',
  },
  nextUpCard: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.md,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radii.md,
    padding: spacing.sm,
  },
  nextUpMeta: {
    flex: 1,
    minWidth: 0,
  },
  nextUpArtist: {
    color: colors.textMuted,
    fontSize: 11,
  },
  nextUpTitle: {
    color: colors.text,
    fontSize: 14,
    fontWeight: '600',
  },
  nextUpPlayIcon: {
    width: 32,
    height: 32,
    borderRadius: radii.pill,
    backgroundColor: colors.surface2,
    alignItems: 'center',
    justifyContent: 'center',
    marginRight: 4,
  },
});
