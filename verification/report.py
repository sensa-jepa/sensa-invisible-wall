"""Build local, offline figures and videos from one researcher's recorded trial."""

import csv
import json

import numpy as np
from PIL import Image


def movie(source):
    import imageio_ffmpeg as ffmpeg

    dest = source.with_suffix(".mp4")
    with Image.open(source) as frames:
        output_size = tuple(v + v % 2 for v in frames.size)
        encoder = ffmpeg.write_frames(
            str(dest),
            output_size,
            codec="libx264",
            fps=25,
            pix_fmt_in="rgb24",
            pix_fmt_out="yuv420p",
            output_params=["-movflags", "+faststart"],
            macro_block_size=1,
            ffmpeg_log_level="error",
        )
        encoder.send(None)
        try:
            for i in range(frames.n_frames):
                frames.seek(i)
                rgb = Image.new("RGB", output_size, "white")
                rgb.paste(frames.convert("RGB"))
                raw = rgb.tobytes()
                for _ in range(max(1, round(frames.info.get("duration", 80) / 40))):
                    encoder.send(raw)
        finally:
            encoder.close()
    if not dest.exists() or dest.stat().st_size < 100:
        raise RuntimeError(f"MP4 encoding failed for {source.name}")
    return dest.name


def chart(title, lines, unit, filename, budget):
    colors = ["#09685F", "#9D5223"]
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="720" height="300" viewBox="0 0 720 300">',
        '<rect width="100%" height="100%" fill="white"/>',
        '<g font-family="Arial,sans-serif" fill="#14283C">',
        f'<text x="20" y="30" font-size="19" font-weight="bold">{title}</text>',
    ]
    top = 100 if unit == "%" else max(max(v) for _, v in lines) * 1.12 or 1
    for f in (0, 0.25, 0.5, 0.75, 1):
        y = 234 - 154 * f
        x = 87 + 597 * f
        svg.extend(
            [
                f'<path d="M87 {y}H684M{x} 80V234" stroke="#E4EAEC"/>',
                f'<text x="77" y="{y + 4}" font-size="12" text-anchor="end">{top * f:.3g}{unit}</text>',
                f'<text x="{x}" y="253" font-size="12" text-anchor="middle">{100 * f:.0f}%</text>',
            ]
        )
    for j, (label, values) in enumerate(lines):
        points = []
        last = 234.0
        for i, v in enumerate(values):
            fraction = i / (len(values) - 1) if unit == "%" else (i + 1) / budget
            x = 87 + 597 * fraction
            y = 234 - 154 * v / top
            if unit == "%" and i:
                points.append(f"{x:.2f},{last:.2f}")
            points.append(f"{x:.2f},{y:.2f}")
            last = y
        svg.append(
            f'<text x="{87 + 295 * j}" y="57" font-size="14" fill="{colors[j]}">{label}</text>'
        )
        svg.append(
            f'<polyline points="{" ".join(points)}" fill="none" stroke="{colors[j]}" stroke-width="2.1"/>'
        )
    svg.append(
        '<text x="385" y="283" font-size="13" text-anchor="middle">Action budget used</text></g></svg>'
    )
    filename.write_text("\n".join(svg), encoding="utf8")


def export(out, episodes, calls, budget):
    for stem, items in (("episodes", episodes), ("actions", calls)):
        with (out / (stem + ".csv")).open("w", encoding="utf8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(items[0]))
            writer.writeheader()
            writer.writerows(items)

    def quantiles(key):
        return dict(
            zip(
                ["median", "p95", "p99"],
                np.percentile([c[key] for c in calls], [50, 95, 99]).tolist(),
            )
        )

    summary = dict(
        episodes=len(episodes),
        goals=sum(r["first_step"] is not None for r in episodes),
        wall_hits=sum(r["wall_hits"] for r in episodes),
        actions=len(calls),
        controller_ms=quantiles("controller_ms"),
        roundtrip_ms=quantiles("roundtrip_ms"),
    )
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf8")
    rate = [
        100
        * sum(r["first_step"] is not None and r["first_step"] <= s for r in episodes)
        / len(episodes)
        for s in range(budget + 1)
    ]
    chart(
        "Cumulative goal attainment",
        [("Success", rate)],
        "%",
        out / "success.svg",
        budget,
    )
    times = []
    for label, key in [("Controller", "controller_ms"), ("Round trip", "roundtrip_ms")]:
        medians = [
            np.median([c[key] for c in calls if c["step"] == s])
            for s in range(1, max(c["step"] for c in calls) + 1)
        ]
        times.append((label, medians))
    chart(
        "Median latency among active episodes",
        times,
        " ms",
        out / "latency.svg",
        budget,
    )
    rows = []
    for r in episodes:
        stem = r["recording"]
        rows.append(f"""<tr><td>{r["task"]}</td><td>{r["repeat"]}</td><td>{r["first_step"] or "Miss"}</td>
        <td>{r["wall_hits"]}</td><td><a href="{stem}.mp4">MP4</a> · <a href="{stem}.webp">WebP</a></td></tr>""")
    (out / "index.html").write_text(
        f"""<!doctype html><html lang="en"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1"><title>SenSa · Invisible wall</title>
    <style>body{{margin:4vw auto;max-width:920px;padding:0 12px;color:#102435;font:16px/1.5 system-ui}}
    a{{color:#00675e}}video,img{{max-width:100%}}td,th{{text-align:left;padding:.6em;border-bottom:1px solid #ddd}}
    table{{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}}section{{overflow:auto}}</style>
    <h1>SenSa · Invisible wall</h1><p>{summary["goals"]} of {len(episodes)} goals reached · {summary["wall_hits"]} wall hits · {len(calls)} controller calls</p>
    <video src="{episodes[0]["recording"]}.mp4" controls playsinline></video>
    <p>The overhead diagram is a local diagnostic. The controller receives only the two camera views.</p>
    <p><a href="episodes.csv">Episodes</a> · <a href="actions.csv">Actions and latency</a> · <a href="summary.json">Summary</a> · <a href="experiment.json">Protocol</a> · <a href="service.json">Service signature</a> · <a href="receipt.json">File hashes</a></p>
    <section><table><thead><tr><th>Task</th><th>Repeat</th><th>First success</th><th>Wall hits</th><th>Video</th></tr></thead>
    <tbody>{"".join(rows)}</tbody></table></section>
    <img src="success.svg" alt="Cumulative success"><img src="latency.svg" alt="Response times"></html>""",
        encoding="utf8",
    )
    return summary
