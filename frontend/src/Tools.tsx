import { useState } from "react";
import { api, fmt, pct, pretty } from "./api";
export function Pick({ label, value, options, on }: any) {
  return (
    <label>
      {label}
      <select value={value} onChange={(e) => on(e.target.value)}>
        {options.map((x: any) => (
          <option key={x} value={x}>
            {pretty(String(x))}
          </option>
        ))}
      </select>
    </label>
  );
}
export function Bars({ data }: any) {
  const sorted = Object.entries<number>(data || {})
    .sort((a, b) => b[1] - a[1])
    .slice(0, 10);
  return sorted.length ? (
    <>
      {sorted.map(([k, v]) => (
        <div className="bar" key={k}>
          <span>{pretty(k)}</span>
          <meter min="0" max={sorted[0][1] || 1} value={v} />
          <code>{fmt(v, 4)}</code>
        </div>
      ))}
    </>
  ) : (
    <p>Insufficient data</p>
  );
}
export function Lab({ d, c, sat, mutate }: any) {
  const [x, set] = useState(d.run);
  return (
    <>
      <section>
        <h2>Scenario controls · {d.run.state}</h2>
        <div className="row">
          <Pick
            label="Scenario"
            value={c.scenarios[x.scenario]}
            options={c.scenarios}
            on={(v) => set({ ...x, scenario: c.scenarios.indexOf(v) })}
          />
          {Object.entries({
            severity: [0.05, 1, 0.05],
            duration: [1, 1000, 1],
            speed: [0.25, 8, 0.25],
            seed: [0, 2147483647, 1],
          }).map(([k, [min, max, step]]) => (
            <label key={k}>
              {
                {
                  severity: "Severity",
                  duration: "Duration (samples)",
                  speed: "Samples / second",
                  seed: "Random seed",
                }[k]
              }
              <input
                type="number"
                {...{ min, max, step }}
                value={x[k]}
                onChange={(e) => set({ ...x, [k]: +e.target.value })}
              />
            </label>
          ))}
        </div>
        <div className="row">
          {["Start", "Pause", "Resume", "Stop", "Reset"].map((action) => (
            <button
              key={action}
              disabled={
                (action === "Pause" && d.run.state !== "Running") ||
                (action === "Resume" && d.run.state !== "Paused")
              }
              onClick={() => mutate("/simulation/" + sat, { ...x, action })}
            >
              {action}
            </button>
          ))}
        </div>
        <p>
          Start applies these controls. Each sample advances five minutes. Reset
          creates a paused run with 24 normal samples. Earlier runs stay in
          storage.
        </p>
      </section>
      <section>
        <h2>Simulator ground truth</h2>
        <strong>{d.latest.truth || "Imported data"}</strong> · Sample{" "}
        {d.run.index} · {d.run.age} elapsed since start
        <p>Scenario labels are excluded from prediction inputs.</p>
      </section>
    </>
  );
}
export function Upload({ sat, d, mutate, download }: any) {
  const [file, set] = useState<File>(),
    [map, mapping] = useState("{}"),
    [units, unit] = useState("{}"),
    [cadence, interval] = useState(5),
    [info, preview] = useState<any>(),
    [busy, working] = useState(false);
  async function submit(commit: boolean) {
    const data = new FormData();
    data.append("file", file!);
    data.append("mapping", map);
    data.append("units", units);
    data.append("cadence", String(cadence));
    working(true);
    try {
      preview(await mutate("/import/" + sat + "?commit=" + commit, data));
    } finally {
      working(false);
    }
  }
  return (
    <>
      <section>
        <h2>Ingest telemetry</h2>
        <div
          className="drop"
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault();
            set(e.dataTransfer.files[0]);
            preview(null);
          }}
        >
          <strong>{file?.name || "Drop a CSV, JSON or Parquet file"}</strong>
          <input
            aria-label="Telemetry file"
            type="file"
            accept=".csv,.json,.parquet"
            onChange={(e) => {
              set(e.target.files?.[0]);
              preview(null);
            }}
          />
        </div>
        <p>
          5 MB · 5,000 rows · UTC timestamps. Sample belongs to AU-01. Commit
          switches this satellite to imported data.
        </p>
        <div className="row">
          <label>
            Column map · source to schema
            <input
              placeholder='{"time":"timestamp"}'
              value={map}
              onChange={(e) => {
                mapping(e.target.value);
                preview(null);
              }}
            />
          </label>
          <label>
            Declared units · schema keys
            <input
              value={units}
              onChange={(e) => {
                unit(e.target.value);
                preview(null);
              }}
            />
          </label>
          <Pick
            label="Pre-bin (min)"
            options={[1, 5]}
            value={cadence}
            on={(v) => {
              interval(+v);
              preview(null);
            }}
          />
        </div>
        <div className="row">
          <button disabled={!file || busy} onClick={() => submit(false)}>
            Validate file
          </button>
          <button disabled={!info || busy} onClick={() => submit(true)}>
            Commit import
          </button>
          <button onClick={() => download("/sample", "thermal.csv")}>
            Sample CSV
          </button>
        </div>
        {busy && <progress />}
        {info && (
          <>
            <p>
              {info.records} samples · {pct(info.coverage)} coverage ·{" "}
              {info.duplicates} duplicates
            </p>
            <pre>{JSON.stringify(info, null, 2)}</pre>
          </>
        )}
        <details>
          <summary>Accepted sensors and limits</summary>
          <pre>{JSON.stringify(d.spec, null, 2)}</pre>
        </details>
      </section>
      <section>
        <h2>Import history</h2>
        {d.imports.length ? (
          d.imports.map((a) => (
            <p key={a.id}>
              {a.created.slice(0, 16)} · {a.data.name} · {a.data.records}{" "}
              samples · {pct(a.data.coverage)} coverage
            </p>
          ))
        ) : (
          <p>No files imported for this satellite.</p>
        )}
      </section>
    </>
  );
}
export function Incidents({ items, mutate }: any) {
  const [q, search] = useState(""),
    [status, filter] = useState("All"),
    [sort, order] = useState("Newest"),
    [note, write] = useState({}),
    [events, log] = useState({});
  const states = [
    "Open",
    "Acknowledged",
    "Investigating",
    "Resolved",
    "Dismissed",
  ];
  const list = items
    .filter(
      (a) =>
        (status === "All" || a.status === status) &&
        JSON.stringify(a).toLowerCase().includes(q.toLowerCase()),
    )
    .sort((a, b) =>
      sort === "Newest"
        ? b.id - a.id
        : sort === "Oldest"
          ? a.id - b.id
          : a.system.localeCompare(b.system),
    );
  async function load(id) {
    log({ ...events, [id]: await api("/incident/" + id) });
  }
  return (
    <section>
      <div className="row">
        <label>
          Search
          <input
            type="search"
            value={q}
            onChange={(e) => search(e.target.value)}
          />
        </label>
        <Pick
          label="Status"
          options={["All", ...states]}
          value={status}
          on={filter}
        />
        <Pick
          label="Sort"
          options={["Newest", "Oldest", "Subsystem"]}
          value={sort}
          on={order}
        />
      </div>
      {!list.length && <p>No matching incidents.</p>}
      {list.map(({ data: a, id, status, system }) => (
        <details key={id} onToggle={(e) => e.currentTarget.open && load(id)}>
          <summary>
            #{id} · {system} · <span className={a.level}>{a.level}</span> ·{" "}
            {status} · {a.reason}
          </summary>
          <p>
            {a.time} · {a.model} score {fmt(a.score, 4)} · Run {a.run}
          </p>
          <p>{a.action}</p>
          <pre>
            {JSON.stringify(
              { readings: a.values, lead_minutes: a.lead },
              null,
              2,
            )}
          </pre>
          <label>
            Investigation note
            <input
              value={note[id] || ""}
              onChange={(e) => write({ ...note, [id]: e.target.value })}
            />
          </label>
          <div className="row">
            {states.map((v) => (
              <button
                key={v}
                onClick={async () => {
                  await mutate("/incident/" + id, {
                    status: v,
                    note: note[id] || "",
                  });
                  write({ ...note, [id]: "" });
                  load(id);
                }}
              >
                {v === "Acknowledged" ? "Acknowledge" : v}
              </button>
            ))}
          </div>
          {events[id]?.map((e) => (
            <p key={e.id}>
              {e.created.slice(0, 19)} · {e.data.actor} {e.data.status}{" "}
              {e.data.note}
            </p>
          ))}
        </details>
      ))}
    </section>
  );
}
export function Settings({ sat, d, prefs, save, mutate }: any) {
  const [cfg, set] = useState(d.config);
  return (
    <>
      <section>
        <h2>Workspace preferences</h2>
        <div className="row">
          {Object.entries({
            theme: ["Dark", "Light"],
            temperature: ["C", "F"],
            refresh: [1, 2, 5, 10],
            curves: ["Straight", "Smooth"],
            session: ["Overview", "Remember page"],
          }).map(([k, v]) => (
            <Pick
              key={k}
              label={k === "refresh" ? "Refresh (seconds)" : k}
              value={prefs[k]}
              options={v}
              on={(x) => save({ ...prefs, [k]: x })}
            />
          ))}
        </div>
      </section>
      <section>
        <h2>Monitoring policy · {sat}</h2>
        <p>
          Administrator changes apply to the next sample. Use Simulation
          Laboratory for speed, severity and seed.
        </p>
        <div className="row">
          {Object.entries({
            model: ["LSTM", "Statistical", "Isolation Forest"],
            forecast: ["Transformer + trend", "Transformer", "Persistence"],
            horizon: [5, 15, 30, 60],
          }).map(([k, opts]) => (
            <Pick
              key={k}
              label={k === "horizon" ? "Horizon (min)" : k}
              value={cfg[k]}
              options={opts}
              on={(x) => set({ ...cfg, [k]: k === "horizon" ? +x : x })}
            />
          ))}
          <label>
            Cooldown (samples)
            <input
              type="number"
              value={cfg.cooldown}
              onChange={(e) => set({ ...cfg, cooldown: +e.target.value })}
            />
          </label>
        </div>
        {Object.entries({
          bands: "Health categories · descending",
          weights: Object.keys(d.latest.systems).join(" / "),
          penalties:
            "Anomaly / limits / frequency / forecast / quality / availability",
        }).map(([k, label]) => (
          <div key={k}>
            <p>{label}</p>
            <div className="row">
              {cfg[k].map((v, i) => (
                <input
                  key={i}
                  type="number"
                  aria-label={k + i}
                  value={v}
                  onChange={(e) =>
                    set({
                      ...cfg,
                      [k]: cfg[k].map((x, j) =>
                        i === j ? +e.target.value : x,
                      ),
                    })
                  }
                />
              ))}
            </div>
          </div>
        ))}
        <button onClick={() => mutate("/settings/" + sat, cfg)}>
          Save policy
        </button>
      </section>
    </>
  );
}
