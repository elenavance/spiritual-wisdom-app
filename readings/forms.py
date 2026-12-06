from django import forms

from .models import Rating


class PublicRatingForm(forms.ModelForm):
    class Meta:
        model = Rating
        fields = ("nickname", "stars", "comment", "reading_type")
        widgets = {
            "nickname": forms.TextInput(attrs={"autocomplete": "nickname"}),
            "comment": forms.Textarea(attrs={"rows": 4, "maxlength": 500}),
        }
