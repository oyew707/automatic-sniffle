/**
 * -------------------------------------------------------
 * Songs Tab Component Tests
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { expect, jest, test, describe, beforeEach } from '@jest/globals';
import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import '@testing-library/jest-dom/jest-globals';
import { SongsTab } from '../src/tabs/SongsTab';
import { usePlayer } from '../src/context/PlayerAccessor';

declare module '@jest/expect' {
    interface Matchers<R> {
        toBeInTheDocument(): R;
    }
}

jest.mock('../src/components/searchableList', () => ({
    SearchableList: ({ onSelect }: { onSelect: (song: { song_id: string; title: string; artist_ids: string[] }) => void }) => (
        <div data-testid="searchable-list">
            <button onClick={() => onSelect({ song_id: 'song-123', title: 'Mock Song', artist_ids: ['artist-1'] })}>
                Select Song
            </button>
        </div>
    ),
}));

jest.mock('../src/context/PlayerAccessor', () => ({
    usePlayer: jest.fn(),
}));

describe('SongsTab Component', () => {
    beforeEach(() => {
        jest.clearAllMocks();
    });

    test('renders the searchable list', () => {
        (usePlayer as jest.Mock).mockReturnValue({ playSong: jest.fn() });

        render(<SongsTab />);

        expect(screen.getByTestId('searchable-list')).toBeInTheDocument();
    });

    test('calls playSong with a catalog source when a song is selected', () => {
        const mockPlaySong = jest.fn();
        (usePlayer as jest.Mock).mockReturnValue({ playSong: mockPlaySong });
        render(<SongsTab />);

        fireEvent.click(screen.getByText('Select Song'));

        expect(mockPlaySong).toHaveBeenCalledWith(
            { song_id: 'song-123', title: 'Mock Song', artist_ids: ['artist-1'] },
            { kind: 'catalog' }
        );
    });
});