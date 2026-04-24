"""
Generate a self-contained animated HTML chat visualization from a transcript JSON.
Open the output file in any browser — no server required.

Usage:
  python scripts/visualize.py                          # visualize most recent transcript
  python scripts/visualize.py transcripts/foo.json     # specific file
  python scripts/visualize.py --latest --mode multi    # most recent multi-agent run
  python scripts/visualize.py --open                   # auto-open in browser after generating
  python scripts/visualize.py --out custom_name.html   # custom output filename
"""

import sys
import json
import argparse
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from utils import transcript as transcript_store

# ---------------------------------------------------------------------------
# Persona config — color, initials, and which side of the chat
# ---------------------------------------------------------------------------

PERSONAS = {
    "Business Analyst":        {"color": "#29b6d4", "initials": "BA",  "side": "left"},
    "Chief Financial Officer": {"color": "#ffa040", "initials": "CFO", "side": "left"},
    "VP of Marketing":         {"color": "#b388ff", "initials": "MKT", "side": "left"},
    "VP of Operations":        {"color": "#66bb6a", "initials": "OPS", "side": "left"},
    "Chief Executive Officer": {"color": "#ef5350", "initials": "CEO", "side": "right"},
    "Chief Strategy Officer":  {"color": "#26a69a", "initials": "CSO", "side": "right"},
    "LLM":                     {"color": "#42a5f5", "initials": "AI",  "side": "left"},
}

DEFAULT_PERSONA = {"color": "#90a4ae", "initials": "??", "side": "left"}


def _persona(role: str) -> dict:
    return PERSONAS.get(role, {**DEFAULT_PERSONA, "initials": role[:2].upper()})


# ---------------------------------------------------------------------------
# HTML template — fully self-contained, no external deps
# ---------------------------------------------------------------------------

def _build_html(data: dict) -> str:
    turns = data["transcript"]
    mode_label = data.get("mode_label", data.get("mode", "Transcript"))
    model = data.get("model", "")
    timestamp = data.get("timestamp", "")[:19]
    elapsed = data.get("elapsed_seconds", "")
    n_turns = len(turns)

    turns_json = json.dumps(turns, ensure_ascii=False)
    personas_json = json.dumps(PERSONAS, ensure_ascii=False)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{mode_label}</title>
<style>
  *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}

  body {{
    background: #0d1117;
    color: #e6edf3;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif;
    height: 100dvh;
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }}

  /* ── Header ── */
  header {{
    background: #161b22;
    border-bottom: 1px solid #30363d;
    padding: 12px 20px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-shrink: 0;
  }}
  header h1 {{ font-size: 15px; font-weight: 600; }}
  header .meta {{ font-size: 11px; color: #8b949e; text-align: right; line-height: 1.6; }}

  /* ── Chat area ── */
  #chat {{
    flex: 1;
    overflow-y: auto;
    padding: 20px 16px 8px;
    scroll-behavior: smooth;
  }}
  #chat-inner {{
    max-width: 780px;
    margin: 0 auto;
    display: flex;
    flex-direction: column;
    gap: 4px;
  }}

  /* ── Round divider ── */
  .round-divider {{
    text-align: center;
    margin: 20px 0 12px;
    display: flex;
    align-items: center;
    gap: 10px;
  }}
  .round-divider::before,
  .round-divider::after {{
    content: "";
    flex: 1;
    height: 1px;
    background: #21262d;
  }}
  .round-divider span {{
    background: #161b22;
    color: #8b949e;
    font-size: 11px;
    font-weight: 600;
    padding: 3px 12px;
    border-radius: 10px;
    border: 1px solid #30363d;
    white-space: nowrap;
    text-transform: uppercase;
    letter-spacing: 0.06em;
  }}

  /* ── Message row ── */
  .msg-row {{
    display: flex;
    align-items: flex-start;
    gap: 10px;
    opacity: 0;
    transform: translateY(10px);
    transition: opacity 0.35s ease, transform 0.35s ease;
    margin: 6px 0;
  }}
  .msg-row.right {{ flex-direction: row-reverse; }}
  .msg-row.visible {{ opacity: 1; transform: translateY(0); }}

  /* ── Avatar ── */
  .avatar {{
    width: 34px;
    height: 34px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: 700;
    font-size: 11px;
    flex-shrink: 0;
    letter-spacing: 0.02em;
    margin-top: 2px;
  }}

  /* ── Bubble group ── */
  .bubble-group {{
    max-width: 72%;
    display: flex;
    flex-direction: column;
    gap: 3px;
  }}
  .msg-row.right .bubble-group {{ align-items: flex-end; }}

  .role-line {{
    display: flex;
    align-items: baseline;
    gap: 6px;
    padding: 0 4px;
  }}
  .msg-row.right .role-line {{ flex-direction: row-reverse; }}
  .role-name {{
    font-size: 11px;
    font-weight: 600;
  }}
  .round-tag {{
    font-size: 10px;
    color: #484f58;
  }}

  /* ── Bubble ── */
  .bubble {{
    background: #21262d;
    border: 1px solid #30363d;
    padding: 10px 14px;
    font-size: 13.5px;
    line-height: 1.65;
    white-space: pre-wrap;
    word-break: break-word;
    max-width: 100%;
  }}
  .msg-row.left  .bubble {{ border-radius: 4px 16px 16px 16px; }}
  .msg-row.right .bubble {{ border-radius: 16px 4px 16px 16px; }}

  .context-line {{
    font-size: 10px;
    color: #484f58;
    padding: 0 4px;
    line-height: 1.4;
  }}
  .msg-row.right .context-line {{ text-align: right; }}

  /* ── Typing indicator ── */
  .typing-row {{
    display: flex;
    align-items: flex-start;
    gap: 10px;
    opacity: 0;
    transition: opacity 0.2s ease;
    margin: 6px 0;
  }}
  .typing-row.right {{ flex-direction: row-reverse; }}
  .typing-row.visible {{ opacity: 1; }}
  .typing-dots {{
    background: #21262d;
    border: 1px solid #30363d;
    border-radius: 16px;
    padding: 10px 16px;
    display: flex;
    gap: 5px;
    align-items: center;
  }}
  .typing-dots span {{
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #8b949e;
    display: block;
    animation: typingBounce 1.1s infinite ease-in-out;
  }}
  .typing-dots span:nth-child(2) {{ animation-delay: 0.18s; }}
  .typing-dots span:nth-child(3) {{ animation-delay: 0.36s; }}
  @keyframes typingBounce {{
    0%, 60%, 100% {{ transform: translateY(0); opacity: 0.5; }}
    30% {{ transform: translateY(-5px); opacity: 1; }}
  }}

  /* ── Controls ── */
  #controls {{
    background: #161b22;
    border-top: 1px solid #30363d;
    padding: 10px 20px;
    display: flex;
    align-items: center;
    gap: 10px;
    flex-shrink: 0;
  }}
  #progress-wrap {{
    flex: 1;
    background: #21262d;
    border-radius: 4px;
    height: 4px;
    overflow: hidden;
  }}
  #progress-bar {{
    height: 100%;
    background: #238636;
    width: 0%;
    transition: width 0.3s ease;
    border-radius: 4px;
  }}
  #turn-counter {{
    font-size: 11px;
    color: #8b949e;
    white-space: nowrap;
    min-width: 60px;
    text-align: right;
  }}
  .btn {{
    background: #21262d;
    color: #e6edf3;
    border: 1px solid #30363d;
    border-radius: 6px;
    padding: 6px 14px;
    font-size: 12px;
    font-weight: 500;
    cursor: pointer;
    transition: background 0.15s;
    white-space: nowrap;
  }}
  .btn:hover {{ background: #30363d; }}
  .btn.primary {{ background: #238636; border-color: #238636; }}
  .btn.primary:hover {{ background: #2ea043; }}
</style>
</head>
<body>

<header>
  <h1>{mode_label}</h1>
  <div class="meta">
    {model} &nbsp;·&nbsp; {timestamp}<br>
    {elapsed}s &nbsp;·&nbsp; {n_turns} turns
  </div>
</header>

<div id="chat"><div id="chat-inner"></div></div>

<div id="controls">
  <button class="btn primary" id="btn-play" onclick="togglePlay()">⏸ Pause</button>
  <button class="btn" id="btn-restart" onclick="restart()">↺ Restart</button>
  <div id="progress-wrap"><div id="progress-bar"></div></div>
  <div id="turn-counter">0 / {n_turns}</div>
</div>

<script>
const TURNS = {turns_json};
const PERSONAS = {personas_json};
const DEFAULT_COLOR = "#90a4ae";

const chatInner = document.getElementById("chat-inner");
const progressBar = document.getElementById("progress-bar");
const turnCounter = document.getElementById("turn-counter");
const btnPlay = document.getElementById("btn-play");

const TYPING_MS = 2000;       // how long the typing indicator shows
const MIN_PAUSE_MS = 1200;    // minimum pause between messages
const CHARS_PER_MS = 0.06;    // reading-speed factor (longer msgs → longer pause)
const MAX_PAUSE_MS = 6000;

let idx = 0;
let playing = true;
let timer = null;
let currentRound = null;

function persona(role) {{
  return PERSONAS[role] || {{ color: DEFAULT_COLOR, initials: role.slice(0, 2).toUpperCase(), side: "left" }};
}}

function sleep(ms) {{
  return new Promise(r => {{ timer = setTimeout(r, ms); }});
}}

function scrollToBottom() {{
  const chat = document.getElementById("chat");
  chat.scrollTop = chat.scrollHeight;
}}

function insertRoundDivider(round) {{
  const div = document.createElement("div");
  div.className = "round-divider";
  div.innerHTML = `<span>Round ${{round}}</span>`;
  chatInner.appendChild(div);
}}

function createTypingRow(role, side) {{
  const p = persona(role);
  const row = document.createElement("div");
  row.className = `typing-row ${{side}}`;
  row.innerHTML = `
    <div class="avatar" style="background:${{p.color}};color:#fff">${{p.initials}}</div>
    <div class="typing-dots"><span></span><span></span><span></span></div>
  `;
  chatInner.appendChild(row);
  requestAnimationFrame(() => row.classList.add("visible"));
  return row;
}}

function createMessageRow(turn) {{
  const p = persona(turn.role);
  const side = p.side;
  const roundTag = turn.round ? `Round ${{turn.round}}` : "";
  const contextText = (turn.context_from && turn.context_from.length)
    ? `↳ read: ${{turn.context_from.join(", ")}}`
    : (idx === 0 ? "↳ first speaker — no prior context" : "");

  const row = document.createElement("div");
  row.className = `msg-row ${{side}}`;
  row.innerHTML = `
    <div class="avatar" style="background:${{p.color}};color:#fff">${{p.initials}}</div>
    <div class="bubble-group">
      <div class="role-line">
        <span class="role-name" style="color:${{p.color}}">${{turn.role}}</span>
        ${{roundTag ? `<span class="round-tag">${{roundTag}}</span>` : ""}}
      </div>
      <div class="bubble">${{escHtml(turn.output)}}</div>
      ${{contextText ? `<div class="context-line">${{escHtml(contextText)}}</div>` : ""}}
    </div>
  `;
  chatInner.appendChild(row);
  requestAnimationFrame(() => {{
    requestAnimationFrame(() => row.classList.add("visible"));
  }});
  return row;
}}

function escHtml(str) {{
  return str.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
}}

function updateProgress() {{
  const pct = TURNS.length ? (idx / TURNS.length) * 100 : 0;
  progressBar.style.width = pct + "%";
  turnCounter.textContent = `${{idx}} / ${{TURNS.length}}`;
}}

async function showNext() {{
  if (idx >= TURNS.length) {{
    progressBar.style.width = "100%";
    turnCounter.textContent = `${{TURNS.length}} / ${{TURNS.length}}`;
    btnPlay.textContent = "✓ Done";
    btnPlay.disabled = true;
    return;
  }}

  const turn = TURNS[idx];

  // Round divider when round changes
  if (turn.round !== undefined && turn.round !== currentRound) {{
    currentRound = turn.round;
    insertRoundDivider(currentRound);
    scrollToBottom();
    await sleep(400);
    if (!playing) return;
  }}

  // Typing indicator
  const typingRow = createTypingRow(turn.role, persona(turn.role).side);
  scrollToBottom();
  await sleep(TYPING_MS);
  if (!playing) {{ typingRow.remove(); return; }}
  typingRow.remove();

  // Message bubble
  createMessageRow(turn);
  idx++;
  updateProgress();
  scrollToBottom();

  // Pause before next message (scales with output length)
  const pause = Math.min(MIN_PAUSE_MS + turn.output.length * CHARS_PER_MS, MAX_PAUSE_MS);
  await sleep(pause);
  if (playing) showNext();
}}

function togglePlay() {{
  playing = !playing;
  if (playing) {{
    btnPlay.textContent = "⏸ Pause";
    if (idx < TURNS.length) showNext();
  }} else {{
    btnPlay.textContent = "▶ Play";
    if (timer) clearTimeout(timer);
  }}
}}

function restart() {{
  playing = false;
  if (timer) clearTimeout(timer);
  chatInner.innerHTML = "";
  idx = 0;
  currentRound = null;
  updateProgress();
  btnPlay.textContent = "⏸ Pause";
  btnPlay.disabled = false;
  playing = true;
  showNext();
}}

// Auto-start
showNext();
</script>
</body>
</html>"""


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Generate an animated chat HTML from a transcript")
    parser.add_argument("file", nargs="?", help="Path to a transcript JSON file")
    parser.add_argument("--latest", action="store_true", help="Use the most recent transcript")
    parser.add_argument("--mode", choices=["llm", "single", "multi"],
                        help="Filter --latest by mode")
    parser.add_argument("--transcripts-dir", default="transcripts", metavar="DIR")
    parser.add_argument("--out", metavar="FILE", help="Output HTML filename")
    parser.add_argument("--open", action="store_true", dest="open_browser",
                        help="Open in browser after generating")
    args = parser.parse_args()

    transcripts_dir = Path(args.transcripts_dir)

    if args.file:
        src = Path(args.file)
    elif args.latest:
        files = transcript_store.list_transcripts(transcripts_dir)
        if args.mode:
            files = [f for f in files if f.stem.endswith(f"_{args.mode}")]
        if not files:
            print("No matching transcripts found.")
            sys.exit(1)
        src = files[0]
    else:
        files = transcript_store.list_transcripts(transcripts_dir)
        if not files:
            print(f"No transcripts found in {transcripts_dir}/")
            sys.exit(1)
        src = files[0]

    data = transcript_store.load(src)
    html = _build_html(data)

    if args.out:
        out_path = Path(args.out)
    else:
        case_name = data.get("case_study_name", src.parent.name)
        anim_dir = Path("animations") / case_name
        anim_dir.mkdir(parents=True, exist_ok=True)
        out_path = anim_dir / (src.stem + ".html")
    out_path.write_text(html, encoding="utf-8")
    print(f"Saved → {out_path}")

    if args.open_browser:
        webbrowser.open(out_path.resolve().as_uri())


if __name__ == "__main__":
    main()
