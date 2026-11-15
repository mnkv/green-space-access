""" Geospatial processing of data."""

import pandas as pd
import geopandas as gpd
import osmnx as ox
import networkx as nx 

def process_data(config, output_dir, region):
    graph_walk = ox.project_graph(ox.graph_from_place(region, network_type="walk"), to_crs="EPSG:27700")
    green_access_points_gdf = gpd.read_file(config.green_space_access.path, columns=[config.green_space_access.id, "geometry"]).to_crs(graph_walk.graph["crs"])
    distances = _get_distances(graph_walk, green_access_points_gdf)


    
    # Load the walking network and greenspace access points, then snap the access
    # points to nearby walkable network nodes.
    # Run one multi-source shortest-path search from the access-point nodes,
    # capped at 800 m (0.8 km); reverse a directed graph so distances represent
    # travel from LSOAs toward access points.
    # Then load population-weighted centroids and LSOA identifiers in batches.
    # Snap each batch of centroids to nearby network nodes and look up their
    # nearest-access distances. Multiple LSOAs may share a snapped node and distance.
    # Include point-to-node connector distances when checking the 800 m threshold.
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