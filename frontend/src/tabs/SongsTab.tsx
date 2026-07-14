/**
 * -------------------------------------------------------
 * SongsTab Component
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { SearchableList } from '../components/searchableList';
import { usePlayer } from '../context/PlayerAccessor';
import { getSongIndex } from '../api';


/**
 * -------------------------------------------------------
 * [Function Description]
 * -------------------------------------------------------
 * @param paramName - [parameter description and constraints]
 * @returns [return value name] - [return value description]
 * -------------------------------------------------------
 */
export function SongsTab() {
    const { playSong } = usePlayer();

    const res = (
        <div className="tab songs-tab">
            <SearchableList
                fetchIndex={getSongIndex}
                onSelect={(entry) => playSong(entry, { kind: 'catalog' })}
                getLabel={(entry) => entry.artist_names?.length ? `${entry.title} - ${entry.artist_names.join(', ')}` : entry.title}
                searchField="title"
            />
        </div>
    );
    return res;
}