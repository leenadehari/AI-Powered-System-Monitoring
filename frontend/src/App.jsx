import React, { useEffect, useMemo, useState } from "react";
import {
  Activity, Bell, Bot, Gauge, HardDrive, LayoutDashboard, Moon, Sun,
  Network, Settings, ShieldAlert, Cpu, MemoryStick, Search, ChevronLeft,
  ChevronRight, CheckCircle2, RotateCcw
} from "lucide-react";
import {
  LineChart, Line, CartesianGrid, XAxis, YAxis, Tooltip, ResponsiveContainer,
  AreaChart, Area
} from "recharts";
import useMetrics from "./hooks/useMetrics";
import {
  getOverview, getLatest, getHistory, getProcesses, getAnomalies, getAlerts,
  acknowledgeAlert, resolveAlert, diagnose
} from "./services/api";

const navItems = [
  ["Overview", LayoutDashboard],
  ["Monitor", Activity],
  ["Processes", Cpu],
  ["Anomalies", ShieldAlert],
  ["Alerts", Bell],
  ["AI Assistant", Bot],
  ["History", Gauge],
];

function Card({ title, value, suffix = "", icon: Icon, tone = "blue" }) {
  return (
    <div className="metric-card">
      <div className={`metric-icon ${tone}`}><Icon size={20} /></div>
      <div><p>{title}</p><strong>{value}{suffix}</strong></div>
    </div>
  );
}

function Loading() {
  return <div className="loading" aria-label="Loading">Loading...</div>;
}

function Chart({ data, fields }) {
  return (
    <div className="chart">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="time" tick={{ fontSize: 11 }} />
          <YAxis tick={{ fontSize: 11 }} />
          <Tooltip />
          {fields.map((field) => (
            <Area key={field.key} type="monotone" dataKey={field.key} name={field.label}
              stroke={field.color} fill={field.color} fillOpacity={0.12} />
          ))}
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

function Overview({ metric, overview }) {
  const diskPercent = metric?.disk?.length ? Math.max(...metric.disk.map((d) => d.percent)) : 0;
  const uptime = metric?.uptime_seconds ? `${Math.floor(metric.uptime_seconds / 3600)}h ${Math.floor((metric.uptime_seconds % 3600) / 60)}m` : "—";
  return (
    <>
      <div className="page-heading">
        <div><p className="eyebrow">Infrastructure</p><h1>System overview</h1></div>
        <span className={`health-badge ${overview?.health === "healthy" ? "healthy" : "warning"}`}>
          {overview?.health === "healthy" ? "Healthy" : "Attention"}
        </span>
      </div>
      <div className="metric-grid">
        <Card title="CPU utilization" value={metric?.cpu_percent?.toFixed(1) ?? "—"} suffix="%" icon={Cpu} tone="blue" />
        <Card title="Memory usage" value={metric?.memory_percent?.toFixed(1) ?? "—"} suffix="%" icon={MemoryStick} tone="purple" />
        <Card title="Disk utilization" value={diskPercent.toFixed(1)} suffix="%" icon={HardDrive} tone="amber" />
        <Card title="Network received" value={metric ? (metric.network_received / 1048576).toFixed(1) : "—"} suffix=" MB" icon={Network} tone="green" />
        <Card title="Active alerts" value={overview?.active_alerts ?? 0} icon={Bell} tone="red" />
        <Card title="Total anomalies" value={overview?.total_anomalies ?? 0} icon={ShieldAlert} tone="amber" />
        <Card title="System uptime" value={uptime} icon={Activity} tone="green" />
        <Card title="CPU temperature" value={metric?.cpu_temperature?.toFixed(1) ?? "N/A"} suffix={metric?.cpu_temperature ? "°C" : ""} icon={Gauge} tone="purple" />
      </div>
    </>
  );
}

function Monitor({ metric, history }) {
  const live = history.map((row) => ({
    time: new Date(row.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" }),
    cpu: row.cpu_percent,
    memory: row.memory_percent,
  }));
  return (
    <>
      <div className="page-heading"><div><p className="eyebrow">Live telemetry</p><h1>Real-time monitor</h1></div></div>
      <div className="chart-grid">
        <section className="panel"><div className="panel-header"><h2>CPU utilization</h2><span>{metric?.cpu_percent?.toFixed(1) ?? 0}%</span></div><Chart data={live} fields={[{ key: "cpu", label: "CPU %", color: "#2563eb" }]} /></section>
        <section className="panel"><div className="panel-header"><h2>Memory utilization</h2><span>{metric?.memory_percent?.toFixed(1) ?? 0}%</span></div><Chart data={live} fields={[{ key: "memory", label: "Memory %", color: "#7c3aed" }]} /></section>
      </div>
      <section className="panel">
        <div className="panel-header"><h2>Top processes</h2></div>
        <ProcessTable processes={metric?.processes?.slice(0, 10) || []} />
      </section>
    </>
  );
}

function ProcessTable({ processes }) {
  const [query, setQuery] = useState("");
  const [sort, setSort] = useState("cpu_percent");
  const [page, setPage] = useState(1);
  const pageSize = 10;
  const filtered = useMemo(() => processes.filter((p) =>
    p.name.toLowerCase().includes(query.toLowerCase())
  ).sort((a, b) => b[sort] - a[sort]), [processes, query, sort]);
  const pages = Math.max(1, Math.ceil(filtered.length / pageSize));
  const visible = filtered.slice((page - 1) * pageSize, page * pageSize);
  return (
    <>
      <div className="toolbar">
        <div className="search-box"><Search size={16} /><input value={query} onChange={(e) => { setQuery(e.target.value); setPage(1); }} placeholder="Search processes" /></div>
        <select value={sort} onChange={(e) => setSort(e.target.value)}><option value="cpu_percent">Highest CPU</option><option value="memory_percent">Highest memory</option></select>
      </div>
      <div className="table-wrap">
        <table><thead><tr><th>PID</th><th>Process</th><th>CPU</th><th>Memory</th><th>Status</th></tr></thead>
          <tbody>{visible.map((p) => <tr key={p.pid}><td>{p.pid}</td><td>{p.name}</td><td>{p.cpu_percent.toFixed(1)}%</td><td>{p.memory_percent.toFixed(1)}%</td><td><span className="status-dot">{p.status}</span></td></tr>)}</tbody>
        </table>
      </div>
      <div className="pagination"><button disabled={page === 1} onClick={() => setPage(page - 1)}><ChevronLeft size={16} /></button><span>{page} / {pages}</span><button disabled={page === pages} onClick={() => setPage(page + 1)}><ChevronRight size={16} /></button></div>
    </>
  );
}

function Processes({ metric }) {
  return (
    <>
      <div className="page-heading"><div><p className="eyebrow">System resources</p><h1>Process monitor</h1></div></div>
      <section className="panel"><ProcessTable processes={metric?.processes || []} /></section>
    </>
  );
}

function Anomalies() {
  const [items, setItems] = useState([]);
  const [severity, setSeverity] = useState("");
  const [metric, setMetric] = useState("");
  useEffect(() => { getAnomalies({ severity: severity || undefined, metric_name: metric || undefined }).then((r) => setItems(r.data)).catch(() => setItems([])); }, [severity, metric]);
  return (
    <>
      <div className="page-heading"><div><p className="eyebrow">Detection engine</p><h1>Anomalies</h1></div></div>
      <div className="filters"><select value={severity} onChange={(e) => setSeverity(e.target.value)}><option value="">All severities</option><option>Low</option><option>Medium</option><option>High</option><option>Critical</option></select><input value={metric} onChange={(e) => setMetric(e.target.value)} placeholder="Filter by metric" /></div>
      <section className="panel">
        {items.length ? <div className="table-wrap"><table><thead><tr><th>Metric</th><th>Observed</th><th>Severity</th><th>Method</th><th>Timestamp</th><th>Explanation</th></tr></thead><tbody>{items.map((a) => <tr key={a.id}><td>{a.metric_name}</td><td>{a.observed_value}</td><td><span className={`severity ${a.severity.toLower?.() || "medium"}`}>{a.severity}</span></td><td>{a.detection_method}</td><td>{new Date(a.timestamp).toLocaleString()}</td><td>{a.explanation}</td></tr>)}</tbody></table></div> : <div className="empty"><ShieldAlert /><p>No anomalies match the selected filters.</p></div>}
      </section>
    </>
  );
}

function Alerts({ notify }) {
  const [items, setItems] = useState([]);
  const [tab, setTab] = useState("active");
  const load = () => getAlerts({ status: tab }).then((r) => setItems(r.data)).catch(() => setItems([]));
  useEffect(load, [tab]);
  const act = async (id, action) => {
    if (!window.confirm(`Confirm alert ${action}?`)) return;
    try {
      action === "acknowledge" ? await acknowledgeAlert(id) : await resolveAlert(id);
      notify(`Alert ${action}d`);
      load();
    } catch { notify("Unable to update alert"); }
  };
  return (
    <>
      <div className="page-heading"><div><p className="eyebrow">Incident response</p><h1>Alerts</h1></div></div>
      <div className="tabs">{["active", "acknowledged", "resolved"].map((t) => <button className={tab === t ? "active" : ""} onClick={() => setTab(t)} key={t}>{t}</button>)}</div>
      <section className="panel">{items.length ? items.map((a) => <div className="alert-row" key={a.id}><div className={`severity ${a.severity.toLowerCase()}`}>{a.severity}</div><div className="alert-info"><strong>{a.title}</strong><p>{a.message}</p><small>{new Date(a.created_at).toLocaleString()}</small></div><div className="alert-actions">{tab === "active" && <button onClick={() => act(a.id, "acknowledge")}><CheckCircle2 size={15}/>Acknowledge</button>}{tab !== "resolved" && <button className="resolve" onClick={() => act(a.id, "resolve")}><RotateCcw size={15}/>Resolve</button>}</div></div>) : <div className="empty"><Bell /><p>No {tab} alerts.</p></div>}</section>
    </>
  );
}

function Assistant({ metric }) {
  const [question, setQuestion] = useState("");
  const [messages, setMessages] = useState([]);
  const [busy, setBusy] = useState(false);
  const ask = async (text = question) => {
    if (!text.trim()) return;
    setMessages((m) => [...m, { role: "user", content: text }]);
    setQuestion(""); setBusy(true);
    try {
      const response = await diagnose(text);
      setMessages((m) => [...m, { role: "assistant", content: response.data }]);
    } catch {
      setMessages((m) => [...m, { role: "assistant", content: { problem_summary: "The diagnostics service is unavailable.", recommendations: ["Verify the backend and provider configuration."] } }]);
    } finally { setBusy(false); }
  };
  const suggestions = ["Why is my CPU usage high?", "Which process is consuming the most resources?", "Summarize system health"];
  return (
    <>
      <div className="page-heading"><div><p className="eyebrow">Context-aware analysis</p><h1>AI diagnostic assistant</h1></div></div>
      <section className="chat-panel">
        <div className="chat-history">{messages.length === 0 && <div className="suggestions">{suggestions.map((s) => <button key={s} onClick={() => ask(s)}>{s}</button>)}</div>}<div>{messages.map((m, i) => m.role === "user" ? <div className="chat-message user" key={i}>{m.content}</div> : <div className="chat-message assistant" key={i}><strong>{m.content.problem_summary}</strong>{m.content.identified_metrics?.length > 0 && <p><b>Identified metrics:</b> {m.content.identified_metrics.join(", ")}</p>}<p><b>Severity:</b> {m.content.severity}</p>{m.content.recommendations?.length > 0 && <><b>Recommendations</b><ul>{m.content.recommendations.map((r, n) => <li key={n}>{r}</li>)}</ul></>}</div>)}</div>{busy && <div className="chat-message assistant">Analyzing system context...</div>}</div>
        <form className="chat-form" onSubmit={(e) => { e.preventDefault(); ask(); }}><input value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Ask about system performance..." /><button disabled={busy || !question.trim()}>Send</button></form>
      </section>
    </>
  );
}

function History() {
  const [range, setRange] = useState("1");
  const [rows, setRows] = useState([]);
  const [summary, setSummary] = useState(null);
  useEffect(() => {
    getHistory(Number(range)).then((r) => {
      setRows(r.data);
      if (r.data.length) {
        const cpu = r.data.map((x) => x.cpu_percent);
        const memory = r.data.map((x) => x.memory_percent);
        const stats = (values) => ({ avg: (values.reduce((a, b) => a + b, 0) / values.length).toFixed(1), min: Math.min(...values).toFixed(1), max: Math.max(...values).toFixed(1) });
        setSummary({ cpu: stats(cpu), memory: stats(memory) });
      } else setSummary(null);
    }).catch(() => setRows([]));
  }, [range]);
  const data = rows.map((row) => ({ time: new Date(row.timestamp).toLocaleString(), cpu: row.cpu_percent, memory: row.memory_percent }));
  return (
    <>
      <div className="page-heading"><div><p className="eyebrow">Telemetry archive</p><h1>Historical analytics</h1></div><select value={range} onChange={(e) => setRange(e.target.value)}><option value="0.25">Last 15 minutes</option><option value="1">Last 1 hour</option><option value="6">Last 6 hours</option><option value="24">Last 24 hours</option></select></div>
      {summary && <div className="metric-grid"><Card title="CPU average" value={summary.cpu.avg} suffix="%" icon={Cpu} /><Card title="CPU peak" value={summary.cpu.max} suffix="%" icon={Activity} tone="red" /><Card title="Memory average" value={summary.memory.avg} suffix="%" icon={MemoryStick} tone="purple" /><Card title="Memory peak" value={summary.memory.max} suffix="%" icon={Gauge} tone="amber" /></div>}
      <section className="panel"><div className="panel-header"><h2>CPU and memory trend</h2></div><Chart data={data} fields={[{ key: "cpu", label: "CPU %", color: "#2563eb" }, { key: "memory", label: "Memory %", color: "#7c3aed" }]} /></section>
    </>
  );
}

export default function App() {
  const [page, setPage] = useState("Overview");
  const [overview, setOverview] = useState(null);
  const [history, setHistory] = useState([]);
  const [dark, setDark] = useState(() => localStorage.getItem("theme") === "dark");
  const [toast, setToast] = useState("");
  const { metric, connected } = useMetrics();

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    localStorage.setItem("theme", dark ? "dark" : "light");
  }, [dark]);
  useEffect(() => {
    getOverview().then((r) => setOverview(r.data)).catch(() => {});
  }, [metric]);
  useEffect(() => {
    getHistory(1).then((r) => setHistory(r.data)).catch(() => setHistory([]));
  }, []);
  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => setToast(""), 3000);
    return () => clearTimeout(timer);
  }, [toast]);

  const notify = (message) => setToast(message);
  let content;
  if (page === "Overview") content = <Overview metric={metric} overview={overview} />;
  else if (page === "Monitor") content = <Monitor metric={metric} history={history} />;
  else if (page === "Processes") content = <Processes metric={metric} />;
  else if (page === "Anomalies") content = <Anomalies />;
  else if (page === "Alerts") content = <Alerts notify={notify} />;
  else if (page === "AI Assistant") content = <Assistant metric={metric} />;
  else content = <History />;

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand"><div className="brand-mark"><Activity size={20} /></div><span>Sentinel<span>Ops</span></span></div>
        <nav>{navItems.map(([label, Icon]) => <button key={label} className={page === label ? "active" : ""} onClick={() => setPage(label)}><Icon size={18} /><span>{label}</span></button>)}</nav>
        <button className="theme-toggle" onClick={() => setDark(!dark)}>{dark ? <Sun size={17}/> : <Moon size={17}/>}<span>{dark ? "Light theme" : "Dark theme"}</span></button>
      </aside>
      <main><header className="topbar"><div className="environment"><span></span> Production <b>Local host</b></div><div className={`connection ${connected ? "online" : ""}`}><span></span>{connected ? "Live" : "Reconnecting"}</div></header><div className="content">{content}</div></main>
      {toast && <div className="toast">{toast}</div>}
    </div>
  );
}
