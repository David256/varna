"""Tests for the documentation access helpers (offline)."""

import pytest

from varna import docs_path, list_docs, read_doc

EXPECTED_DOCS = {
    'index.md',
    'api.md',
    'events.md',
    'inline-mode.md',
    'examples.md',
}


class TestDocsPath:
    def test_returns_existing_directory(self):
        path = docs_path()

        assert path.is_dir()
        assert (path / 'index.md').is_file()

    def test_finds_every_expected_doc(self):
        path = docs_path()

        for name in EXPECTED_DOCS:
            assert (path / name).is_file()


class TestListDocs:
    def test_lists_markdown_files(self):
        names = {path.name for path in list_docs()}

        assert EXPECTED_DOCS <= names

    def test_result_is_sorted(self):
        names = [path.name for path in list_docs()]

        assert names == sorted(names)


class TestReadDoc:
    def test_reads_documentation_file(self):
        content = read_doc('index.md')

        assert '# Varna' in content

    def test_missing_documentation_raises(self):
        with pytest.raises(
            FileNotFoundError, match='documentation file not found'
        ):
            read_doc('does-not-exist.md')
