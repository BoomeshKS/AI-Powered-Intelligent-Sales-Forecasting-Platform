const RAW_BASE = (import.meta.env.VITE_API_URL || "").trim().replace(/\/+$/, "");
const BASE = RAW_BASE || "/api";
let token = null;
let pending = null;
const channel = typeof BroadcastChannel === "undefined" ? null : new BroadcastChannel("salesgenie-session");

function endSession() {
  token = null;
  localStorage.removeItem("sg-signed-in");
  window.dispatchEvent(new Event("sg-signout"));
}
channel?.addEventListener("message", e => { if (e.data === "signout") endSession(); });

async function readError(res) {
  const body = await res.json().catch(() => ({}));
  if (Array.isArray(body.detail)) return body.detail.map(row => row.reason || row.msg).join(" · ");
  return body.detail || `Request failed (${res.status})`;
}

export async function refreshSession() {
  if (pending) return pending;
  const rotate = async () => {
    const res = await fetch(BASE+"/auth/refresh",{method:"POST",credentials:"include",headers:{"X-SalesGenie-Request":"1"}});
    if (res.status === 401) { endSession(); return null; }
    if (!res.ok) throw Error(await readError(res));
    const data = await res.json();
    token = data.access_token;
    return data.user;
  };
  pending = (navigator.locks ? navigator.locks.request("sg-refresh",rotate) : rotate()).finally(() => {pending=null;});
  return pending;
}

export async function request(path, options = {}) {
  const send = () => fetch(BASE+path,{...options,credentials:"include",headers:{
    "X-SalesGenie-Request":"1", ...(token && {Authorization:"Bearer "+token}),
    ...(options.body && !(options.body instanceof FormData) && {"Content-Type":"application/json"}), ...options.headers
  }});
  let res = await send();
  if (res.status === 401 && token && !path.startsWith("/auth/login") && await refreshSession()) res = await send();
  if (!res.ok) throw Error(await readError(res));
  return res.status===204 ? null : res.json();
}

export async function signIn(email,password) {
  const session=await request("/auth/login",{method:"POST",body:JSON.stringify({email,password})});
  token=session.access_token;
  localStorage.setItem("sg-signed-in","1");
  return session.user;
}
export async function signOut() {
  await request("/auth/logout",{method:"POST"});
  endSession();
  channel?.postMessage("signout");
}
