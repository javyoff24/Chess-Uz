import { Chess } from "chess.js";
import { Chessground } from "chessground";
import "chessground/assets/chessground.base.css";
import "chessground/assets/chessground.brown.css";
import "chessground/assets/chessground.cburnett.css";
import "./style.css";

const tg = window.Telegram?.WebApp;
tg?.ready(); tg?.expand();
const rawApi = (import.meta.env.VITE_API_URL || "").replace(/\/$/, "");
const API = rawApi && !/^https?:\/\//i.test(rawApi) ? `https://${rawApi}` : rawApi;
const initData = tg?.initData || "";
let gameId = null, color = "white", ws = null, chess = new Chess(), pgn = "";
const boardEl = document.getElementById("board");
const statusEl = document.getElementById("status");
const movesEl = document.getElementById("moves");
function legalDests() {
  const map = new Map();
  for (const m of chess.moves({ verbose: true })) {
    if (!map.has(m.from)) map.set(m.from, []);
    map.get(m.from).push(m.to);
  }
  return map;
}
const ground = Chessground(boardEl, {
  orientation: color, coordinates: true, viewOnly: false,
  movable: { free: false, color, dests: legalDests(), events: { after: onMove } },
  drawable: { enabled: true }, animation: { enabled: true, duration: 180 },
  highlight: { lastMove: true, check: true }
});
function syncBoard(lastMove) {
  ground.set({ fen: chess.fen(), turnColor: chess.turn() === "w" ? "white" : "black",
    movable: { color: chess.turn() === "w" ? "white" : "black", dests: legalDests() },
    lastMove: lastMove ? [lastMove.slice(0,2), lastMove.slice(2,4)] : undefined,
    check: chess.isCheck() });
  movesEl.innerHTML = chess.history().map((m,i)=>'<li>'+(i%2===0?Math.floor(i/2)+1+'. ':'')+m+'</li>').join("");
}
async function authQuery() { return 'init_data='+encodeURIComponent(initData); }
async function create(mode) {
  if (!initData) { statusEl.textContent = "Mini App’ni Telegram ichidan oching."; return; }
  const res = await fetch(`${API}/games?${await authQuery()}`, { method:"POST", headers:{"Content-Type":"application/json"},
    body:JSON.stringify({mode, minutes:+document.getElementById("minutes").value, increment:0, level:+document.getElementById("level").value}) });
  const data = await res.json();
  if (!res.ok) { statusEl.textContent = data.detail || "Xatolik"; return; }
  gameId=data.game_id; color=data.color; chess.reset(); ground.set({orientation:color}); syncBoard();
  statusEl.textContent = mode==="bot" ? "Bot bilan o‘yin boshlandi" : "Partiya yaratildi";
  if (data.invite_url) { await navigator.clipboard?.writeText(data.invite_url); statusEl.textContent += " · Taklif havolasi nusxalandi"; }
  connect();
}
function connect() {
  ws?.close();
  const base = API || location.origin;
  const socketUrl = new URL(`/ws/${gameId}`, base);
  socketUrl.protocol = socketUrl.protocol === "https:" ? "wss:" : "ws:";
  socketUrl.searchParams.set("init_data", initData);
  ws = new WebSocket(socketUrl);
  ws.onmessage = e => {
    const d=JSON.parse(e.data); chess.load(d.fen); pgn=d.pgn; syncBoard(d.last_move);
    statusEl.textContent=d.status==="finished" ? `Partiya tugadi: ${d.result}` : "Yurish navbati";
  };
}
async function onMove(orig,dest) {
  if (!gameId) return;
  const move=chess.moves({square:orig,verbose:true}).find(m=>m.to===dest);
  if (!move) { syncBoard(); return; }
  const uci=orig+dest+(move.promotion||"");
  const res=await fetch(`${API}/games/${gameId}/move?${await authQuery()}`,{method:"POST",
    headers:{"Content-Type":"application/json"},body:JSON.stringify({uci})});
  const d=await res.json();
  if (!res.ok) { statusEl.textContent=d.detail||"Yurish qabul qilinmadi"; syncBoard(); return; }
  chess.load(d.fen); pgn=d.pgn; syncBoard(d.last_move);
  if(d.status==="finished") statusEl.textContent=`Partiya tugadi: ${d.result}`;
}
document.getElementById("bot").onclick=()=>create("bot");
document.getElementById("friend").onclick=()=>create("friend");
document.getElementById("random").onclick=()=>create("random");
document.getElementById("pgn").onclick=()=>navigator.clipboard?.writeText(pgn);
document.getElementById("resign").onclick=async()=>{
  if(!gameId)return;
  const r=await fetch(`${API}/games/${gameId}/resign?${await authQuery()}`,{method:"POST"});
  const d=await r.json(); statusEl.textContent=`Partiya tugadi: ${d.result}`;
};
