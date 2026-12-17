"""SQLAlchemy models."""

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utc_now() -> datetime:
    """Return current UTC time."""
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    """Base class for all models."""

    pass


class User(Base):
    """User model - simple user identification."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    password: Mapped[str | None] = mapped_column(String(255), nullable=True)  # For future auth
    active_project_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("projects.id", use_alter=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)

    # Relationships
    folder_settings: Mapped[list["UserFolderSetting"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    projects: Mapped[list["Project"]] = relationship(
        back_populates="user", foreign_keys="Project.user_id"
    )
    active_project: Mapped["Project | None"] = relationship(
        foreign_keys=[active_project_id], post_update=True
    )
    metadata_updates: Mapped[list["FileMetadata"]] = relationship(back_populates="updated_by_user")


class FileMetadata(Base):
    """Global metadata for files and folders."""

    __tablename__ = "file_metadata"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    path: Mapped[str] = mapped_column(String(1000), unique=True, nullable=False, index=True)
    metadata_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=utc_now, onupdate=utc_now
    )
    updated_by: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)

    # Relationships
    updated_by_user: Mapped[User | None] = relationship(back_populates="metadata_updates")


class UserFolderSetting(Base):
    """Per-user folder enable/disable settings for downstream applications."""

    __tablename__ = "user_folder_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    folder_path: Mapped[str] = mapped_column(String(1000), nullable=False, index=True)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False)  # For indexing
    search_active: Mapped[bool] = mapped_column(Boolean, default=False)  # For MCP search
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)

    # Unique constraint
    __table_args__ = (UniqueConstraint("user_id", "folder_path", name="uq_user_folder"),)

    # Relationships
    user: Mapped[User] = relationship(back_populates="folder_settings")


class Project(Base):
    """Named project containing a set of search-active folders."""

    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)

    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_user_project_name"),)

    user: Mapped["User"] = relationship(back_populates="projects", foreign_keys=[user_id])
    folder_settings: Mapped[list["ProjectFolderSetting"]] = relationship(
        back_populates="project", cascade="all, delete-orphan"
    )


class ProjectFolderSetting(Base):
    """Per-project folder search-active settings."""

    __tablename__ = "project_folder_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    project_id: Mapped[int] = mapped_column(Integer, ForeignKey("projects.id"), nullable=False)
    folder_path: Mapped[str] = mapped_column(String(1000), nullable=False, index=True)
    search_active: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)

    __table_args__ = (UniqueConstraint("project_id", "folder_path", name="uq_project_folder"),)

    project: Mapped["Project"] = relationship(back_populates="folder_settings")


class FolderIndexStatus(Base):
    """Global index status for folders."""

    __tablename__ = "folder_index_status"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    folder_path: Mapped[str] = mapped_column(String(1000), unique=True, nullable=False, index=True)
    # Status: none, pending, indexing, indexed, disabled, error
    # - disabled: chunks are preserved but excluded from MCP searches
    status: Mapped[str] = mapped_column(String(20), default="none")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    indexed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )


class FolderSyncSource(Base):
    """Remote sync source configuration for a folder."""

    __tablename__ = "folder_sync_sources"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    folder_path: Mapped[str] = mapped_column(String(1000), unique=True, nullable=False, index=True)
    # source_type: "filesystem", "sharepoint", "google_drive", "github", "azure_devops", etc.
    source_type: Mapped[str] = mapped_column(String(20), nullable=False)

    # SharePoint credentials
    sp_tenant_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    sp_client_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    sp_client_secret: Mapped[str | None] = mapped_column(String(500), nullable=True)
    sp_site_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    sp_drive_id: Mapped[str | None] = mapped_column(String(500), nullable=True)
    sp_refresh_token: Mapped[str | None] = mapped_column(Text, nullable=True)
    sp_all_sites: Mapped[bool | None] = mapped_column(Boolean, nullable=True, default=False)
    sp_selected_sites: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON array of {id, displayName, webUrl}

    # Google Drive credentials
    gd_service_account_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    gd_folder_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    gd_client_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    gd_client_secret: Mapped[str | None] = mapped_column(String(500), nullable=True)
    gd_refresh_token: Mapped[str | None] = mapped_column(Text, nullable=True)

    # GitHub credentials
    gh_token: Mapped[str | None] = mapped_column(String(500), nullable=True)  # SSH private key
    gh_repo: Mapped[str | None] = mapped_column(String(255), nullable=True)
    gh_branch: Mapped[str | None] = mapped_column(String(255), nullable=True)
    gh_path: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    gh_auth_method: Mapped[str | None] = mapped_column(String(20), nullable=True)  # "ssh" or "token"
    gh_username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    gh_pat: Mapped[str | None] = mapped_column(String(500), nullable=True)
    gh_all_branches: Mapped[bool | None] = mapped_column(Boolean, nullable=True, default=False)
    gh_llm_tldr: Mapped[bool | None] = mapped_column(Boolean, nullable=True, default=False)

    # Azure DevOps credentials
    ado_tenant_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    ado_client_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    ado_client_secret: Mapped[str | None] = mapped_column(String(500), nullable=True)
    ado_refresh_token: Mapped[str | None] = mapped_column(Text, nullable=True)
    ado_organization: Mapped[str | None] = mapped_column(String(255), nullable=True)
    ado_project: Mapped[str | None] = mapped_column(String(255), nullable=True)
    ado_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    # Jira credentials
    jira_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    jira_project: Mapped[str | None] = mapped_column(String(255), nullable=True)
    jira_token: Mapped[str | None] = mapped_column(String(500), nullable=True)
    jira_auth_method: Mapped[str | None] = mapped_column(String(20), nullable=True)  # "cloud" or "server"
    jira_email: Mapped[str | None] = mapped_column(String(255), nullable=True)  # For Cloud basic auth

    # Confluence credentials
    confluence_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    confluence_space: Mapped[str | None] = mapped_column(String(255), nullable=True)
    confluence_token: Mapped[str | None] = mapped_column(String(500), nullable=True)
    confluence_auth_method: Mapped[str | None] = mapped_column(String(20), nullable=True)  # "cloud" or "server"
    confluence_email: Mapped[str | None] = mapped_column(String(255), nullable=True)  # For Cloud basic auth

    # Box credentials (OAuth 2.0)
    box_client_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    box_client_secret: Mapped[str | None] = mapped_column(String(500), nullable=True)
    box_folder_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    box_refresh_token: Mapped[str | None] = mapped_column(Text, nullable=True)

    # AWS Glue Catalog
    glue_region: Mapped[str | None] = mapped_column(String(50), nullable=True)
    glue_profile: Mapped[str | None] = mapped_column(String(255), nullable=True)
    glue_access_key_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    glue_secret_access_key: Mapped[str | None] = mapped_column(String(500), nullable=True)
    glue_catalog_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    glue_databases: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    # Filesystem connector (local path mapping)
    fs_path: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    is_docker_managed: Mapped[bool | None] = mapped_column(Boolean, nullable=True, default=False)

    # Sync status tracking
    sync_status: Mapped[str] = mapped_column(String(20), default="idle")
    sync_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_synced_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )


class IndexedFile(Base):
    """Track indexed files with their content hash for change detection."""

    __tablename__ = "indexed_files"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    file_path: Mapped[str] = mapped_column(String(1000), unique=True, nullable=False, index=True)
    folder_path: Mapped[str] = mapped_column(String(1000), nullable=False, index=True)
    index_folder: Mapped[str] = mapped_column(
        String(1000), nullable=False, index=True
    )  # The folder at which indexing was triggered
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)  # SHA-256
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    # chunk_count: negative = in progress, positive = complete,
    # 0 with parse_error set = failed (no chunks stored).
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)
    # Why the last indexing attempt failed. Also set alongside a positive
    # chunk_count when only some PDF buckets failed. NULL after a clean index.
    parse_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_created_at: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_modified_at: Mapped[int | None] = mapped_column(Integer, nullable=True)
    indexed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )


class LlmTldrIndexedFile(Base):
    """Track llm-tldr companion analysis chunks per source file."""

    __tablename__ = "llm_tldr_indexed_files"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    folder_path: Mapped[str] = mapped_column(String(1000), nullable=False, index=True)
    related_file: Mapped[str] = mapped_column(String(1000), nullable=False, index=True)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    chunk_count: Mapped[int] = mapped_column(Integer, default=0)
    indexed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now
    )
