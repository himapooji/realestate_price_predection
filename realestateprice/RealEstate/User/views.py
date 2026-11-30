from django.contrib import auth, messages
from django.contrib.auth.models import User
from django.shortcuts import redirect, render

from .models import RealEstate

_localities = []


def get_localities():
    """Localities with more than 10 listings (cheap: only reads the CSV)."""
    if not _localities:
        import csv
        import os
        from collections import Counter
        from django.conf import settings
        path = os.path.join(settings.BASE_DIR, 'static',
                            'Bengaluru_House_Data.csv')
        with open(path, newline='', encoding='utf-8') as fh:
            counts = Counter((row.get('location') or '').strip()
                             for row in csv.DictReader(fh))
        counts.pop('', None)
        _localities.extend(sorted(k for k, v in counts.items() if v > 10))
    return _localities


def index(request):
    return render(request, "index.html")


def register(request):
    if request.method == "POST":
        first = request.POST.get('fname', '').strip()
        last = request.POST.get('lname', '').strip()
        uname = request.POST.get('uname', '').strip()
        email = request.POST.get('email', '').strip()
        psw = request.POST.get('psw', '')
        psw1 = request.POST.get('psw1', '')
        if not (uname and email and psw):
            messages.error(request, "Please fill in all required fields")
        elif psw != psw1:
            messages.error(request, "Password not matching")
        elif User.objects.filter(username=uname).exists():
            messages.error(request, "Username Exists")
        elif User.objects.filter(email=email).exists():
            messages.error(request, "Email Exists")
        else:
            User.objects.create_user(first_name=first, last_name=last,
                                     email=email, username=uname,
                                     password=psw)
            return redirect('login')
    return render(request, "register.html")


def login(request):
    if request.method == "POST":
        username = request.POST.get('uname', '')
        psw = request.POST.get('psw', '')
        user = auth.authenticate(username=username, password=psw)
        if user is not None:
            auth.login(request, user)
            return redirect('index')
        messages.error(request, "Invalid Credentials")
    return render(request, "login.html")


def logout(request):
    auth.logout(request)
    return redirect('index')


def data(request):
    if not request.user.is_authenticated:
        messages.error(request, "Please log in first")
        return redirect('login')

    ctx = {"localities": get_localities(), "values": {}}

    if request.method == "POST":
        loc = request.POST.get('location', '').strip()
        ctx["values"] = {k: request.POST.get(k, '') for k in
                         ('location', 'sqft', 'bhk', 'bath')}
        try:
            sqft = float(request.POST.get('sqft', ''))
            bath = int(float(request.POST.get('bath', '')))
            bhk = int(float(request.POST.get('bhk', '')))
        except ValueError:
            messages.error(request, "Area, bedrooms and bathrooms must be numbers")
            return render(request, "data.html", ctx)
        if not loc or sqft <= 0 or bath <= 0 or bhk <= 0:
            messages.error(request, "Enter a locality and values greater than zero")
            return render(request, "data.html", ctx)

        from .predictor import predict_price
        price_lakh = max(predict_price(loc, sqft, bath, bhk), 0)
        pred_price = int(round(price_lakh * 100000))  # in INR
        size = "%d BHK" % bhk

        RealEstate.objects.create(location=loc, size=size, bhk=bhk,
                                  sqft=sqft, bath=bath, price=pred_price)
        return render(request, "predict.html", {
            "location": loc, "size": size, "bhk": bhk,
            "sqft": sqft, "bath": bath, "price": pred_price,
            "per_sqft": pred_price / sqft})
    return render(request, "data.html", ctx)


def predict(request):
    if not request.user.is_authenticated:
        return redirect('login')
    return render(request, "predict.html")
