/**
 * -------------------------------------------------------
 * Native iOS Liquid Glass Tab Bar (Expo Router NativeTabs)
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Imports
import { View, StyleSheet } from 'react-native';
import { NativeTabs, Icon, Label } from 'expo-router/unstable-native-tabs';
import { MiniPlayerBar } from '../../src/components/MiniPlayerBar';
import { colors } from '../../src/theme/tokens';

/**
 * -------------------------------------------------------
 * Render the native iOS Liquid Glass tab bar and floating MiniPlayerBar.
 * -------------------------------------------------------
 * @returns tabs layout container (JSX.Element)
 * -------------------------------------------------------
 */
export default function TabsLayout() {
  return (
    <View style={styles.root}>
      <NativeTabs
        tintColor={colors.accent}
        backgroundColor={colors.bg}
        minimizeBehavior="onScrollDown"
      >
        <NativeTabs.Trigger name="index">
          <Icon sf={{ default: 'house', selected: 'house.fill' }} />
          <Label>Home</Label>
        </NativeTabs.Trigger>

        <NativeTabs.Trigger name="explore">
          <Icon sf={{ default: 'sparkles', selected: 'sparkles' }} />
          <Label>Explore</Label>
        </NativeTabs.Trigger>

        <NativeTabs.Trigger name="generated">
          <Icon sf={{ default: 'waveform', selected: 'waveform' }} />
          <Label>Generated</Label>
        </NativeTabs.Trigger>

        <NativeTabs.Trigger name="library">
          <Icon sf={{ default: 'music.note.list', selected: 'music.note.list' }} />
          <Label>Library</Label>
        </NativeTabs.Trigger>
      </NativeTabs>

      {/* Floating glass mini-player anchored above the native tab bar */}
      <MiniPlayerBar />
    </View>
  );
}

const styles = StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: colors.bg,
  },
});
