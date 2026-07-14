/**
 * -------------------------------------------------------
 * 
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import {
    createContext,
} from "react";
import type { Song, TabKey } from "../types";

type PlaySource = 
| { kind: "artist"; artistId: string; songs: Song[] }
| { kind: "playlist"; playlistId: string; songs: Song[] }
| { kind: "catalog" };

interface PlayerContextValue {
    activeTab: TabKey;
    setActiveTab: (tab: TabKey) => void;
    nowPlaying: Song | null;
    queue: Song[];
    history: Song[];
    playSong: (song: Song, source: PlaySource) => void;
    playNext: () => void;
    playPrevious: () => void;

    canPlayNext: boolean;
    canPlayPrevious: boolean;
}
export const PlayerContext = createContext<PlayerContextValue | null>(null);