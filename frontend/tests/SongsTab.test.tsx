/**
 * -------------------------------------------------------
 * Songs Tab Component Tests
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { expect, jest, test, describe, beforeAll, beforeEach } from '@jest/globals';
import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import '@testing-library/jest-dom/jest-globals';
import { SongsTab } from '../src/tabs/SongsTab';
import { usePlayer } from '../src/context/PlayerAccessor';
import { getSongIndex, getSongMetadata, streamUrl } from '../src/api';
import { parseBlob } from 'music-metadata';

let mockFetch: jest.MockedFunction<typeof fetch>;
const mockgetsong: jest.MockedFunction<typeof getSongMetadata>= jest.fn();
const mockgetSongsIndex: jest.MockedFunction<typeof getSongIndex> = jest.fn();
const mockstreamSong: jest.MockedFunction<typeof streamUrl> = jest.fn();

declare module '@jest/expect' {
    interface Matchers<R> {
        toBeInTheDocument(): R;
        toHaveClass(className: string): R;
        toHaveAttribute(attr: string, value?: string): R;
    }
}

// Mock dependencies
jest.mock('react-h5-audio-player', () => {
    return (props: { src?: string }) => <div data-testid="audio-player" data-src={props.src} />;
});

jest.mock('../src/components/searchableList', () => ({
    SearchableList: ({ onSelect }: { onSelect: (song: { song_id: string; title: string }) => void }) => (
        <div data-testid="searchable-list">
            <button onClick={() => onSelect({ song_id: 'song-123', title: 'Mock Song' })}>
                Select Song
            </button>
        </div>
    ),
}));

jest.mock('../src/context/PlayerAccessor', () => ({
    usePlayer: jest.fn(),
}));

jest.mock('../src/api', () => ({
    getSongIndex: jest.fn(() => mockgetSongsIndex()),
    getSongMetadata: jest.fn((songId: string) => mockgetsong(songId)),
    streamUrl: jest.fn((songId: string) => mockstreamSong(songId)),
}));

jest.mock('music-metadata', () => ({
    parseBlob: jest.fn(),
}), { virtual: true });

describe('SongsTab Component', () => {
    beforeAll(() => {
        // Mock URL methods which are not implemented in jsdom
        global.URL.createObjectURL = jest.fn(() => 'blob:mocked-url');
        global.URL.revokeObjectURL = jest.fn();
        mockFetch = jest.fn();
        global.fetch = mockFetch;
    });

    beforeEach(() => {
        jest.clearAllMocks();
        mockstreamSong.mockImplementation((id) => `https://mock-stream.com/${id}`);
    });

    test('renders the searchable list and hides the audio player when nothing is playing', () => {
        // Arrange[cite: 1]
        (usePlayer as jest.Mock).mockReturnValue({
            nowPlaying: null,
            playSong: jest.fn(),
        });

        // Act[cite: 1]
        render(<SongsTab />);

        // Assert[cite: 1]
        expect(screen.getByTestId('searchable-list')).toBeInTheDocument();
        expect(screen.queryByTestId('audio-player')).not.toBeInTheDocument();
        expect(screen.queryByText('Loading metadata…')).not.toBeInTheDocument();
    });

    test('calls playSong when a song is selected from the list', () => {
        // Arrange[cite: 1]
        const mockPlaySong = jest.fn();
        (usePlayer as jest.Mock).mockReturnValue({
            nowPlaying: null,
            playSong: mockPlaySong,
        });
        render(<SongsTab />);

        // Act[cite: 1]
        const selectButton = screen.getByText('Select Song');
        fireEvent.click(selectButton);

        // Assert[cite: 1]
        expect(mockPlaySong).toHaveBeenCalledWith({ song_id: 'song-123', title: 'Mock Song' }, { kind: 'catalog'});
    });
});