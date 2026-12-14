def navigation(request):
    return {
        'is_manager': request.user.has_perm('reservations.change_booking'),
    }
