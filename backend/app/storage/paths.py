"""Every stored file lives under its organization's prefix."""

import uuid


def resume_path(org_id: uuid.UUID, candidate_id: uuid.UUID, document_id: uuid.UUID) -> str:
    return f"org/{org_id}/candidates/{candidate_id}/{document_id}.pdf"
