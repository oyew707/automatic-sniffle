/**
 * -------------------------------------------------------
 * Interactive Waveform Scrubber (Reanimated 4 + Gesture Handler)
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Imports
import { useMemo, useState } from 'react';
import { StyleSheet, View, type LayoutChangeEvent } from 'react-native';
import { Gesture, GestureDetector } from 'react-native-gesture-handler';
import { useSharedValue } from 'react-native-reanimated';
import { scheduleOnRN } from 'react-native-worklets';
import * as Haptics from 'expo-haptics';
import { colors, MIN_TOUCH_TARGET, radii } from '../theme/tokens';

const DEFAULT_BARS = [
  0.22, 0.35, 0.58, 0.44, 0.72, 0.88, 0.61, 0.48, 0.79, 0.94,
  0.66, 0.52, 0.84, 0.76, 0.42, 0.68, 0.91, 0.57, 0.49, 0.73,
  0.82, 0.62, 0.38, 0.54, 0.77, 0.65, 0.46, 0.31, 0.48, 0.29,
];

interface WaveformScrubberProps {
  bars?: number[];
  progress: number; // 0..1
  duration: number;
  onSeek: (seconds: number) => void;
}

/**
 * -------------------------------------------------------
 * Render an interactive Reanimated 4 waveform timeline scrubber.
 * -------------------------------------------------------
 * @param props - waveform bars, progress ratio, duration, and seek callback (WaveformScrubberProps)
 * @returns scrubber view (JSX.Element)
 * -------------------------------------------------------
 */
export function WaveformScrubber({
  bars = DEFAULT_BARS,
  progress,
  duration,
  onSeek,
}: WaveformScrubberProps) {
  const [width, setWidth] = useState(300);
  const trackWidth = useSharedValue(300);
  const scrubRatio = useSharedValue(progress);
  const isScrubbing = useSharedValue(false);

  const handleLayout = (e: LayoutChangeEvent) => {
    const measured = e.nativeEvent.layout.width;
    if (measured > 0) {
      setWidth(measured);
      trackWidth.set(measured);
    }
  };

  const commitSeek = (ratio: number) => {
    Haptics.selectionAsync();
    onSeek(ratio * duration);
  };

  const gesture = useMemo(() => {
    const pan = Gesture.Pan()
      .activeOffsetX([-6, 6])
      .onStart((e) => {
        isScrubbing.set(true);
        const r = Math.max(0, Math.min(1, e.x / Math.max(1, trackWidth.get())));
        scrubRatio.set(r);
      })
      .onUpdate((e) => {
        const r = Math.max(0, Math.min(1, e.x / Math.max(1, trackWidth.get())));
        scrubRatio.set(r);
      })
      .onEnd((e) => {
        isScrubbing.set(false);
        const r = Math.max(0, Math.min(1, e.x / Math.max(1, trackWidth.get())));
        scrubRatio.set(r);
        scheduleOnRN(commitSeek, r);
      });

    const tap = Gesture.Tap().onEnd((e) => {
      const r = Math.max(0, Math.min(1, e.x / Math.max(1, trackWidth.get())));
      scrubRatio.set(r);
      scheduleOnRN(commitSeek, r);
    });

    return Gesture.Race(pan, tap);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [duration, onSeek]);

  const activeCount = Math.round(progress * bars.length);
  const barWidth = Math.max(3, Math.floor((width - (bars.length - 1) * 4) / bars.length));

  return (
    <GestureDetector gesture={gesture}>
      <View
        style={styles.container}
        onLayout={handleLayout}
        accessible
        accessibilityRole="adjustable"
        accessibilityLabel="Playback timeline scrubber"
      >
        <View style={styles.barsRow}>
          {bars.map((amp, i) => {
            const played = i < activeCount;
            const height = Math.max(6, Math.round(amp * 38));
            return (
              <View
                key={i}
                style={[
                  styles.bar,
                  {
                    width: barWidth,
                    height,
                    backgroundColor: played ? colors.accent : colors.surface2,
                  },
                ]}
              />
            );
          })}
        </View>
      </View>
    </GestureDetector>
  );
}

const styles = StyleSheet.create({
  container: {
    width: '100%',
    minHeight: MIN_TOUCH_TARGET,
    justifyContent: 'center',
  },
  barsRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    height: 40,
  },
  bar: {
    borderRadius: radii.pill,
  },
});
