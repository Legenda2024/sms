const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

function authHeaders() {
  const token = localStorage.getItem("token");
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export async function getDevices() {
  const res = await fetch(`${API_BASE}/devices`, {
    headers: { ...authHeaders() },
  });
  if (!res.ok) throw new Error("Failed to load devices");
  return res.json();
}

export async function createDevice(payload) {
  const res = await fetch(`${API_BASE}/devices`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(),
    },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error("Failed to create device");
  return res.json();
}

export async function updateDevice(id, payload) {
  const res = await fetch(`${API_BASE}/devices/${id}`, {
    method: "PUT",
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(),
    },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error("Failed to update device");
  return res.json();
}

export async function deleteDevice(id) {
  const res = await fetch(`${API_BASE}/devices/${id}`, {
    method: "DELETE",
    headers: { ...authHeaders() },
  });
  if (!res.ok) throw new Error("Failed to delete device");
}