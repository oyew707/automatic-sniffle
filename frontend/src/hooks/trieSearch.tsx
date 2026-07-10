/**
 * -------------------------------------------------------
 * [Program Description]
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { useMemo, useState } from 'react';
import TrieSearch from 'trie-search';



/**
 * -------------------------------------------------------
 * [Function Description]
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
        return query ? trie.search(query) : items;
    }, [trie, query, items]);

    return { query, setQuery, results };
}