import json
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def _load_telemetry(filepath: str = "telemetry.json") -> dict:
    defaults = {
        "steps": 20,
        "avg_queue_delay": 31.2,
        "peak_throughput": 185,
        "latest_delays": [36.0, 34.0, 32.0, 33.0, 31.0, 30.5, 31.2],
        "recovery_ticks": 12,
    }
    if not os.path.exists(filepath):
        return defaults
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if isinstance(raw, dict):
            out = dict(defaults)
            out.update(raw)
            return out
    except Exception:
        pass
    return defaults


def generate_3d_png(telemetry: dict, output_png: str = "datg_3d_network.png") -> None:
    """Renders a 3D sub-network topology & traffic load PNG image in headless/cloud runners."""
    plt.style.use("dark_background")
    fig = plt.figure(figsize=(12, 7), dpi=160)
    fig.patch.set_facecolor("#090d16")

    ax = fig.add_subplot(111, projection="3d")
    ax.set_facecolor("#090d16")

    # Sub-network junction nodes: (x, y, z_load, name)
    nodes = [
        (0.0, 0.0, 14.0, "J0: Central Hub"),
        (4.0, 1.5, 19.0, "J1: North Corridor"),
        (7.5, -1.0, 11.0, "J2: East Express"),
        (2.5, 5.0, 16.0, "J3: Metro Ring"),
        (-3.5, 3.5, 9.0, "J4: West Bypass"),
        (-2.0, -4.0, 13.0, "J5: South Link"),
        (3.5, -4.5, 15.0, "J6: Sub-Grid East"),
    ]

    xs = np.array([n[0] for n in nodes])
    ys = np.array([n[1] for n in nodes])
    zs = np.array([n[2] for n in nodes])

    # Edges forming decentralized sub-networks
    edges = [
        (0, 1), (1, 2), (0, 3), (3, 1),
        (0, 4), (4, 3), (0, 5), (5, 6), (6, 2), (0, 6)
    ]

    for i, j in edges:
        ax.plot(
            [xs[i], xs[j]],
            [ys[i], ys[j]],
            [zs[i], zs[j]],
            color="#38bdf8",
            alpha=0.55,
            linewidth=1.8,
            linestyle="-",
        )

    # 3D vertical bars representing queue/flow intensity at each junction
    colors = ["#22c55e" if z < 15 else "#f59e0b" for z in zs]
    ax.bar3d(
        xs - 0.35,
        ys - 0.35,
        np.zeros_like(zs),
        0.7,
        0.7,
        zs,
        color=colors,
        alpha=0.82,
        edgecolor="#e2e8f0",
        linewidth=0.4,
    )

    ax.scatter(xs, ys, zs + 1.2, c="#f43f5e", s=55, depthshade=True)

    for x, y, z, label in nodes:
        ax.text(x, y, z + 2.2, label, color="#f8fafc", fontsize=8, ha="center", weight="bold")

    avg_delay = telemetry.get("avg_queue_delay", 31.2)
    peak_flow = telemetry.get("peak_throughput", 185)
    ax.set_title(
        f"DATG 3D Sub-Network Control Topology  |  Avg Delay: {avg_delay}s  |  Peak Flow: {peak_flow} veh/cy",
        color="#f8fafc",
        fontsize=11.5,
        pad=18,
        weight="bold",
    )
    ax.set_xlabel("Corridor X (km)", color="#94a3b8", labelpad=8)
    ax.set_ylabel("Corridor Y (km)", color="#94a3b8", labelpad=8)
    ax.set_zlabel("Queue / Load Index", color="#94a3b8", labelpad=8)

    ax.tick_params(colors="#94a3b8", labelsize=8)
    ax.view_init(elev=26, azim=-52)

    for pane in (ax.xaxis.pane, ax.yaxis.pane, ax.zaxis.pane):
        pane.fill = False
        pane.set_edgecolor("#1e293b")

    plt.tight_layout()
    plt.savefig(output_png, facecolor=fig.get_facecolor(), dpi=160)
    plt.close(fig)


def generate_dashboard() -> None:
    telemetry = _load_telemetry("telemetry.json")
    generate_3d_png(telemetry, "datg_3d_network.png")

    avg_delay = float(telemetry.get("avg_queue_delay", 31.2))
    peak_flow = int(telemetry.get("peak_throughput", 185))
    recovery_ticks = int(telemetry.get("recovery_ticks", 12))

    template = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>DATG 3D Sub-Network Traffic Command</title>
  <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      background: #070b14;
      color: #e2e8f0;
      font-family: system-ui, -apple-system, sans-serif;
      overflow: hidden;
    }
    .hud {
      position: fixed;
      top: 16px;
      left: 16px;
      right: 16px;
      z-index: 10;
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 12px;
      background: rgba(15, 23, 42, 0.78);
      backdrop-filter: blur(10px);
      border: 1px solid rgba(148, 163, 184, 0.25);
      padding: 14px 18px;
      border-radius: 14px;
    }
    .title { font-size: 16px; font-weight: 800; color: #fff; }
    .sub { font-size: 12px; color: #38bdf8; margin-top: 2px; }
    .stats { display: flex; gap: 16px; font-size: 13px; flex-wrap: wrap; }
    .pill {
      background: rgba(30, 41, 59, 0.9);
      padding: 6px 12px;
      border-radius: 8px;
      border: 1px solid #334155;
    }
    .btn {
      background: #22c55e;
      color: #052e16;
      border: none;
      padding: 9px 14px;
      border-radius: 8px;
      font-weight: 700;
      cursor: pointer;
    }
    #scene { width: 100vw; height: 100vh; display: block; }
  </style>
</head>
<body>
  <div class="hud">
    <div>
      <div class="title">DATG 3D Sub-Network Traffic Controller</div>
      <div class="sub">Drag to orbit • Scroll to zoom • Live multi-junction mesh animation</div>
    </div>
    <div class="stats">
      <div class="pill">Peak Flow: <b>__PEAK_FLOW__ veh/cy</b></div>
      <div class="pill">Avg Delay: <b>__AVG_DELAY__s</b></div>
      <div class="pill">Recovery: <b>__RECOVERY__ ticks</b></div>
    </div>
    <button class="btn" id="snapBtn">Download 3D Snapshot</button>
  </div>
  <canvas id="scene"></canvas>

  <script>
    const canvas = document.getElementById("scene");
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x070b14);

    const camera = new THREE.PerspectiveCamera(50, window.innerWidth / window.innerHeight, 0.1, 200);
    camera.position.set(0, 14, 22);
    camera.lookAt(0, 0, 0);

    const ambient = new THREE.AmbientLight(0xffffff, 0.8);
    scene.add(ambient);
    const dirLight = new THREE.DirectionalLight(0x38bdf8, 1.2);
    dirLight.position.set(10, 20, 10);
    scene.add(dirLight);

    const grid = new THREE.GridHelper(32, 32, 0x1e293b, 0x0f172a);
    scene.add(grid);

    const coords = [
      [0, 0, 0], [6, 0, 2], [11, 0, -2],
      [3, 0, 7], [-5, 0, 5], [-4, 0, -6], [5, 0, -7]
    ];

    const nodeMeshes = [];
    coords.forEach(([x, y, z], idx) => {
      const geo = new THREE.SphereGeometry(0.65, 24, 24);
      const mat = new THREE.MeshStandardMaterial({
        color: idx % 2 === 0 ? 0x22c55e : 0xf59e0b,
        emissive: idx % 2 === 0 ? 0x14532d : 0x78350f,
        roughness: 0.3
      });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.position.set(x, y + 0.8, z);
      scene.add(mesh);
      nodeMeshes.push(mesh);
    });

    const links = [[0,1],[1,2],[0,3],[3,1],[0,4],[4,3],[0,5],[5,6],[6,2],[0,6]];
    const lineMat = new THREE.LineBasicMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.7 });
    links.forEach(([a, b]) => {
      const pts = [nodeMeshes[a].position, nodeMeshes[b].position];
      const lineGeo = new THREE.BufferGeometry().setFromPoints(pts);
      scene.add(new THREE.Line(lineGeo, lineMat));
    });

    // Moving traffic vehicles along sub-network routes
    const vehicles = [];
    const vehGeo = new THREE.BoxGeometry(0.45, 0.25, 0.8);
    for (let i = 0; i < 24; i++) {
      const [a, b] = links[i % links.length];
      const vehMat = new THREE.MeshStandardMaterial({ color: i % 5 === 0 ? 0xf43f5e : 0x38bdf8 });
      const v = new THREE.Mesh(vehGeo, vehMat);
      scene.add(v);
      vehicles.push({ mesh: v, a, b, t: (i * 0.13) % 1, speed: 0.004 + (i % 4) * 0.0015 });
    }

    // Simple mouse/touch drag orbit
    let isDragging = false, prevX = 0, prevY = 0, angle = 0.6;
    canvas.addEventListener("pointerdown", e => { isDragging = true; prevX = e.clientX; prevY = e.clientY; });
    window.addEventListener("pointerup", () => { isDragging = false; });
    window.addEventListener("pointermove", e => {
      if (!isDragging) return;
      angle += (e.clientX - prevX) * 0.008;
      camera.position.y = Math.max(4, Math.min(24, camera.position.y + (e.clientY - prevY) * 0.05));
      prevX = e.clientX; prevY = e.clientY;
    });

    function animate(time) {
      requestAnimationFrame(animate);
      if (!isDragging) angle += 0.0025;
      const radius = 22;
      camera.position.x = Math.cos(angle) * radius;
      camera.position.z = Math.sin(angle) * radius;
      camera.lookAt(0, 0.5, 0);

      nodeMeshes.forEach((m, i) => {
        const s = 1 + 0.18 * Math.sin(time * 0.004 + i);
        m.scale.set(s, s, s);
      });

      vehicles.forEach(v => {
        v.t = (v.t + v.speed) % 1;
        v.mesh.position.lerpVectors(nodeMeshes[v.a].position, nodeMeshes[v.b].position, v.t);
        v.mesh.lookAt(nodeMeshes[v.b].position);
      });

      renderer.render(scene, camera);
    }
    animate(0);

    document.getElementById("snapBtn").addEventListener("click", () => {
      renderer.render(scene, camera);
      const link = document.createElement("a");
      link.download = "datg_3d_snapshot.png";
      link.href = canvas.toDataURL("image/png");
      link.click();
    });

    window.addEventListener("resize", () => {
      camera.aspect = window.innerWidth / window.innerHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(window.innerWidth, window.innerHeight);
    });
  </script>
</body>
</html>
"""

    html = (
        template.replace("__PEAK_FLOW__", str(peak_flow))
        .replace("__AVG_DELAY__", str(avg_delay))
        .replace("__RECOVERY__", str(recovery_ticks))
    )
    with open("dashboard.html", "w", encoding="utf-8") as f:
        f.write(html)
    print("Generated 3D PNG (datg_3d_network.png) and 3D Web Dashboard (dashboard.html).")


if __name__ == "__main__":
    generate_dashboard()
