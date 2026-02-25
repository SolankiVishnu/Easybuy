from .models import Cart


def cart_count(request):
    count = 0
    try:
        if request.user.is_authenticated:
            cart = Cart.objects.filter(user=request.user).first()
        else:
            cart = Cart.objects.filter(session_key=request.session.session_key).first() if request.session.session_key else None
        if cart:
            count = cart.total_items
    except Exception:
        pass
    return {'cart_count': count}
