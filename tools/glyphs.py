"""Draws the one-colour interface glyphs, ui/g_*.svg: one 48px grid, one 3.4px stroke, round joins.
Run: python3 tools/glyphs.py"""
import os
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ui")
G={
'machines':'<path d="M9 20h30l-3.2 17.5a3 3 0 0 1-3 2.5H15.200a3 3 0 0 1-3-2.500z"/><path d="M15 27l18 0M16 33.500l16 0M21 21v18M27 21v18" stroke-width="2.200"/><path d="M39 21l6-7"/><path d="M16 15v-7M24 15v-9M32 15v-7"/>',
'upgrades':'<path d="M18 21c-3 2-5 5-5 9v9a3 3 0 0 0 3 3h16a3 3 0 0 0 3-3v-9c0-4-2-7-5-9v-4H18z"/><path d="M21 17l1.500-11h3l1.500 11"/><path d="M24 28v8M20 32h8"/>',
'franchise':'<path d="M7 19l4-11h26l4 11"/><path d="M7 19c0 3.500 2.500 5.500 5.600 5.500s5.700-2 5.700-5.500c0 3.500 2.600 5.500 5.700 5.500s5.700-2 5.700-5.500c0 3.500 2.600 5.500 5.700 5.500S41 22.500 41 19z"/><path d="M11 25v16h26V25"/><path d="M20 41V31h8v10"/>',
'dex':'<path d="M13 13c6-7 18-8 24-1 6 7 4 17-2 23-6 6-16 8-23 3S6 20 13 13z"/><path d="M17 20h.1M30 16h.1M26 27h.1M17 32h.1M34 25h.1" stroke-width="4.600"/>',
'awards':'<circle cx="24" cy="29" r="12"/><path d="M17 18L10 5h9l5 9 5-9h9l-7 13"/><path d="M24 23.500l1.700 3.500 3.800.500-2.800 2.700.700 3.800-3.400-1.800-3.400 1.800.700-3.800-2.800-2.700 3.800-.500z" fill="#fff" stroke-width="1.200"/>',
'menu':'<path d="M8 14h32M8 24h32M8 34h32"/>',
'lock':'<rect x="11" y="21" width="26" height="20" rx="3"/><path d="M16 21v-6a8 8 0 0 1 16 0v6"/><path d="M24 29v5"/>',
'star':'<path d="M24 5l5.600 12 13 1.600-9.600 9 2.500 13L24 34.200 12.500 40.600l2.500-13-9.600-9 13-1.600z" fill="#fff"/>',
'star_o':'<path d="M24 5l5.600 12 13 1.600-9.600 9 2.500 13L24 34.200 12.500 40.600l2.500-13-9.600-9 13-1.600z"/>',
'peel':'<path d="M10 20h28v5H10z"/><path d="M14 25l4 9h12l4-9"/><path d="M24 34v9" stroke-width="5"/><path d="M16 14c4-6 12-6 16 0" stroke-width="2.600"/>',
'fry':'<path d="M8 23h32l-3 15a3 3 0 0 1-3 2.500H14a3 3 0 0 1-3-2.500z"/><path d="M16 16c-3-3 3-5 0-9M24 16c-3-3 3-5 0-9M32 16c-3-3 3-5 0-9" stroke-width="2.800"/>',
'sell':'<path d="M12 20h24l-3 22H15z"/><path d="M16 20V8M22 20V5M28 20V7M33 20V10" stroke-width="4"/>',
'hand':'<path d="M17 24V9a3 3 0 0 1 6 0v11M23 20V6a3 3 0 0 1 6 0v14M29 21V10a3 3 0 0 1 6 0v18c0 9-5 14-12 14-6 0-9-3-12-8l-4-8c-1.500-3 2-5 4.500-2.500L17 28"/>',
'speedy':'<circle cx="24" cy="27" r="15"/><path d="M24 27l6-7M20 5h8M24 5v7"/>',
'frenzies':'<path d="M25 4c2 9 12 13 12 24a13 13 0 0 1-26 0c0-6 3-9 6-13 1 4 3 5 4 5 2-5 1-10 4-16z"/>',
'earned':'<circle cx="24" cy="24" r="17"/><path d="M30 17c-2-2.500-10-3.500-11 1-1 5.500 11 4 11 10 0 5-9 5-12 1.500M24 11v26" stroke-width="3"/>',
'sold':'<path d="M12 20h24l-3 22H15z"/><path d="M16 20V8M22 20V5M28 20V7M33 20V10" stroke-width="4"/>',
'machines_n':'<circle cx="17" cy="15" r="6.500"/><path d="M5 41c0-10 5-16 12-16s12 6 12 16"/><path d="M31 9.500a6 6 0 0 1 0 11.500M35 27c5 2 8 7 8 14"/>',
'kinds':'<rect x="7" y="7" width="14" height="14" rx="2"/><rect x="27" y="7" width="14" height="14" rx="2"/><rect x="7" y="27" width="14" height="14" rx="2"/><rect x="27" y="27" width="14" height="14" rx="2"/>',
'golden':'<path d="M13 18c5-7 17-8 22-1 5 6 3 14-2 19-5 5-14 6-20 2s-5-13 0-20z"/><path d="M40 5v8M36 9h8M7 8v6M4 11h6" stroke-width="2.600"/>',
'orders':'<path d="M11 5h26v37l-4.300-3.500L28.300 42 24 38.500 19.700 42l-4.400-3.500L11 42z"/><path d="M17 14h14M17 21h14M17 28h8"/>',
'spuds':'<circle cx="21" cy="21" r="13"/><path d="M31 31l11 11" stroke-width="5"/>',
'stars':'<path d="M24 5l5.600 12 13 1.600-9.600 9 2.500 13L24 34.200 12.500 40.600l2.500-13-9.600-9 13-1.600z"/>',
'prestiges':'<path d="M7 19l4-11h26l4 11zM11 19v22h26V19M20 41V30h8v11"/>',
'hot_fail':'<circle cx="21" cy="29" r="13"/><path d="M30 19l4-4M34 15c1-5 5-6 8-4"/><path d="M42 5v.1M46 12v.1" stroke-width="4"/>',
'played':'<circle cx="24" cy="24" r="17"/><path d="M24 13v11l7 5"/>',
'total':'<path d="M13 13c6-7 18-8 24-1 6 7 4 17-2 23-6 6-16 8-23 3S6 20 13 13z"/><path d="M12 25c8-7 16-8 27-5" stroke-width="2.800"/>',
'upgrades_n':'<path d="M31 6a11 11 0 0 0-9 15L6 37l5 5 16-16a11 11 0 0 0 14-14l-7 6-5-5z"/>',
'check':'<path d="M9 25l10 10L39 12" stroke-width="5"/>',
'arrow':'<path d="M6 34C14 12 28 10 40 20M40 20l-2-11M40 20l-11 1"/>',
'hold':'<path d="M24 6v36M10 18l14-12 14 12" />',
}
G['machines_tab']=G['machines']
for k,v in G.items():
    open(os.path.join(OUT, f'g_{k}.svg'),'w').write(f'<svg xmlns="http://www.w3.org/2000/svg" width="96" height="96" viewBox="0 0 48 48"><g fill="none" stroke="#fff" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round">{v}</g></svg>')
