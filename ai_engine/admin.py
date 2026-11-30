from django.contrib import admin
from .models import AnalysisResult, FeasibilityAssessment


@admin.register(AnalysisResult)
class AnalysisResultAdmin(admin.ModelAdmin):
    list_display = ('media_file', 'visual_category', 'quality_score', 'confidence_score', 'is_experimental', 'analyzed_at')
    list_filter = ('visual_category', 'is_experimental')


@admin.register(FeasibilityAssessment)
class FeasibilityAssessmentAdmin(admin.ModelAdmin):
    list_display = ('user', 'storage_source', 'category', 'has_backup', 'is_accessible', 'created_at')
    list_filter = ('category', 'storage_source')
