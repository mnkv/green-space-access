import json

import pytest

from green_space_access.load_config import load_config


@pytest.fixture
def config_file(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(
        json.dumps(
            {
                "green_space_access": {
                    "path": "datasets/access_points.gpkg",
                    "id_column": "id",
                    "geometry_column": "geometry",
                },
                "population_centroids": {
                    "path": "datasets/population_centroids.shp",
                    "id_column": "id",
                    "geometry_column": "geometry",
                },
                "population_density": {
                    "path": "datasets/population.parquet",
                    "id_column": "area_code",
                    "value": "density",
                    "units": "people per square kilometre",
                },
                "population_counts": {
                    "path": "datasets/population.parquet",
                    "id_column": "area_code",
                    "value": "residents",
                },
            }
        )
    )
    return path


def test_loads_dataset_path(config_file):
    config = load_config(config_file)

    assert config.green_space_access.path == "datasets/access_points.gpkg"
    assert config.green_space_access.id_column == "id"
    assert config.green_space_access.geometry_column == "geometry"
    assert config.population_centroids.path == "datasets/population_centroids.shp"
    assert config.population_centroids.id_column == "id"
    assert config.population_centroids.geometry_column == "geometry"


def test_defaults_to_800_metres(config_file):
    assert load_config(config_file).analysis.max_walking_distance_m == 800


def test_defaults_to_800_metres_with_empty_analysis(config_file):
    data = json.loads(config_file.read_text())
    data["analysis"] = {}
    config_file.write_text(json.dumps(data))

    assert load_config(config_file).analysis.max_walking_distance_m == 800


@pytest.mark.parametrize("distance", [1000, 625.5])
def test_accepts_custom_walking_distance(config_file, distance):
    data = json.loads(config_file.read_text())
    data["analysis"] = {"max_walking_distance_m": distance}
    config_file.write_text(json.dumps(data))

    assert load_config(config_file).analysis.max_walking_distance_m == distance


def test_rejects_missing_required_field(config_file):
    data = json.loads(config_file.read_text())
    del data["population_density"]["units"]
    config_file.write_text(json.dumps(data))

    with pytest.raises(ValueError, match=r"population_density.*units"):
        load_config(config_file)


@pytest.mark.parametrize("distance", [0, -1, "800"])
def test_rejects_invalid_walking_distance(config_file, distance):
    data = json.loads(config_file.read_text())
    data["analysis"] = {"max_walking_distance_m": distance}
    config_file.write_text(json.dumps(data))

    with pytest.raises(ValueError, match=r"analysis.max_walking_distance_m"):
        load_config(config_file)


@pytest.mark.parametrize(
    ("section", "unexpected_key"),
    [
        (None, "unexpected"),
        ("green_space_access", "unexpected"),
        ("population_centroids", "unexpected"),
        ("population_density", "unexpected"),
        ("population_counts", "unexpected"),
        ("analysis", "max_walking_distnace_m"),
    ],
)
def test_rejects_unknown_config_key(config_file, section, unexpected_key):
    data = json.loads(config_file.read_text())
    target = data if section is None else data.setdefault(section, {})
    target[unexpected_key] = 1000
    config_file.write_text(json.dumps(data))

    with pytest.raises(ValueError, match=unexpected_key):
        load_config(config_file)
