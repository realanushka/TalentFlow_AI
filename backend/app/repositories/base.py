"""Base class for repositories of organization-owned tables.

Every query is filtered by the caller's organization, and inserts always use
the caller's organization id. There is deliberately no unscoped method.
"""

import uuid
from typing import Any, ClassVar

from sqlalchemy import ColumnElement, Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.tenancy import TenantContext
from app.models.base import Base


class TenantScopedRepository[ModelT: Base]:
    model: ClassVar[type[Any]]

    def __init__(self, session: AsyncSession, ctx: TenantContext) -> None:
        self.session = session
        self.ctx = ctx

    def _org_filter(self) -> ColumnElement[bool]:
        condition: ColumnElement[bool] = self.model.organization_id == self.ctx.org_id
        return condition

    def scoped(self) -> Select[ModelT]:
        """SELECT ... WHERE organization_id = <caller's org>. Build every query from this."""
        stmt: Select[ModelT] = select(self.model).where(self._org_filter())
        return stmt

    async def get(self, obj_id: uuid.UUID) -> ModelT | None:
        stmt = self.scoped().where(self.model.id == obj_id)
        return (await self.session.execute(stmt)).scalar_one_or_none()

    async def list(self, *where: Any, order_by: Any = None) -> list[ModelT]:
        stmt = self.scoped().where(*where)
        if order_by is not None:
            stmt = stmt.order_by(order_by)
        return list((await self.session.execute(stmt)).scalars().all())

    async def count(self, *where: Any) -> int:
        stmt = select(func.count()).select_from(self.model).where(self._org_filter(), *where)
        return int((await self.session.execute(stmt)).scalar_one())

    async def add(self, **values: Any) -> ModelT:
        values.pop("organization_id", None)  # never trust a caller-supplied org id
        obj: ModelT = self.model(organization_id=self.ctx.org_id, **values)
        self.session.add(obj)
        await self.session.flush()
        return obj

    async def delete(self, obj: ModelT) -> None:
        if getattr(obj, "organization_id", None) != self.ctx.org_id:
            raise PermissionError("Refusing to delete a row from another organization")
        await self.session.delete(obj)
        await self.session.flush()
