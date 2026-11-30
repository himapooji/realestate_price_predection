from django.contrib import messages
from django.db.models import Count
from django.shortcuts import redirect, render

from User.models import RealEstate

# NOTE: demo credentials kept from the original project; change for real use.
ADMIN_USER = 'admin'
ADMIN_PASSWORD = 'admin'


def login(request):
    if request.method == "POST":
        usid = request.POST.get('username', '')
        pswd = request.POST.get('password', '')
        if usid == ADMIN_USER and pswd == ADMIN_PASSWORD:
            request.session['is_admin'] = True
            return redirect('adminhome')
        messages.error(request, "Invalid Credentials")
    return render(request, 'adminlogin.html')


def adminhome(request):
    if not request.session.get('is_admin'):
        return redirect('adminlogin')
    real_estate = RealEstate.objects.all().order_by('-id')
    prices = []
    for r in real_estate:
        try:
            prices.append(float(r.price))
        except (TypeError, ValueError):
            pass
    top = (real_estate.values('location').annotate(n=Count('id'))
           .order_by('-n').first())
    return render(request, "adminhome.html", {
        "real_estate": real_estate,
        "total": real_estate.count(),
        "avg_price": sum(prices) / len(prices) if prices else None,
        "top_location": top['location'] if top else None,
    })


def adminlogout(request):
    request.session.pop('is_admin', None)
    return redirect('adminlogin')
