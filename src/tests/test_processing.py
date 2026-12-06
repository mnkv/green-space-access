import geopandas as gpd
import networkx as nx
import pytest
import pandas as pd
from types import SimpleNamespace

from green_space_access.processing import (
    _build_access_batch,
    _get_centroid_access_distances,
    _get_distances,
    _get_population_density_dict,
    _iter_population_centroid_batches,
    _write_access_batch,
)


@pytest.fixture
def graph():
    """Create a small directed walking network for processing tests."""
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
    """Create green-space access points for the test walking network."""
    return gpd.GeoDataFrame(
        geometry=gpd.points_from_xy(
            [530_000, 530_100],
            [180_000, 180_000],
        ),
        crs="EPSG:27700",
    )


@pytest.mark.parametrize(
    ("cutoff", "expected"),
    [
        (800, {101: 0, 202: 0, 1: 300, 2: 800}),
        (801, {101: 0, 202: 0, 1: 300, 2: 800, 3: 801}),
    ],
)
def test_get_distances_respects_cutoff(graph, access_points, cutoff, expected):
    """Include routes at the cutoff and exclude routes beyond it."""
    assert _get_distances(graph, access_points, cutoff) == expected


def test_get_centroid_access_distances_maps_missing_nodes_to_none():
    """Verify centroid nodes outside the distance result map to None."""
    distances = {101: 0, 202: 800}
    centroid_nodes = {
        "area-1": 101,
        "area-2": 202,
        "area-3": 303,
    }

    assert _get_centroid_access_distances(distances, centroid_nodes) == {
        "area-1": 0,
        "area-2": 800,
        "area-3": None,
    }


def test_build_access_batch_combines_distances_and_densities():
    """Verify batch rows include distance, density, and the access status."""
    batch = _build_access_batch(
        {"area-1": 300, "area-2": None, "area-3": 800},
        {"area-1": 12.5, "area-2": 20.0},
    )

    records = batch.to_dict("records")
    assert records[0] == {
        "centroid_id": "area-1",
        "walking_distance_m": 300,
        "population_density": 12.5,
        "access_status": "Accessible",
    }
    assert pd.isna(records[1]["walking_distance_m"])
    assert records[1]["centroid_id"] == "area-2"
    assert records[1]["population_density"] == 20.0
    assert records[1]["access_status"] == "NotAccessible"
    assert records[2]["centroid_id"] == "area-3"
    assert records[2]["walking_distance_m"] == 800
    assert pd.isna(records[2]["population_density"])
    assert records[2]["access_status"] == "Accessible"


def test_get_population_density_dict_reads_in_batches(tmp_path):
    """Verify density records are loaded in batches and indexed by centroid ID."""
    density_path = tmp_path / "density.gpkg"
    densities = gpd.GeoDataFrame(
        {
            "area_id": ["area-1", "area-2"],
            "population_density": [12.5, 20.0],
        },
        geometry=gpd.points_from_xy([530_000, 530_100], [180_000, 180_000]),
        crs="EPSG:27700",
    )
    densities.to_file(density_path, driver="GPKG")
    source = SimpleNamespace(
        path=density_path,
        id_column="area_id",
        value="population_density",
    )

    assert _get_population_density_dict(source, batch_size=1) == {
        "area-1": 12.5,
        "area-2": 20.0,
    }


def test_write_access_batch_partitions_output(tmp_path):
    """Verify batches are written to separate access-status Parquet directories."""
    batch = pd.DataFrame(
        {
            "centroid_id": ["area-1", "area-2"],
            "walking_distance_m": [300, None],
            "population_density": [12.5, 20.0],
            "access_status": ["Accessible", "NotAccessible"],
        }
    )

    _write_access_batch(tmp_path, batch, 0)

    accessible = pd.read_parquet(
        tmp_path / "access_status=Accessible" / "part-00000.parquet"
    )
    not_accessible = pd.read_parquet(
        tmp_path / "access_status=NotAccessible" / "part-00000.parquet"
    )
    assert accessible["centroid_id"].tolist() == ["area-1"]
    assert not_accessible["centroid_id"].tolist() == ["area-2"]


def test_iter_population_centroid_batches_reads_batches_and_snaps_them(
    graph, tmp_path
):
    """Verify centroid files are read and snapped one batch at a time."""
    centroids_path = tmp_path / "centroids.gpkg"
    centroids = gpd.GeoDataFrame(
        {"area_id": ["area-1", "area-2", "area-3"]},
        geometry=gpd.points_from_xy(
            [530_011, 530_099, 530_021],
            [180_000, 180_000, 180_000],
        ),
        crs="EPSG:27700",
    )
    centroids.to_file(centroids_path, driver="GPKG")
    config = SimpleNamespace(
        population_centroids=SimpleNamespace(
            path=centroids_path,
            id_column="area_id",
        )
    )

    batches = list(_iter_population_centroid_batches(graph, config, batch_size=1))

    assert batches == [
        {"area-1": 1},
        {"area-2": 202},
        {"area-3": 2},
    ]


def test_iter_population_centroid_batches_rejects_nonpositive_batch_size(
    graph, tmp_path
):
    """Verify an invalid batch size raises an explanatory error."""
    config = SimpleNamespace(
        population_centroids=SimpleNamespace(path=tmp_path / "unused.gpkg")
    )

    with pytest.raises(ValueError, match="batch_size must be greater than zero"):
        list(_iter_population_centroid_batches(graph, config, batch_size=0))
