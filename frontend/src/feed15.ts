// EventSource handles retry. A replacement connection starts with a full snapshot.
export function cursor() {
  let connection = "",
    sequence = 0;
  return (id: string) => {
    if (!id) return "next";
    const [token, raw] = id.split(":");
    const n = Number(raw);
    if (!token || !Number.isSafeInteger(n) || n < 1) return "gap";
    if (token === connection && n <= sequence) return "duplicate";
    const gap = !!connection && (token !== connection || n !== sequence + 1);
    connection = token;
    sequence = n;
    return gap ? "gap" : "next";
  };
}

// Browser-local transport history. Never send quote payloads back to the server.
export const receiptLog: {
  at: number;
  id: string;
  phase: string;
  recoveryMs?: number;
}[] = [];
export function receiver() {
  const step = cursor();
  let interrupted = 0;
  return (id?: string) => {
    const at = Date.now();
    const phase = id === undefined ? "error" : step(id);
    if (phase === "error") interrupted ||= at;
    receiptLog.push({
      at,
      id: id ?? "",
      phase,
      recoveryMs:
        interrupted && id !== undefined ? at - interrupted : undefined,
    });
    if (receiptLog.length > 180) receiptLog.shift();
    if (id !== undefined) interrupted = 0;
    return phase;
  };
}
