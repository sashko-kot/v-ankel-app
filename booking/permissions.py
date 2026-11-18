from rest_framework import permissions


class IsAdminOrReadOnly(permissions.BasePermission):
    """
    Гость может только читать (GET, HEAD, OPTIONS).
    Создавать, изменять и удалять может только авторизованный Администратор.
    """
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)


class GuestCreateAdminManagePermission(permissions.BasePermission):
    """
    - Гость (POST) может отправить заявку без авторизации.
    - Просматривать список, менять статус, выставлять цену и удалять заявки может только Администратор.
    """
    def has_permission(self, request, view):
        if request.method == 'POST':
            return True
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)