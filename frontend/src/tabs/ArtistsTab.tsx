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
import { getArtist, getArtistIndex, getArtistSongs } from '../api';
import type { Artist, Song } from '../types';

/**
 * -------------------------------------------------------
 * [Function Description]
 * -------------------------------------------------------
 * @param paramName - [parameter description and constraints]
 * @returns [return value name] - [return value description]
 * -------------------------------------------------------
 */
export function ArtistsTab() {
    const { playSong } = usePlayer();
    const [selectedId, setSelectedId] = useState<string | null>(null);
    const [loadedId, setLoadedId] = useState<string | null>(null);
    const [artist, setArtist] = useState<Artist | null>(null);
    const [songs, setSongs] = useState<Song[]>([]);
    const [error, setError] = useState<string | null>(null);

    if (selectedId !== loadedId) {
        setLoadedId(selectedId);
        setArtist(null);
        setSongs([]);
        setError(null);
    }

    useEffect(() => {
        if (!selectedId) {
            return;
        }
        let cancelled = false;

        Promise.all([getArtist(selectedId), getArtistSongs(selectedId)])
            .then(([artistData, songsData]) => {
                if (cancelled) return;
                setArtist(artistData);
                setSongs(songsData);
            })
            .catch((err) => {
                if (!cancelled) setError(err instanceof Error ? err.message : 'Failed to load artist');
            });

        return () => {
            cancelled = true;
        };
    }, [selectedId]);

    const res = (
        <div className="tab artists-tab">
            <SearchableList
                fetchIndex={getArtistIndex}
                onSelect={(entry) => setSelectedId(entry.person_id)}
                getLabel={(entry) => entry.name}
                searchField="name"
            />

            {selectedId && (
                <div className="detail-panel">
                    {error && <p className="list-status list-status--error">{error}</p>}
                    {artist && (
                            <h2>{artist.name}{artist.is_band ? ' (band)' : ''}</h2>
                    )}
                    <ul className="result-list">
                        {songs.map((song) => (
                            <li key={song.song_id} className="result-row" onClick={() => playSong(song, { kind: 'artist', artistId: selectedId, songs })}>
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