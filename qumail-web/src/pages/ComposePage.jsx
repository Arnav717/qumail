import { useState } from 'react';
import axios from 'axios';
import { Send, ShieldCheck, CheckCircle } from 'lucide-react';

function ComposePage({ onSent, showToast }) {
    const [to, setTo] = useState('');
    const [subject, setSubject] = useState('');
    const [body, setBody] = useState('');
    const [sending, setSending] = useState(false);
    const [steps, setSteps] = useState([]);

    const handleSend = async (e) => {
        e.preventDefault();
        if (!to.trim() || !subject.trim() || !body.trim()) {
            showToast('All fields are required', 'error');
            return;
        }
        setSending(true);
        setSteps([]);

        try {
            const res = await axios.post('/api/compose', {
                to: to.trim(),
                subject: subject.trim(),
                body: body.trim(),
            });
            setSteps(res.data.steps || []);
            showToast(res.data.message);
            setTimeout(() => {
                onSent();
            }, 2000);
        } catch (err) {
            showToast(err.response?.data?.error || 'Failed to send', 'error');
        }
        setSending(false);
    };

    return (
        <>
            <div className="page-header">
                <h2>✏️ Compose</h2>
            </div>

            <div className="compose-card glass">
                <form onSubmit={handleSend}>
                    <div className="form-group">
                        <label>To</label>
                        <input
                            type="text"
                            placeholder="Recipient username"
                            value={to}
                            onChange={(e) => setTo(e.target.value)}
                            disabled={sending}
                            autoFocus
                        />
                    </div>
                    <div className="form-group">
                        <label>Subject</label>
                        <input
                            type="text"
                            placeholder="Email subject"
                            value={subject}
                            onChange={(e) => setSubject(e.target.value)}
                            disabled={sending}
                        />
                    </div>
                    <div className="form-group">
                        <label>Message</label>
                        <textarea
                            placeholder="Write your message here..."
                            value={body}
                            onChange={(e) => setBody(e.target.value)}
                            disabled={sending}
                            rows={8}
                        />
                    </div>
                    <div className="compose-actions">
                        <button
                            type="submit"
                            className="btn btn-primary"
                            disabled={sending || !to.trim() || !subject.trim() || !body.trim()}
                        >
                            {sending ? <div className="spinner" /> : <Send size={16} />}
                            {sending ? 'Encrypting & Sending...' : 'Send Encrypted Email'}
                        </button>
                    </div>
                </form>

                {/* Encryption Progress */}
                {steps.length > 0 && (
                    <div className="encrypt-steps">
                        {steps.map((step, i) => (
                            <div
                                key={i}
                                className="encrypt-step complete"
                                style={{ animationDelay: `${i * 0.1}s` }}
                            >
                                {i === steps.length - 1 ? (
                                    <CheckCircle size={16} />
                                ) : (
                                    <ShieldCheck size={16} />
                                )}
                                <span>
                                    <strong>[{step.step}/4]</strong> {step.label}
                                </span>
                                <span className="step-time">{step.ms}ms</span>
                            </div>
                        ))}
                    </div>
                )}
            </div>
        </>
    );
}

export default ComposePage;
