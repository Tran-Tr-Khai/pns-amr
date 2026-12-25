#!/usr/bin/env python3
"""Build a stationary 2D occupancy map from a rosbag2 MCAP containing /scan."""

from __future__ import annotations

import argparse
import base64
import io
import json
import math
import webbrowser
from pathlib import Path

from PIL import Image

from mcap.reader import make_reader

from mcap_ros2.decoder import DecoderFactory

import numpy as np


def read_scans(path: Path) -> tuple[list[np.ndarray], object, float]:
    """Decode all LaserScan messages and return their scan metadata and duration."""
    scans: list[np.ndarray] = []
    first_time: int | None = None
    last_time: int | None = None
    scan_info = None
    with path.open('rb') as stream:
        reader = make_reader(stream, decoder_factories=[DecoderFactory()])
        for _, channel, message, scan in reader.iter_decoded_messages(topics=['/scan']):
            if channel.topic != '/scan':
                continue
            if scan_info is None:
                scan_info = scan
            if first_time is None:
                first_time = message.log_time
            last_time = message.log_time
            scans.append(np.asarray(scan.ranges, dtype=np.float64))
    if not scans or scan_info is None:
        raise RuntimeError('No decodable /scan messages found')
    duration = ((last_time or first_time or 0) - (first_time or 0)) / 1e9
    return scans, scan_info, duration


def bresenham_cells(x0: int, y0: int, x1: int, y1: int):
    """Yield integer grid cells on the ray from the sensor to an endpoint."""
    dx = abs(x1 - x0)
    sx = 1 if x0 < x1 else -1
    dy = -abs(y1 - y0)
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        yield x0, y0
        if x0 == x1 and y0 == y1:
            break
        twice = 2 * err
        if twice >= dy:
            err += dy
            x0 += sx
        if twice <= dx:
            err += dx
            y0 += sy


def fit_segments(points, indices):
    """Local RANSAC followed by a total least squares fit. Never bridge large gaps."""
    rng = np.random.default_rng(42)
    remaining = np.arange(len(points))
    lines = []
    while len(remaining) >= 12:
        best = []
        for _ in range(450):
            a, b = rng.choice(remaining, 2, replace=False)
            dx, dy = points[b] - points[a]
            length = np.hypot(dx, dy)
            if length < .25:
                continue
            dist = abs((points[remaining] - points[a]) @ np.array([-dy, dx])) / length
            ids = remaining[dist < .025]
            if len(ids) < 12:
                continue
            gaps = (np.diff(indices[ids]) > 5) | (np.linalg.norm(np.diff(points[ids], axis=0), axis=1) > .13)
            for run in np.split(ids, np.flatnonzero(gaps) + 1):
                if len(run) >= 12 and len(run) > len(best) and np.linalg.norm(points[run[-1]]-points[run[0]]) >= .5:
                    best = run
        if not len(best):
            break
        p = points[best]
        center = p.mean(axis=0)
        axis = np.linalg.svd(p-center, full_matrices=False)[2][0]
        t = (p-center) @ axis
        lines.append(center + np.outer([t.min(), t.max()], axis))
        remaining = np.setdiff1d(remaining, best)
    pairs = []
    for i, (a, b) in enumerate(lines):
        u = (b-a)/np.linalg.norm(b-a)
        n = np.array([-u[1], u[0]])
        for j in range(i):
            c, d = lines[j]
            if abs((d-c) @ n) > .0524*np.linalg.norm(d-c):
                continue
            lo, hi = sorted((lines[j]-a) @ u)
            left, right = max(lo, 0), min(hi, np.linalg.norm(b-a))
            if right-left >= .25:
                q = a + u*((left+right)/2)
                gap = abs((c + (d-c)*(((q-c) @ u)/((d-c) @ u))-q) @ n)
                if gap > .1:
                    pairs.append([j+1, i+1, round(float(gap), 3)])
    return [line.round(4).tolist() for line in lines], pairs


def main() -> None:
    """Build map outputs and statistics from a stationary-viewpoint MCAP."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bag', type=Path, help='rosbag2 MCAP file, or directory containing one')
    parser.add_argument('--output', type=Path, default=Path('maps/phase1_static_map'))
    parser.add_argument('--resolution', type=float, default=0.02)
    parser.add_argument('--open', action='store_true', dest='show')
    parser.add_argument('--padding', type=float, default=0.25)
    args = parser.parse_args()

    bag_file = args.bag
    if bag_file.is_dir():
        bag_files = sorted(bag_file.glob('*.mcap'))
        if len(bag_files) != 1:
            raise RuntimeError(f'Expected one MCAP in {bag_file}, found {len(bag_files)}')
        bag_file = bag_files[0]

    scans, info, duration = read_scans(bag_file)
    values = np.stack(scans)
    valid_mask = (
        np.isfinite(values)
        & (values >= float(info.range_min))
        & (values <= float(info.range_max))
    )
    valid_counts = valid_mask.sum(axis=0)
    min_observations = max(3, len(scans) // 2 + 1)
    candidate = valid_counts >= min_observations
    masked = np.where(valid_mask, values, np.nan)
    if not candidate.any():
        raise ValueError('Insufficient repeat observations')
    medians = np.full(values.shape[1], np.nan)
    medians[candidate] = np.nanmedian(masked[:, candidate], axis=0)
    residual = np.abs(masked - medians)
    mad = np.full_like(medians, np.nan)
    mad[candidate] = np.nanmedian(residual[:, candidate], axis=0)
    tolerance = np.clip(3 * 1.4826 * mad, .015, .05)
    support = residual <= tolerance
    # Reject changes between time windows, including long dropouts.
    windows = np.array_split(support, 4)
    consistent = np.all([part.mean(axis=0) >= .5 for part in windows], axis=0)
    stable_mask = candidate & (mad <= .02) & consistent & (support.sum(axis=0) >= min_observations)
    if not stable_mask.any():
        raise ValueError('No consistent returns across four time windows')
    filtered = np.where(support, masked, np.nan)
    medians[stable_mask] = np.nanmedian(filtered[:, stable_mask], axis=0)

    angles = float(info.angle_min) + np.arange(values.shape[1]) * float(info.angle_increment)
    ranges = medians[stable_mask]
    stable_angles = angles[stable_mask]
    endpoint_x = ranges * np.cos(stable_angles)
    endpoint_y = ranges * np.sin(stable_angles)

    resolution = args.resolution
    xmin = min(float(endpoint_x.min()), 0.0) - args.padding
    xmax = max(float(endpoint_x.max()), 0.0) + args.padding
    ymin = min(float(endpoint_y.min()), 0.0) - args.padding
    ymax = max(float(endpoint_y.max()), 0.0) + args.padding
    # Put the sensor at a cell center.
    xmin = (math.floor(xmin / resolution) - .5) * resolution
    ymin = (math.floor(ymin / resolution) - .5) * resolution
    xmax = math.ceil(xmax / resolution) * resolution
    ymax = math.ceil(ymax / resolution) * resolution
    width = math.ceil((xmax - xmin) / resolution)
    height = math.ceil((ymax - ymin) / resolution)

    free = np.zeros((height, width), dtype=np.uint16)
    occupied = np.zeros((height, width), dtype=np.uint16)
    ox = int(math.floor((0.0 - xmin) / resolution))
    oy = int(math.floor((0.0 - ymin) / resolution))

    for distance, angle in zip(ranges, stable_angles):
        ex = float(distance * math.cos(angle))
        ey = float(distance * math.sin(angle))
        gx = int(math.floor((ex - xmin) / resolution))
        gy = int(math.floor((ey - ymin) / resolution))
        ray = list(bresenham_cells(ox, oy, gx, gy))
        for cx, cy in ray[:-1]:
            if 0 <= cx < width and 0 <= cy < height:
                free[cy, cx] += 1
        if 0 <= gx < width and 0 <= gy < height:
            occupied[gy, gx] += 1

    grid = np.full((height, width), -1, dtype=np.int8)
    observed_free = free > 0
    grid[observed_free] = 0
    yy, xx = np.indices(grid.shape)
    grid[np.hypot(xx - ox, yy - oy) * resolution < info.range_min] = -1
    # A measured endpoint is occupied even when a neighboring ray traverses its cell.
    grid[occupied > 0] = 100

    args.output.mkdir(parents=True, exist_ok=True)
    pgm_path = args.output / 'phase1_static_map.pgm'
    yaml_path = args.output / 'phase1_static_map.yaml'
    png_path = args.output / 'phase1_static_map.png'
    stats_path = args.output / 'phase1_static_map_stats.json'

    # Nav2 trinary convention: occupied black, free white, unknown gray.
    pixels = np.where(grid == 100, 0, np.where(grid == 0, 254, 205)).astype(np.uint8)
    Image.fromarray(np.flipud(pixels)).save(pgm_path)
    yaml_path.write_text(
        'image: phase1_static_map.pgm\n'
        f'resolution: {resolution:.4f}\n'
        f'origin: [{xmin:.4f}, {ymin:.4f}, 0.0]\n'
        'negate: 0\n'
        'occupied_thresh: 0.65\n'
        'free_thresh: 0.196\n'
        'mode: trinary\n',
        encoding='utf-8',
    )

    import matplotlib

    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.colors import BoundaryNorm, ListedColormap

    fig, ax = plt.subplots(figsize=(10, 8), dpi=160)
    ax.imshow(
        grid,
        extent=[xmin, xmin + width * resolution, ymin, ymin + height * resolution],
        origin='lower',
        cmap=ListedColormap(['#dedede', '#ffffff', '#171717']),
        norm=BoundaryNorm([-1.5, -0.5, 50, 100.5], 3),
        interpolation='nearest',
    )
    ax.scatter([0], [0], marker='+', s=100, linewidths=2, c='#d22', label='LiDAR origin')
    ax.set_aspect('equal', adjustable='box')
    ax.set_xlabel('x (m)')
    ax.set_ylabel('y (m)')
    ax.set_title('Phase 1 static LiDAR map · observed scan plane')
    ax.grid(True, color='#999999', linewidth=0.5, alpha=0.45)
    ax.legend(loc='upper right')
    fig.tight_layout()
    fig.savefig(png_path, bbox_inches='tight')
    plt.close(fig)

    valid_per_frame = valid_mask.sum(axis=1)
    stats = {
        'input': str(bag_file),
        'topic': '/scan',
        'frame_id': str(info.header.frame_id),
        'scan_messages': len(scans),
        'duration_seconds': duration,
        'beams_per_scan': int(values.shape[1]),
        'range_min_m': float(info.range_min),
        'range_max_m': float(info.range_max),
        'median_valid_beams_per_scan': float(np.median(valid_per_frame)),
        'stable_beams_used': int(stable_mask.sum()),
        'rejected_variable': int((candidate & ~stable_mask).sum()),
        'insufficient_returns': int((~candidate).sum()),
        'minimum_observations_per_beam': int(min_observations),
        'resolution_m_per_pixel': resolution,
        'map_width_cells': width,
        'map_height_cells': height,
        'map_origin_xy_m': [xmin, ymin],
        'limitations': (
            'Single stationary viewpoint; occluded areas remain unknown. '
            'No odometry or room-scale SLAM was available.'
        ),
    }
    points = np.column_stack((endpoint_x, endpoint_y, support.mean(axis=0)[stable_mask]))
    lines, pairs = fit_segments(points[:, :2], np.flatnonzero(stable_mask))
    stats.update(segments_xy_m=lines, parallel_gaps_m=pairs)
    buffer = io.BytesIO()
    Image.fromarray(np.flipud(pixels)).save(buffer, format='PNG')
    data = dict(stats, raster=base64.b64encode(buffer.getvalue()).decode(),
                points=points.round(5).tolist(),
                variable=[[float(medians[i]*np.cos(angles[i])), float(medians[i]*np.sin(angles[i]))]
                          for i in np.flatnonzero(candidate & ~stable_mask)])
    template = Path(__file__).with_name('static_map.html').read_text(encoding='utf-8')
    page = args.output / 'index.html'
    page.write_text(template.replace('__MAP__', json.dumps(data).replace('<', '\\u003c')), encoding='utf-8')
    if args.show:
        webbrowser.open(page.resolve().as_uri())
    stats_path.write_text(json.dumps(stats, indent=2), encoding='utf-8')
    print(json.dumps(stats, indent=2))
    print(f'Wrote {pgm_path}, {yaml_path}, and {png_path}')


if __name__ == '__main__':
    main()
