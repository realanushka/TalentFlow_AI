"""Interview kits and questions (tenant-scoped)."""

import uuid

from sqlalchemy import delete, func, select

from app.models.interview import InterviewKit, InterviewQuestion
from app.repositories.base import TenantScopedRepository


class InterviewKitRepository(TenantScopedRepository[InterviewKit]):
    model = InterviewKit

    async def for_application(self, application_id: uuid.UUID) -> InterviewKit | None:
        stmt = self.scoped().where(InterviewKit.application_id == application_id)
        return (await self.session.execute(stmt)).scalar_one_or_none()


class InterviewQuestionRepository(TenantScopedRepository[InterviewQuestion]):
    model = InterviewQuestion

    async def for_application(self, application_id: uuid.UUID) -> list[InterviewQuestion]:
        stmt = (
            self.scoped()
            .where(InterviewQuestion.application_id == application_id)
            .order_by(InterviewQuestion.position, InterviewQuestion.created_at)
        )
        return list((await self.session.execute(stmt)).scalars().all())

    async def delete_unapproved_ai(self, application_id: uuid.UUID) -> None:
        """Regenerating replaces untouched AI drafts; approved or edited ones are kept."""
        await self.session.execute(
            delete(InterviewQuestion).where(
                InterviewQuestion.organization_id == self.ctx.org_id,
                InterviewQuestion.application_id == application_id,
                InterviewQuestion.source == "ai",
                InterviewQuestion.approved.is_(False),
                InterviewQuestion.edited.is_(False),
            )
        )

    async def next_position(self, application_id: uuid.UUID) -> int:
        stmt = select(func.coalesce(func.max(InterviewQuestion.position), -1)).where(
            InterviewQuestion.organization_id == self.ctx.org_id,
            InterviewQuestion.application_id == application_id,
        )
        return int((await self.session.execute(stmt)).scalar_one()) + 1
