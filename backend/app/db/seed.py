"""Seed a few HCPs and materials so the demo lines up with the instruction video."""
from app.db.models import HCP, Material
from app.db.session import SessionLocal, engine, Base


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(HCP).count() == 0:
            db.add_all([
                HCP(name="Dr. Smith", specialty="Oncology", institution="City Hospital",
                    email="smith@cityhospital.example"),
                HCP(name="Dr. John", specialty="Cardiology", institution="St. Mary's",
                    email="john@stmarys.example"),
                HCP(name="Dr. Sharma", specialty="Oncology", institution="Apollo",
                    email="sharma@apollo.example"),
                HCP(name="Dr. Patel", specialty="Endocrinology", institution="Fortis",
                    email="patel@fortis.example"),
            ])
        if db.query(Material).count() == 0:
            db.add_all([
                Material(name="OncoBoost Brochure", kind="brochure", product="OncoBoost"),
                Material(name="OncoBoost Phase III PDF", kind="pdf", product="OncoBoost"),
                Material(name="CardioMax Brochure", kind="brochure", product="CardioMax"),
                Material(name="Product X Sample Pack", kind="sample", product="Product X"),
            ])
        db.commit()
    finally:
        db.close()


if __name__ == "__main__":
    seed()
    print("Seeded HCPs and materials.")
