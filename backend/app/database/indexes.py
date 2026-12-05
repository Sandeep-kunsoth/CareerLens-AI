"""MongoDB index declarations for persistent CareerLens collections."""

from pymongo.database import Database

from app.database.collections import Collection


def ensure_database_indexes(database: Database) -> None:
    roadmaps = database[Collection.ROADMAPS.value]
    roadmaps.create_index("roadmap_id", unique=True, name="roadmap_id_unique")
    roadmaps.create_index("target_job_id", name="target_job_id")

    progress = database[Collection.PROGRESS.value]
    progress.create_index("roadmap_id", unique=True, name="roadmap_id_unique")
    progress.create_index("skills.skill_name", name="progress_skill_name")
    progress.create_index(
        [("owner_user_id", 1), ("roadmap_id", 1)],
        name="progress_owner_roadmap",
    )

    roadmaps.create_index(
        [("owner_user_id", 1), ("roadmap_id", 1)],
        name="roadmap_owner_roadmap",
    )
    roadmaps.create_index(
        [("owner_user_id", 1), ("created_at", -1), ("roadmap_id", -1)],
        name="roadmap_owner_latest",
    )
    database[Collection.RESUMES.value].create_index(
        [("owner_user_id", 1), ("created_at", -1), ("id", -1)],
        name="resume_owner_latest",
    )
    matches = database[Collection.MATCHES.value]
    matches.create_index(
        [("owner_user_id", 1), ("resume_id", 1), ("created_at", -1), ("id", -1)],
        name="match_owner_resume_latest",
    )
    for collection in (Collection.RESUMES, Collection.MATCHES):
        database[collection.value].create_index(
            [("owner_user_id", 1), ("id", 1)], name="owner_record_id",
        )

    users = database[Collection.USERS.value]
    users.create_index("email", unique=True, name="user_email_unique")
