from django.contrib.auth.mixins import UserPassesTestMixin
from django.urls import reverse_lazy

class AdminRequiredMixin(UserPassesTestMixin):
    login_url = reverse_lazy('accounts:login')

    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.userprofile.role == 'ADMIN'

    def handle_no_permission(self):
        # Optionally add a message here
        return super().handle_no_permission()

class ManagerRequiredMixin(UserPassesTestMixin):
    login_url = reverse_lazy('accounts:login')

    def test_func(self):
        return self.request.user.is_authenticated and (self.request.user.userprofile.role == 'ADMIN' or self.request.user.userprofile.role == 'MANAGER')

    def handle_no_permission(self):
        # Optionally add a message here
        return super().handle_no_permission()

class CashierRequiredMixin(UserPassesTestMixin):
    login_url = reverse_lazy('accounts:login')

    def test_func(self):
        return self.request.user.is_authenticated and (self.request.user.userprofile.role in ['ADMIN', 'MANAGER', 'CASHIER'])

    def handle_no_permission(self):
        # Optionally add a message here
        return super().handle_no_permission()
