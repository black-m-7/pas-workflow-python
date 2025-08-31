"""
Common mixins for PAS Publication Workflow System.
"""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect


class RoleRequiredMixin(LoginRequiredMixin):
    """
    Mixin that requires specific user role(s) for view access.
    """
    required_role = None  # Single role string or list of roles
    
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        
        if self.required_role:
            if isinstance(self.required_role, str):
                required_roles = [self.required_role]
            else:
                required_roles = self.required_role
            
            if not request.user.has_role_permissions(required_roles):
                raise PermissionDenied(
                    f"This page requires one of the following roles: {', '.join(required_roles)}"
                )
        
        return super().dispatch(request, *args, **kwargs)


class EmailVerifiedRequiredMixin(LoginRequiredMixin):
    """
    Mixin that requires email verification for view access.
    """
    
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        
        if not request.user.email_verified:
            return redirect('users:resend_verification')
        
        return super().dispatch(request, *args, **kwargs)


class ProfileCompletedRequiredMixin(LoginRequiredMixin):
    """
    Mixin that requires profile completion for view access.
    """
    
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        
        if not request.user.profile_completed:
            return redirect('users:profile_complete')
        
        return super().dispatch(request, *args, **kwargs)


class AdminRequiredMixin(RoleRequiredMixin):
    """
    Mixin that requires administrator role.
    """
    required_role = 'administrator'


class EditorRequiredMixin(RoleRequiredMixin):
    """
    Mixin that requires any editor role.
    """
    required_role = ['journal_editor', 'section_editor', 'editor_in_chief']


class ReviewerRequiredMixin(RoleRequiredMixin):
    """
    Mixin that requires reviewer or section editor role.
    """
    required_role = ['reviewer', 'section_editor']