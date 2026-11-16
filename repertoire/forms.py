from django import forms

from .models import Production


class ProductionPosterForm(forms.ModelForm):
    class Meta:
        model = Production
        fields = ('poster',)
        widgets = {'poster': forms.ClearableFileInput(
            attrs={'accept': 'image/jpeg,image/png,image/webp'},
        )}

    def clean_poster(self):
        poster = self.cleaned_data['poster']
        if not self.files.get('poster'):
            return poster
        if poster.size > 2 * 1024 * 1024:
            raise forms.ValidationError('Размер афиши превышает 2 МБ.')
        if poster.image.format not in {'JPEG', 'PNG', 'WEBP'}:
            raise forms.ValidationError(
                'Загрузите изображение JPEG, PNG или WebP.',
            )
        return poster
