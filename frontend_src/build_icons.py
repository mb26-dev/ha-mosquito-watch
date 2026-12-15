"""Card icons of Mosquito Watch: writes icons/*.svg (run in frontend_src)."""
import os
import xml.etree.ElementTree as ET


def write_svg(filename, defs_content, body_content):
    svg = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">\n'
        f"  <defs>\n{defs_content}  </defs>\n"
        f"{body_content}"
        "</svg>\n"
    )
    ET.fromstring(svg)
    path = os.path.join("icons", filename)
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)
    return path


def mosquito_silhouette(cx, cy, scale=1.0, angle=-25, color="#f4f6fa", wing_color="#ffffff"):
    return f"""    <g transform="translate({cx},{cy}) rotate({angle}) scale({scale})">
      <ellipse cx="2.5" cy="-4.2" rx="7.2" ry="2.4" transform="rotate(-18 2.5 -4.2)" fill="{wing_color}" fill-opacity="0.55"/>
      <ellipse cx="3.2" cy="-2.5" rx="6.5" ry="2.0" transform="rotate(-6 3.2 -2.5)" fill="{wing_color}" fill-opacity="0.38"/>
      <path d="M -2.5 1.5 L -6.5 6.5 L -9.5 6.0 M 0.0 2.0 L -1.5 7.5 L -4.0 8.5 M 3.0 1.8 L 6.5 7.2 L 9.5 6.5"
            fill="none" stroke="{color}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M -6.2 -0.5 L -11.5 2.2" fill="none" stroke="{color}" stroke-width="1.6" stroke-linecap="round"/>
      <circle cx="-5.4" cy="-0.8" r="2.1" fill="{color}"/>
      <ellipse cx="-1.8" cy="-1.2" rx="3.2" ry="2.4" fill="{color}"/>
      <ellipse cx="4.8" cy="0.6" rx="5.2" ry="2.1" transform="rotate(14 4.8 0.6)" fill="{color}"/>
    </g>
"""


def build_all_icons():
    os.makedirs("icons", exist_ok=True)

    # 1. trip.svg
    write_svg(
        "trip.svg",
        """    <radialGradient id="trip_globe_bg" cx="35%" cy="30%" r="70%">
      <stop offset="0%" stop-color="#1d6a78"/>
      <stop offset="55%" stop-color="#0f3e4a"/>
      <stop offset="100%" stop-color="#072129"/>
    </radialGradient>
    <linearGradient id="trip_globe_rim" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#4fc3f7" stop-opacity="0.75"/>
      <stop offset="100%" stop-color="#0d3b46" stop-opacity="0.3"/>
    </linearGradient>
    <linearGradient id="trip_plane_gold" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#fff0b3"/>
      <stop offset="40%" stop-color="#e6c353"/>
      <stop offset="100%" stop-color="#9e7b18"/>
    </linearGradient>
    <linearGradient id="trip_arc" x1="0%" y1="100%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#d4af37" stop-opacity="0.15"/>
      <stop offset="100%" stop-color="#ffe58f" stop-opacity="0.95"/>
    </linearGradient>
    <radialGradient id="trip_gloss" cx="32%" cy="25%" r="50%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#ffffff" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="trip_globe_clip">
      <circle cx="26" cy="39" r="19"/>
    </clipPath>
""",
        """  <g>
    <circle cx="26" cy="39" r="19" fill="url(#trip_globe_bg)" stroke="url(#trip_globe_rim)" stroke-width="2.5"/>
    <g clip-path="url(#trip_globe_clip)">
      <path d="M 12 31 C 17 28, 23 30, 24 35 C 25 39, 19 42, 20 47 C 21 51, 15 53, 12 49 Z" fill="#2a8c9e" fill-opacity="0.55"/>
      <path d="M 30 27 C 36 27, 42 32, 40 38 C 38 43, 32 42, 31 37 Z" fill="#2a8c9e" fill-opacity="0.5"/>
      <ellipse cx="26" cy="39" rx="19" ry="7.5" fill="none" stroke="#4fc3f7" stroke-opacity="0.28" stroke-width="1.8"/>
      <ellipse cx="26" cy="39" rx="8.5" ry="19" fill="none" stroke="#4fc3f7" stroke-opacity="0.28" stroke-width="1.8"/>
      <circle cx="26" cy="39" r="19" fill="url(#trip_gloss)"/>
    </g>
    <path d="M 12 29 A 24 24 0 0 1 42 15" fill="none" stroke="url(#trip_arc)" stroke-width="2.8" stroke-linecap="round" stroke-dasharray="4 4.5"/>
    <g transform="translate(47, 15) rotate(-32)">
      <path d="M 11 0 C 11 -1.8 7.5 -2.6 3.5 -2.6 L -3.5 -11.5 L -6.8 -11.5 L -2.5 -2.6 L -8.5 -2.2 L -11.2 -5.8 L -13.4 -5.8 L -11.6 0 L -13.4 5.8 L -11.2 5.8 L -8.5 2.2 L -2.5 2.6 L -6.8 11.5 L -3.5 11.5 L 3.5 2.6 C 7.5 2.6 11 1.8 11 0 Z"
            fill="url(#trip_plane_gold)" stroke="#6e530c" stroke-width="1.2" stroke-linejoin="round"/>
      <path d="M 8.5 -0.6 L -1.5 -0.6" stroke="#fff9db" stroke-width="1.4" stroke-linecap="round"/>
    </g>
  </g>
""",
    )

    # 2. world.svg
    write_svg(
        "world.svg",
        """ <radialGradient id="world_ocean" cx="35%" cy="28%" r="72%">
<stop offset="0%" stop-color="#1d3b66"/>
<stop offset="55%" stop-color="#0f213d"/>
<stop offset="100%" stop-color="#071021"/>
</radialGradient>
<linearGradient id="world_gold" x1="0%" y1="0%" x2="100%" y2="100%">
<stop offset="0%" stop-color="#f7df8b"/>
<stop offset="50%" stop-color="#d4af37"/>
<stop offset="100%" stop-color="#8c6d14"/>
</linearGradient>
<linearGradient id="world_rim" x1="0%" y1="0%" x2="100%" y2="100%">
<stop offset="0%" stop-color="#7ab8ff" stop-opacity="0.72"/>
<stop offset="50%" stop-color="#d4af37" stop-opacity="0.58"/>
<stop offset="100%" stop-color="#13294b" stop-opacity="0.45"/>
</linearGradient>
<radialGradient id="world_gloss" cx="30%" cy="24%" r="52%">
<stop offset="0%" stop-color="#ffffff" stop-opacity="0.42"/>
<stop offset="100%" stop-color="#ffffff" stop-opacity="0"/>
</radialGradient>
<clipPath id="world_clip">
<circle cx="32" cy="32" r="26.5"/>
</clipPath>
""",
        """ <g>
<circle cx="32" cy="32" r="26.5" fill="url(#world_ocean)"/>
<g clip-path="url(#world_clip)">
<ellipse cx="32" cy="32" rx="26.5" ry="9.5" fill="none" stroke="#6aa6e8" stroke-opacity="0.34" stroke-width="2.2"/>
<ellipse cx="32" cy="32" rx="13" ry="26.5" fill="none" stroke="#6aa6e8" stroke-opacity="0.34" stroke-width="2.2"/>
<line x1="5.5" y1="32" x2="58.5" y2="32" stroke="#6aa6e8" stroke-opacity="0.3" stroke-width="2.2"/>
<line x1="32" y1="5.5" x2="32" y2="58.5" stroke="#6aa6e8" stroke-opacity="0.26" stroke-width="2.2"/>
<path d="M 4 13 L 23 11 L 26 16 L 22 22 L 18 26 L 20 30 L 17 32 L 12 28 L 7 25 L 4 20 Z"
fill="url(#world_gold)"/>
<path d="M 18 33 L 25 35 L 28 41 L 24 49 L 19 56 L 16 53 L 16 42 L 15 36 Z"
fill="url(#world_gold)"/>
<path d="M 27 7 L 35 7 L 33 13 L 28 13 Z"
fill="url(#world_gold)"/>
<path d="M 38 11 L 55 10 L 58 18 L 52 21 L 46 21 L 41 23 L 37 21 L 38 16 L 42 15 Z"
fill="url(#world_gold)"/>
<path d="M 36 25 L 47 24 L 54 29 L 55 36 L 50 45 L 45 53 L 41 51 L 40 41 L 35 35 L 34 29 Z"
fill="url(#world_gold)"/>
<circle cx="32" cy="32" r="26.5" fill="url(#world_gloss)"/>
</g>
<circle cx="32" cy="32" r="26.5" fill="none" stroke="url(#world_rim)" stroke-width="2.6"/>
</g>
""",
    )

    # 3. cluster.svg
    write_svg(
        "cluster.svg",
        """    <radialGradient id="cluster_red" cx="35%" cy="25%" r="75%">
      <stop offset="0%" stop-color="#ff8a80"/>
      <stop offset="45%" stop-color="#ef5350"/>
      <stop offset="100%" stop-color="#8e1313"/>
    </radialGradient>
    <linearGradient id="cluster_rim" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#ffcdd2" stop-opacity="0.85"/>
      <stop offset="100%" stop-color="#6e0d0d" stop-opacity="0.5"/>
    </linearGradient>
    <radialGradient id="cluster_core" cx="50%" cy="45%" r="55%">
      <stop offset="0%" stop-color="#3b0909"/>
      <stop offset="100%" stop-color="#1c0404"/>
    </radialGradient>
    <radialGradient id="cluster_dot" cx="35%" cy="30%" r="70%">
      <stop offset="0%" stop-color="#fff6d6"/>
      <stop offset="55%" stop-color="#ffb300"/>
      <stop offset="100%" stop-color="#ef5350"/>
    </radialGradient>
""",
        """  <g>
    <ellipse cx="32" cy="56.5" rx="13" ry="3.5" fill="#ef5350" fill-opacity="0.28" stroke="#ef5350" stroke-opacity="0.55" stroke-width="2"/>
    <path d="M 32 5 C 19.5 5 10 14.3 10 26.5 C 10 40.5 27.5 52.8 30.6 54.9 C 31.4 55.5 32.6 55.5 33.4 54.9 C 36.5 52.8 54 40.5 54 26.5 C 54 14.3 44.5 5 32 5 Z"
          fill="url(#cluster_red)" stroke="url(#cluster_rim)" stroke-width="2.5"/>
    <path d="M 15.5 22 C 16.5 14 23 9.5 30 9" fill="none" stroke="#ffffff" stroke-opacity="0.5" stroke-width="2.6" stroke-linecap="round"/>
    <circle cx="32" cy="25.5" r="12.5" fill="url(#cluster_core)" stroke="#ff8a80" stroke-opacity="0.35" stroke-width="1.8"/>
    <circle cx="32" cy="20.2" r="3.4" fill="url(#cluster_dot)"/>
    <circle cx="26.8" cy="28.8" r="3.4" fill="url(#cluster_dot)"/>
    <circle cx="37.2" cy="28.8" r="3.4" fill="url(#cluster_dot)"/>
  </g>
""",
    )

    def make_season_calendar(prefix, accent_light, accent_main, accent_dark, mosquitoes_svg, extra_badge=""):
        write_svg(
            f"{prefix}.svg",
            f"""    <linearGradient id="{prefix}_body" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#2a2d36"/>
      <stop offset="100%" stop-color="#16181e"/>
    </linearGradient>
    <linearGradient id="{prefix}_header" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{accent_light}"/>
      <stop offset="55%" stop-color="{accent_main}"/>
      <stop offset="100%" stop-color="{accent_dark}"/>
    </linearGradient>
    <linearGradient id="{prefix}_rim" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="{accent_main}" stop-opacity="0.45"/>
    </linearGradient>
""",
            f"""  <g>
    <rect x="8" y="11" width="48" height="47" rx="9" fill="url(#{prefix}_body)" stroke="url(#{prefix}_rim)" stroke-width="2.5"/>
    <path d="M 8 20 C 8 15 12 11 17 11 L 47 11 C 52 11 56 15 56 20 L 56 24 L 8 24 Z" fill="url(#{prefix}_header)"/>
    <line x1="12" y1="14.5" x2="52" y2="14.5" stroke="#ffffff" stroke-opacity="0.42" stroke-width="2.2" stroke-linecap="round"/>
    <rect x="19" y="6" width="4.5" height="10" rx="2.2" fill="#e6e9f0" stroke="#15161a" stroke-width="1.2"/>
    <rect x="40.5" y="6" width="4.5" height="10" rx="2.2" fill="#e6e9f0" stroke="#15161a" stroke-width="1.2"/>
{mosquitoes_svg}{extra_badge}  </g>
""",
        )

    # 4. season_off.svg
    make_season_calendar(
        "season_off",
        "#a5d6a7",
        "#66bb6a",
        "#2e7d32",
        mosquito_silhouette(32, 41, scale=1.45, angle=-18, color="#81c784", wing_color="#c8e6c9"),
    )

    # 5. season_in.svg
    m_in = (
        mosquito_silhouette(24, 36, scale=1.18, angle=-24, color="#ffca28", wing_color="#fff3cd")
        + mosquito_silhouette(40, 46, scale=1.18, angle=-14, color="#ffb300", wing_color="#ffe082")
    )
    make_season_calendar("season_in", "#ffe082", "#ffb300", "#b26a00", m_in)

    # 6. season_peak.svg
    m_peak = (
        mosquito_silhouette(22, 34, scale=0.98, angle=-26, color="#ff8a80", wing_color="#ffcdd2")
        + mosquito_silhouette(39, 34, scale=0.98, angle=-16, color="#ff8a80", wing_color="#ffcdd2")
        + mosquito_silhouette(26, 48, scale=1.02, angle=-20, color="#ef5350", wing_color="#ffcdd2")
    )
    flame_badge = """    <path d="M 48 38 C 51 42 54.5 45.2 54.5 49.5 C 54.5 53.5 51.3 56.5 47.5 56.5 C 43.7 56.5 40.8 53.6 40.8 49.8 C 40.8 47.4 42.1 45.4 43.5 44 C 43.3 46.2 44.6 47.3 45.8 47.3 C 45.2 44.2 46.3 40.8 48 38 Z"
          fill="#ff7043" stroke="#15161a" stroke-width="1.6" stroke-linejoin="round"/>
    <path d="M 47.6 46.5 C 49.3 48.4 50.4 49.9 50.4 51.8 C 50.4 53.4 49.1 54.6 47.5 54.6 C 45.9 54.6 44.7 53.4 44.7 51.8 C 44.7 50.3 46.1 48.6 47.6 46.5 Z"
          fill="#ffe082"/>
"""
    make_season_calendar("season_peak", "#ff8a80", "#ef5350", "#9a1b1b", m_peak, flame_badge)

    # 7. estimate.svg
    write_svg(
        "estimate.svg",
        """    <linearGradient id="estimate_gold" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#fae18c"/>
      <stop offset="50%" stop-color="#d4af37"/>
      <stop offset="100%" stop-color="#8f6f14"/>
    </linearGradient>
    <linearGradient id="estimate_bar_muted" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#8b7328"/>
      <stop offset="100%" stop-color="#4d3f14"/>
    </linearGradient>
    <linearGradient id="estimate_sparkle" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="55%" stop-color="#ffe082"/>
      <stop offset="100%" stop-color="#d4af37"/>
    </linearGradient>
""",
        """  <g>
    <line x1="7" y1="56" x2="57" y2="56" stroke="#d4af37" stroke-opacity="0.55" stroke-width="2.6" stroke-linecap="round"/>
    <rect x="9" y="37" width="9.5" height="16" rx="2.5" fill="url(#estimate_bar_muted)"/>
    <rect x="21.5" y="29" width="9.5" height="24" rx="2.5" fill="url(#estimate_gold)"/>
    <line x1="23.5" y1="31.5" x2="29" y2="31.5" stroke="#fff7d6" stroke-opacity="0.6" stroke-width="2" stroke-linecap="round"/>
    <rect x="34" y="21" width="9.5" height="32" rx="2.5" fill="url(#estimate_gold)"/>
    <line x1="36" y1="23.5" x2="41.5" y2="23.5" stroke="#fff7d6" stroke-opacity="0.65" stroke-width="2" stroke-linecap="round"/>
    <rect x="46.5" y="16" width="9.5" height="37" rx="2.5" fill="#d4af37" fill-opacity="0.26"
          stroke="#fae18c" stroke-width="2.5" stroke-dasharray="4 3"/>
    <path d="M 51.2 4.5 L 52.8 9.2 L 57.5 10.8 L 52.8 12.4 L 51.2 17.1 L 49.6 12.4 L 44.9 10.8 L 49.6 9.2 Z"
          fill="url(#estimate_sparkle)"/>
    <circle cx="43.5" cy="6.5" r="1.6" fill="#ffe082"/>
  </g>
""",
    )

    # 8. home.svg
    write_svg(
        "home.svg",
        """    <radialGradient id="home_glow" cx="50%" cy="52%" r="50%">
      <stop offset="0%" stop-color="#ffd54f" stop-opacity="0.45"/>
      <stop offset="65%" stop-color="#d4af37" stop-opacity="0.14"/>
      <stop offset="100%" stop-color="#d4af37" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="home_gold_body" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#f7df8b"/>
      <stop offset="50%" stop-color="#d4af37"/>
      <stop offset="100%" stop-color="#876812"/>
    </linearGradient>
    <linearGradient id="home_roof_gold" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#fff2b8"/>
      <stop offset="45%" stop-color="#e3be49"/>
      <stop offset="100%" stop-color="#9c7916"/>
    </linearGradient>
""",
        """  <g>
    <circle cx="32" cy="34" r="29" fill="url(#home_glow)"/>
    <path d="M 15 30 L 32 16.5 L 49 30 L 49 51 C 49 53.5 47 55.5 44.5 55.5 L 19.5 55.5 C 17 55.5 15 53.5 15 51 Z"
          fill="url(#home_gold_body)" stroke="#fff0b3" stroke-opacity="0.55" stroke-width="2"/>
    <path d="M 27 55.5 L 27 41.5 C 27 39.2 28.8 37.5 31 37.5 L 33 37.5 C 35.2 37.5 37 39.2 37 41.5 L 37 55.5 Z"
          fill="#1b1811" stroke="#fae18c" stroke-opacity="0.5" stroke-width="1.8"/>
    <path d="M 8 31.5 L 32 11.5 L 56 31.5" fill="none" stroke="url(#home_roof_gold)" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/>
    <path d="M 11 29.2 L 32 11.8 L 53 29.2" fill="none" stroke="#fffbe6" stroke-opacity="0.7" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
  </g>
""",
    )

    # 9. season.svg
    write_svg(
        "season.svg",
        """    <linearGradient id="season_arc_grad" x1="15%" y1="85%" x2="85%" y2="15%">
      <stop offset="0%" stop-color="#66bb6a"/>
      <stop offset="52%" stop-color="#ffb300"/>
      <stop offset="100%" stop-color="#ef5350"/>
    </linearGradient>
    <radialGradient id="season_center_bg" cx="40%" cy="35%" r="65%">
      <stop offset="0%" stop-color="#272932"/>
      <stop offset="100%" stop-color="#14151a"/>
    </radialGradient>
""",
        f"""  <g>
    <circle cx="32" cy="32" r="18" fill="url(#season_center_bg)"/>
    <circle cx="32" cy="32" r="23.5" fill="none" stroke="#323540" stroke-width="6.5"/>
    <circle cx="32" cy="32" r="23.5" fill="none" stroke="url(#season_arc_grad)" stroke-width="6.5"
            stroke-linecap="round" stroke-dasharray="103.4 148" transform="rotate(-90 32 32)"/>
    <circle cx="32" cy="32" r="24.5" fill="none" stroke="#ffffff" stroke-opacity="0.32" stroke-width="1.6"
            stroke-linecap="round" stroke-dasharray="88 160" transform="rotate(-86 32 32)"/>
{mosquito_silhouette(32, 32, scale=1.22, angle=-22, color="#f3f5fa", wing_color="#ffffff")}  </g>
""",
    )

    # 10. trend_up.svg & trend_down.svg
    def make_trend_badge(prefix, light_c, main_c, dark_c, rim_c, arrow_path):
        write_svg(
            f"{prefix}.svg",
            f"""    <radialGradient id="{prefix}_bg" cx="34%" cy="26%" r="74%">
      <stop offset="0%" stop-color="{light_c}"/>
      <stop offset="48%" stop-color="{main_c}"/>
      <stop offset="100%" stop-color="{dark_c}"/>
    </radialGradient>
    <linearGradient id="{prefix}_rim" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{rim_c}" stop-opacity="0.9"/>
      <stop offset="100%" stop-color="{dark_c}" stop-opacity="0.5"/>
    </linearGradient>
    <radialGradient id="{prefix}_gloss" cx="35%" cy="22%" r="48%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.48"/>
      <stop offset="100%" stop-color="#ffffff" stop-opacity="0"/>
    </radialGradient>
""",
            f"""  <g>
    <circle cx="32" cy="32" r="27" fill="url(#{prefix}_bg)" stroke="url(#{prefix}_rim)" stroke-width="2.5"/>
    <ellipse cx="32" cy="18" rx="18" ry="10" fill="url(#{prefix}_gloss)"/>
    <path d="{arrow_path}" fill="none" stroke="#ffffff" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>
  </g>
""",
        )

    make_trend_badge(
        "trend_up",
        "#ff8a80",
        "#ef5350",
        "#8e1313",
        "#ffcdd2",
        "M 19 42 L 30 31 L 36 37 L 45 22 M 34 22 L 45 22 L 45 33",
    )

    make_trend_badge(
        "trend_down",
        "#a5d6a7",
        "#66bb6a",
        "#1b5e20",
        "#c8e6c9",
        "M 19 22 L 30 33 L 36 27 L 45 42 M 34 42 L 45 42 L 45 31",
    )


if __name__ == "__main__":
    build_all_icons()
