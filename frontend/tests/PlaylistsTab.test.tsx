/**
 * -------------------------------------------------------
 * Playlists Tab Component Tests
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { expect, jest, test, describe, beforeEach } from '@jest/globals';
import '@testing-library/jest-dom/jest-globals';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { PlaylistsTab } from '../src/tabs/PlaylistsTab'; // Adjust import path
import { usePlayer } from '../src/context/PlayerAccessor';
import { Playlist, Song } from '../src/types';

// Constants
const mockgetPlaylist = jest.fn();
const mockgetPlaylistSongs = jest.fn();

jest.mock('../src/context/PlayerAccessor', () => ({
    usePlayer: jest.fn(),
}));
jest.mock('../src/api', () => ({
    getPlaylist: jest.fn((playlistId: string) => mockgetPlaylist(playlistId)),
    getPlaylistSongs: jest.fn((playlistId: string) => mockgetPlaylistSongs(playlistId)),
}));
jest.mock('../src/components/searchableList', () => ({
    SearchableList: ({ onSelect }: { onSelect: (playlist: { playlist_id: string; name: string }) => void }) => (
        <button 
            data-testid="mock-search-list" 
            onClick={() => onSelect({ playlist_id: 'playlist-1', name: 'Chill Vibes' })}
        >
            Select Playlist
        </button>
    )
}));


describe('PlaylistsTab Component', () => {
    const mockPlaySong = jest.fn();

    beforeEach(() => {
        jest.clearAllMocks();
        (usePlayer as jest.Mock).mockReturnValue({ playSong: mockPlaySong });
    });

    test('should render the SearchableList initially', () => {
        // Arrange
        
        // Act
        render(<PlaylistsTab />);
        
        // Assert
        expect(screen.getByTestId('mock-search-list')).toBeInTheDocument();
    });

    test('should fetch and display playlist details and songs when a playlist is selected', async () => {
        // Arrange
        const mockPlaylist: Playlist = {
            playlist_id: 'playlist-1',
            name: 'Chill Vibes',
            description: 'Relaxing tunes',
            user_ids: [],
            is_album: false,
        };
        const mockSongs: Song[] = [
            { song_id: 's1', title: 'Song One', artist_ids: [] },
            { song_id: 's2', title: 'Song Two', artist_ids: [] }
        ];
        
        mockgetPlaylist.mockReturnValue(mockPlaylist);
        mockgetPlaylistSongs.mockReturnValue(mockSongs);
        render(<PlaylistsTab />);

        // Act
        fireEvent.click(screen.getByTestId('mock-search-list'));

        // Assert
        await waitFor(() => {
            expect(screen.getByText('Chill Vibes')).toBeInTheDocument();
        });
        expect(screen.getByText('Relaxing tunes')).toBeInTheDocument();
        expect(screen.getByText('Song One')).toBeInTheDocument();
        expect(screen.getByText('Song Two')).toBeInTheDocument();
    });

    test('should call playSong when a song is clicked', async () => {
        // Arrange
        const mockPlaylist: Playlist = {
            playlist_id: 'playlist-1',
            name: 'Chill Vibes',
            description: 'Relaxing tunes',
            user_ids: [],
            is_album: false,
        };
        const mockSongs: Song[] = [{ song_id: 's1', title: 'Song One', artist_ids: [] }];

        mockgetPlaylist.mockReturnValue(mockPlaylist);
        mockgetPlaylistSongs.mockReturnValue(mockSongs);
        render(<PlaylistsTab />);

        // Act
        fireEvent.click(screen.getByTestId('mock-search-list'));
        
        const songElement = await screen.findByText('Song One');
        fireEvent.click(songElement);

        // Assert
        expect(mockPlaySong).toHaveBeenCalledWith(mockSongs[0], { kind: 'playlist', playlistId: mockPlaylist.playlist_id, songs: mockSongs });
    });

    test('should display an error message if fetching playlist data fails', async () => {
        // Arrange
        mockgetPlaylist.mockImplementation(() => Promise.reject(new Error('Network Error')));
        mockgetPlaylistSongs.mockReturnValue([]);
        render(<PlaylistsTab />);

        // Act
        fireEvent.click(screen.getByTestId('mock-search-list'));

        // Assert
        const errorMessage = await screen.findByText('Network Error');
        expect(errorMessage).toBeInTheDocument();
        expect(errorMessage).toHaveClass('list-status--error');
    });
});