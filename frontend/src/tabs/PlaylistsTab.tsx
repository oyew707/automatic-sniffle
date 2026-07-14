/**
 * -------------------------------------------------------
 * [Program Description]
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { useEffect, useState } from 'react';
import { SearchableList } from '../components/searchableList';
import { usePlayer } from '../context/PlayerAccessor';
import { getPlaylist, getPlaylistIndex, getPlaylistSongs } from '../api';
import type { Playlist, Song } from '../types';

/**
 * -------------------------------------------------------
 * [Function Description]
 * -------------------------------------------------------
 * @returns [return value name] - [return value description]
 * -------------------------------------------------------
 */
export function PlaylistsTab() {
    const { playSong } = usePlayer();
    const [selectedId, setSelectedId] = useState<string | null>(null);
    const [loadedId, setLoadedId] = useState<string | null>(null);
    const [playlist, setPlaylist] = useState<Playlist | null>(null);
    const [songs, setSongs] = useState<Song[]>([]);
    const [error, setError] = useState<string | null>(null);

    if (selectedId !== loadedId) {
        setLoadedId(selectedId);
        setPlaylist(null);
        setSongs([]);
        setError(null);
    }

    useEffect(() => {
        if (!selectedId) return;
        let cancelled = false;

        Promise.all([getPlaylist(selectedId), getPlaylistSongs(selectedId)])
            .then(([playlistData, songsData]) => {
                if (cancelled) return;
                setPlaylist(playlistData);
                setSongs(songsData);
            })
            .catch((err) => {
                if (!cancelled) setError(err instanceof Error ? err.message : 'Failed to load playlist');
            });

        return () => {
            cancelled = true;
        };
    }, [selectedId]);

    const res = (
        <div className="tab playlists-tab">
            <SearchableList
                fetchIndex={getPlaylistIndex}
                onSelect={(entry) => setSelectedId(entry.playlist_id)}
                searchField="name"
                getLabel={(entry) => entry.name}
            />

            {selectedId && (
                <div className="detail-panel">
                    {error && <p className="list-status list-status--error">{error}</p>}
                    {playlist && (
                        <>
                            <h2>{playlist.name}</h2>
                            <p>{playlist.description}</p>
                        </>
                    )}
                    <ul className="result-list">
                        {songs.map((song) => (
                            <li key={song.song_id} className="result-row" onClick={() => selectedId && playSong(song, { kind: 'playlist', playlistId: selectedId, songs })}>
                                <div className="result-thumb">ART</div>
                                <div className="result-text">
                                    <span className="result-title">{song.title}</span>
                                </div>
                            </li>
                        ))}
                    </ul>
                </div>
            )}
        </div>
    );


    return res;
}