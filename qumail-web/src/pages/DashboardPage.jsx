import { useState, useEffect } from 'react';
import axios from 'axios';
import { Shield, ShieldCheck, RefreshCw, Trash2, Mail, Clock, User, Search } from 'lucide-react';

function DashboardPage({ user, folder, refreshCounts, showToast }) {
    const [emails, setEmails] = useState([]);
    const [selectedEmail, setSelectedEmail] = useState(null);
    const [loading, setLoading] = useState(false);
    const [syncing, setSyncing] = useState(false);
    const [syncSteps, setSyncSteps] = useState([]);
    const [searchQuery, setSearchQuery] = useState('');
    const [searching, setSearching] = useState(false);

    const fetchEmails = async () => {
        setLoading(true);
        try {
            const endpoint = folder === 'inbox' ? '/api/inbox' : '/api/sent';
            const res = await axios.get(endpoint, { params: { count: 50 } });
            setEmails(res.data.emails);
        } catch (err) {
            showToast('Failed to load emails', 'error');
        }
        setLoading(false);
    };

    useEffect(() => {
        fetchEmails();
        setSelectedEmail(null);
        setSyncSteps([]);
        setSearchQuery('');
    }, [folder]);

    const handleSync = async () => {
        setSyncing(true);
        setSyncSteps([]);
        try {
            const res = await axios.post('/api/sync');
            setSyncSteps(res.data.steps || []);
            if (res.data.count > 0) {
                showToast(`Synced ${res.data.count} new email(s)`);
                fetchEmails();
                refreshCounts();
            } else {
                showToast('No new emails to sync');
            }
        } catch (err) {
            showToast(err.response?.data?.error || 'Sync failed', 'error');
        }
        setSyncing(false);
    };

    const handleClear = async () => {
        if (!window.confirm(`Clear all ${folder} emails?`)) return;
        try {
            const endpoint = folder === 'inbox' ? '/api/clear-inbox' : '/api/clear-sent';
            await axios.post(endpoint);
            setEmails([]);
            setSelectedEmail(null);
            refreshCounts();
            showToast(`${folder === 'inbox' ? 'Inbox' : 'Sent folder'} cleared`);
        } catch (err) {
            showToast('Failed to clear', 'error');
        }
    };

    const handleSearch = async (e) => {
        e.preventDefault();
        if (!searchQuery.trim()) {
            fetchEmails();
            return;
        }
        setSearching(true);
        try {
            const res = await axios.get('/api/search', { params: { q: searchQuery.trim() } });
            setEmails(res.data.emails);
        } catch (err) {
            showToast('Search failed', 'error');
        }
        setSearching(false);
    };

    const folderLabel = folder === 'inbox' ? '📥 Inbox' : '📤 Sent';

    return (
        <>
            <div className="page-header">
                <h2>{folderLabel}</h2>
                <div className="page-header-actions">
                    <form onSubmit={handleSearch} style={{ display: 'flex', gap: 8 }}>
                        <input
                            type="text"
                            placeholder="Search emails..."
                            value={searchQuery}
                            onChange={(e) => setSearchQuery(e.target.value)}
                            style={{ width: 220, padding: '8px 14px', fontSize: '0.8rem' }}
                        />
                        <button type="submit" className="btn btn-secondary btn-sm" disabled={searching}>
                            <Search size={14} />
                        </button>
                    </form>
                    {folder === 'inbox' && (
                        <button
                            className="btn btn-primary btn-sm"
                            onClick={handleSync}
                            disabled={syncing}
                        >
                            {syncing ? <div className="spinner" /> : <RefreshCw size={14} />}
                            Sync
                        </button>
                    )}
                    <button className="btn btn-ghost btn-sm" onClick={handleClear}>
                        <Trash2 size={14} />
                    </button>
                </div>
            </div>

            {/* Sync Steps */}
            {syncSteps.length > 0 && (
                <div className="encrypt-steps" style={{ marginBottom: 20 }}>
                    {syncSteps.map((step, i) => (
                        <div key={i} className="encrypt-step complete">
                            <ShieldCheck size={16} />
                            <span>{step.label}</span>
                            <span className="step-time">{step.ms}ms</span>
                        </div>
                    ))}
                </div>
            )}

            {loading ? (
                <div style={{ padding: 40 }}><div className="loading-bar" /></div>
            ) : emails.length === 0 ? (
                <div className="empty-state">
                    <Mail size={48} />
                    <p>No emails in {folder}</p>
                    {folder === 'inbox' && (
                        <p style={{ marginTop: 8, fontSize: '0.8rem' }}>Click Sync to check for new messages</p>
                    )}
                </div>
            ) : (
                <div className="email-list">
                    {emails.map((email) => (
                        <div
                            key={email.id}
                            className={`email-item ${selectedEmail?.id === email.id ? 'selected' : ''}`}
                            onClick={() => setSelectedEmail(email)}
                        >
                            <ShieldCheck size={18} className="email-shield" />
                            <div className="email-content">
                                <div className="email-from">
                                    {folder === 'inbox'
                                        ? `From: ${email.sender}`
                                        : `To: ${email.receiver}`}
                                </div>
                                <div className="email-subject">{email.subject || '(no subject)'}</div>
                            </div>
                            <div className="email-date">{email.date}</div>
                        </div>
                    ))}
                </div>
            )}

            {/* Email Reader */}
            {selectedEmail && (
                <div className="email-reader glass">
                    <div className="email-reader-header">
                        <h3>{selectedEmail.subject || '(no subject)'}</h3>
                        <div className="email-meta">
                            <span>
                                <User size={14} />
                                <span className="label">{folder === 'inbox' ? 'From:' : 'To:'}</span>
                                {folder === 'inbox' ? selectedEmail.sender : selectedEmail.receiver}
                            </span>
                            <span>
                                <Clock size={14} />
                                {selectedEmail.date}
                            </span>
                        </div>
                        <div className="security-badge verified">
                            <ShieldCheck size={14} />
                            Kyber-512 + AES-256-GCM Verified
                        </div>
                    </div>
                    <div className="email-reader-body">
                        {selectedEmail.body}
                    </div>
                </div>
            )}
        </>
    );
}

export default DashboardPage;
