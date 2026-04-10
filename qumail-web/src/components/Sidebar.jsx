import { Inbox, Send, PenSquare, Shield, LogOut, Info } from 'lucide-react';

function Sidebar({ user, counts, activePage, onNavigate, onLogout, connected, serverHost }) {
    const initial = (user?.name || user?.username || '?')[0].toUpperCase();

    return (
        <div className="sidebar">
            <div className="sidebar-brand">
                <h1>QuMail</h1>
                <p>Post-Quantum Secure Email</p>
            </div>

            <nav className="sidebar-nav">
                <button
                    className={`nav-item ${activePage === 'dashboard' ? 'active' : ''}`}
                    onClick={() => onNavigate('dashboard')}
                >
                    <Inbox size={18} />
                    <span>Inbox</span>
                    {counts.inbox > 0 && <span className="badge">{counts.inbox}</span>}
                </button>

                <button
                    className={`nav-item ${activePage === 'sent' ? 'active' : ''}`}
                    onClick={() => onNavigate('sent')}
                >
                    <Send size={18} />
                    <span>Sent</span>
                    {counts.sent > 0 && <span className="badge">{counts.sent}</span>}
                </button>

                <button
                    className={`nav-item ${activePage === 'compose' ? 'active' : ''}`}
                    onClick={() => onNavigate('compose')}
                >
                    <PenSquare size={18} />
                    <span>Compose</span>
                </button>

                <div style={{ flex: 1 }} />

                <button
                    className={`nav-item ${activePage === 'kyber' ? 'active' : ''}`}
                    onClick={() => onNavigate('kyber')}
                >
                    <Shield size={18} />
                    <span>Kyber Info</span>
                </button>

                <button className="nav-item" onClick={onLogout}>
                    <LogOut size={18} />
                    <span>Logout</span>
                </button>
            </nav>

            {connected && (
                <div className="sidebar-server">
                    <div className="dot" />
                    {serverHost}
                </div>
            )}

            <div className="sidebar-user">
                <div className="user-avatar">{initial}</div>
                <div className="user-info">
                    <h4>{user?.name || user?.username}</h4>
                    <p>@{user?.username}</p>
                </div>
            </div>
        </div>
    );
}

export default Sidebar;
