from sqlalchemy import text
from sqlalchemy.orm import Session


def update_postgis_geometry(db: Session, table_name: str, dataset_id: str) -> None:
    db.execute(
        text(
            f"""
            UPDATE {table_name}
            SET geom = ST_SetSRID(ST_MakePoint(longitude, latitude), 4326)
            WHERE dataset_id = :dataset_id
              AND latitude BETWEEN 8 AND 38
              AND longitude BETWEEN 68 AND 98
            """
        ),
        {"dataset_id": dataset_id},
    )
