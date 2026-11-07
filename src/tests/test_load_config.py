import json
import pytest

from green_space_access.load_config import load_config


@pytest.fixture
def config_file(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(
        json.dumps(
            {
                "green_space_access_path": {
                    "path": "datasets/access_points.gpkg",
                    "id_column": "id",
                    "geometry_column": "geometry",
                },
                "population_centroids": {
                    "path": "datasets/population_centroids.shp",
                    "id_column": "id",
                    "geometry_column": "geometry",
                },
            }
        )
    )
    return path


def test_loads_dataset_path(config_file):
    config = load_config(config_file)

    assert config.green_space_access_path.path == "datasets/access_points.gpkg"
    assert config.green_space_access_path.id_column == "id"
    assert config.green_space_access_path.geometry_column == "geometry"
    assert config.population_centroids.path == "datasets/population_centroids.shp"
    assert config.population_centroids.id_column == "id"
    assert config.population_centroids.geometry_column == "geometry"
