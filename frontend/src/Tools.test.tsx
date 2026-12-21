// @vitest-environment jsdom
import { it, expect, vi, afterEach } from "vitest";
import { render, screen, fireEvent, cleanup } from "@testing-library/react";
import { Pick, Incidents, Bars, Settings } from "./Tools";
import { Diagram } from "./Diagram";
afterEach(cleanup);
it("changes selection", () => {
  const on = vi.fn();
  render(<Pick label="Satellite" value="A" options={["A", "B"]} on={on} />);
  fireEvent.change(screen.getByRole("combobox"), { target: { value: "B" } });
  expect(on).toHaveBeenCalledWith("B");
});
it("filters incidents", () => {
  render(
    <Incidents
      items={[
        { id: 1, system: "Power", data: { level: "Warning" }, status: "Open" },
      ]}
    />,
  );
  fireEvent.change(screen.getByRole("searchbox"), {
    target: { value: "Thermal" },
  });
  expect(screen.getByText("No matching incidents.")).toBeDefined();
});
it("ranks sensor errors", () => {
  render(<Bars data={{ a: 1, b: 8 }} />);
  expect(screen.getAllByRole("meter")[0].getAttribute("value")).toBe("8");
});
it("exposes keyboard actions for every subsystem", () => {
  const open = vi.fn();
  render(
    <Diagram
      systems={new Proxy({}, { get: () => ({ flag: false }) })}
      open={open}
    />,
  );
  expect(screen.getAllByRole("button")).toHaveLength(6);
  fireEvent.keyDown(screen.getByRole("button", { name: "Inspect Power" }), {
    key: "Enter",
  });
  expect(open).toHaveBeenCalledWith("Power");
});
