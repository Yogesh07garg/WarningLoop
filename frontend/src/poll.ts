const started = Date.now();
let interaction = started;
export function awake() {
  return (
    !document.hidden &&
    navigator.onLine &&
    Date.now() - started < 900000 &&
    Date.now() - interaction < 120000
  );
}
export function poll(
  task: () => Promise<boolean>,
  interval: number,
  paused?: () => void,
) {
  let timer: number | undefined,
    stopped = false,
    running = false,
    reconnect = false,
    failures = 0;
  async function tick() {
    if (stopped || running) return;
    clearTimeout(timer);
    running = true;
    try {
      if (awake()) {
        failures = (await task()) ? 0 : Math.min(5, failures + 1);
      } else if (!document.hidden && navigator.onLine) paused?.();
    } finally {
      running = false;
      if (!stopped)
        timer = window.setTimeout(
          tick,
          reconnect ? 0 : Math.min(60000, interval * 2 ** failures),
        );
      reconnect = false;
    }
  }
  function online() {
    // A request begun before disconnect can still be failing as the link returns.
    if (running) reconnect = true;
    else void tick();
  }
  function interact() {
    const resume = !awake();
    interaction = Date.now();
    if (resume) void tick();
  }
  const events = ["pointerdown", "keydown", "wheel"];
  events.forEach((e) => window.addEventListener(e, interact));
  window.addEventListener("online", online);
  document.addEventListener("visibilitychange", tick);
  void tick();
  return () => {
    stopped = true;
    clearTimeout(timer);
    events.forEach((e) => window.removeEventListener(e, interact));
    window.removeEventListener("online", online);
    document.removeEventListener("visibilitychange", tick);
  };
}
