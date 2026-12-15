# Sniffle iOS App (Expo / React Native + TypeScript)

Native iOS music streaming client for **Automatic Sniffle**, built with Expo Router `NativeTabs` (real iOS `UITabBarController` with iOS 26 Liquid Glass), Reanimated 4 + Gesture Handler, background/lock-screen audio (`expo-audio`), Clerk Expo auth, and Sniffle's Dark Zinc-950 (`#09090b`) + Violet-500 (`#8b5cf6`) design system.

## Features
- **Native Liquid Glass Tabs (`app/(tabs)/_layout.tsx`):** `Home`, `Explore`, `Generated`, and `Library` using SF Symbols and native `UITabBarController`.
- **Now Playing Sheet (`app/player.tsx`):** Rounded-square SVG progress ring around artwork, `AI Generated` badge + mood prompt caption, interactive Reanimated 4 waveform scrubber with haptics, transport controls, and "Next up" preview card.
- **Background & Lock-Screen Audio (`src/audio/audioService.ts`):** Configured with `UIBackgroundModes: ["audio"]`, 120fps ProMotion (`CADisableMinimumFrameDurationOnPhone: true`), HTTP Range (`206 Partial Content`) streaming with `?token=<jwt>`, and speculative next-track preloading.
- **Offline Mock Mode + 1-Tap Live Pi Flip:** Runs out of the box with realistic catalog + `Sniffle AI` lo-fi tracks and 3 bespoke Nano Banana 3 album covers (`assets/covers/`). Flip **Offline Mock Mode** off in the `Library` tab (or set `EXPO_PUBLIC_USE_MOCK_DATA=false` & `EXPO_PUBLIC_API_BASE_URL`) once your Raspberry Pi server is online.

## Getting Started

```bash
cd mobile
npx expo install
npx expo start
```

### Environment Variables (`.env`)
```bash
EXPO_PUBLIC_API_BASE_URL=http://sniffle-pi.local:8000
EXPO_PUBLIC_CLERK_PUBLISHABLE_KEY=pk_test_...
EXPO_PUBLIC_USE_MOCK_DATA=true
```
