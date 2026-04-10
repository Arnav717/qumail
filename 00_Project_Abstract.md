
# What is QuMail?

**QuMail** is a next-generation, **post-quantum secure email client** engineered to protect sensitive communications against the imminent threat of quantum computing.

In an era where state-sponsored actors reap data today to decrypt it later ("Store Now, Decrypt Later"), traditional encryption standards like RSA and Elliptic Curve Cryptography are becoming liabilities. QuMail addresses this by integrating **CRYSTALS-Kyber**—the NIST-selected post-quantum cryptographic standard—directly into the email flow.

### Core Philosophy
-   **Quantum Immunity:** Uses lattice-based cryptography (Kyber-512) which is mathematically resistant to both classical and quantum attacks.
-   **Hybrid Security:** Combines the post-quantum strength of Kyber with the proven speed of **AES-256** for a "defense-in-depth" strategy.
-   **Zero-Trust Architecture:** Private keys are generated and stored strictly on the client device. The server acts as a blind relay, storing only encrypted ciphertext that it cannot read.

QuMail serves as a functional prototype for the future of privacy, proving that quantum-safe communication is not just theoretical, but practical and performant for everyday use.
