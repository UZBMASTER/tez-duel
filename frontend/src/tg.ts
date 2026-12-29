declare global {
  interface Window {
    Telegram?: {
      WebApp?: {
        ready: () => void;
        initData: string;
        initDataUnsafe?: {
          start_param?: string;
        };
      };
    };
  }
}

export function getTgContext() {
  const tg = window.Telegram?.WebApp;
  tg?.ready();

  const startParam = tg?.initDataUnsafe?.start_param || "";
  const duelMatch = startParam.match(/^duel_(\d+)$/);

  return {
    initData: tg?.initData || "",
    challengerId: duelMatch ? Number(duelMatch[1]) : null,
  };
}