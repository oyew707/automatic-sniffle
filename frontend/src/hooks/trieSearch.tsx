/**
 * -------------------------------------------------------
 * Trie Search Hook
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { useMemo, useState } from 'react';
import TrieSearch from 'trie-search';

// Constants
const maxResults = 20;

/**
 * -------------------------------------------------------
 * Implementes a Trie Search hook for searching through a list of items based on specified key fields.
 * -------------------------------------------------------
 * @param paramName - [parameter description and constraints]
 * @returns [return value name] - [return value description]
 * -------------------------------------------------------
 */
export function useTrieSearch<T extends object>(items: T[], keyFields: string) {
    const [query, setQuery] = useState('');

    const trie = useMemo(() => {
        const search = new TrieSearch<T>(keyFields, { ignoreCase: true, min: 1 });
        search.addAll(items);
        return search;
    }, [items, keyFields]);

    const results = useMemo(() => {
        const results = query ? trie.search(query) : items;
        return results.slice(0, maxResults);
    }, [trie, query, items]);

    return { query, setQuery, results };
}