import { useState, useEffect } from 'react';
import axios from 'axios';
import { Shield, Key, Lock, Cpu, ArrowRight } from 'lucide-react';

function KyberInfoPage() {
    const [info, setInfo] = useState(null);

    useEffect(() => {
        axios.get('/api/kyber-info').then(res => setInfo(res.data)).catch(() => { });
    }, []);

    if (!info) {
        return <div style={{ padding: 40 }}><div className="loading-bar" /></div>;
    }

    return (
        <>
            <div className="page-header">
                <h2>🔐 CRYSTALS-Kyber Encryption</h2>
                <div className="security-badge verified">
                    <Shield size={14} />
                    FIPS 203 (ML-KEM)
                </div>
            </div>

            <div className="kyber-grid">
                {/* Parameters */}
                <div className="kyber-card glass">
                    <h3><Cpu size={18} /> Algorithm Parameters</h3>
                    <table className="param-table">
                        <thead>
                            <tr>
                                <th>Parameter</th>
                                <th>Description</th>
                                <th>Value</th>
                            </tr>
                        </thead>
                        <tbody>
                            {Object.entries(info.parameters).map(([key, param]) => (
                                <tr key={key}>
                                    <td style={{ fontFamily: 'var(--font-mono)', fontWeight: 600 }}>{key}</td>
                                    <td style={{ color: 'var(--text-secondary)' }}>{param.desc}</td>
                                    <td>{param.value}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>

                {/* Key Sizes */}
                <div className="kyber-card glass">
                    <h3><Key size={18} /> Key & Ciphertext Sizes</h3>
                    <table className="param-table">
                        <thead>
                            <tr>
                                <th>Component</th>
                                <th>Size</th>
                            </tr>
                        </thead>
                        <tbody>
                            {Object.entries(info.key_sizes).map(([key, size]) => (
                                <tr key={key}>
                                    <td>{key.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase())}</td>
                                    <td>{size}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>

                    <div style={{ marginTop: 20, padding: '12px 16px', borderRadius: 8, background: 'var(--info-bg)', border: '1px solid rgba(56,189,248,0.15)' }}>
                        <div style={{ fontSize: '0.8rem', color: 'var(--info)', fontWeight: 600 }}>
                            Security Level
                        </div>
                        <div style={{ fontSize: '0.85rem', marginTop: 4 }}>
                            {info.security_level}
                        </div>
                        <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: 4 }}>
                            Basis: {info.basis}
                        </div>
                        <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)' }}>
                            Ring: {info.ring}
                        </div>
                    </div>
                </div>

                {/* Key Size Comparison */}
                <div className="kyber-card glass">
                    <h3><Lock size={18} /> Key Size Comparison</h3>
                    <table className="param-table">
                        <thead>
                            <tr>
                                <th>Algorithm</th>
                                <th>Public Key</th>
                                <th>Security</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td style={{ color: 'var(--accent)', fontWeight: 600 }}>Kyber-512 ★</td>
                                <td>800 bytes</td>
                                <td>Quantum-Safe</td>
                            </tr>
                            <tr>
                                <td>RSA-2048</td>
                                <td>256 bytes</td>
                                <td style={{ color: 'var(--error)' }}>Quantum-Vulnerable</td>
                            </tr>
                            <tr>
                                <td>RSA-4096</td>
                                <td>512 bytes</td>
                                <td style={{ color: 'var(--error)' }}>Quantum-Vulnerable</td>
                            </tr>
                            <tr>
                                <td>ECC P-256</td>
                                <td>32 bytes</td>
                                <td style={{ color: 'var(--error)' }}>Quantum-Vulnerable</td>
                            </tr>
                            <tr>
                                <td>ECC P-384</td>
                                <td>48 bytes</td>
                                <td style={{ color: 'var(--error)' }}>Quantum-Vulnerable</td>
                            </tr>
                        </tbody>
                    </table>
                </div>

                {/* Encryption Workflow */}
                <div className="kyber-card glass">
                    <h3><ArrowRight size={18} /> Encryption Workflow</h3>
                    <div className="workflow-steps">
                        {info.workflow.map((step, i) => {
                            const [name, ...desc] = step.split(' — ');
                            return (
                                <div key={i} className="workflow-step">
                                    <div className="step-num">{i + 1}</div>
                                    <div className="step-text">
                                        <strong>{name}</strong>
                                        {desc.length > 0 && <> — {desc.join(' — ')}</>}
                                    </div>
                                </div>
                            );
                        })}
                    </div>
                </div>
            </div>
        </>
    );
}

export default KyberInfoPage;
