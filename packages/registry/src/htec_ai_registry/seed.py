"""Fill a local registry with synthetic packages: `make seed`. Safe to run again."""

import sys
from pathlib import Path

import semver
from sqlalchemy import select
from sqlalchemy.orm import Session

from htec_ai_registry.config import Settings
from htec_ai_registry.db import make_engine
from htec_ai_registry.models import Group, Membership, Package, User, Version
from htec_ai_registry.services.publishing import PublishError, add_version, build_archive
from htec_ai_registry.storage import LocalStorage, Storage

USERS = {"ana": "Ana", "marko": "Marko"}
TEAMS = {"embedded": ["ana", "marko"], "platform": ["marko"], "web": ["ana"]}

# Package folder and author. A package comes after the ones it depends on.
PACKAGES = [
    ("embedded/cpp-coding-guidelines", "ana"),
    ("embedded/cpp-code-review", "marko"),
    ("ana/git-helpers", "ana"),
    ("marko/git-helpers", "marko"),
    ("platform/security-reviewer", "marko"),
    ("web/accessibility-checker", "ana"),
    ("platform/release-checklist", "marko"),
    ("web/pr-description", "ana"),
    ("platform/postgres-tools", "marko"),
    ("ana/explain-code", "ana"),
]


class SeedError(Exception):
    """The registry already holds something else than the seed folder."""


def seed(session: Session, storage: Storage, folder: Path) -> list[str]:
    """Add the users, groups and package versions that aren't there yet.

    Returns the added versions.
    """
    users = {handle: _ensure_user(session, handle, name) for handle, name in USERS.items()}
    for handle, user in users.items():
        _ensure_group(session, handle, "personal", [user])
    for name, members in TEAMS.items():
        _ensure_group(session, name, "team", [users[handle] for handle in members])
    # Now, because add_version rolls back everything uncommitted if it fails.
    session.commit()

    added = []
    for package, author in PACKAGES:
        versions = sorted((folder / package).iterdir(), key=lambda p: semver.Version.parse(p.name))
        for version_folder in versions:
            if _add_if_missing(session, storage, version_folder, users[author]):
                added.append(f"@{package} {version_folder.name}")
    return added


def _ensure_user(session: Session, handle: str, display_name: str) -> User:
    user = session.scalar(select(User).where(User.handle == handle))
    if user is None:
        user = User(handle=handle, display_name=display_name, email=f"{handle}@example.com")
        session.add(user)
        session.flush()
    return user


def _ensure_group(session: Session, name: str, kind: str, members: list[User]) -> None:
    group = session.scalar(select(Group).where(Group.name == name))
    if group is None:
        group = Group(name=name, kind=kind)
        session.add(group)
        session.flush()
    for user in members:
        if session.get(Membership, (user.id, group.id)) is None:
            session.add(Membership(user_id=user.id, group_id=group.id))


def _add_if_missing(session: Session, storage: Storage, folder: Path, author: User) -> bool:
    manifest, archive = build_archive(folder)
    namespace, name = manifest.name.removeprefix("@").split("/")
    existing = session.scalar(
        select(Version)
        .join(Package, Version.package_id == Package.id)
        .join(Group)
        .where(Group.name == namespace, Package.name == name, Version.version == manifest.version)
    )
    if existing is None:
        add_version(session, storage, manifest=manifest, archive=archive, author=author)
        return True

    # Published versions never change, so a difference is reported and not repaired.
    if not storage.exists(existing.storage_key):
        raise SeedError(f"the archive of {manifest.name} {manifest.version} is missing")
    if storage.get(existing.storage_key) != archive:
        raise SeedError(f"the content of {manifest.name} {manifest.version} has changed")
    return False


def main() -> None:
    """Seed the registry in the settings from the folder given on the command line."""
    folder = Path(sys.argv[1])
    settings = Settings()
    engine = make_engine(str(settings.database_url))
    try:
        with Session(engine) as session:
            added = seed(session, LocalStorage(settings.storage_dir), folder)
    except (SeedError, PublishError) as error:
        sys.exit(
            f"error: {error}\n"
            "Published versions can't change. Add a new version folder instead, or reset the\n"
            f"local registry: run `docker compose down -v`, delete {settings.storage_dir}, then\n"
            "run `make db migrate seed`. This deletes all local registry data."
        )
    print("\n".join(f"added {version}" for version in added) or "nothing to add")


if __name__ == "__main__":
    main()
