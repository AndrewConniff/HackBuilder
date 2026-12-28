# Fluent-style 24px outline icons (hand-drawn, stroke-based)
S='fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"'
ICONS = {
 "home": f'<path {S} d="M3.5 10.5 12 3.8l8.5 6.7V19a1.5 1.5 0 0 1-1.5 1.5h-4v-6h-6v6H5A1.5 1.5 0 0 1 3.5 19z"/>',
 "book": f'<path {S} d="M12 6.5C10.3 5.2 7.8 4.5 4 4.5v13c3.8 0 6.3.7 8 2 1.7-1.3 4.2-2 8-2v-13c-3.8 0-6.3.7-8 2zM12 6.5v13"/>',
 "diagram": f'<rect {S} x="3" y="3.5" width="7" height="5" rx="1.2"/><rect {S} x="14" y="3.5" width="7" height="5" rx="1.2"/><rect {S} x="8.5" y="15.5" width="7" height="5" rx="1.2"/><path {S} d="M6.5 8.5v3h11v-3M12 11.5v4"/>',
 "shield": f'<path {S} d="M12 3 4.5 5.8v5.6c0 4.6 3.1 8 7.5 9.6 4.4-1.6 7.5-5 7.5-9.6V5.8z"/><path {S} d="m8.8 12 2.2 2.2 4.4-4.4"/>',
 "bot": f'<rect {S} x="4" y="8" width="16" height="11" rx="3"/><path {S} d="M12 4.5V8M9 13h.01M15 13h.01M9.5 16h5"/><circle cx="12" cy="4" r="1.2" fill="currentColor"/>',
 "ground": f'<path {S} d="M6 3.5h8l4 4V20a.5.5 0 0 1-.5.5h-11A.5.5 0 0 1 6 20z"/><path {S} d="M14 3.5v4h4"/><circle {S} cx="11.5" cy="13" r="2.6"/><path {S} d="m13.4 14.9 2.3 2.3"/>',
 "personcheck": f'<circle {S} cx="10" cy="7.5" r="3.5"/><path {S} d="M3.5 20c0-3.6 2.9-6 6.5-6 1.2 0 2.3.3 3.2.7"/><path {S} d="m14.5 18 2 2 4-4.2"/>',
 "rocket": f'<path {S} d="M14.5 4.5c2.6-.9 4.6-.9 5 .0.4.4.4 2.4-.5 5L13 15.5 8.5 11z"/><path {S} d="M8.5 11 5 10.5l2.5-3 4-.3M13 15.5l.5 3.5 3-2.5.3-4"/><path {S} d="M6.5 15.5c-1.5.8-2 2.4-2 4 1.6 0 3.2-.5 4-2"/><circle {S} cx="15.5" cy="8.5" r="1.2"/>',
 "coach": f'<rect {S} x="5" y="4.5" width="14" height="16" rx="1.8"/><path {S} d="M9 4.5V3.5h6v1M8.5 10l1.5 1.5 2.5-2.5M8.5 15.5l1.5 1.5 2.5-2.5M14.5 10.5h2M14.5 16h2"/>',
 "warning": f'<path {S} d="M10.3 4.3 2.8 17.5A2 2 0 0 0 4.5 20.5h15a2 2 0 0 0 1.7-3L13.7 4.3a2 2 0 0 0-3.4 0z"/><path {S} d="M12 9.5v4.5M12 17h.01"/>',
 "bulb": f'<path {S} d="M9 17.5h6M10 20.5h4M12 3.5a6 6 0 0 0-3.5 10.9c.3.3.5.8.5 1.2v1.9h6v-1.9c0-.4.2-.9.5-1.2A6 6 0 0 0 12 3.5z"/>',
 "check": f'<circle {S} cx="12" cy="12" r="8.5"/><path {S} d="m8.3 12.3 2.5 2.5 5-5.2"/>',
 "clock": f'<circle {S} cx="12" cy="12" r="8.5"/><path {S} d="M12 7.5V12l3 2"/>',
 "target": f'<circle {S} cx="12" cy="12" r="8.5"/><circle {S} cx="12" cy="12" r="4.5"/><circle cx="12" cy="12" r="1.2" fill="currentColor"/>',
 "chevleft": f'<path {S} d="m14.5 6-6 6 6 6"/>',
 "chevright": f'<path {S} d="m9.5 6 6 6-6 6"/>',
 "data": f'<ellipse {S} cx="12" cy="6" rx="7" ry="2.5"/><path {S} d="M5 6v12c0 1.4 3.1 2.5 7 2.5s7-1.1 7-2.5V6M5 12c0 1.4 3.1 2.5 7 2.5s7-1.1 7-2.5"/>',
 "info": f'<circle {S} cx="12" cy="12" r="8.5"/><path {S} d="M12 11v5.5M12 7.8h.01"/>',
 "people": f'<circle {S} cx="9" cy="8" r="3.2"/><path {S} d="M3 19.5c0-3.2 2.7-5.5 6-5.5s6 2.3 6 5.5"/><circle {S} cx="17" cy="9" r="2.5"/><path {S} d="M16.5 14.2c2.6.2 4.5 2.2 4.5 4.8"/>',
 "flag": f'<path {S} d="M5.5 20.5v-16M5.5 4.5h11l-2.2 4 2.2 4h-11"/>',
 "map": f'<path {S} d="m3.5 6.5 5.5-2 6 2 5.5-2v13l-5.5 2-6-2-5.5 2zM9 4.5v13M15 6.5v13"/>',
 "lock": f'<rect {S} x="5" y="10.5" width="14" height="10" rx="2"/><path {S} d="M8 10.5V8a4 4 0 0 1 8 0v2.5M12 14.5v2.5"/>',
 "sparkle": f'<path {S} d="M12 3.5l1.6 4.9 4.9 1.6-4.9 1.6L12 16.5l-1.6-4.9L5.5 10l4.9-1.6z"/><path {S} d="M18.5 15.5l.7 2 2 .7-2 .7-.7 2-.7-2-2-.7 2-.7z"/>',
 "menu": f'<path {S} d="M4 7h16M4 12h16M4 17h16"/>',
 "key": f'<circle {S} cx="8" cy="15" r="4.5"/><path {S} d="M11.2 11.8 19.5 3.5M16.5 6.5l2.5 2.5M14.5 8.5l2 2"/>',
 "unlock": f'<rect {S} x="5" y="10.5" width="14" height="10" rx="2"/><path {S} d="M8 10.5V8a4 4 0 0 1 7.7-1.5M12 14.5v2.5"/>',
 "folder": f'<path {S} d="M3.5 7a1.5 1.5 0 0 1 1.5-1.5h4.2l2 2H19a1.5 1.5 0 0 1 1.5 1.5v9A1.5 1.5 0 0 1 19 19.5H5A1.5 1.5 0 0 1 3.5 18z"/>',
 "trophy": f'<path {S} d="M8 4.5h8v5a4 4 0 0 1-8 0zM8 6.5H5v1.5a3 3 0 0 0 3 3M16 6.5h3v1.5a3 3 0 0 1-3 3M12 13.5v3.5M8.5 20.5h7M9.5 17h5v3.5h-5z"/>',
}
ICONS["copy"]=f'<rect {S} x="8" y="8" width="12" height="12.5" rx="2"/><path {S} d="M16 8V5.5A1.5 1.5 0 0 0 14.5 4h-9A1.5 1.5 0 0 0 4 5.5v9A1.5 1.5 0 0 0 5.5 16H8"/>'
def icon(name, size=20, cls="ic"):
    return f'<svg class="{cls}" width="{size}" height="{size}" viewBox="0 0 24 24" aria-hidden="true">{ICONS[name]}</svg>'
ICONS["list"]=f'<rect {S} x="4" y="4" width="16" height="16" rx="2"/><path {S} d="M8 9h8M8 12.5h8M8 16h5"/>'
ICONS["table"]=f'<rect {S} x="3.5" y="4.5" width="17" height="15" rx="2"/><path {S} d="M3.5 9.5h17M3.5 14.5h17M9.5 4.5v15"/>'
ICONS["doc"]=f'<path {S} d="M6 3.5h8l4 4V20a.5.5 0 0 1-.5.5h-11A.5.5 0 0 1 6 20z"/><path {S} d="M14 3.5v4h4M9 12h6M9 15.5h6"/>'
ICONS["star"]=f'<path {S} d="M12 3.8l2.5 5.1 5.6.8-4 3.9.9 5.6-5-2.6-5 2.6.9-5.6-4-3.9 5.6-.8z"/>'
