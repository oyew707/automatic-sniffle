/**
 * -------------------------------------------------------
 * [Program Description]
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import {
    useContext,
} from "react";
import { PlayerContext } from "./PlayerContext";

/**
 * -------------------------------------------------------
 * Access the PlayerContext to get the current active tab,
 * now playing song, and functions to update them.
 * -------------------------------------------------------
 * @returns PlayerContextValue - The current state and functions of the player context
 * -------------------------------------------------------
 */
export function usePlayer() {
    const context = useContext(PlayerContext);
    if (!context) {
        throw new Error("usePlayer must be used within a PlayerProvider");
    }
    return context;
}
