from __future__ import annotations

import logging
import os
import zipfile
from typing import Dict

import geopandas as gpd
import pandas as pd
import psycopg2

logger = logging.getLogger("zone_loader")


def _connect(db_config: Dict[str, str]):
    conn = psycopg2.connect(
        host=db_config.get("host"),
        port=db_config.get("port"),
        user=db_config.get("user"),
        password=db_config.get("password"),
        dbname=db_config.get("db"),
    )
    conn.autocommit = True
    return conn


def load_zones(raw_dir: str, db_config: Dict[str, str], skip_existing: bool = False) -> None:
    csv_path = os.path.join(raw_dir, "taxi_zone_lookup.csv")
    shapefile_zip = os.path.join(raw_dir, "taxi_zones.zip")

    if not os.path.exists(csv_path):
        logger.warning("taxi_zone_lookup.csv not found in %s", raw_dir)
        return

    df = pd.read_csv(csv_path)
    logger.info("Loaded taxi zone lookup with %d rows", len(df))

    # If shapefile zip exists, extract and read shapefile
    gdf = None
    if os.path.exists(shapefile_zip):
        with zipfile.ZipFile(shapefile_zip, 'r') as z:
            z.extractall(raw_dir)
        # find .shp in extracted files
        shp = None
        for f in os.listdir(raw_dir):
            if f.lower().endswith('.shp') and 'taxi' in f.lower():
                shp = os.path.join(raw_dir, f)
                break
        if shp:
            gdf = gpd.read_file(shp)
            gdf = gdf.to_crs(epsg=4326)
            logger.info("Loaded shapefile with %d geometries", len(gdf))

    # Upsert into PostGIS
    conn = _connect(db_config)
    try:
        with conn.cursor() as cur:
            for _, row in df.iterrows():
                zone_id = int(row['LocationID'])
                zone_name = row.get('Zone', '')
                borough = row.get('Borough', '')
                service = row.get('service_zone', '') if 'service_zone' in row else ''

                geom_wkb = None
                if gdf is not None:
                    match = gdf[gdf['LocationID'] == zone_id]
                    if not match.empty:
                        geom_wkb = match.iloc[0].geometry.wkb

                if skip_existing:
                    cur.execute("SELECT 1 FROM taxi_zones WHERE zone_id = %s", (zone_id,))
                    if cur.fetchone():
                        continue

                if geom_wkb:
                    cur.execute(
                        "INSERT INTO taxi_zones (zone_id, zone_name, borough, service_zone, geom) VALUES (%s,%s,%s,%s, ST_Multi(ST_GeomFromWKB(%s,4326))) "
                        "ON CONFLICT (zone_id) DO UPDATE SET zone_name = EXCLUDED.zone_name, borough = EXCLUDED.borough, service_zone = EXCLUDED.service_zone, geom = EXCLUDED.geom",
                        (zone_id, zone_name, borough, service, psycopg2.Binary(geom_wkb)),
                    )
                else:
                    cur.execute(
                        "INSERT INTO taxi_zones (zone_id, zone_name, borough, service_zone) VALUES (%s,%s,%s,%s) "
                        "ON CONFLICT (zone_id) DO UPDATE SET zone_name = EXCLUDED.zone_name, borough = EXCLUDED.borough, service_zone = EXCLUDED.service_zone",
                        (zone_id, zone_name, borough, service),
                    )
        logger.info("Upserted taxi zones into PostGIS")
    finally:
        conn.close()
