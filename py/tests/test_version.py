from importlib.metadata import PackageNotFoundError, version

import todoosy


def test_version_matches_installed_metadata():
    try:
        expected = version('todoosy')
    except PackageNotFoundError:
        expected = '0.0.0'
    assert todoosy.__version__ == expected
