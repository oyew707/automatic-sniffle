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
    useRef,
    useEffect,
    type ReactNode,
} from "react";
import type { Song, SongIndexEntry, TabKey } from "../types";
import { PlayerContext } from "./PlayerContext";
import { getRecommendations, getSongIndex } from "../api";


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
    const [nowPlaying, setNowPlaying] = useState<Song | null>(null);
    const [queue, setQueue] = useState<Song[]>([]);
    const [history, setHistory] = useState<Song[]>([]);
    const [songIndex, setSongIndex] = useState<SongIndexEntry[]>([]);

    useEffect(() => {
        let cancelled = false;
        getSongIndex()
            .then((data) => { if (!cancelled) setSongIndex(data); })
            .catch((err) => console.error('Failed to load song index', err));
        return () => { cancelled = true; };
    }, []);

    const recommendationRequestId = useRef(0);
    const songById = useMemo(
        () => new Map(songIndex.map((s) => [s.song_id, s])),
        [songIndex]
    );

    const value = useMemo<PlayerContextValue>(
        () => ({
            activeTab,
            setActiveTab,
            nowPlaying,
            queue,
            history,
            playSong: (song, source) => {
                async function buildCatalogQueue(seedIds: string[]): Promise<Song[]> {
                    const res = await getRecommendations(seedIds);
                    const ids = res.recommendations;
                    return ids.map((id) => songById.get(id)).filter((s): s is SongIndexEntry => Boolean(s));
                }
                if (nowPlaying) {
                    setHistory((prev) => (nowPlaying ? [...prev, nowPlaying] : prev));
                }
                if (source.kind === "artist" || source.kind === "playlist") {
                    const idx = source.songs.findIndex((s) => s.song_id === song.song_id);
                    const upcoming = idx === -1 ? [] : source.songs.slice(idx + 1);
                    setQueue(upcoming);
                } else {
                    const requestId = ++recommendationRequestId.current;
                    buildCatalogQueue([song.song_id])
                        .then((newQueue) => {
                            if (requestId === recommendationRequestId.current) {
                                setQueue(newQueue);
                            }
                        })
                        .catch((err) => console.error('Failed to build catalog queue', err));
                }
                setNowPlaying(song);
            },
            playNext: () => {
                if (queue.length === 0) {
                    return;
                }
                if (nowPlaying) {
                    setHistory((prev) => (nowPlaying ? [...prev, nowPlaying] : prev));
                }
                const [nextSong, ...rest] = queue;
                setNowPlaying(nextSong);
                setQueue(rest);
            },
            playPrevious: () => {
                if (history.length === 0) {
                    return;
                }
                const prev = history[history.length - 1];
                setHistory(history.slice(0, history.length - 1));

                if (nowPlaying) {
                    setQueue([nowPlaying, ...queue]);
                }
                setNowPlaying(prev);
            },
            canPlayNext: queue.length > 0,
            canPlayPrevious: history.length > 0,
        }),
        [activeTab, nowPlaying, queue, history, songById],
    );

    return (
        <PlayerContext.Provider value={value}>{children}</PlayerContext.Provider>
    );
}