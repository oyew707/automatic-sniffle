/**
 * -------------------------------------------------------
 * Track Artwork Component with Local, Remote & Fallback States
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Imports
import { Image, StyleSheet, View } from 'react-native';
import { Music } from 'lucide-react-native';
import { colors, radii } from '../theme/tokens';
import type { Song } from '../types';

interface TrackArtworkProps {
  song: Song;
  size: number;
  borderRadius?: number;
}

/**
 * -------------------------------------------------------
 * Render local cover artwork, remote cover URL, or music icon fallback.
 * -------------------------------------------------------
 * @param props - song, pixel size, and optional border radius (TrackArtworkProps)
 * @returns artwork view or image (JSX.Element)
 * -------------------------------------------------------
 */
export function TrackArtwork({ song, size, borderRadius = radii.md }: TrackArtworkProps) {
  const remoteUri = song.meta?.cover_art;

  if (song.localCover) {
    return (
      <Image
        source={song.localCover}
        style={{ width: size, height: size, borderRadius, backgroundColor: colors.surface2 }}
        resizeMode="cover"
        accessibilityIgnoresInvertColors
      />
    );
  }

  if (remoteUri) {
    return (
      <Image
        source={{ uri: remoteUri }}
        style={{ width: size, height: size, borderRadius, backgroundColor: colors.surface2 }}
        resizeMode="cover"
        accessibilityIgnoresInvertColors
      />
    );
  }

  return (
    <View
      style={[
        styles.placeholder,
        { width: size, height: size, borderRadius },
      ]}
      accessibilityElementsHidden
    >
      <Music size={Math.round(size * 0.4)} color={colors.textMuted} strokeWidth={1.75} />
    </View>
  );
}

const styles = StyleSheet.create({
  placeholder: {
    backgroundColor: colors.surface2,
    alignItems: 'center',
    justifyContent: 'center',
  },
});
