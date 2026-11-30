"""Clinic policy layer of Ploudrli.

The clinic behaviour is the only behaviour: there is no mode switch. A
leftover CLINIC_MODE variable, set or unset, true or false, changes nothing.

This file stays free of imports on purpose: src.models.system imports
src.clinic.config at module load, and a package __init__ that pulled in Flask
or the models would create an import cycle.
"""
