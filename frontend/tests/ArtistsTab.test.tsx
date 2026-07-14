/**
 * -------------------------------------------------------
 * Artists Tab Component Tests
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { expect, jest, test, describe, beforeEach } from '@jest/globals';
import '@testing-library/jest-dom/jest-globals';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { ArtistsTab } from '../src/tabs/ArtistsTab'; 
import { usePlayer } from '../src/context/PlayerAccessor';
import { Artist, Song } from '../src/types';
import { getArtist, getArtistSongs } from '../src/api';

const mockgetArtist: jest.MockedFunction<typeof getArtist> = jest.fn();
const mockgetArtistSongs: jest.MockedFunction<typeof getArtistSongs> = jest.fn();

jest.mock('../src/context/PlayerAccessor', () => ({
    usePlayer: jest.fn(),
}));
jest.mock('../src/api', () => ({
    getArtist: jest.fn((artistId: string) => mockgetArtist(artistId)),
    getArtistSongs: jest.fn((artistId: string) => mockgetArtistSongs(artistId)),
}));
jest.mock('../src/components/searchableList', () => ({
    SearchableList: ({ onSelect }: { onSelect: (a: { person_id: string; name: string }) => void }) => (
        <button 
            data-testid="mock-search-list" 
            onClick={() => onSelect({ person_id: 'artist-1', name: 'The Beatles' })}
        >
            Select Artist
        </button>
    )
}));

describe('ArtistsTab Component', () => {
    const mockPlaySong = jest.fn();

    beforeEach(() => {
        jest.clearAllMocks();
        (usePlayer as jest.Mock).mockReturnValue({ playSong: mockPlaySong });
    });

    test('should render the SearchableList initially', () => {
        // Arrange
        
        // Act
        render(<ArtistsTab />);
        
        // Assert
        expect(screen.getByTestId('mock-search-list')).toBeInTheDocument();
    });

    test('should fetch and display artist details and songs when an artist is selected', async () => {
        // Arrange
        const mockArtist: Artist = { person_id: 'artist-1', name: 'The Beatles', is_band: true, username: 'thebeatles' };
        const mockSongs: Song[] = [
            { song_id: 's1', title: 'Hey Jude', artist_ids: ['artist-1'] },
            { song_id: 's2', title: 'Let It Be', artist_ids: ['artist-1'] }
        ];
        
        mockgetArtist.mockResolvedValueOnce(mockArtist);
        mockgetArtistSongs.mockResolvedValueOnce(mockSongs);
        render(<ArtistsTab />);

        // Act
        fireEvent.click(screen.getByTestId('mock-search-list'));

        // Assert
        await waitFor(() => {
            // Checks for the (band) string concatenation logic
            expect(screen.getByText('The Beatles (band)')).toBeInTheDocument(); 
        });
        expect(screen.getByText('Hey Jude')).toBeInTheDocument();
        expect(screen.getByText('Let It Be')).toBeInTheDocument();
    });

    test('should not display (band) if the artist is not a band', async () => {
        // Arrange
        const mockArtist: Artist = { name: 'John Doe', is_band: false, person_id: 'artist-2', username: 'johndoe' };
        mockgetArtist.mockResolvedValueOnce(mockArtist);
        mockgetArtistSongs.mockResolvedValueOnce([]);
        render(<ArtistsTab />);

        // Act
        fireEvent.click(screen.getByTestId('mock-search-list'));

        // Assert
        await waitFor(() => {
            expect(screen.getByText('John Doe')).toBeInTheDocument(); 
        });
        expect(screen.queryByText('John Doe (band)')).not.toBeInTheDocument();
    });

    test('should call playSong when a song is clicked', async () => {
        // Arrange
        const mockArtist: Artist = { name: 'The Beatles', is_band: true, person_id: 'artist-1', username: 'thebeatles' };
        const mockSongs: Song[] = [{ song_id: 's1', title: 'Hey Jude', artist_ids: ['artist-1'] }];
        
        mockgetArtist.mockResolvedValueOnce(mockArtist);
        mockgetArtistSongs.mockResolvedValueOnce(mockSongs);
        render(<ArtistsTab />);

        // Act
        fireEvent.click(screen.getByTestId('mock-search-list'));
        
        const songElement = await screen.findByText('Hey Jude');
        fireEvent.click(songElement);

        // Assert
        expect(mockPlaySong).toHaveBeenCalledWith(mockSongs[0], { kind: 'artist', artistId: mockArtist.person_id, songs: mockSongs });
    });

    test('should display an error message if fetching artist data fails', async () => {
        // Arrange
        mockgetArtist.mockRejectedValue(new Error('Failed to load artist data'));
        mockgetArtistSongs.mockResolvedValueOnce([]);
        render(<ArtistsTab />);

        // Act
        fireEvent.click(screen.getByTestId('mock-search-list'));

        // Assert
        const errorMessage = await screen.findByText('Failed to load artist data');
        expect(errorMessage).toBeInTheDocument();
        expect(errorMessage).toHaveClass('list-status--error');
    });
});