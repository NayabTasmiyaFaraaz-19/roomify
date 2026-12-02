"""SQLite repository for explicitly saved designs."""

from datetime import datetime, timezone
import json
from pathlib import Path
import uuid

from sqlalchemy import DateTime, ForeignKey, Integer, LargeBinary, String, Text, create_engine, select
from sqlalchemy.engine import URL
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from roomify_ai.config import settings
from roomify_ai.models import SavedDesign, SavedDesignImage


class HistoryRepositoryError(RuntimeError):
    """A safe message for a local history database failure."""


class _Base(DeclarativeBase):
    pass


class _DesignRecord(_Base):
    __tablename__ = "saved_designs"

    design_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    theme: Mapped[str] = mapped_column(String(80), nullable=False)
    budget: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(String(8), nullable=False)
    photo_bytes: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    photo_mime_type: Mapped[str] = mapped_column(String(40), nullable=False)
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)


class _DesignImageRecord(_Base):
    __tablename__ = "saved_design_images"

    image_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    design_id: Mapped[str] = mapped_column(
        String(32), ForeignKey("saved_designs.design_id"), nullable=False, index=True
    )
    variation_number: Mapped[int] = mapped_column(Integer, nullable=False)
    image_bytes: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(40), nullable=False)
    model: Mapped[str] = mapped_column(String(120), nullable=False)


def _get_engine():
    database_path: Path = settings.history_database
    try:
        database_path.parent.mkdir(parents=True, exist_ok=True)
        engine = create_engine(
            URL.create("sqlite", database=str(database_path)),
            connect_args={"check_same_thread": False},
        )
        _Base.metadata.create_all(engine)
        return engine
    except (OSError, SQLAlchemyError) as exc:
        raise HistoryRepositoryError(
            "Local design history could not be opened. Check that the project data folder is writable."
        ) from exc


def save_design_record(
    *,
    title: str,
    theme: str,
    budget: int,
    currency: str,
    photo_bytes: bytes,
    photo_mime_type: str,
    payload: dict,
    generated_images: tuple[dict, ...] = (),
) -> str:
    """Insert one explicitly saved design and return its ID."""
    design_id = uuid.uuid4().hex
    record = _DesignRecord(
        design_id=design_id,
        created_at=datetime.now(timezone.utc),
        title=title[:240],
        theme=theme[:80],
        budget=budget,
        currency=currency[:8],
        photo_bytes=photo_bytes,
        photo_mime_type=photo_mime_type[:40],
        payload_json=json.dumps(payload, ensure_ascii=False),
    )
    engine = _get_engine()
    try:
        with Session(engine) as session:
            session.add(record)
            session.flush()
            for index, image in enumerate(generated_images, start=1):
                session.add(
                    _DesignImageRecord(
                        design_id=design_id,
                        variation_number=index,
                        image_bytes=image["image_bytes"],
                        mime_type=image["mime_type"],
                        model=image["model"],
                    )
                )
            session.commit()
        return design_id
    except (SQLAlchemyError, TypeError, ValueError) as exc:
        raise HistoryRepositoryError(
            "This design could not be saved to local history. Try again or check the project data folder."
        ) from exc
    finally:
        engine.dispose()


def list_design_records() -> list[SavedDesign]:
    """Return saved designs newest first."""
    engine = _get_engine()
    try:
        with Session(engine) as session:
            records = session.scalars(
                select(_DesignRecord).order_by(_DesignRecord.created_at.desc())
            ).all()
            image_records = session.scalars(
                select(_DesignImageRecord).order_by(
                    _DesignImageRecord.design_id,
                    _DesignImageRecord.variation_number,
                )
            ).all()
            images_by_design: dict[str, list[SavedDesignImage]] = {}
            for image in image_records:
                images_by_design.setdefault(image.design_id, []).append(
                    SavedDesignImage(
                        variation_number=image.variation_number,
                        image_bytes=image.image_bytes,
                        mime_type=image.mime_type,
                        model=image.model,
                    )
                )
            return [
                SavedDesign(
                    design_id=row.design_id,
                    created_at=row.created_at,
                    title=row.title,
                    theme=row.theme,
                    budget=row.budget,
                    currency=row.currency,
                    photo_bytes=row.photo_bytes,
                    photo_mime_type=row.photo_mime_type,
                    payload=json.loads(row.payload_json),
                    generated_images=tuple(images_by_design.get(row.design_id, ())),
                )
                for row in records
            ]
    except (SQLAlchemyError, ValueError, TypeError) as exc:
        raise HistoryRepositoryError(
            "Saved designs could not be loaded from local history. Check the project data folder."
        ) from exc
    finally:
        engine.dispose()


def delete_design_record(design_id: str) -> bool:
    """Delete one saved design by its generated ID."""
    if len(design_id) != 32 or any(char not in "0123456789abcdef" for char in design_id):
        return False
    engine = _get_engine()
    try:
        with Session(engine) as session:
            record = session.get(_DesignRecord, design_id)
            if record is None:
                return False
            session.query(_DesignImageRecord).filter_by(design_id=design_id).delete()
            session.delete(record)
            session.commit()
            return True
    except SQLAlchemyError as exc:
        raise HistoryRepositoryError(
            "This saved design could not be deleted from local history. Try again."
        ) from exc
    finally:
        engine.dispose()
