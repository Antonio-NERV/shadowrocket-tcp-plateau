"""Deterministic SVG figures for the published case study. No file or network I/O."""

from collections import Counter
from html import escape

INK = "#142E43"
MUTED = "#486174"
BLUE = "#0077BB"
RUST = "#BB4515"
RULE = "#D9E4EA"
WIDTH = 1120
FONT = "Arial, Hiragino Sans GB, PingFang SC, Noto Sans CJK SC, sans-serif"


class Figure:
    def __init__(self, height, title, description):
        self.items = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
            f'viewBox="0 0 {WIDTH} {height}" role="img" font-family="{FONT}">',
            f'<title>{escape(title)}</title>',
            f'<desc>{escape(description)}</desc>',
            '<rect width="100%" height="100%" fill="white"/>',
        ]

    def text(self, x, y, label, size=18, color=INK, bold=False, anchor="start"):
        self.items.append(
            f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" fill="{color}" '
            f'font-weight="{700 if bold else 400}" text-anchor="{anchor}">'
            f'{escape(str(label))}</text>'
        )

    def line(self, x1, y1, x2, y2, color=RULE, weight=1.5):
        self.items.append(
            f'<path d="M{x1:g} {y1:g}L{x2:g} {y2:g}" stroke="{color}" stroke-width="{weight}"/>'
        )

    def rect(self, x, y, w, h, color, radius=0):
        self.items.append(
            f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{radius}" fill="{color}"/>'
        )

    def output(self):
        return "\n".join(self.items + ["</svg>", ""])


def plateau(frames, zh):
    """Display counts at observed times only. A break is left at each missing second."""
    counts = Counter(f["est"] for f in frames if f["est"] >= 500)
    high = sum(counts.values())
    peak = max(counts)
    peak_hits = counts[peak]
    low = len(frames) - high
    start, end = frames[0]["t_s"], frames[-1]["t_s"]
    missing = sorted(set(range(start, end + 1)).difference(f["t_s"] for f in frames))
    title = (f"在 {peak_hits} 帧快照中，已建立连接数恰好达到 {peak}" if zh else
             f"Established TCP counts reached {peak} in {peak_hits} snapshots")
    subtitle = (f"筛选后的 IPv4 套接字行数  /  共 {len(frames):,} 帧  /  竖线标出 {len(missing)} 个缺测秒" if zh else
                f"Filtered IPv4 socket rows  /  {len(frames):,} snapshots  /  Ticks below the plot mark {len(missing)} missing seconds")
    g = Figure(732, title, subtitle)
    g.text(40, 52, title, 32, INK, True)
    g.text(41, 88, subtitle, 20, MUTED)
    g.text(40, 138, "A    按时间观察" if zh else "A    Counts over time", 22, INK, True)
    for x, label, color in [(699, "ESTABLISHED", BLUE), (927, "SYN_SENT", RUST)]:
        g.line(x, 131, x + 26, 131, color, 4)
        g.text(x + 35, 138, label, 18, color, True)

    def x_at(t):
        return 90 + 980 * (t - start) / (end - start)

    def y_at(n):
        return 370 - 200 * n / peak

    for n in (0, 100, 200, 300, 400, peak):
        y = y_at(n)
        g.line(90, y, 1070, y)
        g.text(75, y + 6, n, 18, MUTED, n == peak, "end")
    for key, color in [("est", BLUE), ("syn", RUST)]:
        points = []
        previous = None
        for row in frames:
            t = row["t_s"]
            op = "L" if previous == t - 1 else "M"
            # A tiny dash makes an isolated sample visible without bridging gaps.
            dot = "l0.2 0" if op == "M" else ""
            points.append(f'{op}{x_at(t):.2f} {y_at(row[key]):.2f}{dot}')
            previous = t
        g.items.append(
            f'<path d="{"".join(points)}" fill="none" stroke="{color}" '
            'stroke-width="2.5" stroke-linejoin="round" stroke-linecap="butt"/>'
        )
    for t in missing:
        g.line(x_at(t), 377, x_at(t), 386, MUTED, 2)
    for t in range(start, end + 1, 120):
        g.text(x_at(t), 408, t, 18, MUTED, anchor="middle")
    g.text(580, 438, "距首帧的时间（秒）" if zh else "Seconds since first snapshot",
           18, MUTED, anchor="middle")
    g.line(40, 459, 1080, 459)
    g.text(40, 498, f"B    已建立连接数 ≥ 500 的 {high} 帧" if zh else
           f"B    {high} snapshots with at least 500 established rows", 22, INK, True)

    # Include empty bins on both sides of the observed high range.
    bins = range(500, peak + 3)
    step = 650 / len(bins)
    g.line(51, 652, 701, 652)
    for i, n in enumerate(bins):
        x = 51 + (i + 0.5) * step
        h = 108 * counts[n] / max(counts.values())
        color = BLUE if n == peak else INK
        if h:
            g.rect(x - 0.33 * step, 652 - h, 0.66 * step, h, color)
        g.text(x, 643 - h, counts[n], 18, color if h else MUTED, True, "middle")
        g.text(x, 676, n, 18, color, n == peak, "middle")
    g.text(376, 710, "已建立连接数（柱上数字为帧数）" if zh else
           "Established rows (labels above bars count snapshots)", 17, MUTED, anchor="middle")

    g.line(732, 520, 732, 703)
    g.text(765, 558, f"{peak_hits / high:.1%}", 42, BLUE, True)
    notes = ([
        f"在这 {high} 帧中，{peak_hits} 帧达到 {peak}。",
        f"另有 {low} 帧低于 500。",
        f"{peak} 是按此口径观测到的峰值。",
        "内部是否设有上限仍未知。",
    ] if zh else [
        f"{peak_hits} of {high} were at {peak}.",
        f"{low} more were below 500.",
        f"{peak} is the peak for this filter.",
        "An internal cap is unverified.",
    ])
    for y, label in zip((594, 623, 668, 697), notes):
        g.text(765, y, label, 19, INK if y < 650 else MUTED)
    return g.output()


def paths(frames, probes, zh):
    """Select all rounds containing the four paths. Use only exact second matches."""
    paths_order = ("default", "http", "hy", "xr")
    visits = {}
    for p in probes:
        visits.setdefault(p["round"], {})[p["path"]] = p
    paired = [rows for _, rows in sorted(visits.items()) if set(rows) == set(paths_order)]
    times = [rows["default"]["t_s"] for rows in paired]
    snapshots = {f["t_s"]: f for f in frames}
    # Keep the case-specific captions tied to the observed values.
    timeouts = [t for t, pair in zip(times, paired) if pair["default"]["rc"] == 28]
    if (timeouts != [360, 390, 420, 450] or any(pair["http"]["rc"] for pair in paired)
            or any(snapshots.get(t, {}).get("est") != 509 for t in (450, 480))
            or 480 not in times or paired[times.index(480)]["default"]["rc"] != 0):
        raise ValueError("This recording does not match the figure captions")
    title = ("默认入口连续四轮超时，显式 HTTP 入口均成功" if zh else
             "Four consecutive default timeouts while HTTP CONNECT succeeded")
    subtitle = (f"同一 HTTPS 目标  /  {len(times)} 轮配对 HEAD 请求  /  各路径启动时间接近，顺序未随机化" if zh else
                f"Same HTTPS target  /  {len(times)} paired HEAD rounds  /  Near-simultaneous starts without randomization")
    g = Figure(595, title, subtitle)
    g.text(40, 52, title, 30, INK, True)
    g.text(41, 88, subtitle, 20, MUTED)
    g.text(40, 144, "距首帧（秒）" if zh else "Elapsed (s)", 18, MUTED, True)
    g.text(1041, 144, "成功" if zh else "OK", 18, MUTED, True, "middle")
    labels = (["默认入口", "显式 HTTP", "独立 HY", "独立 XR"] if zh else
              ["Default", "HTTP CONNECT", "Separate HY", "Separate XR"])
    left, step = 220, 41
    for i, t in enumerate(times):
        x = left + step * i
        g.text(x, 144, t, 17, MUTED, anchor="middle")
    g.line(40, 158, 1080, 158)
    for r, (path, name) in enumerate(zip(paths_order, labels)):
        y = 191 + r * 45
        g.text(40, y + 6, name, 18, INK, True)
        good = 0
        for i, pair in enumerate(paired):
            x = left + step * i
            request = pair[path]
            ok = request["rc"] == 0 and request["status"] == 200 and request["verify"] == 0
            good += int(ok)
            if ok:
                g.rect(x - 17, y - 17, 34, 34, "#E2F1F8", 4)
                g.items.append(f'<circle cx="{x}" cy="{y}" r="5.6" fill="{BLUE}"/>')
            elif request["rc"] == 28:
                g.rect(x - 17, y - 17, 34, 34, RUST, 4)
                for d in (-7, 7):
                    g.line(x - 7, y - d, x + 7, y + d, "white", 3)
            else:
                raise ValueError("Unclassified probe result")
        g.text(1041, y + 6, f"{good}/{len(paired)}", 20, INK, True, "middle")
    g.line(40, 360, 1080, 360)
    for key, y in (("est", 392), ("syn", 426)):
        g.text(40, y, "ESTABLISHED" if key == "est" else "SYN_SENT", 18, MUTED, True)
        for i, t in enumerate(times):
            row = snapshots.get(t)
            high = row is not None and row["est"] >= 500
            g.text(left + i * step, y, row[key] if row else "—", 17,
                   INK if high else MUTED, high, "middle")
    g.line(40, 449, 1080, 449)
    g.items.append(f'<circle cx="49" cy="479" r="6" fill="{BLUE}"/>')
    g.text(66, 486, "HTTP 200", 18, BLUE, True)
    for d in (-7, 7):
        g.line(207, 479 - d, 221, 479 + d, RUST, 3)
    g.text(232, 486, "超时（curl 28）" if zh else "Timeout (curl 28)", 18, RUST, True)
    g.text(442, 486, "—   默认请求启动同秒没有快照" if zh else
           "—   No snapshot in the second the default request started", 18, MUTED)
    g.text(40, 533, "450 秒和 480 秒时均有 509 条已建立连接，默认入口先超时，后成功。" if zh else
           "At 450 s and 480 s, the count was 509 both times. The default request timed out, then succeeded.",
           20, INK, True)
    g.text(40, 568, "同秒快照只提供上下文。各路径的解析、建连和复用方式可能不同。" if zh else
           "Snapshots give context only. DNS, connection setup and reuse may differ by path.", 19, MUTED)
    return g.output()


def render(frames, probes):
    """Return SVG file names and text, ready for serialization as UTF-8."""
    files = {}
    for zh, suffix in ((False, ""), (True, ".zh-CN")):
        files[f"plateau{suffix}.svg"] = plateau(frames, zh)
        files[f"paths{suffix}.svg"] = paths(frames, probes, zh)
    return files
