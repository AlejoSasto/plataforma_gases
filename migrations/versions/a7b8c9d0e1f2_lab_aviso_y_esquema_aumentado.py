"""Laboratorio de aviso anticipado (real vs aumentado) y esquema `aumentado`.

- lab_model_runs / lab_predictions: corridas y puntuaciones por dataset_variant.
- Esquema `aumentado`: copia vacía de las tablas de datos para el modo de datos
  aumentados (ver app/core/data_variant.py). public.gas_readings no cambia y
  conserva ck_gas_readings_no_synthetic.

Revision ID: a7b8c9d0e1f2
Revises: f4a5b6c7d8e9
Create Date: 2026-12-13 18:30:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "a7b8c9d0e1f2"
down_revision: Union[str, None] = "f4a5b6c7d8e9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "lab_model_runs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("batch", sa.String(32), nullable=False),
        sa.Column("dataset_variant", sa.String(16), nullable=False),
        sa.Column("model", sa.String(64), nullable=False),
        sa.Column("status", sa.String(32), nullable=False, server_default="evaluado"),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("threshold", sa.Float(), nullable=True),
        sa.Column("metrics_val", postgresql.JSONB(), nullable=True),
        sa.Column("metrics_test", postgresql.JSONB(), nullable=True),
        sa.Column("metrics_test_by_gas", postgresql.JSONB(), nullable=True),
        sa.Column("params", postgresql.JSONB(), nullable=True),
        sa.Column("data_summary", postgresql.JSONB(), nullable=True),
        sa.Column("mlflow_run_id", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("dataset_variant IN ('real', 'aumentado')", name="ck_lab_runs_variant"),
    )
    op.create_index("ix_lab_model_runs_batch", "lab_model_runs", ["batch"])
    op.create_index("ix_lab_model_runs_dataset_variant", "lab_model_runs", ["dataset_variant"])
    op.create_table(
        "lab_predictions",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column(
            "run_id", sa.Integer(), sa.ForeignKey("lab_model_runs.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("split", sa.String(8), nullable=False),
        sa.Column("sensor_code", sa.String(64), nullable=False),
        sa.Column("gas", sa.String(16), nullable=False),
        sa.Column("ts", sa.DateTime(timezone=True), nullable=False),
        sa.Column("score", sa.Float(), nullable=True),
        sa.Column("alert", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("y_true", sa.Integer(), nullable=True),
        sa.Column("in_event", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_index("ix_lab_predictions_run_id", "lab_predictions", ["run_id"])

    from app.core.data_variant import build_aug_schema

    build_aug_schema(op.get_bind())


def downgrade() -> None:
    op.execute("DROP SCHEMA IF EXISTS aumentado CASCADE")
    op.drop_index("ix_lab_predictions_run_id", table_name="lab_predictions")
    op.drop_table("lab_predictions")
    op.drop_index("ix_lab_model_runs_dataset_variant", table_name="lab_model_runs")
    op.drop_index("ix_lab_model_runs_batch", table_name="lab_model_runs")
    op.drop_table("lab_model_runs")
