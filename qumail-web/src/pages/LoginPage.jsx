import { useState } from 'react';
import axios from 'axios';
import { ServerIcon, LogIn, UserPlus, Zap } from 'lucide-react';
import Identicon from '../components/Identicon.jsx';

function LoginPage({ onLogin, onConnect, connected, serverHost, showToast }) {
    const [mode, setMode] = useState('login');
    const [host, setHost] = useState(serverHost || 'localhost:8000');
    const [username, setUsername] = useState('');
    const [password, setPassword] = useState('');
    const [name, setName] = useState('');
    const [confirmPassword, setConfirmPassword] = useState('');
    const [loading, setLoading] = useState(false);
    const [keygenInfo, setKeygenInfo] = useState(null);

    const handleConnect = async (e) => {
        e.preventDefault();
        if (!host.trim()) return;
        await onConnect(host.trim());
    };

    const handleLogin = async (e) => {
        e.preventDefault();
        if (!username.trim()) return;
        setLoading(true);
        try {
            const res = await axios.post('/api/login', { username: username.trim() });
            onLogin(res.data);
        } catch (err) {
            showToast(err.response?.data?.error || 'Login failed', 'error');
        }
        setLoading(false);
    };

    const handleCreate = async (e) => {
        e.preventDefault();
        if (!name.trim() || !username.trim() || !password) return;
        if (password !== confirmPassword) {
            showToast('Passwords do not match', 'error');
            return;
        }
        setLoading(true);
        setKeygenInfo({ status: 'generating' });

        try {
            const res = await axios.post('/api/create-account', {
                name: name.trim(),
                username: username.trim(),
                password,
            });
            setKeygenInfo({
                status: 'complete',
                keygen_ms: res.data.keygen_ms,
                pk_preview: res.data.public_key_preview,
            });
            setTimeout(() => {
                onLogin({ username: res.data.username, name: name.trim() });
            }, 1500);
        } catch (err) {
            showToast(err.response?.data?.error || 'Account creation failed', 'error');
            setKeygenInfo(null);
        }
        setLoading(false);
    };

    return (
        <div className="login-page">
            <div className="login-card glass">
                <div className="login-logo">QuMail</div>
                <p className="login-subtitle">
                    Quantum-Secure Email • <span>CRYSTALS-Kyber + AES-256-GCM</span>
                </p>

                {/* Connection Bar */}
                <form className="connect-bar" onSubmit={handleConnect}>
                    <input
                        type="text"
                        placeholder="Server address (e.g. localhost:8000)"
                        value={host}
                        onChange={(e) => setHost(e.target.value)}
                    />
                    <button type="submit" className="btn btn-secondary btn-sm">
                        <ServerIcon size={14} />
                    </button>
                </form>

                <div className={`connect-status ${connected ? 'connected' : 'disconnected'}`}>
                    <div className="status-dot" />
                    {connected ? `Connected to ${serverHost}` : 'Not connected'}
                </div>

                {/* Tabs */}
                <div className="tabs">
                    <button
                        className={`tab ${mode === 'login' ? 'active' : ''}`}
                        onClick={() => setMode('login')}
                    >
                        <LogIn size={14} style={{ marginRight: 6, verticalAlign: 'middle' }} />
                        Login
                    </button>
                    <button
                        className={`tab ${mode === 'create' ? 'active' : ''}`}
                        onClick={() => setMode('create')}
                    >
                        <UserPlus size={14} style={{ marginRight: 6, verticalAlign: 'middle' }} />
                        Create Account
                    </button>
                </div>

                {/* Login Form */}
                {mode === 'login' && (
                    <form onSubmit={handleLogin}>
                        <div className="form-group">
                            <label>Username</label>
                            <input
                                type="text"
                                placeholder="Enter your username"
                                value={username}
                                onChange={(e) => setUsername(e.target.value)}
                                autoFocus
                            />
                        </div>
                        <button
                            type="submit"
                            className="btn btn-primary btn-full"
                            disabled={loading || !connected || !username.trim()}
                        >
                            {loading ? <div className="spinner" /> : <LogIn size={16} />}
                            Sign In
                        </button>
                    </form>
                )}

                {/* Create Account Form */}
                {mode === 'create' && (
                    <form onSubmit={handleCreate}>
                        <div className="form-group">
                            <label>Full Name</label>
                            <input
                                type="text"
                                placeholder="Your full name"
                                value={name}
                                onChange={(e) => setName(e.target.value)}
                                autoFocus
                            />
                        </div>
                        <div className="form-group">
                            <label>Username</label>
                            <input
                                type="text"
                                placeholder="Choose a unique username"
                                value={username}
                                onChange={(e) => setUsername(e.target.value)}
                            />
                        </div>
                        <div className="form-group">
                            <label>Password</label>
                            <input
                                type="password"
                                placeholder="Create a password"
                                value={password}
                                onChange={(e) => setPassword(e.target.value)}
                            />
                        </div>
                        <div className="form-group">
                            <label>Confirm Password</label>
                            <input
                                type="password"
                                placeholder="Confirm your password"
                                value={confirmPassword}
                                onChange={(e) => setConfirmPassword(e.target.value)}
                            />
                        </div>
                        <button
                            type="submit"
                            className="btn btn-primary btn-full"
                            disabled={loading || !connected || !name.trim() || !username.trim() || !password}
                        >
                            {loading ? <div className="spinner" /> : <Zap size={16} />}
                            Generate Kyber Keys & Create Account
                        </button>

                        {keygenInfo && (
                            <div className="keygen-anim">
                                {keygenInfo.status === 'generating' ? (
                                    <>
                                        <div className="spinner" />
                                        Generating CRYSTALS-Kyber-512 keypair...
                                    </>
                                ) : (
                                    <>
                                        <Zap size={18} />
                                        <div>
                                            <strong>Kyber keypair generated in {keygenInfo.keygen_ms}ms</strong>
                                            <br />
                                            <span style={{ fontSize: '0.75rem', fontFamily: 'var(--font-mono)', opacity: 0.7 }}>
                                                PK: {keygenInfo.pk_preview}
                                            </span>
                                        </div>
                                    </>
                                )}
                            </div>
                        )}
                    </form>
                )}
            </div>
        </div>
    );
}

export default LoginPage;
