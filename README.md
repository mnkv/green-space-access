# Green-space access

This CLI estimates walking access to green space for each neighbourhood. It uses OSMnx to retrieve an OpenStreetMap walking network, projects it to British National Grid (EPSG:27700), and snaps population-weighted centroids and entrances to their nearest network nodes. It finds the shortest walking route to an entrance within a configurable distance and joins population density by neighbourhood ID.

The result describes each centroid. The current version does not calculate the share of residents with access, compare access against density, or produce maps or charts.

## Set up and generate a template

Install [uv](https://docs.astral.sh/uv/) and use Python 3.14 or later. Run the commands from the repository root. The input datasets are local files excluded from Git. The network projection is designed for Great Britain.

```sh
uv sync --locked
uv run green-space-access --help
uv run green-space-access get-config-template > config.json
```

The second command replaces any existing `config.json`. Choose a different filename to keep an earlier configuration.

## Fill in the template

Replace every placeholder in angle brackets. Relative paths start from the directory where you run the CLI. Use the exact column names, including spaces and capitalisation.

| Section | What to supply |
| --- | --- |
| `green_space_access` | A point layer of eligible pedestrian entrances. Set `id_column` to the entrance identifier. |
| `population_centroids` | A point layer with one population-weighted centroid per neighbourhood. Set `id_column` to the neighbourhood identifier. |
| `population_density` | A Parquet table or readable vector layer. Set `id_column` to the matching neighbourhood key, `value` to the numeric density column and `units` to its units. |
| `population_counts` | Set `path`, `id_column` and `value` for resident counts. The schema requires this section, but processing currently ignores it. |
| `analysis` | Set `max_walking_distance_m` to a positive distance in metres. The default is 800. |

Both point layers need a defined coordinate reference system. Set `geometry_column` to `geometry` for both. Processing uses the active geometry read by GeoPandas. Keep the neighbourhood IDs unique and use the same type in both sources. Missing density matches produce nulls.

**Filter your inputs first.** The region selects the walking network. The CLI processes every centroid and entrance you supply, including points outside the region.

## Example configuration

This example uses two GeoPackages and one Parquet table. Replace the example paths and column names with yours. The centroid layer and population table use different column names for the same neighbourhood IDs.

```json
{
  "green_space_access": {
    "path": "datasets/entrances.gpkg",
    "id_column": "entrance_id",
    "geometry_column": "geometry"
  },
  "population_centroids": {
    "path": "datasets/centroids.gpkg",
    "id_column": "area_id",
    "geometry_column": "geometry"
  },
  "population_density": {
    "path": "datasets/population.parquet",
    "id_column": "neighbourhood_id",
    "value": "density",
    "units": "people per square kilometre"
  },
  "population_counts": {
    "path": "datasets/population.parquet",
    "id_column": "neighbourhood_id",
    "value": "residents"
  },
  "analysis": {
    "max_walking_distance_m": 800
  }
}
```

## Run processing

Allow network access for the place lookup and street data. Replace the example region with a place name that resolves to a polygon covering your study area. The first two arguments are the config file and the output directory.

```sh
uv run green-space-access run-processing config.json output \
  --region "City, Region, Country"
```

The CLI writes one Parquet file per batch under `output/centroid_access/`. It refuses to replace an existing results directory unless you append `--overwrite`. New batches are staged before replacement, so a failed batch leaves earlier results intact.

The `run` command takes the same arguments and reports that analysis is unavailable. The standalone `run-analyse-data` command currently exits with status 1.

## Check the results

Read the directory as one table. Each file contains all four columns.

```sh
uv run python - <<'PY'
import pandas as pd

results = pd.read_parquet("output/centroid_access")
print(results.head())
print("Rows:", len(results))
print(results["access_status"].value_counts())
print("Unique centroids:", results["centroid_id"].nunique())
print("Missing densities:", results["population_density"].isna().sum())
PY
```

Check that the row count and unique `centroid_id` count match the input centroid count. For `Accessible` rows, `walking_distance_m` is the shortest network distance within the cutoff. For `NotAccessible` rows, the distance is null because no route was found within the cutoff. `population_density` uses the configured units.
