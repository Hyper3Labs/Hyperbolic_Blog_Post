"""Draw the disk plate with geodesics and equally spaced intrinsic rings."""
from math import cos, pi, sin, tan, tanh
from pathlib import Path

RADIUS = 200
CENTER_X = 300
CENTER_Y = 233


def point(angle):
    return CENTER_X + RADIUS * cos(angle), CENTER_Y + RADIUS * sin(angle)


def arc(angle, span):
    delta = span / 2
    x1, y1 = point(angle - delta)
    x2, y2 = point(angle + delta)
    radius = RADIUS * tan(delta)
    return f"M{x1:.2f} {y1:.2f} A{radius:.2f} {radius:.2f} 0 0 0 {x2:.2f} {y2:.2f}"


def draw():
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 468" width="600" height="468">',
        '<title>Geodesics and distance rings in the Poincaré disk</title>',
        '<desc>The concentric rings mark hyperbolic distances one through four. Each circular geodesic intersects the disk boundary orthogonally.</desc>',
        '<rect width="600" height="468" fill="#0c1725"/>',
        '<defs><pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" stroke="#1d2c40" stroke-width="1"/></pattern></defs>',
        '<rect x="14" y="13" width="572" height="440" fill="url(#grid)"/>',
        '<circle cx="300" cy="233" r="200" fill="#0e1d2f" stroke="#a2ccf5" stroke-width="1.45"/>',
        '<path d="M50 233H550 M300 22V445" stroke="#4a6787" stroke-dasharray="4 5" fill="none"/>',
    ]
    for distance in range(1, 5):
        r = RADIUS * tanh(distance / 2)
        lines.append(f'<circle cx="300" cy="233" r="{r:.2f}" stroke="#5680a8" stroke-opacity=".54" stroke-dasharray="3 5" fill="none"/>')
    for count, span, shift, color, opacity in [
        (24, pi / 4, 0, "#456a8e", ".62"),
        (16, pi / 2, pi / 16, "#547fa8", ".70"),
        (8, 3 * pi / 4, pi / 8, "#74a1cb", ".72"),
    ]:
        for index in range(count):
            d = arc(2 * pi * index / count + shift, span)
            lines.append(f'<path d="{d}" fill="none" stroke="{color}" opacity="{opacity}"/>')
    for midpoint in (-pi / 4, 3 * pi / 4):
        span = pi * 0.69
        lines.append(f'<path d="{arc(midpoint, span)}" fill="none" stroke="#b3d9ff" stroke-width="2.2"/>')
        for angle in (midpoint - span / 2, midpoint + span / 2):
            x, y = point(angle)
            lines.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3" fill="#d5ebff"/>')
    lines.extend([
        '<circle cx="300" cy="233" r="3.5" fill="#e4f2ff"/>',
        '<g fill="#b4cbe1" font-family="monospace" font-size="12">',
        '<text x="311" y="249">O</text><text x="556" y="237">x</text><text x="308" y="30">y</text>',
        '<path d="M488 110L533 76H557" stroke="#a1b6cb" fill="none"/>',
        '<text x="557" y="69" text-anchor="end">ideal boundary</text>',
        '<path d="M97 331l-32 24H46" stroke="#a1b6cb" fill="none"/>',
        '<text x="40" y="373">geodesics</text>',
        '</g>',
        '</svg>',
    ])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    out = Path(__file__).resolve().parents[1] / "assets" / "diagrams" / "poincare-atlas.svg"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(draw(), encoding="utf-8")
