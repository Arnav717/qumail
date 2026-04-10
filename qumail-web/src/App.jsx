import { useState, useEffect } from 'react';
import axios from 'axios';
import LoginPage from './pages/LoginPage.jsx';
import DashboardPage from './pages/DashboardPage.jsx';
import ComposePage from './pages/ComposePage.jsx';
import KyberInfoPage from './pages/KyberInfoPage.jsx';
import Sidebar from './components/Sidebar.jsx';

function App() {
    const [page, setPage] = useState('login');
    const [user, setUser] = useState(null);
    const [serverHost, setServerHost] = useState('');
    const [connected, setConnected] = useState(false);
    const [counts, setCounts] = useState({ inbox: 0, sent: 0 });
    const [toast, setToast] = useState(null);

    const showToast = (msg, type = 'success') => {
        setToast({ msg, type });
        setTimeout(() => setToast(null), 4000);
    };

    const refreshCounts = async () => {
        try {
            const res = await axios.get('/api/status');
            setCounts({ inbox: res.data.inbox_count, sent: res.data.sent_count });
        } catch { /* ignore */ }
    };

    const handleConnect = async (host) => {
        try {
            await axios.post('/api/connect', { host });
            setServerHost(host);
            setConnected(true);
            showToast(`Connected to ${host}`);
        } catch (e) {
            showToast(e.response?.data?.error || 'Connection failed', 'error');
        }
    };

    const handleLogin = async (data) => {
        setUser(data);
        setCounts({ inbox: data.inbox_count || 0, sent: data.sent_count || 0 });
        setPage('dashboard');
        showToast(`Welcome back, ${data.name || data.username}`);
    };

    const handleLogout = async () => {
        try { await axios.post('/api/logout'); } catch { /* ignore */ }
        setUser(null);
        setPage('login');
        setCounts({ inbox: 0, sent: 0 });
    };

    if (!user || page === 'login') {
        return (
            <>
                <LoginPage
                    onLogin={handleLogin}
                    onConnect={handleConnect}
                    connected={connected}
                    serverHost={serverHost}
                    showToast={showToast}
                />
                {toast && (
                    <div className={`toast toast-${toast.type}`}>
                        {toast.msg}
                    </div>
                )}
            </>
        );
    }

    return (
        <div className="app-layout">
            <Sidebar
                user={user}
                counts={counts}
                activePage={page}
                onNavigate={setPage}
                onLogout={handleLogout}
                connected={connected}
                serverHost={serverHost}
            />
            <main className="main-content">
                {page === 'dashboard' && (
                    <DashboardPage
                        user={user}
                        folder="inbox"
                        refreshCounts={refreshCounts}
                        showToast={showToast}
                    />
                )}
                {page === 'sent' && (
                    <DashboardPage
                        user={user}
                        folder="sent"
                        refreshCounts={refreshCounts}
                        showToast={showToast}
                    />
                )}
                {page === 'compose' && (
                    <ComposePage
                        onSent={() => { refreshCounts(); setPage('sent'); }}
                        showToast={showToast}
                    />
                )}
                {page === 'kyber' && <KyberInfoPage />}
            </main>
            {toast && (
                <div className={`toast toast-${toast.type}`}>
                    {toast.msg}
                </div>
            )}
        </div>
    );
}

export default App;
