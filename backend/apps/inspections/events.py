"""Domain signals for the inspection lifecycle.

Services fire these via ``transaction.on_commit`` so downstream work (notifications,
report generation, scoring) only runs once the state change is durably committed.
Receivers are attached in the notifications/reports phases.
"""
import django.dispatch

inspection_submitted = django.dispatch.Signal()  # kwargs: inspection_id
inspection_approved = django.dispatch.Signal()   # kwargs: inspection_id
inspection_published = django.dispatch.Signal()  # kwargs: inspection_id
