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


class AuthorRequiredMixin(RoleRequiredMixin):
    """
    Mixin that requires author role.
    """
    required_role = 'author'


class MultiRoleRequiredMixin(LoginRequiredMixin):
    """
    Mixin that allows access to users with multiple specific roles.
    More flexible than RoleRequiredMixin for complex permissions.
    """
    allowed_roles = []  # List of allowed roles
    require_all_roles = False  # If True, user must have ALL roles
    
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        
        if self.allowed_roles:
            user_roles = [request.user.role] if hasattr(request.user, 'role') else []
            
            if self.require_all_roles:
                # User must have all specified roles
                if not all(role in user_roles for role in self.allowed_roles):
                    raise PermissionDenied(
                        f"This page requires all of the following roles: {', '.join(self.allowed_roles)}"
                    )
            else:
                # User must have at least one of the specified roles
                if not any(role in user_roles for role in self.allowed_roles):
                    raise PermissionDenied(
                        f"This page requires one of the following roles: {', '.join(self.allowed_roles)}"
                    )
        
        return super().dispatch(request, *args, **kwargs)


class VerifiedEmailAndActiveRequiredMixin(LoginRequiredMixin):
    """
    Mixin that requires both authentication, email verification, and active status.
    """
    
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        
        if not request.user.is_active:
            raise PermissionDenied("Your account has been deactivated.")
        
        if not request.user.email_verified:
            return redirect('users:resend_verification')
        
        return super().dispatch(request, *args, **kwargs)


class SuperuserRequiredMixin(LoginRequiredMixin):
    """
    Mixin that requires superuser status.
    """
    
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        
        if not request.user.is_superuser:
            raise PermissionDenied("This page requires superuser privileges.")
        
        return super().dispatch(request, *args, **kwargs)


class ObjectOwnerRequiredMixin:
    """
    Mixin that requires the user to be the owner of the object.
    Must be used with DetailView, UpdateView, DeleteView, etc.
    """
    ownership_field = 'user'  # Field name that contains the owner
    
    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        
        # Check if user owns this object
        if hasattr(obj, self.ownership_field):
            owner = getattr(obj, self.ownership_field)
            if owner != self.request.user:
                raise PermissionDenied("You don't have permission to access this object.")
        else:
            raise AttributeError(f"Object has no field '{self.ownership_field}'")
        
        return obj


class ManuscriptAccessMixin:
    """
    Mixin for manuscript-related views that checks access permissions.
    Users can access manuscripts if they are:
    - The primary contact (author)
    - One of the co-authors
    - Assigned as a reviewer
    - An editor with relevant permissions
    - An administrator
    """
    
    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        user = self.request.user
        
        # Allow administrators and editors
        if user.is_admin() or user.is_editor():
            return obj
        
        # Check if user has manuscript access
        if hasattr(obj, 'can_access'):
            if not obj.can_access(user):
                raise PermissionDenied("You don't have permission to access this manuscript.")
        elif hasattr(obj, 'primary_contact'):
            # Basic check for primary contact
            if obj.primary_contact != user:
                # TODO: Add check for co-authors and assigned reviewers when those models exist
                raise PermissionDenied("You don't have permission to access this manuscript.")
        
        return obj