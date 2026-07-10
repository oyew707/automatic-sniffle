/**
 * -------------------------------------------------------
 * [Program Description]
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import {
    useMemo,
    useState,
    type ReactNode,
} from "react";
import type { TabKey } from "../types";
import { PlayerContext } from "./PlayerContext";

interface NowPlaying {
    songId: string;
    title?: string;
}

interface PlayerContextValue {
    activeTab: TabKey;
    setActiveTab: (tab: TabKey) => void;
    nowPlaying: NowPlaying | null;
    playSong: (songId: string, title?: string) => void;
}

/**
 * -------------------------------------------------------
 * Provides the PlayerContext to its children, allowing them to access 
 * and update the current active tab and now playing song.
 * -------------------------------------------------------
 * @param children - The child components that will have access to the PlayerContext
 * @returns JSX.Element - The PlayerProvider component wrapping its children with the PlayerContext
 * -------------------------------------------------------
 */
export function PlayerProvider({ children }: { children: ReactNode }) {
    const [activeTab, setActiveTab] = useState<TabKey>("songs");
    const [nowPlaying, setNowPlaying] = useState<NowPlaying | null>(null);

    const value = useMemo<PlayerContextValue>(
        () => ({
            activeTab,
            setActiveTab,
            nowPlaying,
            playSong: (songId, title) => {
                setNowPlaying({ songId, title });
                setActiveTab("songs");
            },
        }),
        [activeTab, nowPlaying],
    );

    return (
        <PlayerContext.Provider value={value}>{children}</PlayerContext.Provider>
    );
}