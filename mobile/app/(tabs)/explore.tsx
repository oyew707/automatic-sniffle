/**
 * -------------------------------------------------------
 * Explore Screen — Mood-based Stable Audio Generator & Genres
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Imports
import { useState } from 'react';
import {
  KeyboardAvoidingView,
  Platform,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useRouter } from 'expo-router';
import * as Haptics from 'expo-haptics';
import { AlertCircle, ArrowRight, CheckCircle2, Sparkles } from 'lucide-react-native';
import { requestSongGeneration } from '../../src/api/client';
import { PressableScale } from '../../src/components/PressableScale';
import { useMobilePlayerStore } from '../../src/store/playerStore';
import { colors, MIN_TOUCH_TARGET, radii, spacing } from '../../src/theme/tokens';

const DURATION_OPTIONS: Array<{ label: string; value: number | null }> = [
  { label: 'Auto', value: null },
  { label: '30s', value: 30 },
  { label: '45s', value: 45 },
  { label: '90s', value: 90 },
];

const GENRES = [
  { label: 'Lo-Fi', tint: '#8b5cf6' },
  { label: 'Jazz Hop', tint: '#a78bfa' },
  { label: 'Downtempo', tint: '#38bdf8' },
  { label: 'Ambient', tint: '#4ade80' },
  { label: 'Psychedelic Soul', tint: '#fb923c' },
  { label: 'Electronic', tint: '#ec4899' },
];

/**
 * -------------------------------------------------------
 * Render the Explore screen with mood-based AI generation and genres.
 * -------------------------------------------------------
 * @returns Explore tab screen (JSX.Element)
 * -------------------------------------------------------
 */
export default function ExploreScreen() {
  const insets = useSafeAreaInsets();
  const router = useRouter();
  const { authToken } = useMobilePlayerStore();

  const [mood, setMood] = useState('');
  const [durationSeconds, setDurationSeconds] = useState<number | null>(45);
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState<{ kind: 'success' | 'error'; text: string } | null>(null);

  const handleGenerate = async () => {
    const trimmed = mood.trim();
    if (!trimmed || submitting) return;

    setSubmitting(true);
    setFeedback(null);
    try {
      await requestSongGeneration(
        { mood: trimmed, duration_seconds: durationSeconds },
        authToken,
      );
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success);
      setMood('');
      setFeedback({
        kind: 'success',
        text: `Queued "${trimmed}" for Stable Audio generation.`,
      });
    } catch (err) {
      Haptics.notificationAsync(Haptics.NotificationFeedbackType.Error);
      setFeedback({
        kind: 'error',
        text: err instanceof Error ? err.message : 'Unable to queue generation.',
      });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <KeyboardAvoidingView
      style={styles.screen}
      behavior={Platform.OS === 'ios' ? 'padding' : undefined}
    >
      <ScrollView
        style={styles.screen}
        contentContainerStyle={[
          styles.content,
          { paddingTop: insets.top + spacing.md, paddingBottom: insets.bottom + 156 },
        ]}
        keyboardShouldPersistTaps="handled"
        showsVerticalScrollIndicator={false}
      >
        <Text style={styles.pageTitle}>Explore</Text>

        {/* Made For You — Mood Generator */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Made For You</Text>
          <View style={styles.generatorBox}>
            <View style={styles.inputRow}>
              <Sparkles size={18} color={colors.accent} strokeWidth={1.9} />
              <TextInput
                style={styles.input}
                placeholder="Describe a mood for offline lo-fi…"
                placeholderTextColor={colors.textMuted}
                value={mood}
                onChangeText={setMood}
                returnKeyType="send"
                onSubmitEditing={handleGenerate}
                editable={!submitting}
                accessibilityLabel="Mood prompt for AI music generation"
              />
            </View>

            <View style={styles.durationRow}>
              {DURATION_OPTIONS.map((opt) => {
                const selected = durationSeconds === opt.value;
                return (
                  <PressableScale
                    key={opt.label}
                    onPress={() => {
                      Haptics.selectionAsync();
                      setDurationSeconds(opt.value);
                    }}
                    style={[styles.chip, selected && styles.chipActive]}
                    accessibilityState={{ selected }}
                  >
                    <Text style={[styles.chipText, selected && styles.chipTextActive]}>
                      {opt.label}
                    </Text>
                  </PressableScale>
                );
              })}
            </View>

            <PressableScale
              onPress={handleGenerate}
              disabled={submitting || !mood.trim()}
              style={styles.generateBtn}
              accessibilityLabel="Generate AI track"
            >
              <Text style={styles.generateBtnText}>
                {submitting ? 'Queuing…' : 'Generate Track'}
              </Text>
            </PressableScale>
          </View>

          {feedback && (
            <View
              style={[
                styles.feedbackBanner,
                feedback.kind === 'error' ? styles.feedbackError : styles.feedbackSuccess,
              ]}
              accessibilityRole="alert"
            >
              {feedback.kind === 'success' ? (
                <CheckCircle2 size={16} color={colors.success} />
              ) : (
                <AlertCircle size={16} color={colors.danger} />
              )}
              <Text style={styles.feedbackText}>{feedback.text}</Text>
              {feedback.kind === 'success' && (
                <PressableScale
                  onPress={() => router.push('/(tabs)/generated')}
                  style={styles.feedbackCta}
                >
                  <Text style={styles.feedbackCtaText}>View</Text>
                  <ArrowRight size={13} color={colors.text} />
                </PressableScale>
              )}
            </View>
          )}
        </View>

        {/* Browse Genres */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Browse Genres</Text>
          <View style={styles.genreGrid}>
            {GENRES.map((g) => (
              <PressableScale
                key={g.label}
                onPress={() => {
                  Haptics.selectionAsync();
                  setMood(`${g.label.toLowerCase()} late-night instrumental`);
                }}
                style={styles.genreCard}
                accessibilityLabel={`Prefill ${g.label} mood`}
              >
                <View style={[styles.genreDot, { backgroundColor: g.tint }]} />
                <Text style={styles.genreLabel}>{g.label}</Text>
              </PressableScale>
            ))}
          </View>
        </View>
      </ScrollView>
    </KeyboardAvoidingView>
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
  sectionTitle: {
    color: colors.text,
    fontSize: 18,
    fontWeight: '700',
    letterSpacing: -0.3,
  },
  generatorBox: {
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radii.lg,
    padding: spacing.lg,
    gap: spacing.md,
  },
  inputRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    backgroundColor: colors.bg,
    borderWidth: 1,
    borderColor: colors.border,
    borderRadius: radii.md,
    paddingHorizontal: spacing.md,
    minHeight: MIN_TOUCH_TARGET,
  },
  input: {
    flex: 1,
    color: colors.text,
    fontSize: 15,
    paddingVertical: 10,
  },
  durationRow: {
    flexDirection: 'row',
    gap: spacing.sm,
  },
  chip: {
    paddingHorizontal: 14,
    paddingVertical: 8,
    borderRadius: radii.pill,
    backgroundColor: colors.surface2,
    borderWidth: 1,
    borderColor: colors.border,
  },
  chipActive: {
    backgroundColor: colors.accentBg,
    borderColor: colors.accent,
  },
  chipText: {
    color: colors.textMuted,
    fontSize: 13,
    fontWeight: '600',
    fontVariant: ['tabular-nums'],
  },
  chipTextActive: {
    color: colors.text,
  },
  generateBtn: {
    minHeight: MIN_TOUCH_TARGET,
    borderRadius: radii.md,
    backgroundColor: colors.accent,
    alignItems: 'center',
    justifyContent: 'center',
  },
  generateBtnText: {
    color: colors.text,
    fontSize: 15,
    fontWeight: '600',
  },
  feedbackBanner: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    padding: spacing.md,
    borderRadius: radii.md,
    backgroundColor: colors.surface,
    borderWidth: 1,
  },
  feedbackSuccess: {
    borderColor: 'rgba(34, 197, 94, 0.35)',
  },
  feedbackError: {
    borderColor: 'rgba(239, 68, 68, 0.4)',
  },
  feedbackText: {
    flex: 1,
    color: colors.text,
    fontSize: 13,
    lineHeight: 18,
  },
  feedbackCta: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 4,
    paddingHorizontal: 10,
    paddingVertical: 6,
    borderRadius: radii.sm,
    backgroundColor: colors.accentBg,
    borderWidth: 1,
    borderColor: colors.accent,
  },
  feedbackCtaText: {
    color: colors.text,
    fontSize: 12,
    fontWeight: '600',
  },
  genreGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: spacing.sm,
  },
  genreCard: {
    width: '48.5%',
    flexDirection: 'row',
    alignItems: 'center',
    gap: spacing.sm,
    padding: spacing.lg,
    borderRadius: radii.md,
    backgroundColor: colors.surface,
    borderWidth: 1,
    borderColor: colors.border,
  },
  genreDot: {
    width: 10,
    height: 10,
    borderRadius: radii.pill,
  },
  genreLabel: {
    color: colors.text,
    fontSize: 14,
    fontWeight: '600',
  },
});
