"""Test package marker.

Makes ``tests`` a regular package so ``from tests.n8_helpers import ...``
resolves on Kaggle as well as locally. Without this file, ``tests`` is only
a namespace package and the import failed on the Kaggle V1 run
(ModuleNotFoundError: No module named 'tests.n8_helpers'), the same class
of failure as N7's R10 (tests/ not a package on Kaggle).
"""
