"""Tests for the service configuration."""

import os
import runpy
from unittest import TestCase
from unittest.mock import patch


class TestServiceConfig(TestCase):
    """Service configuration tests"""

    def test_default_database_uri(self):
        """It should use the default database connection settings"""
        with patch.dict(os.environ, {}, clear=True):
            settings = runpy.run_path("service/config.py")

        self.assertEqual(
            settings["SQLALCHEMY_DATABASE_URI"],
            "postgresql://postgres:postgres@localhost:5432/postgres",
        )
