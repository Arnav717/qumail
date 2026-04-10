/**
 * Identicon — SVG visual fingerprint generator from a string (public key hash).
 * Generates a deterministic 5x5 symmetric grid of colored cells.
 */
function Identicon({ value = '', size = 40 }) {
    // Simple hash function to generate deterministic values from a string
    const hash = (str) => {
        let h = 0;
        for (let i = 0; i < str.length; i++) {
            h = ((h << 5) - h + str.charCodeAt(i)) | 0;
        }
        return Math.abs(h);
    };

    const h = hash(value);
    const hue = h % 360;
    const sat = 50 + (h % 30);
    const color1 = `hsl(${hue}, ${sat}%, 60%)`;
    const color2 = `hsl(${(hue + 120) % 360}, ${sat}%, 45%)`;

    // Generate 5x5 grid (mirrored horizontally for symmetry → only need 3 columns)
    const cells = [];
    for (let row = 0; row < 5; row++) {
        for (let col = 0; col < 3; col++) {
            const idx = row * 3 + col;
            const on = ((h >> (idx % 30)) & 1) === 1;
            if (on) {
                const cellSize = size / 5;
                // Left side
                cells.push(
                    <rect
                        key={`${row}-${col}`}
                        x={col * cellSize}
                        y={row * cellSize}
                        width={cellSize}
                        height={cellSize}
                        fill={col === 2 ? color2 : color1}
                    />
                );
                // Mirror (right side), skip center column
                if (col < 2) {
                    cells.push(
                        <rect
                            key={`${row}-${4 - col}`}
                            x={(4 - col) * cellSize}
                            y={row * cellSize}
                            width={cellSize}
                            height={cellSize}
                            fill={color1}
                        />
                    );
                }
            }
        }
    }

    return (
        <svg
            className="identicon"
            width={size}
            height={size}
            viewBox={`0 0 ${size} ${size}`}
            style={{ borderRadius: 4, background: 'rgba(255,255,255,0.05)' }}
        >
            {cells}
        </svg>
    );
}

export default Identicon;
