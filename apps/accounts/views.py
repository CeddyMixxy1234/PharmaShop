from django.shortcuts import render, redirect
from django.contrib.auth.views import LoginView, LogoutView
from django.views.generic import CreateView, TemplateView, ListView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.db.models import Sum, F
from django.utils import timezone
from datetime import timedelta
from django.contrib.auth import get_user_model

from .models import UserProfile
from .forms import CustomUserCreationForm, CustomUserChangeForm
from apps.sales.models import Sale
from apps.inventory.models import Inventory
from apps.purchases.models import Purchase
from apps.accounts.mixins import AdminRequiredMixin, ManagerRequiredMixin, CashierRequiredMixin

User = get_user_model()

class CustomLoginView(LoginView):
    template_name = 'accounts/login.html'
    redirect_authenticated_user = True

    def get_success_url(self):
        if self.request.user.is_authenticated:
            if hasattr(self.request.user, 'userprofile'):
                if self.request.user.userprofile.role == 'ADMIN':
                    return reverse_lazy('admin:index')
                else:
                    return reverse_lazy('accounts:dashboard')
        return reverse_lazy('accounts:dashboard')

class CustomLogoutView(LogoutView):
    next_page = reverse_lazy('accounts:login')

class RegisterView(AdminRequiredMixin, CreateView):
    form_class = CustomUserCreationForm
    template_name = 'accounts/register.html'
    success_url = reverse_lazy('accounts:login')

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, "Account created successfully! Please log in.")
        return response

class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'accounts/dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['user_profile'] = self.request.user.userprofile if hasattr(self.request.user, 'userprofile') else None

        today = timezone.now().date()

        # Daily Sales Summary
        daily_sales = Sale.objects.filter(date__date=today).aggregate(total=Sum('total_amount'))['total'] or 0

        # Low Stock Count
        low_stock_count = Inventory.objects.filter(quantity__lte=10, expiry_date__gte=today).count()

        # Near Expiry Count (within 60 days)
        sixty_days_from_now = today + timedelta(days=60)
        near_expiry_count = Inventory.objects.filter(
            expiry_date__gte=today,
            expiry_date__lte=sixty_days_from_now
        ).count()

        context.update({
            'daily_sales': daily_sales,
            'low_stock_count': low_stock_count,
            'near_expiry_count': near_expiry_count,
        })

        return context

# User Management Views (Admin Only)
class UserListView(AdminRequiredMixin, ListView):
    model = User
    template_name = 'accounts/user_list.html'
    context_object_name = 'users'
    paginate_by = 10

    def get_queryset(self):
        return User.objects.select_related('userprofile').order_by('username')

class UserCreateView(AdminRequiredMixin, CreateView):
    model = User
    form_class = CustomUserCreationForm
    template_name = 'accounts/user_form.html'
    success_url = reverse_lazy('accounts:user-list')

    def form_valid(self, form):
        messages.success(self.request, "User created successfully!")
        return super().form_valid(form)

class UserUpdateView(AdminRequiredMixin, UpdateView):
    model = User
    form_class = CustomUserChangeForm
    template_name = 'accounts/user_form.html'
    success_url = reverse_lazy('accounts:user-list')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if hasattr(self.object, 'userprofile'):
            context['form'].fields['role'].initial = self.object.userprofile.role
        return context

    def form_valid(self, form):
        messages.success(self.request, "User updated successfully!")
        return super().form_valid(form)

class UserDeleteView(AdminRequiredMixin, DeleteView):
    model = User
    template_name = 'accounts/user_confirm_delete.html'
    success_url = reverse_lazy('accounts:user-list')

    def form_valid(self, form):
        messages.success(self.request, "User deleted successfully!")
        return super().form_valid(form)
