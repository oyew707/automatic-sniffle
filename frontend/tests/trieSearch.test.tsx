/**
 * -------------------------------------------------------
 * Test File: frontend/tests/trieSearch.test.tsx
 * Description: Unit tests for the Trie search functionality in the frontend.
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { expect, test, describe } from '@jest/globals';
import { renderHook, act } from '@testing-library/react';
import { useTrieSearch } from '../src/hooks/trieSearch';

describe('useTrieSearch Hook', () => {
    const mockItems = [
        { id: 1, name: 'Apple' },
        { id: 2, name: 'Banana' },
        { id: 3, name: 'Apricot' }
    ];
    const keyFields = 'name';

    test('Should handle an empty list correctly', () => {
        // Arrange
        const { result } = renderHook(() => useTrieSearch([], keyFields));

        // Act
        act(() => {
            result.current.setQuery('');
        });

        // Assert
        expect(result.current.results).toEqual([]);
        expect(result.current.query).toBe('');
    });

    test('Should return all items when query is empty', () => {
        // Arrange
        const { result } = renderHook(() => useTrieSearch(mockItems, keyFields));

        // Act
        act(() => {
            result.current.setQuery('');
        });

        // Assert
        expect(result.current.query).toBe('');
        expect(result.current.results).toEqual(mockItems);
    });

    test('should return filtered results when a query is provided', () => {
        // Arrange
        const { result } = renderHook(() => useTrieSearch(mockItems, keyFields));

        // Act
        act(() => {
            result.current.setQuery('ap');
        });

        // Assert
        expect(result.current.results).toHaveLength(2);
        expect(result.current.results).toEqual(
            expect.arrayContaining([
                expect.objectContaining({ name: 'Apple' }),
                expect.objectContaining({ name: 'Apricot' })
            ])
        );
    });

    test('should rebuild the trie when items change', () => {
        // Arrange
        const { result, rerender } = renderHook(
            ({ items, keys }) => useTrieSearch(items, keys),
            {
                initialProps: { items: mockItems, keys: keyFields }
            }
        );

        act(() => {
            result.current.setQuery('ban');
        });

        // Initially, it should only find 'Banana'
        expect(result.current.results).toEqual(expect.arrayContaining([
            expect.objectContaining({ id: 2, name: 'Banana' })
        ]));

        // Act
        const newItems = [
            { id: 2, name: 'Banana' },
            { id: 4, name: 'Bandana' }
        ];

        // Rerender the hook with the new items array
        rerender({ items: newItems, keys: keyFields });

        // Assert
        expect(result.current.results).toHaveLength(2);
        expect(result.current.results).toEqual(
            expect.arrayContaining([
                expect.objectContaining({ name: 'Banana' }),
                expect.objectContaining({ name: 'Bandana' })
            ])
        );
    });
});