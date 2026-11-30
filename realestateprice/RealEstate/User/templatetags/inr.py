from django import template

register = template.Library()


def format_inr(value):
    """Format a rupee amount as '₹ 69.9 Lakh' / '₹ 1.25 Cr'."""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return value
    if v >= 10000000:
        return "₹ %.2f Cr" % (v / 10000000)
    if v >= 100000:
        return "₹ %.1f Lakh" % (v / 100000)
    return "₹ {:,.0f}".format(v)


@register.filter(name='inr')
def inr(value):
    return format_inr(value)


@register.filter(name='trim_num')
def trim_num(value):
    """'1056.0' -> '1056', leaves other values alone."""
    try:
        f = float(value)
    except (TypeError, ValueError):
        return value
    return int(f) if f == int(f) else f
