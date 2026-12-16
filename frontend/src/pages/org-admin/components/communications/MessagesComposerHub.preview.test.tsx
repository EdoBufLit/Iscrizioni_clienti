import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";

import { PreviewFrame } from "./MessagesComposerHub";

test("renders active email preview in a sandboxed iframe without scripts", () => {
  render(
    <PreviewFrame
      html={'<script>window.top.location="https://evil.example"</script><p>Ciao</p>'}
      device="desktop"
      emptyMessage="Nessuna anteprima"
    />,
  );

  const frame = screen.getByTitle("Anteprima email");
  expect(frame.getAttribute("sandbox")).toBe("allow-same-origin");
  expect(frame.getAttribute("sandbox")).not.toContain("allow-scripts");
  expect(frame.getAttribute("srcdoc")).toContain("<script>");
});

test("shows the empty message when preview html is unavailable", () => {
  render(<PreviewFrame html={null} device="mobile" emptyMessage="Nessuna anteprima" />);

  expect(screen.getByText("Nessuna anteprima")).toBeVisible();
  expect(screen.queryByTitle("Anteprima email")).not.toBeInTheDocument();
});
