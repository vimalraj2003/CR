"""Seed script: creates default roles, admin user and a sample approval template."""

import asyncio
import sys
sys.path.insert(0, ".")

from app.core.database import AsyncSessionLocal, engine, Base
from app.core.security import hash_password
from app.models.user import Role, Department, User
from app.models.approval import ApprovalTemplate, ApprovalTemplateStage, ApproverType
# Import every model module so create_all can resolve all foreign keys.
from app.models import application, audit, change_request  # noqa: F401


async def seed():
    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        # Roles
        admin_role = Role(
            name="admin",
            permissions=["admin:all"],
            is_system=True,
        )
        manager_role = Role(
            name="manager",
            permissions=["cr:create", "cr:view", "cr:approve", "reports:view"],
            is_system=True,
        )
        user_role = Role(
            name="user",
            permissions=["cr:create", "cr:view"],
            is_system=True,
        )
        db.add_all([admin_role, manager_role, user_role])
        await db.flush()

        # Department
        engineering = Department(name="Engineering", code="ENG")
        db.add(engineering)
        await db.flush()

        # Admin user
        admin = User(
            email="admin@shrus.in",
            display_name="System Admin",
            hashed_password=hash_password("admin123"),
            role_id=admin_role.id,
            department_id=engineering.id,
            is_active=True,
        )
        db.add(admin)
        await db.flush()

        # Demo manager so the default template's first stage has an approver
        db.add(User(
            email="manager@shrus.in",
            display_name="Demo Manager",
            hashed_password=hash_password("manager123"),
            role_id=manager_role.id,
            department_id=engineering.id,
            is_active=True,
        ))

        # Sample application so CRs can be raised right away
        db.add(application.Application(name="Core Platform", code="CORE", owner_id=admin.id))

        # Default approval template (2-stage: manager then admin)
        template = ApprovalTemplate(
            name="Standard Approval",
            category="default",
            is_default=True,
        )
        db.add(template)
        await db.flush()

        stage1 = ApprovalTemplateStage(
            template_id=template.id,
            stage_order=1,
            stage_name="Manager Review",
            approver_type=ApproverType.ROLE,
            approver_value="manager",
            sla_hours=24,
        )
        stage2 = ApprovalTemplateStage(
            template_id=template.id,
            stage_order=2,
            stage_name="Admin Approval",
            approver_type=ApproverType.ROLE,
            approver_value="admin",
            sla_hours=48,
        )
        db.add_all([stage1, stage2])

        await db.commit()
        print("Seed complete: 3 roles, 1 department, admin (admin@shrus.in / admin123), manager (manager@shrus.in / manager123), 1 application, 1 approval template.")


if __name__ == "__main__":
    asyncio.run(seed())
