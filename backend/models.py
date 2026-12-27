from database import Base
from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    DateTime,
    Boolean,
    ForeignKey,
    Index,
)
from sqlalchemy.sql import func


class Equipment(Base):
    __tablename__ = "equipment"

    equipment_id = Column(Integer, primary_key=True, index=True)
    equipment_name = Column(String, nullable=False, index=True)
    equipment_type = Column(String, nullable=False)
    manufacturer = Column(String, nullable=True)
    installation_date = Column(DateTime, nullable=True)
    operating_status = Column(String, nullable=False, default="unknown")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class DatasetImport(Base):
    __tablename__ = "dataset_import"

    id = Column(Integer, primary_key=True, index=True)
    original_filename = Column(String, nullable=False)
    checksum = Column(String(64), nullable=False)  # sha256 hex
    source = Column(String, nullable=False)  # "url" or "upload"
    uploaded_at = Column(DateTime, server_default=func.now())
    records_count = Column(Integer, nullable=False)
    columns = Column(String, nullable=True)  # JSON string of column names


class SensorReading(Base):
    __tablename__ = "sensor_reading"

    reading_id = Column(Integer, primary_key=True, index=True)
    equipment_id = Column(Integer, ForeignKey("equipment.equipment_id"), nullable=False, index=True)
    air_temperature = Column(Float, nullable=False)
    process_temperature = Column(Float, nullable=False)
    rotational_speed = Column(Float, nullable=False)
    torque = Column(Float, nullable=False)
    tool_wear = Column(Float, nullable=False)
    recorded_at = Column(DateTime, server_default=func.now())
    data_source = Column(String, nullable=True)


class PredictionHistory(Base):
    __tablename__ = "prediction_history"

    prediction_id = Column(Integer, primary_key=True, index=True)
    equipment_id = Column(Integer, ForeignKey("equipment.equipment_id"), nullable=False, index=True)
    failure_probability = Column(Float, nullable=False)
    predicted_status = Column(String, nullable=False)
    predicted_failure_mode = Column(String, nullable=True)
    model_version = Column(String, nullable=False)
    created_at = Column(DateTime, server_default=func.now())


class AnomalyEvent(Base):
    __tablename__ = "anomaly_event"

    anomaly_id = Column(Integer, primary_key=True, index=True)
    equipment_id = Column(Integer, ForeignKey("equipment.equipment_id"), nullable=False, index=True)
    anomaly_score = Column(Float, nullable=False)
    anomaly_status = Column(String, nullable=False, default="undetected")
    affected_parameters = Column(String, nullable=True)
    detected_at = Column(DateTime, server_default=func.now())
    acknowledgement_status = Column(Boolean, nullable=False, default=False)


class MaintenanceRecommendation(Base):
    __tablename__ = "maintenance_recommendation"

    recommendation_id = Column(Integer, primary_key=True, index=True)
    equipment_id = Column(Integer, ForeignKey("equipment.equipment_id"), nullable=False, index=True)
    predicted_issue = Column(String, nullable=False)
    risk_category = Column(String, nullable=False)
    recommended_action = Column(String, nullable=False)
    recommendation_status = Column(String, nullable=False, default="pending")
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        Index("ix_maintenance_recommendation_status", "recommendation_status"),
    )