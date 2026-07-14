/**
 * -------------------------------------------------------
 * Test File: frontend/tests/searchableList.test.tsx
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { jest, test, describe, beforeEach, expect } from '@jest/globals';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import '@testing-library/jest-dom/jest-globals';
import { SearchableList } from '../src/components/searchableList';
import { useTrieSearch } from '../src/hooks/trieSearch';
import { SongIndexEntry } from '../src/types';

// Constants

interface Props {
    fetchIndex: () => Promise<SongIndexEntry[]>;
    onSelect: (entry: SongIndexEntry) => void;
    getLabel: (entry: SongIndexEntry) => string;
    searchField: keyof SongIndexEntry & string;
    placeholder?: string;
}


const mockedUseTrieSearch = useTrieSearch as jest.Mock;

const SONGS: SongIndexEntry[] = [
    { song_id: "1", title: 'Bohemian Rhapsody', artist_ids: ['1'], artist_names: ['Queen'] },
    { song_id: "2", title: 'Stairway to Heaven', artist_ids: ['2'], artist_names: ['Led Zeppelin'] },
    { song_id: "3", title: 'Hotel California', artist_ids: ['3'], artist_names: ['Eagles'] },
];

const getLabel = (song: SongIndexEntry) => song.title;

const renderList = (overrides: Partial<Props> = {}) => {
    const props: Props = {
        fetchIndex: jest.fn().mockImplementation(() => { return Promise.resolve(SONGS); }) as jest.MockedFunction<() => Promise<SongIndexEntry[]>>,
        onSelect: jest.fn(),
        getLabel,
        searchField: 'title',
        ...overrides,
    };
    return { ...render(<SearchableList<SongIndexEntry> {...props} />), props };
};

jest.mock('../src/hooks/trieSearch', () => ({
    useTrieSearch: jest.fn(),
}));


describe('SearchableList Component', () => {
    beforeEach(() => {
        jest.clearAllMocks();
        // Sensible default so tests that don't care about search behavior still work
        mockedUseTrieSearch.mockReturnValue({
            query: '',
            setQuery: jest.fn(),
            results: [],
        });
    });

    describe('loading state', () => {
        test('shows a loading indicator while fetchIndex is pending', () => {
            // Arrange
            const pendingFetch = jest.fn(() => new Promise<SongIndexEntry[]>(() => { })); // never resolves

            // Act
            render(
                <SearchableList<SongIndexEntry>
                    fetchIndex={pendingFetch}
                    onSelect={jest.fn()}
                    getLabel={getLabel}
                    searchField="title"
                />
            );

            // Assert
            expect(screen.getByText('Loading...')).toBeInTheDocument();
            expect(screen.queryByRole('list')).not.toBeInTheDocument();
        });

        test('calls fetchIndex exactly once on mount', () => {
            // Arrange
            const fetchIndex = jest.fn().mockImplementation(() => { return Promise.resolve(SONGS); }) as jest.MockedFunction<() => Promise<SongIndexEntry[]>>;

            // Act
            render(
                <SearchableList<SongIndexEntry>
                    fetchIndex={fetchIndex}
                    onSelect={jest.fn()}
                    getLabel={getLabel}
                    searchField="title"
                />
            )

            // Assert
            expect(fetchIndex).toHaveBeenCalledTimes(1);
        });
    });

    describe('error state', () => {
        test('shows the error message when fetchIndex rejects with an Error', async () => {
            // Arrange
            const fetchIndex = jest.fn().mockImplementationOnce(() => Promise.reject(new Error('Network down'))) as jest.MockedFunction<() => Promise<SongIndexEntry[]>>;

            // Act
            render(
                <SearchableList<SongIndexEntry>
                    fetchIndex={fetchIndex} 
                    onSelect={jest.fn()}
                    getLabel={getLabel}
                    searchField="title"
                />
            );

            // Assert
            expect(await screen.findByText('Network down')).toBeInTheDocument();
            expect(screen.queryByText('Loading...')).not.toBeInTheDocument();
        });

        test('shows a fallback message when fetchIndex rejects with a non-Error value', async () => {
            // Arrange
            const fetchIndex = jest.fn().mockImplementationOnce(() =>Promise.reject('some string failure')) as jest.MockedFunction<() => Promise<SongIndexEntry[]>>;

            // Act
            render(
                <SearchableList<SongIndexEntry>
                    fetchIndex={fetchIndex}
                    onSelect={jest.fn()}
                    getLabel={getLabel}
                    searchField="title"
                />
            );

            // Assert
            expect(await screen.findByText('Failed to load')).toBeInTheDocument();
        });

        test('does not render the results list when there is an error', async () => {
            // Arrange
            const fetchIndex = jest.fn().mockImplementationOnce(() =>Promise.reject(new Error('boom'))) as jest.MockedFunction<() => Promise<SongIndexEntry[]>>;

            // Act
            render(
                <SearchableList<SongIndexEntry>
                    fetchIndex={fetchIndex}
                    onSelect={jest.fn()}
                    getLabel={getLabel}
                    searchField="title"
                />
            );
            await screen.findByText('boom');

            // Assert
            expect(screen.queryByRole('list')).not.toBeInTheDocument();
        });
    });

    describe('successful data load', () => {
        test('renders one result item per entry returned by the search hook', async () => {
            // Arrange
            mockedUseTrieSearch.mockReturnValue({ query: '', setQuery: jest.fn(), results: SONGS });

            // Act
            renderList();

            // Assert
            await waitFor(() => {
                expect(screen.getAllByRole('listitem')).toHaveLength(SONGS.length);
            });
            SONGS.forEach((song) => {
                expect(screen.getByText(song.title)).toBeInTheDocument();
            });
            expect(screen.getAllByText('ART')).toHaveLength(SONGS.length);
        });

        test('removes the loading indicator once data has loaded', async () => {
            // Arrange
            mockedUseTrieSearch.mockReturnValue({ query: '', setQuery: jest.fn(), results: SONGS });

            // Act
            renderList();

            // Assert
            await waitFor(() => {
                expect(screen.queryByText('Loading...')).not.toBeInTheDocument();
            });
        });

        test('renders an empty list with no errors when results is empty', async () => {
            // Arrange
            mockedUseTrieSearch.mockReturnValueOnce({ query: '', setQuery: jest.fn(), results: [] });
            const fetchIndex = jest.fn().mockImplementation(() => { return Promise.resolve([]); })  as jest.MockedFunction<() => Promise<SongIndexEntry[]>>;

            // Act
            render(
                <SearchableList<SongIndexEntry>
                    fetchIndex={fetchIndex}
                    onSelect={jest.fn()}
                    getLabel={getLabel}
                    searchField="title"
                />
            );
            await waitFor(() => expect(screen.queryByText('Loading...')).not.toBeInTheDocument());

            // Assert
            expect(screen.queryAllByRole('listitem')).toHaveLength(0);
        });

        test('passes the fetched items and searchField through to useTrieSearch', async () => {
            // Arrange
            const fetchIndex = jest.fn().mockImplementation(() => { return Promise.resolve(SONGS); })  as jest.MockedFunction<() => Promise<SongIndexEntry[]>>;

            // Act
            render(
                <SearchableList<SongIndexEntry>
                    fetchIndex={fetchIndex}
                    onSelect={jest.fn()}
                    getLabel={getLabel}
                    searchField="title"
                />
            );

            // Assert
            await waitFor(() => {
                expect(mockedUseTrieSearch).toHaveBeenLastCalledWith(SONGS, 'title');
            });
        });
    });

    describe('search input', () => {
        test('renders the default placeholder when none is provided', () => {
            // Arrange
            // (default beforeEach mock is sufficient; input renders unconditionally)

            // Act
            renderList();

            // Assert
            expect(screen.getByPlaceholderText('Search bar')).toBeInTheDocument();
        });

        test('renders a custom placeholder when provided', () => {
            // Arrange & Act
            renderList({ placeholder: 'Find a track...' });

            // Assert
            expect(screen.getByPlaceholderText('Find a track...')).toBeInTheDocument();
        });

        test('reflects the query value returned by the search hook', () => {
            // Arrange
            mockedUseTrieSearch.mockReturnValue({ query: 'stair', setQuery: jest.fn(), results: SONGS });

            // Act
            renderList();

            // Assert
            expect(screen.getByDisplayValue('stair')).toBeInTheDocument();
        });

        test('calls setQuery with the typed value when the user types', async () => {
            // Arrange
            const setQuery = jest.fn();
            mockedUseTrieSearch.mockReturnValue({ query: '', setQuery, results: SONGS });
            const user = userEvent.setup();
            renderList();
            const input = screen.getByPlaceholderText('Search bar');

            // Act
            await user.type(input, 'stair');

            // Assert
            expect(setQuery).toHaveBeenCalled();
            expect(setQuery).toHaveBeenLastCalledWith('r');
        });
    });

    describe('selecting a result', () => {
        test('calls onSelect with the clicked entry', async () => {
            // Arrange
            mockedUseTrieSearch.mockReturnValue({ query: '', setQuery: jest.fn(), results: SONGS });
            const onSelect = jest.fn();
            const user = userEvent.setup();
            renderList({ onSelect });
            const target = await screen.findByText('Hotel California');

            // Act
            await user.click(target);

            // Assert
            expect(onSelect).toHaveBeenCalledTimes(1);
            expect(onSelect).toHaveBeenCalledWith(SONGS[2]);
        });

        test('does not call onSelect until a result is clicked', async () => {
            // Arrange
            mockedUseTrieSearch.mockReturnValue({ query: '', setQuery: jest.fn(), results: SONGS });
            const onSelect = jest.fn();

            // Act
            renderList({ onSelect });
            await screen.findAllByRole('listitem');

            // Assert
            expect(onSelect).not.toHaveBeenCalled();
        });
    });

    describe('unmounting mid-fetch', () => {
        test('does not warn about state updates after unmount when fetchIndex resolves late', async () => {
            // Arrange
            let resolveFetch: (songs: SongIndexEntry[]) => void = () => { };
            const fetchIndex =  jest.fn(
                () =>
                    new Promise<SongIndexEntry[]>((resolve) => {
                        resolveFetch = resolve;
                    })
            );
            const consoleErrorSpy = jest.spyOn(console, 'error').mockImplementation(() => { });
            const { unmount } = render(
                <SearchableList<SongIndexEntry>
                    fetchIndex={fetchIndex}
                    onSelect={jest.fn()}
                    getLabel={getLabel}
                    searchField="title"
                />
            );

            // Act
            unmount();
            resolveFetch(SONGS);
            await Promise.resolve();
            await Promise.resolve();

            // Assert
            expect(consoleErrorSpy).not.toHaveBeenCalledWith(
                expect.stringContaining("Can't perform a React state update")
            );
            consoleErrorSpy.mockRestore();
        });
    });
});