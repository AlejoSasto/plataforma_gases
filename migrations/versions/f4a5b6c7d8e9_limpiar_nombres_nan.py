"""Limpiar nombres nan en sites y display_name en instruments.

Revision ID: f4a5b6c7d8e9
Revises: e3f4a5b6c7d8
Create Date: 2026-12-09 16:20:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "f4a5b6c7d8e9"
down_revision: Union[str, None] = "e3f4a5b6c7d8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    rows = conn.execute(
        sa.text(
            "SELECT id FROM sites WHERE lower(coalesce(name, '')) IN ('nan','none','null','') "
            "ORDER BY id"
        )
    ).fetchall()
    for i, (site_id,) in enumerate(rows):
        name = "Zona principal" if i == 0 else f"Zona {i + 1}"
        # Evitar choque con nombre ya existente
        exists = conn.execute(
            sa.text("SELECT 1 FROM sites WHERE name = :n LIMIT 1"), {"n": name}
        ).fetchone()
        if exists:
            name = f"Zona {site_id}"
        conn.execute(
            sa.text("UPDATE sites SET name = :n WHERE id = :id"),
            {"n": name, "id": site_id},
        )

    insp = sa.inspect(conn)
    cols = {c["name"] for c in insp.get_columns("instruments")}
    if "display_name" not in cols:
        op.add_column(
            "instruments",
            sa.Column("display_name", sa.String(length=255), nullable=True),
        )


def downgrade() -> None:
    # No revertimos renombres de zonas (datos corregidos).
    insp = sa.inspect(op.get_bind())
    cols = {c["name"] for c in insp.get_columns("instruments")}
    if "display_name" in cols:
        op.drop_column("instruments", "display_name")
