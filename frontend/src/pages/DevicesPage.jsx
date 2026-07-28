import { useEffect, useState } from "react";
import {
  getDevices,
  createDevice,
  updateDevice,
  deleteDevice,
} from "../api/devices";

const emptyForm = {
  name: "",
  ip_address: "",
  model: "",
  location: "",
  is_active: true,
};

export default function DevicesPage() {
  const [devices, setDevices] = useState([]);
  const [form, setForm] = useState(emptyForm);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true);
    setError("");
    try {
      const data = await getDevices();
      setDevices(data);
    } catch (e) {
      setError(e.message || "Load error");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  const onChange = (e) => {
    const { name, value, type, checked } = e.target;
    setForm((s) => ({ ...s, [name]: type === "checkbox" ? checked : value }));
  };

  const onCreate = async (e) => {
    e.preventDefault();
    setError("");
    try {
      await createDevice(form);
      setForm(emptyForm);
      await load();
    } catch (e) {
      setError(e.message || "Create error");
    }
  };

  const onToggle = async (d) => {
    try {
      await updateDevice(d.id, { ...d, is_active: !d.is_active });
      await load();
    } catch (e) {
      setError(e.message || "Toggle error");
    }
  };

  const onDelete = async (id) => {
    if (!confirm("Delete device?")) return;
    try {
      await deleteDevice(id);
      await load();
    } catch (e) {
      setError(e.message || "Delete error");
    }
  };

  return (
    <div style={{ padding: 24, maxWidth: 900, margin: "0 auto" }}>
      <h1>Devices Admin</h1>

      <form
        onSubmit={onCreate}
        style={{ display: "grid", gap: 10, marginBottom: 24 }}
      >
        <input
          name="name"
          placeholder="Name"
          value={form.name}
          onChange={onChange}
          required
        />
        <input
          name="ip_address"
          placeholder="IP address"
          value={form.ip_address}
          onChange={onChange}
          required
        />
        <input
          name="model"
          placeholder="Model"
          value={form.model}
          onChange={onChange}
        />
        <input
          name="location"
          placeholder="Location"
          value={form.location}
          onChange={onChange}
        />
        <label>
          <input
            type="checkbox"
            name="is_active"
            checked={form.is_active}
            onChange={onChange}
          />{" "}
          Active
        </label>
        <button type="submit">Add device</button>
      </form>

      {error && <p style={{ color: "crimson" }}>{error}</p>}
      {loading ? (
        <p>Loading...</p>
      ) : (
        <table width="100%" cellPadding="8" border="1">
          <thead>
            <tr>
              <th>ID</th>
              <th>Name</th>
              <th>IP</th>
              <th>Model</th>
              <th>Location</th>
              <th>Active</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {devices.map((d) => (
              <tr key={d.id}>
                <td>{d.id}</td>
                <td>{d.name}</td>
                <td>{d.ip_address}</td>
                <td>{d.model || "-"}</td>
                <td>{d.location || "-"}</td>
                <td>{d.is_active ? "Yes" : "No"}</td>
                <td style={{ display: "flex", gap: 8 }}>
                  <button onClick={() => onToggle(d)}>
                    {d.is_active ? "Disable" : "Enable"}
                  </button>
                  <button onClick={() => onDelete(d.id)}>Delete</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}