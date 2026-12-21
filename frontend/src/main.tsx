import React, { useState, useEffect, lazy, Suspense } from "react";
import { createRoot } from "react-dom/client";
import {
  QueryClient,
  QueryClientProvider,
  useQuery,
} from "@tanstack/react-query";
import {
  Orbit,
  LayoutDashboard,
  Satellite,
  Activity,
  Layers,
  ScanLine,
  ChartSpline,
  Network,
  BrainCircuit,
  Bell,
  FlaskConical,
  Database,
  Gauge,
  FileText,
  Settings2,
  Menu,
  ArrowUpRight,
  Radio,
} from "lucide-react";
import { motion, useReducedMotion } from "framer-motion";
import { api, base, fmt, pct, pretty } from "./api";
import { Lab, Pick, Bars, Upload, Settings, Incidents } from "./Tools";
import { Diagram, Graph } from "./Diagram";
import "./style.css";
const Chart = lazy(() => import("./Chart"));
const names = [
  "Mission Overview",
  "Satellite Fleet",
  "Live Telemetry",
  "Subsystem Diagnostics",
  "Anomaly Detection",
  "Predictive Analytics",
  "Root Cause Analysis",
  "Explainable AI",
  "Alerts and Incidents",
  "Simulation Laboratory",
  "Dataset Management",
  "Model Performance",
  "Reports",
  "Settings",
];
const icons = [
  LayoutDashboard,
  Satellite,
  Activity,
  Layers,
  ScanLine,
  ChartSpline,
  Network,
  BrainCircuit,
  Bell,
  FlaskConical,
  Database,
  Gauge,
  FileText,
  Settings2,
];
const client = new QueryClient({
  defaultOptions: { queries: { retry: false } },
});
function App() {
  const { data: c, error } = useQuery({
    queryKey: ["config"],
    queryFn: () => api("/config"),
  });
  const [msg, set] = useState("");
  if (error?.message === "Sign in")
    return (
      <form
        onSubmit={async (e) => {
          e.preventDefault();
          try {
            sessionStorage.token = (
              await api(
                "/login",
                Object.fromEntries(new FormData(e.currentTarget)),
              )
            ).token;
            location.reload();
          } catch {
            set("Invalid login");
          }
        }}
      >
        <h2>Aurora · Sign in</h2>
        <label>
          User
          <input name="name" />
        </label>
        <label>
          Password
          <input type="password" name="password" />
        </label>
        <button>Sign in</button>
        {msg}
      </form>
    );
  if (error)
    return (
      <p role="alert">
        Unable to reach mission service.{" "}
        <button onClick={() => location.reload()}>Retry</button>
      </p>
    );
  return c ? (
    <Console c={c} />
  ) : (
    <p role="status">Connecting to mission service…</p>
  );
}
function Console({ c }: any) {
  const [prefs, change] = useState({
    theme: "Dark",
    temperature: "C",
    curves: "Straight",
    refresh: 2,
    session: "Overview",
    ...c.prefs,
  });
  const [page, go] = useState(
      prefs.session === "Remember page" ? Number(localStorage.page) || 0 : 0,
    ),
    [menu, toggle] = useState(false),
    [sat, select] = useState("AU-01"),
    [group, choose] = useState("Power"),
    [sensor, pick] = useState("voltage"),
    [range, span] = useState("72"),
    [cursor, seek] = useState(-1),
    [playing, play] = useState(false),
    [msg, tell] = useState(""),
    [horizon, setH] = useState("60");
  const reduced = useReducedMotion();
  const {
    data: d,
    error,
    refetch,
  } = useQuery({
    queryKey: ["snapshot", sat],
    queryFn: () => api("/fleet/" + sat),
    refetchInterval: +prefs.refresh * 1000,
  });
  useEffect(() => {
    if (sessionStorage.token) return;
    const stream = new EventSource(base + "/stream/" + sat);
    let then = Date.now();
    stream.onmessage = () => {
      if (Date.now() - then >= prefs.refresh * 1000) {
        then = Date.now();
        refetch();
      }
    };
    return () => stream.close();
  }, [sat, prefs.refresh]);
  useEffect(() => {
    if (!playing) return;
    const t = setInterval(
      () =>
        seek((x) => {
          if (x >= d.history.length - 1) {
            play(false);
            return -1;
          }
          return x + 1;
        }),
      500,
    );
    return () => clearInterval(t);
  }, [playing, d?.history.length]);
  function nav(i) {
    go(i);
    localStorage.page = i;
    toggle(false);
    seek(-1);
    play(false);
    tell("");
    window.scrollTo(0, 0);
  }
  async function mutate(path, data?, file?) {
    try {
      const result = await api(path, data, file);
      tell(
        file
          ? "Export prepared"
          : path.includes("commit=false")
            ? "Validation complete"
            : "Saved",
      );
      refetch();
      return result;
    } catch (e) {
      tell("Error · " + e.message);
    }
  }
  const download = (path, file) => mutate(path, undefined, file);
  if (!d)
    return (
      <p role="status">
        {error ? "Telemetry unavailable. Retrying…" : "Loading telemetry…"}
      </p>
    );
  const r = d.latest,
    systems = r.systems,
    entries = Object.keys(systems),
    fleet = d.fleet,
    asset = fleet.find((a) => a.id === sat),
    live = d.run.state === "Running",
    uploaded = d.run.state === "Imported",
    active = d.alerts.filter(
      (a) => !["Resolved", "Dismissed"].includes(a.status),
    ),
    flags = entries.filter((g) => systems[g].flag),
    risks = Object.keys(r.forecast).filter((k) => r.forecast[k].lead);
  const keys = Object.keys(d.spec).filter((k) => d.spec[k][0] === group),
    hist = d.history
      .slice(0, cursor < 0 ? undefined : cursor + 1)
      .slice(-Number(range)),
    labels = hist.map((x) => x.timestamp.slice(11, 16));
  const unit = (k) => (d.spec[k][1] === "C" ? prefs.temperature : d.spec[k][1]);
  const transform = (k, x) =>
    x == null ? null : unit(k) === "F" ? +(32 + x * 1.8).toFixed(4) : x;
  const series = (k) => hist.map((x) => transform(k, x.raw[k]));
  const limits = (k) => d.spec[k].slice(2).map((x) => transform(k, x));
  function system(g) {
    choose(g);
    pick(Object.keys(d.spec).find((k) => d.spec[k][0] === g)!);
  }
  function open(g) {
    system(g);
    nav(3);
  }
  const selectors = (
    <div className="row">
      <Pick label="Subsystem" value={group} options={entries} on={system} />
      <Pick label="Sensor" value={sensor} options={keys} on={pick} />
      <Pick
        label="History (samples)"
        options={["12", "36", "72", "144", "288"]}
        value={range}
        on={span}
      />
    </div>
  );
  const streamControl = (
    <button
      onClick={() =>
        mutate("/simulation/" + sat, {
          action: live
            ? "Pause"
            : d.run.state === "Paused"
              ? "Resume"
              : "Start",
          seed: d.run.seed,
        })
      }
    >
      {live
        ? "Pause simulation"
        : uploaded
          ? "Start new simulation"
          : "Resume simulation"}
    </button>
  );
  const trend = (k, sync = "") => (
    <section key={k}>
      <h2>
        {pretty(k)} · {unit(k)} <code>{fmt(series(k).at(-1))}</code>
      </h2>
      <Chart
        labels={labels}
        group={sync}
        series={{ Observed: series(k) }}
        limits={limits(k)}
        flags={hist.map((x) => x.flags.includes(d.spec[k][0]))}
        lines={prefs.curves === "Smooth"}
      />
      <p>Orange lines mark demo limits. Dots mark subsystem incidents.</p>
    </section>
  );
  const timeline = (
    <section>
      <h2>
        Recent incidents
        <button onClick={() => nav(8)}>
          View all <ArrowUpRight size={14} />
        </button>
      </h2>
      {d.alerts.length ? (
        d.alerts.slice(0, 5).map((a) => (
          <button key={a.id} className="list" onClick={() => nav(8)}>
            <code>{a.data.time.slice(11, 16)}</code>
            <span className={a.data.level}>{a.data.level}</span>
            {a.system} · {a.status}
          </button>
        ))
      ) : (
        <p>
          No incidents recorded. Run a fault in the simulation laboratory to
          investigate.
        </p>
      )}
    </section>
  );
  const contributions = (
    <section>
      <h2>
        {r.model === "Limits"
          ? "Baseline deviations"
          : "LSTM reconstruction error"}
      </h2>
      <Bars
        data={Object.fromEntries(
          Object.entries<any>(r.evidence).map(([k, v]) => [k, v.error]),
        )}
      />
      <p>
        Squared differences in standardized units. Larger errors identify
        unusual readings. These bars explain the reconstruction model only.
      </p>
    </section>
  );
  const score = (
    <section>
      <h2>Detector score · {r.model}</h2>
      <Chart
        labels={labels}
        series={{
          Score: hist.map((x) => (x.model === r.model ? x.score : null)),
          Threshold: hist.map((x) =>
            x.model === r.model ? x.threshold : null,
          ),
        }}
        flags={hist.map((x) => x.detected)}
      />
      <p>
        {r.detected ? "Flagged" : "Below decision boundary"} · {fmt(r.score, 5)}{" "}
        vs {fmt(r.threshold, 5)}{" "}
        {r.model === "Limits" &&
          "· Limit checks only until 12 samples and 75% window coverage are available. Any breach triggers detection."}
      </p>
    </section>
  );
  const causes = (
    <section>
      <h2>Ranked hypotheses</h2>
      {r.hypotheses.length ? (
        r.hypotheses.map((h, i) => (
          <div className="item" key={h.system}>
            <strong>
              {i + 1}. {h.system} · {h.minutes} min observed before now
            </strong>
            <p>
              Leading sensors ·{" "}
              {systems[h.system].contributors.join(", ") || "Unavailable"} ·{" "}
              {h.support} downstream flags · cross-system |r|{" "}
              {fmt(h.association)}
            </p>
            <p>
              {h.action} Alternative · {h.alternative}
            </p>
          </div>
        ))
      ) : (
        <p>No current fault evidence.</p>
      )}
      <button onClick={() => nav(8)}>Investigate incidents</button>
    </section>
  );
  function forecast() {
    const f = r.forecast[sensor];
    if (!f) return <p>No current measurement for this sensor.</p>;
    const n = Math.min(+horizon / 5, f.values.length),
      future = f.values.slice(0, n),
      pad = Array(hist.length - 1).fill(null);
    const data: any = {
      Observed: series(sensor),
      [r.forecaster]: [
        ...pad,
        series(sensor).at(-1),
        ...future.map((x) => transform(sensor, x)),
      ],
    };
    if (f.radius.length)
      for (const sign of [-1, 1])
        data[sign < 0 ? "Lower" : "Upper"] = [
          ...pad,
          null,
          ...future.map((x, i) => transform(sensor, x + sign * f.radius[i])),
        ];
    return (
      <section>
        <h2>
          {pretty(sensor)} · {unit(sensor)}
        </h2>
        <Chart
          labels={[...labels, ...future.map((_, i) => "+" + (i + 1) * 5 + "m")]}
          series={data}
          limits={limits(sensor)}
        />
        <p>
          {n * 5} min shown ·{" "}
          {f.lead && f.lead <= n * 5
            ? "Possible crossing in " +
              f.lead +
              " min at " +
              new Date(Date.parse(r.timestamp) + 60000 * f.lead).toISOString()
            : "No new projected crossing"}
          .
        </p>
        <p>
          Bounds use the 90th percentile of absolute errors on clean validation
          windows. Coverage during faults is unknown. A crossing is a warning,
          not a failure prediction.
        </p>
      </section>
    );
  }
  const metrics = c.metrics;
  const summary = (
    <div className="stats">
      {[
        ["Health score", fmt(r.health, 1), r.category],
        [
          "Fleet running",
          fleet.filter((a) => a.run.state === "Running").length +
            " / " +
            fleet.length,
          "Simulators",
        ],
        [
          "Availability",
          pct(entries.reduce((a, g) => a + systems[g].availability, 0) / 6),
          "Sensor coverage",
        ],
        ["Anomalies", flags.length, "Subsystem flags"],
        [
          "Critical",
          active.filter((a) => a.data.level === "Critical").length,
          "Active incidents",
        ],
        ["Forecast risks", risks.length, "Sensor crossings"],
      ].map(([label, value, sub], i) => (
        <div key={label}>
          <small>{label}</small>
          <b className={i === 0 ? "accent" : i >= 3 && value ? "Warning" : ""}>
            {value}
          </b>
          <small>{sub}</small>
        </div>
      ))}
    </div>
  );
  function content() {
    switch (page) {
      case 0:
        return (
          <>
            {summary}
            <div className="grid2">
              <section className="drawing">
                <h2>
                  {asset.name}{" "}
                  <small>
                    {asset.mission} / {asset.altitude} km · simulated orbit
                  </small>
                </h2>
                <Diagram systems={systems} open={open} />
                <p>Select a component to inspect its sensors.</p>
              </section>
              <section>
                <h2>
                  Subsystem health <small>Score / 100</small>
                </h2>
                {entries.map((g) => (
                  <button className="bar" key={g} onClick={() => open(g)}>
                    <span>{g}</span>
                    <meter max="100" value={systems[g].health || 0} />
                    <code className={systems[g].flag ? "Warning" : ""}>
                      {fmt(systems[g].health, 1)}
                    </code>
                  </button>
                ))}
                <p>Mean coverage across six subsystems.</p>
              </section>
            </div>
            <div className="grid2">
              <section>
                <h2>
                  Health history <small>UTC</small>
                </h2>
                <Chart
                  labels={labels}
                  height={205}
                  series={{ Health: hist.map((x) => x.health) }}
                  flags={hist.map((x) => x.detected)}
                />
              </section>
              {timeline}
            </div>
          </>
        );
      case 1:
        return fleet.map((a) => (
          <section key={a.id}>
            <h2>
              {a.name} / {a.id}
              <button
                onClick={() => {
                  select(a.id);
                  nav(0);
                }}
              >
                Inspect <ArrowUpRight size={14} />
              </button>
            </h2>
            <p>
              {a.mission} · {a.run.state} · {a.latest.timestamp} ·{" "}
              {a.latest.category}
            </p>
            <strong>
              Health {fmt(a.latest.health)} ·{" "}
              {
                Object.values<any>(a.latest.systems).filter((v) => v.flag)
                  .length
              }{" "}
              flags
            </strong>
            <div className="row">
              {entries.map((g) => (
                <span key={g}>
                  {g} {fmt(a.latest.systems[g].health)}
                </span>
              ))}
            </div>
          </section>
        ));
      case 2:
        return (
          <>
            {selectors}
            <div className="row">
              {streamControl}
              <button
                onClick={() =>
                  download("/report/" + sat + "/csv", sat + ".csv")
                }
              >
                Export CSV
              </button>
              <button onClick={() => play(!playing)}>
                {playing ? "Pause playback" : "Play history"}
              </button>
              <input
                aria-label="Playback cursor"
                type="range"
                min="0"
                max={d.history.length - 1}
                value={cursor < 0 ? d.history.length - 1 : cursor}
                onChange={(e) => seek(+e.target.value)}
              />
              <button
                onClick={() => {
                  play(false);
                  seek(-1);
                }}
              >
                Latest
              </button>
            </div>
            <div className="grid2">
              {trend(sensor, "live")}
              {trend(
                keys.find((k) => k !== sensor),
                "live",
              )}
            </div>
          </>
        );
      case 3:
        return (
          <>
            {selectors}
            <div className="grid2">
              {trend(sensor)}
              <section>
                <h2>
                  {group} · {fmt(systems[group].health)} / 100
                </h2>
                {keys.map((k) => (
                  <button
                    key={k}
                    className={
                      "list " + (r.evidence[k]?.outside ? "Warning" : "")
                    }
                    onClick={() => pick(k)}
                  >
                    {pretty(k)}
                    <code>
                      {fmt(transform(k, r.raw[k]))} {unit(k)}
                    </code>
                    <small>{limits(k).join(" … ")}</small>
                  </button>
                ))}
                <p>
                  {pct(systems[group].availability)} available · Forecast risks{" "}
                  {systems[group].risk.join(", ") || "none"}
                </p>
              </section>
            </div>
            <section>
              <h2>Health deductions</h2>
              <p>
                Starting at 100, subtract points for anomaly, limits, frequency,
                forecast, quality and availability respectively.
              </p>
              <strong>{systems[group].deductions.join(" / ")}</strong>
              <p>{systems[group].action}</p>
            </section>
            {timeline}
          </>
        );
      case 4:
        return (
          <>
            <div className="grid2">
              {score}
              {contributions}
            </div>
            <section>
              <h2>Model comparison</h2>
              {Object.entries<any>(r.scores).map(([k, v]) => (
                <p key={k}>
                  {k} · {fmt(v, 5)} / {fmt(metrics.detectors[k].threshold, 5)} ·{" "}
                  {v > metrics.detectors[k].threshold ? "Flagged" : "Clear"}
                </p>
              ))}
            </section>
            {timeline}
          </>
        );
      case 5:
        return (
          <>
            {selectors}
            <Pick
              label="Forecast display (minutes)"
              value={horizon}
              options={[5, 15, 30, 60]}
              on={setH}
            />
            {forecast()}
            <section>
              <h2>Experimental crossings · configured horizon</h2>
              {risks.length ? (
                risks.map((k) => (
                  <button
                    className="list"
                    key={k}
                    onClick={() => {
                      system(d.spec[k][0]);
                      pick(k);
                    }}
                  >
                    {pretty(k)} · +{r.forecast[k].lead} min
                  </button>
                ))
              ) : (
                <p>None projected. Failure probabilities are uncalibrated.</p>
              )}
            </section>
          </>
        );
      case 6:
        return (
          <>
            <div className="grid2">
              <section>
                <h2>Subsystem dependencies</h2>
                <Graph
                  graph={c.graph}
                  systems={systems}
                  selected={group}
                  select={system}
                />
                <p>
                  {group} →{" "}
                  {c.graph[group].join(", ") || "No modeled dependencies"}
                </p>
              </section>
              {causes}
            </div>
            <section>
              <h2>Window correlations · association only</h2>
              {r.correlations.map(([a, b, v]) => (
                <p key={b}>
                  {a} × {b} · r = {v}
                </p>
              ))}
            </section>
            {timeline}
          </>
        );
      case 7:
        return (
          <>
            <div className="grid2">
              {contributions}
              <section>
                <h2>Global importance · Isolation Forest</h2>
                <Bars data={metrics.forest_mean_abs_SHAP} />
                <p>
                  Mean absolute TreeSHAP values for isolation path length on
                  sampled test windows.
                </p>
              </section>
            </div>
            <section>
              <h2>
                Observed / {r.model === "Limits" ? "baseline" : "reconstructed"}{" "}
                · native units
              </h2>
              <p>
                {r.model} · {fmt(r.score, 5)} {r.detected ? "flagged" : "clear"}{" "}
                · threshold {fmt(r.threshold, 5)}. Scores are not probabilities.
              </p>
              {Object.entries<any>(r.evidence).map(([k, v]) => (
                <div className="list" key={k}>
                  {pretty(k)}{" "}
                  <code>
                    {fmt(r.raw[k])} / {fmt(v.expected)} {d.spec[k][1]}
                  </code>
                  <span>{v.outside ? "Outside limits" : "Within limits"}</span>
                </div>
              ))}
            </section>
          </>
        );
      case 8:
        return <Incidents items={d.alerts} mutate={mutate} />;
      case 9:
        return (
          <>
            <Lab {...{ c, sat, d, mutate }} />
            <div className="grid2">
              {score}
              {causes}
            </div>
            {timeline}
          </>
        );
      case 10:
        return <Upload {...{ sat, d, mutate, download }} />;
      case 11:
        return (
          <>
            <section>
              <h2>{metrics.version} · synthetic evaluation</h2>
              <p>
                {metrics.windows} held-out windows · {metrics.positive}{" "}
                positives · {metrics.test_start} to {metrics.test_end}
              </p>
              <p>
                Current mean absolute window shift · {fmt(r.drift)} training
                standard deviations
              </p>
              <p>
                Recent simulation disagreements ·{" "}
                {uploaded
                  ? "Unavailable"
                  : d.history.filter(
                      (x) => x.model !== "Limits" && x.detected !== x.label,
                    ).length}{" "}
                of {d.history.filter((x) => x.model !== "Limits").length} scored
                samples
              </p>
            </section>
            {Object.entries<any>(metrics.detectors).map(([k, v]) => (
              <section key={k}>
                <h2>{k}</h2>
                <div className="row">
                  {Object.entries<any>(v).map(([key, x]) => (
                    <div key={key}>
                      <small>{pretty(key)}</small>
                      <strong>
                        {Array.isArray(x) ? JSON.stringify(x) : fmt(x, 4)}
                      </strong>
                    </div>
                  ))}
                </div>
              </section>
            ))}
            <section>
              <h2>Localization and forecasts</h2>
              <pre>
                {JSON.stringify(
                  {
                    localization: metrics.reconstruction_localization,
                    forecast: metrics.forecast,
                  },
                  null,
                  2,
                )}
              </pre>
            </section>
          </>
        );
      case 12:
        return (
          <section>
            <h2>{asset.name} · mission report</h2>
            <p>
              PDF includes diagnostics, investigations, risks and recent
              incidents. CSV contains the last 288 samples. JSON adds model
              evaluation and detailed evidence.
            </p>
            <div className="row">
              {["pdf", "csv", "json"].map((f) => (
                <button
                  key={f}
                  onClick={() =>
                    download("/report/" + sat + "/" + f, sat + "." + f)
                  }
                >
                  Export {f.toUpperCase()}
                </button>
              ))}
            </div>
          </section>
        );
      case 13:
        return (
          <Settings
            {...{ d, sat, prefs, mutate }}
            save={(v) => {
              change(v);
              mutate("/preferences", v);
            }}
          />
        );
    }
  }
  return (
    <div className={"app " + prefs.theme}>
      <aside className={menu ? "show" : ""}>
        <div className="logo">
          <Orbit size={34} />
          <div>
            AURORA<small>SmartSat Guardian</small>
          </div>
        </div>
        {names.map((name, i) => {
          const I = icons[i];
          return (
            <React.Fragment key={name}>
              {[0, 4, 9, 12].includes(i) && (
                <small className="group">
                  {
                    {
                      0: "Operations",
                      4: "Intelligence",
                      9: "Laboratory",
                      12: "Workspace",
                    }[i]
                  }
                </small>
              )}
              <button
                className={page === i ? "selected" : ""}
                onClick={() => nav(i)}
              >
                <I size={16} />
                {name}
              </button>
            </React.Fragment>
          );
        })}
      </aside>
      <main>
        <header>
          <button
            className="mobile"
            aria-label="Open navigation"
            onClick={() => toggle(!menu)}
          >
            <Menu />
          </button>
          <select
            aria-label="Satellite"
            value={sat}
            onChange={(e) => {
              select(e.target.value);
              seek(-1);
              play(false);
            }}
          >
            {fleet.map((a) => (
              <option key={a.id} value={a.id}>
                {a.id} / {a.name}
              </option>
            ))}
          </select>
          <span className="tag">
            <Radio size={14} />
            {uploaded ? "Uploaded" : "Simulated"} · {d.run.state}
          </span>
          <span className="right">{c.user[1]}</span>
          {sessionStorage.token && (
            <button
              onClick={() => {
                sessionStorage.clear();
                location.reload();
              }}
            >
              Sign out
            </button>
          )}
        </header>
        <article>
          <div className="heading">
            <div>
              <small>PROJECT AURORA / {sat}</small>
              <h1>{names[page]}</h1>
            </div>
            <div>
              <small>Last telemetry · UTC</small>
              <code>{r.timestamp.slice(0, 19).replace("T", " ")}</code>
            </div>
          </div>
          {(msg || error) && (
            <button className="message" role="status" onClick={() => tell("")}>
              {error ? "Connection lost · showing cached telemetry" : msg} ×
            </button>
          )}
          <motion.div
            key={sat + page}
            initial={reduced ? false : { opacity: 0.6, y: 3 }}
            animate={{ opacity: 1, y: 0 }}
          >
            <Suspense fallback={<p>Loading charts…</p>}>{content()}</Suspense>
          </motion.div>
          <footer>
            Decision support only · Demo limits · No spacecraft commands
          </footer>
        </article>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={client}>
    <App />
  </QueryClientProvider>,
);
