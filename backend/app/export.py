from fastapi import Response
from reportlab.pdfgen.canvas import Canvas
import json, csv, io, textwrap
from simulator.engine import K, FLEET


def export(sat, d, metrics, fmt):
    buf = io.BytesIO()
    if fmt == "csv":
        text = io.StringIO()
        writer = csv.writer(text)
        writer.writerow(["timestamp", "satellite", "source", "health", "score", *K])
        for r in d["history"]:
            writer.writerow(
                [
                    r["timestamp"],
                    sat,
                    "Imported" if r["state"] == "Imported" else "Simulated",
                    r["health"],
                    r["score"],
                    *[r["raw"].get(k) for k in K],
                ]
            )
        buf.write(text.getvalue().encode())
    elif fmt == "json":
        buf.write(json.dumps(dict(**d, metrics=metrics)).encode())
    else:
        c = Canvas(buf, pagesize=(595, 842))
        y = 0

        def line(t, title=False):
            nonlocal y
            for part in textwrap.wrap(str(t), 70 if title else 95):
                if y < 55:
                    if y:
                        c.showPage()
                    c.setFillColorRGB(0.05, 0.16, 0.25)
                    c.rect(0, 780, 595, 62, fill=1)
                    c.setFillColorRGB(1, 1, 1)
                    c.setFont("Helvetica-Bold", 14)
                    c.drawString(
                        36, 804, "AURORA    /    SmartSat Guardian     +     " + sat
                    )
                    y = 750
                c.setFillColorRGB(0.03, 0.35, 0.43) if title else c.setFillColorRGB(
                    0.1, 0.18, 0.25
                )
                c.setFont(
                    "Helvetica-Bold" if title else "Helvetica", 13 if title else 10
                )
                c.drawString(36, y, part)
                y -= 22 if title else 15

        r = d["latest"]
        line(
            f"{FLEET[sat][0]} | {r['timestamp']} | "
            + ("Uploaded" if r["state"] == "Imported" else "Simulated"),
            True,
        )
        line(
            f"Health {r['health']} / 100 | {r['category']} | {r['model']} score {r['score']:.4f} | threshold {r['threshold']:.4f}"
        )
        line("Subsystem diagnostics and investigation steps", True)
        for g, v in r["systems"].items():
            line(
                f"{g}: {v['health']} | Outside limits: {v['out']} | Leading residuals: {v['contributors']}"
            )
            line(v["action"])
        line("Forecast / possible crossings, not confirmed failures", True)
        line(
            str({k: v["lead"] for k, v in r["forecast"].items() if v["lead"]})
            + " minutes"
        )
        line("Synthetic evaluation / " + metrics["version"], True)
        for k, v in metrics["detectors"].items():
            line(
                f"{k}: precision {v['precision']:.3f}, recall {v['recall']:.3f}, F1 {v['F1']:.3f}"
            )
        line("Recent incidents / up to 100", True)
        for a in d["alerts"]:
            line(
                f"#{a['id']} {a['data']['time']} | {a['system']} | {a['status']} | {a['data']['reason']}"
            )
        c.save()
    return Response(
        buf.getvalue(),
        media_type={
            "pdf": "application/pdf",
            "json": "application/json",
            "csv": "text/csv",
        }[fmt],
        headers={"Content-Disposition": f'attachment; filename="{sat}.{fmt}"'},
    )
