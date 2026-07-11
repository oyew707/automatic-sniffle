/**
 * -------------------------------------------------------
 * Tests for PlayerProvider and Accessor component and its context.
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { expect, jest, test, describe } from '@jest/globals';
import { renderHook, act } from "@testing-library/react";
import React from "react";
import { PlayerProvider } from "../src/context/PlayerProvider";
import { usePlayer } from "../src/context/PlayerAccessor";
import { TabKey } from "../src/types"; // Adjust the path as necessary


describe("PlayerProvider and Accessor Tests", () => {
  const wrapper = ({ children }: { children: React.ReactNode }) => (
    <PlayerProvider>
      {children}
    </PlayerProvider>
  );
  test("throws an error if usePlayer is used outside of PlayerProvider", () => {
    // Suppress console.error for the expected throw to keep test output clean
    const originalError = console.error;
    console.error = jest.fn();
    
    expect(() => renderHook(() => usePlayer())).toThrow(
      "usePlayer must be used within a PlayerProvider"
    );
    
    console.error = originalError;
  });

  test("provides the correct default values", () => {
    const { result } = renderHook(() => usePlayer(), { wrapper });
    
    expect(result.current.activeTab).toBe("songs");
    expect(result.current.nowPlaying).toBeNull();
  });

  test("updates the activeTab when setActiveTab is called", () => {
    const { result } = renderHook(() => usePlayer(), { wrapper });
    
    act(() => {
      // Assuming 'playlists' is a valid TabKey in your types
      result.current.setActiveTab("playlists" as TabKey); 
    });
    
    expect(result.current.activeTab).toBe("playlists");
  });

  test("updates nowPlaying and sets activeTab to 'songs' when playSong is called", () => {
    const { result } = renderHook(() => usePlayer(), { wrapper });
    
    // First, change the tab to something else to ensure playSong resets it
    act(() => {
      result.current.setActiveTab("playlists" as TabKey);
    });
    
    // Play a new song
    act(() => {
      result.current.playSong("song-123", "Midnight City");
    });
    
    expect(result.current.nowPlaying).toEqual({
      songId: "song-123",
      title: "Midnight City",
    });
    // activeTab should be reset back to "songs"
    expect(result.current.activeTab).toBe("songs");
  });

});