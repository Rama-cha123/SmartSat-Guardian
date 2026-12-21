export function Diagram({ systems, open }: any) {
  const component = (g: string) => ({
    role: "button",
    tabIndex: 0,
    "aria-label": "Inspect " + g,
    onKeyDown: (e: any) => {
      if (["Enter", " "].includes(e.key)) open(g);
    },
    onClick: () => open(g),
    stroke: systems[g].flag ? "#ff966b" : "#98d5ed",
    strokeWidth: 1.3,
  });
  return (
    <svg viewBox="0 0 550 272" className="schematic">
      <defs>
        <pattern
          id="panel"
          width="14"
          height="17"
          patternUnits="userSpaceOnUse"
        >
          <rect width="13" height="16" fill="#285087" />
          <path d="M6 0V16" stroke="#5789ba" strokeWidth=".6" />
        </pattern>
        <linearGradient id="metal">
          <stop stopColor="#cee0eb" />
          <stop offset="1" stopColor="#55768b" />
        </linearGradient>
      </defs>
      <g fill="none" stroke="#5398b6" opacity=".35" strokeDasharray="3 6">
        <circle cx="275" cy="136" r="124" />
        <circle cx="275" cy="136" r="98" />
        <path d="M0 136H550M275 0V272" />
      </g>
      <g transform="rotate(-14 275 136)">
        <g {...component("Power")} fill="url(#panel)">
          <path d="M185 136H365" strokeWidth="9" />
          {[36, 123, 345, 432].map((x) => (
            <rect key={x} x={x} y="94" width="82" height="84" rx="2" />
          ))}
        </g>
        <g {...component("Computing")} fill="#24435e">
          <path d="M218 82H316L335 101V188H230L218 174Z" />
          <path d="M218 82L232 99H335M232 99V188" />
          <rect x="240" y="107" width="86" height="72" fill="#456276" />
        </g>
        <g {...component("Thermal")} fill="url(#metal)">
          <rect x="244" y="110" width="28" height="65" />
          {Array.from({ length: 10 }, (_, i) => (
            <path
              key={i}
              d={"M247 " + (115 + i * 6) + "h22"}
              stroke="#385369"
            />
          ))}
        </g>
        <g {...component("Attitude")} fill="#112740">
          <circle cx="298" cy="146" r="22" />
          <circle cx="298" cy="146" r="13" />
          <circle cx="298" cy="146" r="4" fill="#73ccce" />
        </g>
        <g {...component("Communications")} fill="url(#metal)">
          <path d="M267 83V60H279V83ZM232 44Q270 102 309 44Z" />
          <ellipse cx="270" cy="44" rx="39" ry="7" />
          <path d="M270 44V23" strokeWidth="4" />
          <circle cx="270" cy="22" r="4" />
        </g>
        <g {...component("Payload")} fill="#355b79">
          <path d="M251 188H307V205L298 212H259L251 205Z" />
          <rect x="259" y="212" width="39" height="17" />
          <ellipse cx="279" cy="229" rx="20" ry="5" fill="#7ae0df" />
        </g>
      </g>
    </svg>
  );
}
export function Graph({ graph, systems, select, selected }: any) {
  const nodes = Object.keys(graph),
    point = (i: number) => [
      270 + 186 * Math.cos((i * Math.PI) / 3),
      150 + 108 * Math.sin((i * Math.PI) / 3),
    ];
  return (
    <svg viewBox="0 0 540 300">
      <defs>
        <marker
          id="arrow"
          markerWidth="8"
          markerHeight="8"
          refX="6"
          refY="3"
          orient="auto"
        >
          <path d="M0 0L6 3L0 6Z" fill="#44afbb" />
        </marker>
      </defs>
      {nodes.flatMap((g, i) =>
        graph[g].map((b: string) => {
          let [x, y] = point(i),
            [u, v] = point(nodes.indexOf(b));
          return (
            <path
              key={g + b}
              d={`M${x} ${y} Q270 150 ${u * 0.76 + 270 * 0.24} ${v * 0.76 + 150 * 0.24}`}
              fill="none"
              stroke="#44afbb"
              strokeWidth={selected === g ? 3 : 1}
              markerEnd="url(#arrow)"
            />
          );
        }),
      )}
      {nodes.map((g, i) => {
        const [x, y] = point(i);
        return (
          <g
            key={g}
            role="button"
            tabIndex={0}
            onClick={() => select(g)}
            onKeyDown={(e) => e.key === "Enter" && select(g)}
          >
            <rect
              x={x - 62}
              y={y - 18}
              width="124"
              height="36"
              rx="4"
              fill={selected === g ? "#185962" : "#162b42"}
              stroke={systems[g].flag ? "#ff9065" : "#6496a8"}
            />
            <text
              x={x}
              y={y + 4}
              fill="white"
              textAnchor="middle"
              fontSize="13"
            >
              {g}
            </text>
          </g>
        );
      })}
    </svg>
  );
}
