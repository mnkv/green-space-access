import geopandas as gpd
import networkx as nx
import pytest

from green_space_access.processing import _get_distances


@pytest.fixture
def graph():
    graph = nx.MultiDiGraph(crs="EPSG:27700")
    graph.add_node(101, x=530_000, y=180_000)
    graph.add_node(202, x=530_100, y=180_000)
    graph.add_node(1, x=530_010, y=180_000)
    graph.add_node(2, x=530_020, y=180_000)
    graph.add_node(3, x=530_030, y=180_000)
    graph.add_node(4, x=530_040, y=180_000)
    graph.add_edge(1, 101, length=450)
    graph.add_edge(1, 202, length=300)
    graph.add_edge(2, 101, length=800)
    graph.add_edge(3, 202, length=801)
    return graph


@pytest.fixture
def access_points():
    return gpd.GeoDataFrame(
        geometry=gpd.points_from_xy(
            [530_000, 530_100],
            [180_000, 180_000],
        ),
        crs="EPSG:27700",
    )


def test_get_distances_returns_nearest_access_distance_with_800m_cutoff(
    graph, access_points
):
    distances = _get_distances(graph, access_points)

    assert distances == {
        101: 0,
        202: 0,
        1: 300,
        2: 800,
    }
