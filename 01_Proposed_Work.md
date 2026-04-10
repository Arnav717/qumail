
# 01 - Proposed Cryptographic Advancements and Roadmap

This document outlines the research and development roadmap for **QuMail**, with a specific focus on **advanced cryptographic protocols**, **Quantum Key Distribution (QKD)** integration, and secure user interface design.

## 1. Advanced Cryptographic Research (Priority: High)

### 1.1 Integration of Quantum Key Distribution (QKD)
**Current Status:** The system relies solely on **CRYSTALS-Kyber** (Post-Quantum Cryptography) for key exchange. While mathematically secure against quantum computers, it is still based on computational hardness assumptions (Lattice problems).
**Proposal:** Implement a **Hybrid Key Exchange** mechanism that integrates **simulated QKD** (Quantum Key Distribution) networks.
-   **Methodology:** Integrate with a QKD simulation framework (e.g., **SimulaQron** or **QuISP**) to simulate the exchange of qubits and generation of Information-Theoretically Secure (ITS) keys.
-   **Fallback Protocol:** The system will prioritize QKD-derived keys when a simulated quantum link is "active," falling back to Kyber-512 when the link is unstable or unavailable.
-   **Goal:** Achieve **Perfect Forward Secrecy (PFS)** at the physical layer, offering defense-in-depth beyond algorithmic security.

### 1.2 Authenticated Encryption (AES-GCM)
**Current Status:** The system currently uses `AES.MODE_ECB`.
**Critique:** ECB mode creates patterns in ciphertext and lacks integrity checks, making it vulnerable to replay and tampering attacks.
**Proposal:** Migrate to **AES-256-GCM** (Galois/Counter Mode).
-   **Confidentiality:** Encrypts data to hide patterns.
-   **Integrity:** Includes an authentication tag to ensure the message has not been modified in transit.
-   **Associated Data:** Allows binding metadata (sender, timestamp) to the encrypted payload, preventing context-swapping attacks.

### 1.3 Post-Quantum Digital Signatures (Authentication)
**Current Status:** Sender identity is loosely verified by the server. There is no cryptographic proof of authorship.
**Proposal:** Implement **CRYSTALS-Dilithium** (NIST-standard Post-Quantum Digital Signature).
-   **Non-Repudiation:** Users will *sign* every email with their Dilithium Private Key.
-   **Verification:** Recipients will *verify* the signature using the sender's Dilithium Public Key.
-   **Benefit:** Prevents Alice from impersonating Bob, even if the server is compromised.

### 1.4 The Double Ratchet Algorithm
**Current Status:** Static public/private key pairs are used.
**Risk:** If a private key is ever stolen, all past messages can be decrypted.
**Proposal:** Implement a **Double Ratchet** algorithm (similar to the Signal Protocol) adjusted for KEMs.
-   **Session Keys:** Keys will rotate with every message sent/received.
-   **Self-Healing:** Compromise of a current key does not compromise past keys (Forward Secrecy) or future keys (Post-Compromise Security).

---

## 2. Secure Application Development (Priority: Medium)

### 2.1 Cryptographically Secure GUI
**Current Status:** CLI-only.
**Proposal:** Develop a desktop Graphical User Interface (GUI) using **PyQt6** or **Electron** that visualizes cryptographic trust.
-   **Visual Fingerprints:** displaying distinct "Identicons" or "Abstract Art" generated from the recipient's public key (hash) to help users easy verify they are talking to the right person.
-   **Trust Indicators:** Visual indicators showing the security level of the current conversation (e.g., "Kyber-Only" vs "QKD+Kyber Hybrid").
-   **Local Sandbox:** The GUI will run in a sandboxed process, ensuring that decrypted message contents cannot be scraped by other applications.

### 2.2 Hardware Security Module (HSM) Integration
**Current Status:** Keys stored in JSON files on disk.
**Proposal:** Add support for storing the permanent Kyber/Dilithium private keys on a hardware token (e.g., YubiKey or generic PKCS#11 token) to prevent key exfiltration.

---

## 3. Project Timeline (Research & Implementation)

The following Gantt chart illustrates the phased approach to integrating these complex cryptographic subsystems.

```mermaid
gantt
    title QuMail Cryptographic Research Roadmap
    dateFormat  YYYY-MM-DD
    axisFormat  %b %Y

    section Phase 1: Core Crypto Hardening
    Audit & Refactor (AES-ECB to GCM)   :crit, a1, 2024-03-01, 21d
    Implement Dilithium Signatures       :a2, after a1, 30d
    
    section Phase 2: Quantum Networking
    QKD Simulation Setup (SimulaQron)    :active, b1, 2024-04-15, 25d
    Design Hybrid QKD+Kyber Protocol     :b2, after b1, 20d
    Implement QKD Key Negotiation        :b3, after b2, 35d

    section Phase 3: Application Layer
    Secure GUI Design (UX/UI)            :c1, 2024-05-01, 30d
    GUI Implementation (PyQt)            :c2, after c1, 45d
    Visual Trust/Fingerprint Logic       :c3, after c2, 14d

    section Phase 4: Verification
    Formal Verification of Protocol      :d1, 2024-08-01, 45d
```
