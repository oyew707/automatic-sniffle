/**
 * -------------------------------------------------------
 * SongsTab Component
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { useEffect, useRef, useState } from 'react';
import AudioPlayer from 'react-h5-audio-player';
import 'react-h5-audio-player/lib/styles.css';
import { parseBlob } from 'music-metadata';
import { SearchableList } from '../components/searchableList';
import { usePlayer } from '../context/PlayerAccessor';
import { getSongIndex, getSongMetadata, streamUrl } from '../api';
import type { SongMetadata } from '../types';


/**
 * -------------------------------------------------------
 * [Function Description]
 * -------------------------------------------------------
 * @param paramName - [parameter description and constraints]
 * @returns [return value name] - [return value description]
 * -------------------------------------------------------
 */
export function SongsTab() {
    const { nowPlaying, playSong } = usePlayer();
    const [metadata, setMetadata] = useState<SongMetadata | null>(null);
    const [coverUrl, setCoverUrl] = useState<string | null>(null);
    const [loadError, setLoadError] = useState<string | null>(null);
    const coverUrlRef = useRef<string | null>(null);

    useEffect(() => {
        if (!nowPlaying) {
            return;
        }
        let cancelled = false;
        let officialCoverSet = false; // local flag, not state — coordinates the two racing fetches below

        if (coverUrlRef.current) {
            URL.revokeObjectURL(coverUrlRef.current);
            coverUrlRef.current = null;
            setCoverUrl(null);
        }
        getSongMetadata(nowPlaying.songId)
            .then((meta) => {
                if (cancelled) return;
                setMetadata(meta);
                if (meta.cover_art) {
                    if (coverUrlRef.current) {
                        URL.revokeObjectURL(coverUrlRef.current);
                        coverUrlRef.current = null;
                    }
                    officialCoverSet = true;
                    setCoverUrl(meta.cover_art);
                }
            })
            .catch((err) => {
                if (cancelled) return;
                console.error('Error loading song metadata:', err);
                setLoadError('Failed to load song metadata.');
            });

        fetch(streamUrl(nowPlaying.songId))
            .then((response) => response.blob())
            .then((blob) => parseBlob(blob))
            .then((parsed) => {
                if (cancelled || officialCoverSet) return;
                const picture = parsed.common.picture?.[0];
                if (picture) {
                    const url = URL.createObjectURL(
                        new Blob([new Uint8Array(picture.data)], { type: picture.format })
                    );
                    coverUrlRef.current = url;
                    setCoverUrl(url);
                }
            })
            .catch((err) => {
                if (cancelled) return;
                console.error('Error parsing embedded artwork:', err);
            });

        return () => {
            cancelled = true;
            if (coverUrlRef.current) {
                URL.revokeObjectURL(coverUrlRef.current);
                coverUrlRef.current = null;
            }
        };
    }, [nowPlaying]);

    useEffect(
        () => () => {
            if (coverUrlRef.current) URL.revokeObjectURL(coverUrlRef.current);
        },
        []
    );

    const res = (
        <div className="tab songs-tab">
            <SearchableList
                fetchIndex={getSongIndex}
                onSelect={(entry) => playSong(entry.song_id, entry.title)}
                getLabel={(entry) => entry.title}
                searchField="title"
            />

            {nowPlaying && (
                <div className="now-playing">
                    <div className="now-playing__header">
                        {coverUrl && (
                            <img
                                className="now-playing__cover"
                                src={coverUrl}
                                alt={nowPlaying.title ? `${nowPlaying.title} cover art` : 'Album cover'}
                            />
                        )}
                        <div>
                            <h2>{nowPlaying.title ?? 'Loading…'}</h2>
                            {metadata ? (
                                <p className="now-playing__tags">
                                    {metadata.genres ? metadata.genres.join(', ') : ''} · {metadata.explicit ? 'Explicit' : 'Clean'}
                                </p>
                            ) : loadError ? (
                                <p className="list-status list-status--error">{loadError}</p>
                            ) : (
                                <p className="list-status">Loading metadata…</p>
                            )}
                        </div>
                    </div>

                    <AudioPlayer
                        src={streamUrl(nowPlaying.songId)}
                        autoPlay
                        autoPlayAfterSrcChange
                        showSkipControls={false}
                    />
                </div>
            )}
        </div>
    );
    return res;
}