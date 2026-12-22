import React, { useEffect, useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import {
  Activity,
  Bell,
  Briefcase,
  LayoutDashboard,
  LogOut,
  Menu,
  Settings,
  UserCog,
  Users,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { notificationApi } from '../services/api';

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [unreadCount, setUnreadCount] = useState(0);
  const [sidebarOpen, setSidebarOpen] = useState(false);

  useEffect(() => {
    let active = true;
    const fetchUnread = () => {
      notificationApi
        .get<{ unread_count: number }>('/api/notifications/unread-count')
        .then((res) => {
          if (active) setUnreadCount(res.data.unread_count);
        })
        .catch(() => {});
    };
    fetchUnread();
    const timer = setInterval(fetchUnread, 15000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, []);

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <div className="app-shell">
      <aside className={`sidebar ${sidebarOpen ? 'open' : ''}`}>
        <div className="sidebar-brand">
          <span className="brand-dot" />
          <div>
            <strong>CloudCRM</strong>
            <small>Microservices &amp; Dapr</small>
          </div>
          <button className="icon-btn mobile-only" onClick={() => setSidebarOpen(false)} aria-label="Fermer le menu">
            <X size={20} />
          </button>
        </div>

        <nav className="sidebar-nav" onClick={() => setSidebarOpen(false)}>
          <NavLink to="/" end className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
            <LayoutDashboard size={18} /> Tableau de bord
          </NavLink>
          <NavLink to="/customers" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
            <Users size={18} /> Clients
          </NavLink>
          <NavLink to="/opportunities" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
            <Briefcase size={18} /> Opportunités
          </NavLink>
          <NavLink to="/notifications" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
            <Bell size={18} /> Notifications
            {unreadCount > 0 && <span className="badge badge-danger">{unreadCount}</span>}
          </NavLink>

          {user?.role === 'ADMIN' && (
            <>
              <div className="nav-section">Administration</div>
              <NavLink to="/users" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                <UserCog size={18} /> Utilisateurs
              </NavLink>
              <NavLink to="/admin" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
                <Settings size={18} /> Administration
              </NavLink>
            </>
          )}

          <div className="nav-section">Observabilité</div>
          <NavLink to="/monitoring" className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}>
            <Activity size={18} /> Supervision technique
          </NavLink>
        </nav>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <button className="icon-btn mobile-only" onClick={() => setSidebarOpen(true)} aria-label="Ouvrir le menu">
            <Menu size={22} />
          </button>
          <div className="topbar-title">Plateforme CRM Cloud Native</div>
          <div className="topbar-actions">
            <Link to="/notifications" className="notif-pill" title="Notifications non lues">
              <Bell size={18} />
              <span>{unreadCount}</span>
            </Link>
            <div className="user-chip">
              <span className="user-name">{user?.full_name}</span>
              <span className={`role-tag role-${user?.role.toLowerCase()}`}>{user?.role}</span>
            </div>
            <button className="btn btn-outline btn-sm" onClick={handleLogout}>
              <LogOut size={16} /> Déconnexion
            </button>
          </div>
        </header>

        <main className="page-content">{children}</main>
      </div>
    </div>
  );
};
