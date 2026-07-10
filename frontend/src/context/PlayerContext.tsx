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
    createContext,
} from "react";
import type { TabKey } from "../types";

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
export const PlayerContext = createContext<PlayerContextValue | null>(null);