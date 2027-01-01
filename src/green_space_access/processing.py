""" Geospatial processing of data."""

import geopandas as gpd
import osmnx as ox
import networkx as nx
import pandas as pd
import pyogrio
import pyarrow.parquet as pq
from pathlib import Path
from tempfile import TemporaryDirectory

def process_data(config, output_dir, region=None, batch_size=10, *, overwrite=False):
    """Write centroid distances and densities as one Parquet file per batch."""
    if not region or not region.strip():
        raise ValueError("region must be provided")
    if batch_size <= 0:
        raise ValueError("batch_size must be greater than zero")

    output_root = Path(output_dir) / "centroid_access"
    if output_root.is_symlink() or (output_root.exists() and not output_root.is_dir()):
        raise ValueError(f"Expected a directory at {output_root}")
    if output_root.exists() and not overwrite:
        raise FileExistsError(f"{output_root} already exists. Use --overwrite to replace it.")
    for name in ("green_space_access", "population_centroids", "population_density"):
        path = Path(getattr(config, name).path)
        if not path.exists():
            raise FileNotFoundError(f"{name}.path: {path} does not exist")

    graph_walk = ox.project_graph(ox.graph_from_place(region, network_type="walk"), to_crs="EPSG:27700")
    green_access_points_gdf = gpd.read_file(config.green_space_access.path, columns=[config.green_space_access.id_column, "geometry"]).to_crs(graph_walk.graph["crs"])
    distances = _get_distances(
        graph_walk, green_access_points_gdf, config.analysis.max_walking_distance_m
    )
    densities = _get_population_density_dict(config.population_density, batch_size)

    output_root.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output_root.parent) as directory:
        staged = Path(directory) / "new"
        staged.mkdir()
        batches = _iter_population_centroid_batches(graph_walk, config, batch_size)
        for batch_number, centroid_nodes in enumerate(batches):
            centroid_distances = _get_centroid_access_distances(distances, centroid_nodes)
            batch = _build_access_batch(centroid_distances, densities)
            _write_access_batch(staged, batch, batch_number)

        lock = output_root.with_name(".centroid_access.lock")
        lock.mkdir()
        try:
            _publish_results(staged, output_root, overwrite)
        finally:
            lock.rmdir()
    return output_root


def _publish_results(staged, output_root, overwrite):
    if not output_root.exists():
        staged.rename(output_root)
        return
    if not overwrite:
        raise FileExistsError(f"{output_root} already exists. Use --overwrite to replace it.")
    if output_root.is_symlink() or not output_root.is_dir():
        raise ValueError(f"Expected a directory at {output_root}")
    backup = output_root.with_name(f".centroid_access-{staged.parent.name}")
    output_root.rename(backup)
    try:
        staged.rename(output_root)
    except OSError:
        backup.rename(output_root)
        raise
    backup.rename(staged.parent / "previous")

def _build_access_batch(centroid_distances, densities):
    """Build a result DataFrame for one batch of centroid distances and densities."""
    rows = [
        {
            "centroid_id": centroid_id,
            "walking_distance_m": distance,
            "population_density": densities.get(centroid_id),
            "access_status": "Accessible" if distance is not None else "NotAccessible",
        }
        for centroid_id, distance in centroid_distances.items()
    ]
    return pd.DataFrame(rows)

def _get_population_density_dict(source, batch_size):
    """Load population density values into a centroid ID lookup dictionary."""
    density_by_id = {}
    path = Path(source.path)

    if path.suffix.lower() == ".parquet":
        parquet_file = pq.ParquetFile(path)
        for batch in parquet_file.iter_batches(
            batch_size=batch_size,
            columns=[source.id_column, source.value],
        ):
            frame = batch.to_pandas()
            density_by_id.update(
                zip(frame[source.id_column], frame[source.value])
            )
        return density_by_id

    feature_count = pyogrio.read_info(path)["features"]
    for start in range(0, feature_count, batch_size):
        frame = gpd.read_file(
            path,
            rows=slice(start, start + batch_size),
            columns=[source.id_column, source.value],
        )
        density_by_id.update(
            zip(frame[source.id_column], frame[source.value])
        )
    return density_by_id

def _write_access_batch(output_root, batch, batch_number):
    """Keep access status in each file so the entire directory can be read together."""
    batch.to_parquet(output_root / f"part-{batch_number:05d}.parquet", index=False)

def _get_centroid_access_distances(distances, centroid_nodes):
    """Map centroid IDs to their shortest walking distance or None."""
    return {
        centroid_id: distances.get(node_id)
        for centroid_id, node_id in centroid_nodes.items()
    }

def _get_distances(graph, points, cutoff):
    """Find distances to the nearest entrance within the cutoff in metres."""
    node_ids = set(ox.distance.nearest_nodes(
        graph,
        X=points.geometry.x,
        Y=points.geometry.y,
        ))

    distances = nx.multi_source_dijkstra_path_length(
        graph.reverse(copy=False), 
        sources=node_ids,
        cutoff=cutoff,
        weight="length",
    )

    return distances

def _iter_population_centroid_batches(graph, config, batch_size):
    """Yield dictionaries that snap one batch of centroid IDs to network nodes."""
    if batch_size <= 0:
        raise ValueError("batch_size must be greater than zero")

    source = config.population_centroids
    feature_count = pyogrio.read_info(source.path)["features"]

    for start in range(0, feature_count, batch_size):
        population_centroids = gpd.read_file(
            source.path,
            rows=slice(start, start + batch_size),
            columns=[source.id_column, "geometry"],
        ).to_crs(graph.graph["crs"])

        node_ids = ox.distance.nearest_nodes(
            graph,
            X=population_centroids.geometry.x,
            Y=population_centroids.geometry.y,
        )

        yield dict(zip(population_centroids[source.id_column], node_ids))
