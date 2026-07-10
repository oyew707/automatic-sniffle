/**
 * -------------------------------------------------------
 * SearchableList Component for Artists, Songs, and Playlists
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { useEffect, useState } from 'react';
import { useTrieSearch } from '../hooks/trieSearch';


interface SearchableListProps<T> {
    fetchIndex: () => Promise<T[]>;
    onSelect: (entry: T) => void;
    getLabel: (entry: T) => string;
    searchField: keyof T & string;
    placeholder?: string;
}

/**
 * -------------------------------------------------------
 * Search Bar Component that fetches an index of items and allows the user to search through them.
 * -------------------------------------------------------
 * @param fetchIndex - A function that fetches the index of items to be searched
 * @param onSelect - A callback function that is called when an item is selected from the search results
 * @param getLabel - A function that returns the display label for each item in the search results
 * @param searchField - The key of the item object to be used for searching
 * @param placeholder - An optional placeholder text for the search input field
 * @returns JSX.Element - The SearchableList component rendering the search bar and results
 * -------------------------------------------------------
 */
export function SearchableList<T extends object>({ fetchIndex, onSelect, getLabel, searchField, placeholder = 'Search bar' }: SearchableListProps<T>) {
    const [items, setItems] = useState<T[]>([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        let cancelled = false;
        fetchIndex()
            .then((data) => {
                if (!cancelled) setItems(data);
            })
            .catch((err) => {
                if (!cancelled) setError(err instanceof Error ? err.message : 'Failed to load');
            })
            .finally(() => {
                if (!cancelled) setLoading(false);
            });
        return () => {
            cancelled = true;
        };
    }, [fetchIndex]);

    const { query, setQuery, results } = useTrieSearch(items, searchField);
    const res = (
        <div className="searchable-list">
            <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder={placeholder}
                className="search-bar"
            />
            {loading && <p>Loading...</p>}
            {error && <p className="error">{error}</p>}
            {!loading && !error && (
                <ul className="results-list">
                    {results.map((entry, index) => (
                        <li key={`${getLabel(entry)}-${index}`} onClick={() => onSelect(entry)} className="result-item">
                            <div className="result-thumb">ART</div>
                            <div className="result-text">
                                <span className="result-title">{getLabel(entry)}</span>
                            </div>
                        </li>
                    ))}
                </ul>
            )}
        </div>
    );
    return res;
}