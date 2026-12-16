/**
 * -------------------------------------------------------
 * Root Expo Router Layout (GestureHandler, SafeArea, ClerkProvider)
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Imports
import { useEffect } from 'react';
import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { GestureHandlerRootView } from 'react-native-gesture-handler';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import { useReducedMotion } from 'react-native-reanimated';
import { ClerkProvider, useAuth } from '@clerk/clerk-expo';
import { CLERK_PUBLISHABLE_KEY } from '../src/config/env';
import { tokenCache } from '../src/auth/tokenCache';
import { useMobilePlayerStore } from '../src/store/playerStore';
import { colors } from '../src/theme/tokens';

/**
 * -------------------------------------------------------
 * Sync the active Clerk session JWT into the mobile player Zustand store.
 * -------------------------------------------------------
 * @returns null
 * -------------------------------------------------------
 */
function ClerkTokenSync() {
  const { getToken, isSignedIn } = useAuth();
  const setAuthToken = useMobilePlayerStore((s) => s.setAuthToken);

  useEffect(() => {
    if (!isSignedIn) {
      setAuthToken(null);
      return;
    }
    let cancelled = false;
    getToken()
      .then((t) => {
        if (!cancelled) setAuthToken(t ?? null);
      })
      .catch(() => {
        if (!cancelled) setAuthToken(null);
      });
    return () => {
      cancelled = true;
    };
  }, [isSignedIn, getToken, setAuthToken]);

  return null;
}

/**
 * -------------------------------------------------------
 * Configure the root Expo Router Stack with reduced-motion transitions.
 * -------------------------------------------------------
 * @returns root navigation stack (JSX.Element)
 * -------------------------------------------------------
 */
function AppNavigator() {
  const reduced = useReducedMotion();

  return (
    <Stack
      screenOptions={{
        headerShown: false,
        contentStyle: { backgroundColor: colors.bg },
        animation: reduced ? 'fade' : 'default',
      }}
    >
      <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
      <Stack.Screen
        name="player"
        options={{
          presentation: 'modal',
          headerShown: false,
          contentStyle: { backgroundColor: colors.bg },
        }}
      />
    </Stack>
  );
}

/**
 * -------------------------------------------------------
 * Root Expo Router layout wrapping GestureHandler, SafeArea, and ClerkProvider.
 * -------------------------------------------------------
 * @returns root application tree (JSX.Element)
 * -------------------------------------------------------
 */
export default function RootLayout() {
  const content = (
    <GestureHandlerRootView style={{ flex: 1, backgroundColor: colors.bg }}>
      <SafeAreaProvider>
        <StatusBar style="light" />
        {CLERK_PUBLISHABLE_KEY ? <ClerkTokenSync /> : null}
        <AppNavigator />
      </SafeAreaProvider>
    </GestureHandlerRootView>
  );

  if (CLERK_PUBLISHABLE_KEY) {
    return (
      <ClerkProvider publishableKey={CLERK_PUBLISHABLE_KEY} tokenCache={tokenCache}>
        {content}
      </ClerkProvider>
    );
  }

  return content;
}
