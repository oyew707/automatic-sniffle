/**
 * -------------------------------------------------------
 * Sidebar Navigation — Home / Explore / Library
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * -------------------------------------------------------
 */

// Imports


import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Home, Compass, Library, Menu } from 'lucide-react';
import { usePlayerStore, type ViewKey } from '../store/playerStore';

// Constants
const NAV: { key: ViewKey; label: string; Icon: React.ElementType }[] = [
  { key: 'home', label: 'Home', Icon: Home },
  { key: 'explore', label: 'Explore', Icon: Compass },
  { key: 'library', label: 'Library', Icon: Library },
];
interface SidebarProps {
  isMobileOpen: boolean;
  onClose: () => void;
}

/**
 * -------------------------------------------------------
 * Sidebar component for the Automatic Sniffle frontend application
 * -------------------------------------------------------
 * @returns The rendered sidebar component
 * -------------------------------------------------------
 */
export function Sidebar({ isMobileOpen, onClose }: SidebarProps) {
  const { activePage, setActivePage } = usePlayerStore();
  const [isCollapsed, setIsCollapsed] = useState(false);


  return (
    <>

      {/* Overlay for mobile when sidebar is open */}
      <AnimatePresence>
        {isMobileOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="sidebar__overlay"
            onClick={onClose}
          />
        )}
      </AnimatePresence>

      <aside className={`sidebar ${isCollapsed ? 'sidebar--collapsed' : ''} ${isMobileOpen ? 'sidebar--mobile-open' : ''}`}>
        <div className="sidebar__header">
          {
            !isMobileOpen && (
              <button className="sidebar__toggle-btn" onClick={() => setIsCollapsed(!isCollapsed)}>
                <Menu size={20} />
              </button>
            )
          }
          {!isCollapsed && (
            <div className="sidebar__brand">
              <span className="sidebar__logo-text">Sniffle</span>
            </div>
          )}
        </div>

        <nav className="sidebar__nav">
          {NAV.map(({ key, label, Icon }) => (
            <button
              key={key}
              className={`sidebar__item ${activePage.kind === 'view' && activePage.view === key ? 'sidebar__item--active' : ''}`}
              onClick={() => {
                setActivePage({ kind: 'view', view: key });
                if (window.innerWidth < 768) onClose(); // Close sidebar on mobile after selection
              }}
            >
              <Icon size={20} />
              {(!isCollapsed) && (
                <motion.span
                  initial={{ opacity: 0, x: -10 }}
                  animate={{ opacity: 1, x: 0 }}
                  className="sidebar__label"
                >
                  {label}
                </motion.span>
              )}
              {activePage.kind === 'view' && activePage.view === key && (
                <motion.div
                  layoutId="sidebar-active"
                  className="sidebar__active-pill"
                  transition={{ type: 'spring', stiffness: 380, damping: 30 }}
                />
              )}
            </button>
          ))}
        </nav>
      </aside>
    </>
  );
}

