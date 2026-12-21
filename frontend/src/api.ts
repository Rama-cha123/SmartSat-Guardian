export const base = (import.meta.env.VITE_API || "") + "/api/v1";
export const headers = () => ({
  Authorization: "Bearer " + (sessionStorage.token || ""),
});
export async function api(path: string, data?: any, download?: string) {
  const file = data instanceof FormData;
  const res = await fetch(base + path, {
    headers: {
      ...headers(),
      ...(!file && data ? { "Content-Type": "application/json" } : {}),
    },
    method: data ? "POST" : "GET",
    body: file ? data : JSON.stringify(data),
  });
  if (!res.ok) {
    let msg = await res.json().catch(() => ({ detail: "Service unavailable" }));
    throw Error(
      res.status === 401
        ? "Sign in"
        : typeof msg.detail === "string"
          ? msg.detail
          : JSON.stringify(msg.detail),
    );
  }
  if (download) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(await res.blob());
    a.download = download;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 3000);
    return;
  }
  return res.json();
}
export const fmt = (x: any, n = 2) =>
  typeof x === "number" ? Number(x.toFixed(n)) : "—";
export const pct = (x: number) => fmt(x * 100, 1) + "%";
export const pretty = (k: string) => k.replaceAll("_", " ");
