from django.core.management.base import BaseCommand
from accounts.models import User
from access.models import Role, Permission, RolePermission, UserRole

RESOURCES = ["documents", "reports"]
ACTIONS = ["read", "create", "update", "delete"]

# имя_роли -> список пар (ресурс, действие)
ROLE_PERMS = {
    "admin": [(r, a) for r in RESOURCES for a in ACTIONS] + [("rbac", "manage")],
    "manager": [(r, a) for r in RESOURCES for a in ("read", "create", "update")],
    "viewer": [(r, "read") for r in RESOURCES],
}

# email -> (имя, пароль, роль)
USERS = {
    "admin@example.com":   ("Alice",   "Admin12345",   "admin"),
    "manager@example.com": ("Bob",     "Manager12345", "manager"),
    "viewer@example.com":  ("Carol",   "Viewer12345",  "viewer"),
}


class Command(BaseCommand): 
    def handle(self, *args, **opts):
        # права
        perms = {}
        for r in RESOURCES:
            for a in ACTIONS:
                p, _ = Permission.objects.get_or_create(resource=r, action=a)
                perms[(r, a)] = p
        perms[("rbac", "manage")], _ = Permission.objects.get_or_create(
            resource="rbac", action="manage",
            defaults={"description": "Manage roles & permissions"})

        # роли + связи роль-право
        roles = {}
        for name, pairs in ROLE_PERMS.items():
            role, _ = Role.objects.get_or_create(name=name)
            roles[name] = role
            for pair in pairs:
                RolePermission.objects.get_or_create(role=role, permission=perms[pair])

        # пользователи + связи пользователь-роль
        for email, (first, pwd, role_name) in USERS.items():
            user, created = User.objects.get_or_create(
                email=email, defaults={"first_name": first})
            if created:
                user.set_password(pwd)
                user.save()
            UserRole.objects.get_or_create(user=user, role=roles[role_name])

        self.stdout.write(self.style.SUCCESS(
            "Создано: 3 роли, %d прав, 3 пользователя"
            "(admin@/manager@/viewer@ example.com)" % Permission.objects.count()))
