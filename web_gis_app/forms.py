from django import forms
from .models import GISData

class GISDataUploadForm(forms.ModelForm):
    class Meta:
        model = GISData
        fields = ['name', 'vector_file', 'raster_file', 'is_public', 'metadata']
        widgets = {
            'metadata': forms.Textarea(attrs={'rows': 5, 'placeholder': 'Enter metadata as JSON (e.g., {"projection": "EPSG:4326", "keywords": ["river", "Ganga"]}'}),
        }

    def clean(self):
        cleaned_data = super().clean()
        vector_file = cleaned_data.get('vector_file')
        raster_file = cleaned_data.get('raster_file')
        if not vector_file and not raster_file:
            raise forms.ValidationError("At least one of vector_file or raster_file must be provided.")
        return cleaned_data