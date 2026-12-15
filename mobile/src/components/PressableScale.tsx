/**
 * -------------------------------------------------------
 * PressableScale — animate-expo press feedback primitive
 * -------------------------------------------------------
 * Gate: Tens of times/day -> near-imperceptible 120ms, scale 0.97
 * Tool: Reanimated CSS transition (UI thread, zero shared values)
 * Reduced motion: drops scale, keeps subtle opacity feedback
 */

import { useState, type ReactNode } from 'react';
import {
  Pressable,
  StyleSheet,
  type AccessibilityRole,
  type AccessibilityState,
  type Insets,
  type StyleProp,
  type ViewStyle,
} from 'react-native';
import Animated, { useReducedMotion } from 'react-native-reanimated';

interface PressableScaleProps {
  onPress?: () => void;
  disabled?: boolean;
  children: ReactNode;
  style?: StyleProp<ViewStyle>;
  hitSlop?: number | Insets;
  accessibilityLabel?: string;
  accessibilityRole?: AccessibilityRole;
  accessibilityState?: AccessibilityState;
}

export function PressableScale({
  onPress,
  disabled = false,
  children,
  style,
  hitSlop = 8,
  accessibilityLabel,
  accessibilityRole = 'button',
  accessibilityState,
}: PressableScaleProps) {
  const [pressed, setPressed] = useState(false);
  const reducedMotion = useReducedMotion();

  return (
    <Pressable
      onPress={onPress}
      disabled={disabled}
      onPressIn={() => setPressed(true)}
      onPressOut={() => setPressed(false)}
      hitSlop={hitSlop}
      pressRetentionOffset={16}
      accessibilityRole={accessibilityRole}
      accessibilityLabel={accessibilityLabel}
      accessibilityState={{ disabled, ...accessibilityState }}
    >
      <Animated.View
        style={[
          styles.base,
          style,
          pressed && !disabled && (reducedMotion ? styles.pressedReduced : styles.pressed),
          disabled && styles.disabled,
        ]}
      >
        {children}
      </Animated.View>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  base: {
    transform: [{ scale: 1 }],
    opacity: 1,
    transitionProperty: ['transform', 'opacity'],
    transitionDuration: '120ms',
    transitionTimingFunction: 'cubic-bezier(0.23, 1, 0.32, 1)',
  },
  pressed: {
    transform: [{ scale: 0.97 }],
    opacity: 0.92,
  },
  pressedReduced: {
    opacity: 0.78,
  },
  disabled: {
    opacity: 0.45,
  },
});
