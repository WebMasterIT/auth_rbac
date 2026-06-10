from django.core.management.base import BaseCommand
from accounts.models import User
from access.models import Role, Permission, RolePermission, UserRole

RESOURCES = ["documents", "reports"]
ACTIONS = ["read", "create", "update", "delete"]

# role_name -> list of (resource, action)
ROLE_PERMS = {
    "admin": [(r, a) for r in RESOURCES for a in ACTIONS] + [("rbac", "manage")],
    "manager": [(r, a) for r in RESOURCES for a in ("read", "create", "update")],
    "viewer": [(r, "read") for r in RESOURCES],
}

# email -> (first_name, password, role)
USERS = {
    "admin@example.com":   ("Alice",   "Admin12345",   "admin"),
    "manager@example.com": ("Bob",     "Manager12345", "manager"),
    "viewer@example.com":  ("Carol",   "Viewer12345",  "viewer"),
}


class Command(BaseCommand):
    help = "Seed roles, permissions and test users."

    def handle(self, *args, **opts):
        # permissions
        perms = {}
        for r in RESOURCES:
            for a in ACTIONS:
                p, _ = Permission.objects.get_or_create(resource=r, action=a)
                perms[(r, a)] = p
        perms[("rbac", "manage")], _ = Permission.objects.get_or_create(
            resource="rbac", action="manage",
            defaults={"description": "Manage roles & permissions"})

        # roles + role_permissions
        roles = {}
        for name, pairs in ROLE_PERMS.items():
            role, _ = Role.objects.get_or_create(name=name)
            roles[name] = role
            for pair in pairs:
                RolePermission.objects.get_or_create(role=role, permission=perms[pair])

        # users + user_roles
        for email, (first, pwd, role_name) in USERS.items():
            user, created = User.objects.get_or_create(
                email=email, defaults={"first_name": first})
            if created:
                user.set_password(pwd)
                user.save()
            UserRole.objects.get_or_create(user=user, role=roles[role_name])

        self.stdout.write(self.style.SUCCESS(
            "Seeded: 3 roles, %d permissions, 3 users "
            "(admin@/manager@/viewer@ example.com)." % Permission.objects.count()))
