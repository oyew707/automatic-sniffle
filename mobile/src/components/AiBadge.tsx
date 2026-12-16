/**
 * -------------------------------------------------------
 * AI Generated Indicator Badge for Mobile Tracks & Player
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Imports
import { StyleSheet, Text, View } from 'react-native';
import { Sparkles } from 'lucide-react-native';
import { colors, radii } from '../theme/tokens';

interface AiBadgeProps {
  compact?: boolean;
}

/**
 * -------------------------------------------------------
 * Render the restrained AI Generated pill badge.
 * -------------------------------------------------------
 * @param props - optional compact size flag (AiBadgeProps)
 * @returns badge element (JSX.Element)
 * -------------------------------------------------------
 */
export function AiBadge({ compact = false }: AiBadgeProps) {
  return (
    <View
      style={[styles.badge, compact && styles.badgeCompact]}
      accessibilityLabel="AI Generated"
    >
      <Sparkles size={compact ? 10 : 12} color={colors.accent} strokeWidth={2} />
      <Text style={[styles.text, compact && styles.textCompact]}>
        {compact ? 'AI' : 'AI Generated'}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  badge: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    paddingHorizontal: 8,
    paddingVertical: 3,
    borderRadius: radii.pill,
    backgroundColor: colors.accentBg,
    borderWidth: 1,
    borderColor: colors.accentBorder,
    alignSelf: 'flex-start',
  },
  badgeCompact: {
    paddingHorizontal: 6,
    paddingVertical: 2,
  },
  text: {
    color: colors.accent,
    fontSize: 12,
    fontWeight: '600',
  },
  textCompact: {
    fontSize: 10,
  },
});
