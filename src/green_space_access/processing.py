""" Geospatial processing of data."""

import pandas as pd
import geopandas as gpd
import osmnx as ox
import networkx as nx 
import numpy as np
import pyogrio

def process_data(config, output_dir, region, batch_size=10):
    graph_walk = ox.project_graph(ox.graph_from_place(region, network_type="walk"), to_crs="EPSG:27700")
    green_access_points_gdf = gpd.read_file(config.green_space_access.path, columns=[config.green_space_access.id_column, "geometry"]).to_crs(graph_walk.graph["crs"])
    distances = _get_distances(graph_walk, green_access_points_gdf)

    centroid_nodes = _get_population_centroids_shortest_path(graph_walk, config, batch_size)

    centroid_nodes_with_access = {
        centroid_id: distances.get(node_id)
        for centroid_id, node_id in centroid_nodes.items()
    }
    

    # Load the walking network and greenspace access points, then snap the access
    # points to nearby walkable network nodes.
    # Run one multi-source shortest-path search from the access-point nodes,
    # capped at 800 m (0.8 km); reverse a directed graph so distances represent
    # travel from LSOAs toward access points.
    # Then load population-weighted centroids and LSOA identifiers in batches.
    # Snap each batch of centroids to nearby network nodes and look up their
    # nearest-access distances. Multiple LSOAs may share a snapped node and distance.
    # >> Include point-to-node connector distances when checking the 800 m threshold.
    # Use a CRS with metres as its units and include enough network coverage for
    # routes to cross the region boundary; the 800 m threshold approximates a
    # 10-minute walk at an assumed 4.8 km/h, not a 10 km buffer.
    # Mark an LSOA accessible only when its estimated walking distance is <= 800 m;
    # distances above 800 m (or nodes not reached within the search cutoff) are
    # not accessible within 10 minutes.
    # Save each processed batch under output_dir, then release it before continuing.
    pass

def _get_distances(graph, points):
    node_ids = set(ox.distance.nearest_nodes(
        graph,
        X=points.geometry.x,
        Y=points.geometry.y,
        ))

    distances = nx.multi_source_dijkstra_path_length(
        graph.reverse(copy=False), 
        sources=node_ids,
        cutoff=800,
        weight="length",
    )

    return distances

def _get_population_centroids_shortest_path(graph, config, batch_size):
    if batch_size <= 0:
        raise ValueError("batch_size must be greater than zero")

    source = config.population_centroids
    feature_count = pyogrio.read_info(source.path)["features"]
    centroid_nodes = {}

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

        centroid_nodes.update(zip(population_centroids[source.id_column], node_ids))

    return centroid_nodes