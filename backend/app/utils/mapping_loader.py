"""
Mapping configuration loader.

This module handles loading and validating mapping configuration files.
All field name access in the application must go through loaded mappings.
"""

import json
from pathlib import Path
from typing import Dict, Any, List

# Directory containing mapping files (relative to this module)
MAPPINGS_DIR = Path(__file__).parent.parent / "mappings"


def get_available_versions() -> List[str]:
    """
    Returns a list of available mapping versions.
    Scans the mappings directory for mapping_*.json files.
    """
    versions = []
    for file_path in MAPPINGS_DIR.glob("mapping_*.json"):
        # Extract version from filename (e.g., "mapping_v1.json" -> "v1")
        version = file_path.stem.replace("mapping_", "")
        versions.append(version)
    return sorted(versions)


def load_mapping(version: str = "v1") -> Dict[str, Any]:
    """
    Load a mapping configuration by version.
    
    Args:
        version: The mapping version to load (e.g., "v1", "v2")
        
    Returns:
        Dictionary containing the mapping configuration
        
    Raises:
        FileNotFoundError: If the mapping file doesn't exist
        json.JSONDecodeError: If the mapping file is invalid JSON
    """
    mapping_file = MAPPINGS_DIR / f"mapping_{version}.json"
    
    if not mapping_file.exists():
        available = get_available_versions()
        raise FileNotFoundError(
            f"Mapping version '{version}' not found. "
            f"Available versions: {available}"
        )
    
    with open(mapping_file, "r", encoding="utf-8") as f:
        mapping = json.load(f)
    
    # Validate required keys exist
    required_keys = ["excel_config", "excel_to_pdf", "remarks", "validation"]
    missing_keys = [key for key in required_keys if key not in mapping]
    if missing_keys:
        raise ValueError(
            f"Mapping file is missing required keys: {missing_keys}"
        )
    
    return mapping


def get_excel_headers(mapping: Dict[str, Any]) -> List[str]:
    """
    Extract all expected Excel column headers from a mapping.
    
    Args:
        mapping: The loaded mapping configuration
        
    Returns:
        List of Excel column header names
    """
    headers = list(mapping["excel_to_pdf"].keys())
    headers.extend(mapping["remarks"].keys())
    return headers


def get_pdf_fields(mapping: Dict[str, Any]) -> List[str]:
    """
    Extract all expected PDF field names from a mapping.
    
    Args:
        mapping: The loaded mapping configuration
        
    Returns:
        List of PDF field names
    """
    fields = list(mapping["excel_to_pdf"].values())
    fields.extend(mapping["remarks"].values())
    if "metadata_to_pdf" in mapping:
        fields.extend(mapping["metadata_to_pdf"].values())
    return fields
