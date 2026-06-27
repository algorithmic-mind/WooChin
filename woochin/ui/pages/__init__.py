"""صفحات برنامه (هر کدام یک QWidget مستقل)."""

from __future__ import annotations

from .connections_page import ConnectionsPage
from .extract_page import ExtractPage
from .help_page import HelpPage
from .import_page import ImportPage
from .logs_page import LogsPage
from .mapping_page import MappingPage
from .products_page import ProductsPage
from .projects_page import ProjectsPage

__all__ = [
    "ConnectionsPage",
    "ExtractPage",
    "HelpPage",
    "ImportPage",
    "LogsPage",
    "MappingPage",
    "ProductsPage",
    "ProjectsPage",
]
