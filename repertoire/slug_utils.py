from django.utils.text import slugify


def production_slug(title, pk):
    letters = dict(zip(
        'абвгдеёжзийклмнопрстуфхцчшщъыьэюя',
        ('a b v g d e e zh z i y k l m n o p r s t u f kh ts ch sh shch '
         '_ y _ e yu ya').split(),
    ))
    text = ''.join(letters.get(c, c) for c in title.lower()).replace('_', '')
    return f'{slugify(text)[:150] or "production"}-{pk}'
