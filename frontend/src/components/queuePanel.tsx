/**
 * -------------------------------------------------------
 * Queue Side Panel — slide-in, drag-and-drop reorder
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports
import { createPortal } from 'react-dom';
import { motion, AnimatePresence } from 'framer-motion';
import { X, GripVertical, Trash2 } from 'lucide-react';
import {
  DndContext, closestCenter, PointerSensor, useSensor, useSensors,
  type DragEndEvent,
} from '@dnd-kit/core';
import {
  SortableContext, verticalListSortingStrategy,
  useSortable, 
} from '@dnd-kit/sortable';
import { CSS } from '@dnd-kit/utilities';
import { usePlayerStore } from '../store/playerStore';

// Constants

/**
 * -------------------------------------------------------
 * 
 * -------------------------------------------------------
 * @param 
 * @returns 
 * -------------------------------------------------------
 */
export function QueuePanel() {
  const { queueOpen, setQueueOpen, queue, reorderQueue, removeFromQueue } = usePlayerStore();
  const sensors = useSensors(useSensor(PointerSensor));

  const handleDragEnd = (e: DragEndEvent) => {
    const { active, over } = e;
    if (!over || active.id === over.id) return;
    const oldIdx = queue.findIndex((_, i) => String(i) === active.id);
    const newIdx = queue.findIndex((_, i) => String(i) === over.id);
    if (oldIdx !== -1 && newIdx !== -1) reorderQueue(oldIdx, newIdx);
  };

  const content = (
    <AnimatePresence>
      {queueOpen && (
        <>
          <motion.div
            className="queue-backdrop"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={() => setQueueOpen(false)}
          />
          <motion.aside
            className="queue-panel"
            initial={{ x: '100%' }}
            animate={{ x: 0 }}
            exit={{ x: '100%' }}
            transition={{ type: 'spring', stiffness: 320, damping: 32 }}
          >
            <div className="queue-panel__header">
              <h2 className="queue-panel__title">Up Next</h2>
              <button className="fp-icon-btn" onClick={() => setQueueOpen(false)}>
                <X size={20} />
              </button>
            </div>
            {queue.length === 0
              ? <p className="fp-lyrics__empty">Queue is empty.</p>
              : (
                <DndContext sensors={sensors} collisionDetection={closestCenter} onDragEnd={handleDragEnd}>
                  <SortableContext
                    items={queue.map((_, i) => String(i))}
                    strategy={verticalListSortingStrategy}
                  >
                    <ul className="queue-list">
                      {queue.map((song, i) => (
                        <SortableQueueItem
                          key={`${song.song_id}-${i}`}
                          id={String(i)}
                          song={{ ...song, artist_names: song.artist_names ?? undefined }}
                          index={i}
                          onRemove={removeFromQueue}
                        />
                      ))}
                    </ul>
                  </SortableContext>
                </DndContext>
              )
            }
          </motion.aside>
        </>
      )}
    </AnimatePresence>
  );

  return createPortal(content, document.body);
}

/**
 * -------------------------------------------------------
 * 
 * -------------------------------------------------------
 * @param 
 * @returns 
 * -------------------------------------------------------
 */
function SortableQueueItem({
  id, song, index, onRemove,
}: {
  id: string; song: { song_id: string; title: string; artist_names?: string[] };
  index: number; onRemove: (i: number) => void;
}) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } =
    useSortable({ id });

  return (
    <li
      ref={setNodeRef}
      className={`queue-item ${isDragging ? 'queue-item--dragging' : ''}`}
      style={{ transform: CSS.Transform.toString(transform), transition }}
    >
      <span className="queue-item__grip" {...attributes} {...listeners}>
        <GripVertical size={16} />
      </span>
      <div className="queue-item__text">
        <p className="queue-item__title">{song.title}</p>
        <p className="queue-item__artist">{song.artist_names?.join(', ')}</p>
      </div>
      <button className="queue-item__remove" onClick={() => onRemove(index)}>
        <Trash2 size={14} />
      </button>
    </li>
  );
}