import { useEffect, useRef, useState } from "react";
import { getTgContext } from "./tg";

const API_URL = "https://tez-duel-1.onrender.com";

export default function App() {
  const [status, setStatus] = useState("Yuklanmoqda...");
  const [roundToken, setRoundToken] = useState<string | null>(null);
  const [playing, setPlaying] = useState(false);
  const [result, setResult] = useState<string | null>(null);
  const [paymentId, setPaymentId] = useState<number | null>(null);
  const startTimeRef = useRef<number>(0);

  useEffect(() => {
    const { initData, challengerId } = getTgContext();
    setStatus(challengerId ? `Duel #${challengerId} tayyor` : "Oddiy rejim");

    fetch(`${API_URL}/auth`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ init_data: initData }),
    })
      .then((r) => (r.ok ? r.json() : Promise.reject(r.status)))
      .then(() => setStatus("Auth OK"))
      .catch(() => setStatus("Auth xato (Telegram ichidan och)"));
  }, []);

  async function startRound() {
    const { initData, challengerId } = getTgContext();
    setResult(null);

    const res = await fetch(`${API_URL}/round/start`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ init_data: initData, duel_id: challengerId }),
    });
    const data = await res.json();
    if (!data.round_token) {
      setResult("Token olinmadi (auth tekshir)");
      return;
    }
    setRoundToken(data.round_token);
    startTimeRef.current = performance.now();
    setPlaying(true);
  }

  async function stopAndSubmit() {
    if (!roundToken) return;
    const scoreMs = Math.round(performance.now() - startTimeRef.current);
    setPlaying(false);

    const { initData } = getTgContext();
    const res = await fetch(`${API_URL}/round/submit`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        init_data: initData,
        round_token: roundToken,
        score_ms: scoreMs,
      }),
    });
    const data = await res.json();
    setResult(
      data.ok
        ? `Natija: ${data.status.toUpperCase()} (${data.score_ms} ms)`
        : `Xato: ${data.detail || "submit"}`
    );
  }

  async function buyRevive(provider: "click" | "payme") {
    const { initData } = getTgContext();
    const res = await fetch(`${API_URL}/payment/revive/create`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ init_data: initData, provider }),
    });
    const data = await res.json();
    if (data.payment_id) {
      setPaymentId(data.payment_id);
      setResult(`Revive (#${data.payment_id}) — 5 000 so'm (${provider}) yaratildi`);
    }
  }

  function shareDuelLink() {
    const tg = (window as any).Telegram?.WebApp;
    const myId = tg?.initDataUnsafe?.user?.id || 123;
    const link = `https://t.me/TezDual_Bot/app?startapp=duel_${myId}`;
    navigator.clipboard?.writeText(link);
    setResult(`Havola nusxalandi: ${link}`);
  }

  return (
    <div style={{ padding: 20, fontFamily: "sans-serif" }}>
      <h2>5 Soniyalik Duel</h2>
      <p>Holat: {status}</p>

      {!playing ? (
        <button onClick={startRound}>Raundni boshlash</button>
      ) : (
        <button onClick={stopAndSubmit}>TO‘XTAT (Natija yubor)</button>
      )}

      {result && <p>{result}</p>}

      <hr style={{ margin: "16px 0" }} />
      <p>Yutqazdingmi? Revive — 5 000 so‘m:</p>
      <button onClick={() => buyRevive("click")} style={{ marginRight: 8 }}>
        Click (5 000 so‘m)
      </button>
      <button onClick={() => buyRevive("payme")}>Payme (5 000 so‘m)</button>
      {paymentId && <p>Payment ID: #{paymentId}</p>}

      <button onClick={shareDuelLink} style={{ marginTop: 8, display: "block" }}>
        Do‘stga duel havolasini nusxalash
      </button>
    </div>
  );
}