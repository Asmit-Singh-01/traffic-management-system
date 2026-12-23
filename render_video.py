import json
import os
import subprocess
import sys
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def _load_metrics(filepath: str = "telemetry.json") -> dict:
    defaults = {
        "avg_queue_delay": 31.2,
        "peak_throughput": 185,
        "recovery_ticks": 12,
    }
    if not os.path.exists(filepath):
        return defaults
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            merged = dict(defaults)
            merged.update(data)
            return merged
    except Exception:
        pass
    return defaults


def render_20s_video(output_mp4: str = "datg_20s_sim.mp4", fps: int = 30, seconds: int = 20) -> None:
    total_frames = fps * seconds
    frames_dir = "_sim_frames"
    os.makedirs(frames_dir, exist_ok=True)

    metrics = _load_metrics("telemetry.json")
    target_delay = float(metrics.get("avg_queue_delay", 31.2))
    target_flow = int(metrics.get("peak_throughput", 185))

    nodes = [
        (0.0, 0.0, "J0 Hub"),
        (5.5, 2.0, "J1 North"),
        (9.5, -2.5, "J2 East"),
        (3.5, 6.5, "J3 Ring"),
        (-5.0, 4.5, "J4 West"),
        (-4.5, -5.0, "J5 South"),
        (4.5, -6.0, "J6 Grid"),
    ]
    edges = [
        (0, 1), (1, 2), (0, 3), (3, 1),
        (0, 4), (4, 3), (0, 5), (5, 6), (6, 2), (0, 6),
    ]

    xs = np.array([n[0] for n in nodes])
    ys = np.array([n[1] for n in nodes])

    plt.style.use("dark_background")

    for frame in range(total_frames):
        t = frame / float(total_frames)  # 0.0 -> 1.0
        phase = "BOOT & MESH SYNC" if t < 0.25 else ("YOLO SURGE STRESS" if t < 0.65 else "DQN RL STABILIZED")

        # Surge rises then stabilizes under RL
        surge = np.sin(np.clip((t - 0.15) / 0.7, 0.0, 1.0) * np.pi)
        base_loads = np.array([11.0, 15.0, 9.5, 13.0, 8.5, 10.5, 12.0])
        zs = base_loads + surge * np.array([5.0, 7.0, 4.0, 6.5, 3.5, 4.5, 5.5])
        zs = zs * (1.0 - 0.22 * max(0.0, (t - 0.65) / 0.35))

        fig = plt.figure(figsize=(12.8, 7.2), dpi=100)
        fig.patch.set_facecolor("#070b14")
        ax = fig.add_subplot(111, projection="3d")
        ax.set_facecolor("#070b14")

        for i, j in edges:
            pulse = 0.35 + 0.55 * abs(np.sin(t * 18.0 + i + j))
            ax.plot(
                [xs[i], xs[j]],
                [ys[i], ys[j]],
                [zs[i], zs[j]],
                color="#38bdf8",
                alpha=pulse,
                linewidth=1.8,
            )

        colors = ["#22c55e" if z < 14.5 else "#f59e0b" for z in zs]
        ax.bar3d(
            xs - 0.45,
            ys - 0.45,
            np.zeros_like(zs),
            0.9,
            0.9,
            zs,
            color=colors,
            alpha=0.88,
            edgecolor="#e2e8f0",
            linewidth=0.4,
        )

        # Moving traffic packets along sub-network links
        for k, (i, j) in enumerate(edges):
            u = (t * (2.2 + (k % 3) * 0.6) + k * 0.17) % 1.0
            vx = xs[i] + (xs[j] - xs[i]) * u
            vy = ys[i] + (ys[j] - ys[i]) * u
            vz = zs[i] + (zs[j] - zs[i]) * u + 1.0
            ax.scatter([vx], [vy], [vz], c="#f43f5e" if k % 4 == 0 else "#a855f7", s=38)

        for x, y, z, label in zip(xs, ys, zs, [n[2] for n in nodes]):
            ax.text(x, y, z + 2.2, label, color="#f8fafc", fontsize=8.5, ha="center", weight="bold")

        live_delay = round(42.8 - (42.8 - target_delay) * min(1.0, t * 1.35), 1)
        live_flow = int(140 + (target_flow - 140) * min(1.0, t * 1.3))
        sec_now = frame / float(fps)

        ax.set_title(
            f"DATG 20s Simulation  |  {sec_now:04.1f}s / 20.0s  |  {phase}  |  Delay: {live_delay}s  |  Flow: {live_flow} veh/cy",
            color="#f8fafc",
            fontsize=11,
            pad=16,
            weight="bold",
        )
        ax.set_zlim(0, 26)
        ax.set_xlabel("Corridor X", color="#94a3b8")
        ax.set_ylabel("Corridor Y", color="#94a3b8")
        ax.set_zlabel("Queue Load", color="#94a3b8")
        ax.tick_params(colors="#64748b", labelsize=7)
        ax.view_init(elev=25, azim=-65 + t * 95.0)

        for pane in (ax.xaxis.pane, ax.yaxis.pane, ax.zaxis.pane):
            pane.fill = False
            pane.set_edgecolor("#1e293b")

        frame_path = os.path.join(frames_dir, f"frame_{frame:04d}.png")
        plt.subplots_adjust(left=0.03, right=0.97, top=0.90, bottom=0.05)
        plt.savefig(frame_path, facecolor=fig.get_facecolor(), dpi=100)
        plt.close(fig)

    cmd = [
        "ffmpeg",
        "-y",
        "-framerate",
        str(fps),
        "-i",
        os.path.join(frames_dir, "frame_%04d.png"),
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "22",
        output_mp4,
    ]
    subprocess.run(cmd, check=True)
    print(f"Rendered {output_mp4} ({seconds}s @ {fps}fps).")


if __name__ == "__main__":
    render_20s_video()
