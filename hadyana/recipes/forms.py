from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.forms import inlineformset_factory

from .models import Recipe, Ingredient, Step, Report


class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=False)

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': 'form-control'})


class RecipeForm(forms.ModelForm):
    class Meta:
        model = Recipe
        fields = [
            'title', 'category', 'description', 'image',
            'prep_time_minutes', 'cook_time_minutes', 'servings', 'difficulty',
            'province', 'is_vegetarian',
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Sadza neMuriwo'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'image': forms.ClearableFileInput(attrs={'class': 'form-control'}),
            'prep_time_minutes': forms.NumberInput(attrs={'class': 'form-control'}),
            'cook_time_minutes': forms.NumberInput(attrs={'class': 'form-control'}),
            'servings': forms.NumberInput(attrs={'class': 'form-control'}),
            'difficulty': forms.Select(attrs={'class': 'form-select'}),
            'province': forms.Select(attrs={'class': 'form-select'}),
            'is_vegetarian': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


IngredientFormSet = inlineformset_factory(
    Recipe, Ingredient,
    fields=['quantity', 'name'],
    extra=3, can_delete=True,
    min_num=1, validate_min=True,
    widgets={
        'quantity': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 2 cups'}),
        'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. mealie meal'}),
    }
)

StepFormSet = inlineformset_factory(
    Recipe, Step,
    fields=['instruction'],
    extra=3, can_delete=True,
    min_num=1, validate_min=True,
    widgets={
        'instruction': forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Describe this step...'}),
    }
)


class ReportForm(forms.ModelForm):
    class Meta:
        model = Report
        fields = ['reason', 'details']
        widgets = {
            'reason': forms.Select(attrs={'class': 'form-select'}),
            'details': forms.Textarea(attrs={
                'class': 'form-control', 'rows': 3,
                'placeholder': "e.g. 'Step 3 says 400g mealie meal but the ingredient list says 250g'",
            }),
        }
