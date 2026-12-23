/**
 * -------------------------------------------------------
 * Sidebar Navigation — Home / Explore / Library
 * -------------------------------------------------------
 * Author:  Einstein Oyewole
 * Email:   eo2233@nyu.edu
 * __updated__ = "2026-12-15"
 * -------------------------------------------------------
 */

// Imports


import { useEffect, useState } from 'react';
import { useAuth } from '@clerk/clerk-react';
import { motion, AnimatePresence } from 'framer-motion';
import { Home, Compass, Library, Menu, SlidersHorizontal } from 'lucide-react';
import { getAdminMe } from '../api';
import { USE_MOCK_DATA } from '../env';
import { usePlayerStore, type ViewKey } from '../store/playerStore';

// Constants
const BASE_NAV: { key: ViewKey; label: string; Icon: React.ElementType }[] = [
  { key: 'home', label: 'Home', Icon: Home },
  { key: 'explore', label: 'Explore', Icon: Compass },
  { key: 'library', label: 'Library', Icon: Library },
];
const ADMIN_NAV_ITEM = { key: 'admin' as ViewKey, label: 'Admin', Icon: SlidersHorizontal };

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
  const [isAdmin, setIsAdmin] = useState(USE_MOCK_DATA);
  const { isSignedIn, getToken } = useAuth();

  useEffect(() => {
    document.documentElement.style.setProperty('--sidebar-width', isCollapsed ? '72px' : '228px');
    return () => {
      document.documentElement.style.removeProperty('--sidebar-width');
    };
  }, [isCollapsed]);

  useEffect(() => {
    if (USE_MOCK_DATA) {
      setIsAdmin(true);
      return;
    }
    if (!isSignedIn) {
      setIsAdmin(false);
      return;
    }
    let cancelled = false;
    getToken()
      .then((token) => (token ? getAdminMe(token) : null))
      .then((res) => {
        if (!cancelled) setIsAdmin(Boolean(res?.is_admin));
      })
      .catch(() => {
        if (!cancelled) setIsAdmin(false);
      });
    return () => { cancelled = true; };
  }, [isSignedIn, getToken]);

  const navItems = isAdmin ? [...BASE_NAV, ADMIN_NAV_ITEM] : BASE_NAV;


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
              <button
                type="button"
                className="sidebar__toggle-btn"
                onClick={() => setIsCollapsed(!isCollapsed)}
                aria-label={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
                title={isCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
              >
                <Menu size={20} aria-hidden="true" />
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
          {navItems.map(({ key, label, Icon }) => (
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

