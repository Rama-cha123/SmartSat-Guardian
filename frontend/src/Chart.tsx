import { useRef, useEffect } from "react";
import * as ec from "echarts/core";
import { LineChart } from "echarts/charts";
import {
  GridComponent,
  TooltipComponent,
  DataZoomComponent,
  MarkLineComponent,
  MarkPointComponent,
  LegendComponent,
} from "echarts/components";
import { CanvasRenderer } from "echarts/renderers";
ec.use([
  CanvasRenderer,
  LineChart,
  GridComponent,
  TooltipComponent,
  DataZoomComponent,
  MarkLineComponent,
  MarkPointComponent,
  LegendComponent,
]);
export default function Chart({
  labels,
  series,
  limits = [],
  flags = [],
  lines = false,
  group = "",
  height = 265,
}: any) {
  const node = useRef<HTMLDivElement>(null),
    chart = useRef<ec.ECharts>(null);
  useEffect(() => {
    let c = ec.init(node.current!);
    chart.current = c;
    if (group) {
      c.group = group;
      ec.connect(group);
    }
    const observer = new ResizeObserver(() => c.resize());
    observer.observe(node.current!);
    return () => {
      observer.disconnect();
      c.dispose();
    };
  }, [group]);
  useEffect(() => {
    const color = getComputedStyle(node.current!).getPropertyValue("--muted");
    chart.current!.setOption(
      {
        animation: false,
        color: ["#33c6b6", "#8098ff", "#a592e9", "#a592e9"],
        textStyle: { color },
        grid: { left: 48, right: 23, bottom: 49, top: 38 },
        legend: { left: 20, textStyle: { color } },
        tooltip: {
          trigger: "axis",
          renderMode: "richText",
          valueFormatter: (v: any) =>
            typeof v === "number" ? v.toFixed(3) : "—",
        },
        xAxis: {
          type: "category",
          data: labels,
          boundaryGap: false,
          axisLabel: { hideOverlap: true, color },
        },
        yAxis: {
          type: "value",
          scale: true,
          min: series.Health ? 0 : undefined,
          max: series.Health ? 100 : undefined,
          axisLabel: { color },
          splitLine: { lineStyle: { color: "#8294b42b" } },
        },
        dataZoom: [
          { type: "inside" },
          { type: "slider", height: 13, bottom: 4, showDetail: false },
        ],
        series: Object.entries(series).map(([name, data], i) => ({
          name,
          data,
          type: "line",
          showSymbol: false,
          smooth: lines ? 0.25 : false,
          lineStyle: { width: i > 1 ? 1 : 2, type: i ? "dashed" : "solid" },
          areaStyle: !i ? { opacity: 0.055 } : undefined,
          markLine: i
            ? undefined
            : {
                silent: true,
                symbol: "none",
                lineStyle: { color: "#df9a52" },
                label: { position: "insideEndTop" },
                data: limits.map((yAxis) => ({ yAxis })),
              },
          markPoint: i
            ? undefined
            : {
                symbol: "circle",
                symbolSize: 7,
                itemStyle: { color: "#ff796e" },
                data: flags.flatMap((v, j) =>
                  v ? [{ coord: [j, (data as any)[j]] }] : [],
                ),
              },
        })),
      },
      { replaceMerge: ["series"] },
    );
  });
  return (
    <div
      ref={node}
      style={{ height }}
      role="img"
      aria-label={Object.keys(series).join(", ") + " trend"}
    />
  );
}
